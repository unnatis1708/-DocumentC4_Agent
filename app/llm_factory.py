import json
import os
from dotenv import load_dotenv


def _provider():
    name = os.getenv('LLM_PROVIDER', 'google').strip().lower()
    aliases = {
        'gemini': 'google',
        'claude': 'anthropic',
        'gpt': 'openai',
        'custom': 'openai-compatible',
        'antigravity': 'openai-compatible',
    }
    return aliases.get(name, name)


def _setting(primary, *fallbacks):
    for name in (primary,) + fallbacks:
        value = os.getenv(name)
        if value:
            return value
    return None


def get_llm():
    load_dotenv()
    provider = _provider()
    providers = {
        'google': ('GEMINI_MODEL', 'GOOGLE_API_KEY'),
        'openai': ('OPENAI_MODEL', 'OPENAI_API_KEY'),
        'anthropic': ('ANTHROPIC_MODEL', 'ANTHROPIC_API_KEY'),
        'openai-compatible': ('ANTIGRAVITY_MODEL', 'ANTIGRAVITY_API_KEY'),
    }
    if provider not in providers:
        raise ValueError(
            'Unsupported LLM_PROVIDER; use google, openai, anthropic, '
            'or openai-compatible'
        )
    model_setting, key_setting = providers[provider]
    model = _setting('LLM_MODEL', model_setting)
    if not model:
        raise ValueError(f'Set LLM_MODEL for the {provider} provider')
    key = _setting('LLM_API_KEY', key_setting)
    if not key:
        raise ValueError(f'Set LLM_API_KEY for the {provider} provider')
    max_tokens = int(os.getenv('MAX_OUTPUT_TOKENS', '16384'))
    base_url_setting = {
        'openai': 'OPENAI_BASE_URL',
        'anthropic': 'ANTHROPIC_BASE_URL',
        'openai-compatible': 'ANTIGRAVITY_BASE_URL',
    }.get(provider, 'OPENAI_BASE_URL')
    base_url = _setting('LLM_BASE_URL', base_url_setting)

    if provider == 'google':
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model, google_api_key=key, vertexai=False, temperature=0,
            max_tokens=max_tokens, max_retries=0, timeout=180)
    if provider == 'anthropic':
        from langchain_anthropic import ChatAnthropic
        options = {
            'model': model, 'api_key': key, 'temperature': 0,
            'max_tokens': max_tokens, 'max_retries': 0, 'timeout': 180,
        }
        if base_url:
            options['base_url'] = base_url
        return ChatAnthropic(**options)

    from langchain_openai import ChatOpenAI
    options = {
        'model': model, 'api_key': key, 'temperature': 0,
        'max_tokens': max_tokens, 'max_retries': 0, 'timeout': 180,
    }
    if base_url:
        options['base_url'] = base_url
    return ChatOpenAI(**options)


def provider_schema(schema):
    # Inline local references and remove constraints handled by local validation.
    # The original schema remains authoritative for local validation.
    def visit(node):
        if isinstance(node, list):
            return [visit(x) for x in node]
        if not isinstance(node, dict):
            return node
        if '$ref' in node:
            ref = node['$ref']
            if not ref.startswith('#/$defs/'):
                raise ValueError('Unsupported schema reference')
            return visit(schema['$defs'][ref.split('/')[-1]])
        return {k: ({n: visit(v) for n,v in x.items()} if k == 'properties' else visit(x))
                for k,x in node.items() if k not in {'$schema','$defs','additionalProperties','minLength','pattern','title'}}
    return visit(schema)


def structured_output(model, schema):
    method = os.getenv('LLM_STRUCTURED_OUTPUT_METHOD')
    if not method:
        method = 'function_calling' if _provider() in {
            'anthropic', 'openai-compatible', 'custom', 'antigravity'
        } else 'json_schema'
    return model.with_structured_output(
        provider_schema(schema), method=method, include_raw=True)


def invoke_structured(structured, messages):
    response = structured.invoke(messages)
    if response.get('parsing_error') is not None:
        raise ValueError('Structured response parsing failed: ' + type(response['parsing_error']).__name__)
    parsed = response.get('parsed')
    if not isinstance(parsed, dict):
        raise ValueError('Structured response is not an object')
    return parsed


def safe_error(exc):
    message = str(exc)
    if message.startswith(('Structured response parsing failed:', 'Structured response is not an object', 'Input exceeds conservative', 'Incomplete standards batch', 'Duplicate standard identifier')):
        return type(exc).__name__ + ': ' + message
    code = getattr(exc, 'status_code', None) or getattr(exc, 'code', None)
    return type(exc).__name__ + (f' (HTTP {code})' if isinstance(code, int) else '')


def check_budget(messages, schema):
    # Conservative UTF-8 byte budget; avoids extra remote token-count calls.
    size = sum(len(str(m.content).encode('utf-8')) for m in messages)
    size += len(json.dumps(provider_schema(schema)).encode('utf-8'))
    if size > int(os.getenv('MAX_INPUT_BYTES', os.getenv('MAX_INPUT_TOKENS','60000'))):
        raise ValueError('Input exceeds conservative preflight budget; shorten documents or adjust limit')
