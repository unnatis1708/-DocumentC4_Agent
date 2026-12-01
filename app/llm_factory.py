## Purpose: Configure the selected AI provider and its structured responses.
import json
import os

from dotenv import load_dotenv


## Normalize provider aliases to the names used by the factory.
def _get_provider_name():
    provider_name = os.getenv('LLM_PROVIDER', 'google').strip().lower()
    provider_aliases = {
        'gemini': 'google',
        'claude': 'anthropic',
        'gpt': 'openai',
        'custom': 'openai-compatible',
        'antigravity': 'openai-compatible',
    }
    return provider_aliases.get(provider_name, provider_name)


## Read the first available value from the environment.
def _get_configured_setting(primary_setting, *fallback_settings):
    setting_names = (primary_setting,) + fallback_settings
    for setting_name in setting_names:
        setting_value = os.getenv(setting_name)
        if setting_value:
            return setting_value
    return None


## Create a chat model using the selected provider's settings.
def get_llm():
    load_dotenv()
    provider_name = _get_provider_name()
    provider_settings = {
        'google': ('GEMINI_MODEL', 'GOOGLE_API_KEY'),
        'openai': ('OPENAI_MODEL', 'OPENAI_API_KEY'),
        'anthropic': ('ANTHROPIC_MODEL', 'ANTHROPIC_API_KEY'),
        'openai-compatible': (
            'ANTIGRAVITY_MODEL',
            'ANTIGRAVITY_API_KEY',
        ),
    }
    if provider_name not in provider_settings:
        raise ValueError(
            'Unsupported LLM_PROVIDER; use google, openai, anthropic, '
            'or openai-compatible'
        )

    model_setting, api_key_setting = provider_settings[provider_name]
    model_name = _get_configured_setting('LLM_MODEL', model_setting)
    if not model_name:
        raise ValueError(
            f'Set LLM_MODEL for the {provider_name} provider')

    api_key = _get_configured_setting('LLM_API_KEY', api_key_setting)
    if not api_key:
        raise ValueError(
            f'Set LLM_API_KEY for the {provider_name} provider')

    max_output_tokens = int(os.getenv('MAX_OUTPUT_TOKENS', '16384'))
    base_url_setting = {
        'openai': 'OPENAI_BASE_URL',
        'anthropic': 'ANTHROPIC_BASE_URL',
        'openai-compatible': 'ANTIGRAVITY_BASE_URL',
    }.get(provider_name, 'OPENAI_BASE_URL')
    base_url = _get_configured_setting(
        'LLM_BASE_URL',
        base_url_setting,
    )

    if provider_name == 'google':
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=api_key,
            vertexai=False,
            temperature=0,
            max_tokens=max_output_tokens,
            max_retries=0,
            timeout=180,
        )

    if provider_name == 'anthropic':
        from langchain_anthropic import ChatAnthropic

        model_options = {
            'model': model_name,
            'api_key': api_key,
            'temperature': 0,
            'max_tokens': max_output_tokens,
            'max_retries': 0,
            'timeout': 180,
        }
        if base_url:
            model_options['base_url'] = base_url
        return ChatAnthropic(**model_options)

    from langchain_openai import ChatOpenAI

    model_options = {
        'model': model_name,
        'api_key': api_key,
        'temperature': 0,
        'max_tokens': max_output_tokens,
        'max_retries': 0,
        'timeout': 180,
    }
    if base_url:
        model_options['base_url'] = base_url
    return ChatOpenAI(**model_options)


## Adapt the local schema to the format sent to the model provider.
def provider_schema(schema):
    # Inline local references and remove constraints handled by local validation.
    # The original schema remains authoritative for local validation.
    def visit_schema_node(schema_node):
        if isinstance(schema_node, list):
            return [
                visit_schema_node(list_item)
                for list_item in schema_node
            ]
        if not isinstance(schema_node, dict):
            return schema_node
        if '$ref' in schema_node:
            schema_reference = schema_node['$ref']
            if not schema_reference.startswith('#/$defs/'):
                raise ValueError('Unsupported schema reference')
            definition_name = schema_reference.split('/')[-1]
            return visit_schema_node(schema['$defs'][definition_name])

        removed_constraints = {
            '$schema',
            '$defs',
            'additionalProperties',
            'minLength',
            'pattern',
            'title',
        }
        provider_schema_node = {}
        for field_name, field_value in schema_node.items():
            if field_name in removed_constraints:
                continue
            if field_name == 'properties':
                provider_schema_node[field_name] = {
                    property_name: visit_schema_node(property_schema)
                    for property_name, property_schema in field_value.items()
                }
            else:
                provider_schema_node[field_name] = visit_schema_node(
                    field_value)

        return provider_schema_node

    return visit_schema_node(schema)


## Bind a provider-compatible structured-output method to the model.
def structured_output(model, schema):
    structured_output_method = os.getenv('LLM_STRUCTURED_OUTPUT_METHOD')
    if not structured_output_method:
        structured_output_method = (
            'function_calling'
            if _get_provider_name() in {
                'anthropic',
                'openai-compatible',
                'custom',
                'antigravity',
            }
            else 'json_schema'
        )
    return model.with_structured_output(
        provider_schema(schema),
        method=structured_output_method,
        include_raw=True,
    )


## Invoke the model and reject missing or malformed structured results.
def invoke_structured(structured, messages):
    response = structured.invoke(messages)
    if response.get('parsing_error') is not None:
        raise ValueError(
            'Structured response parsing failed: '
            + type(response['parsing_error']).__name__
        )
    parsed_response = response.get('parsed')
    if not isinstance(parsed_response, dict):
        raise ValueError('Structured response is not an object')
    return parsed_response


## Return useful error details without exposing full provider responses.
def safe_error(exc):
    error_message = str(exc)
    safe_messages = (
        'Structured response parsing failed:',
        'Structured response is not an object',
        'Input exceeds conservative',
        'Incomplete standards batch',
        'Duplicate standard identifier',
    )
    if error_message.startswith(safe_messages):
        return type(exc).__name__ + ': ' + error_message

    http_status = getattr(exc, 'status_code', None) or getattr(exc, 'code', None)
    if isinstance(http_status, int):
        return f'{type(exc).__name__} (HTTP {http_status})'
    return type(exc).__name__


## Estimate request size before sending content to the provider.
def check_budget(messages, schema):
    # Conservative UTF-8 byte budget; avoids extra remote token-count calls.
    message_bytes = sum(
        len(str(message.content).encode('utf-8'))
        for message in messages
    )
    schema_bytes = len(
        json.dumps(provider_schema(schema)).encode('utf-8'))
    estimated_input_bytes = message_bytes + schema_bytes
    maximum_input_bytes = int(
        os.getenv('MAX_INPUT_BYTES', os.getenv('MAX_INPUT_TOKENS', '60000'))
    )
    if estimated_input_bytes > maximum_input_bytes:
        raise ValueError(
            'Input exceeds conservative preflight budget; shorten documents '
            'or adjust limit'
        )
