import json
import os
from dotenv import load_dotenv


def get_llm():
    from langchain_google_genai import ChatGoogleGenerativeAI
    load_dotenv()
    key = os.getenv('GOOGLE_API_KEY')
    if not key:
        raise ValueError('Set GOOGLE_API_KEY in .env')
    return ChatGoogleGenerativeAI(
        model=os.environ['GEMINI_MODEL'],
        google_api_key=key, vertexai=False, temperature=0,
        max_tokens=int(os.getenv('MAX_OUTPUT_TOKENS', '16384')),
        max_retries=0, timeout=180)


def provider_schema(schema):
    # Inline local references and remove constraints not needed by Gemini.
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
    return model.with_structured_output(provider_schema(schema), method='json_schema', include_raw=True)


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
