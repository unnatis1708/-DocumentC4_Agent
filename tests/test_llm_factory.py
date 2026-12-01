## Purpose: Test provider selection and structured output setup without API calls.
import sys
from types import ModuleType

import pytest

from app.llm_factory import get_llm, structured_output


## Stand in for provider chat models so tests need no network access.
class FakeChatModel:
    def __init__(self, **model_parameters):
        self.model_parameters = model_parameters

    def with_structured_output(self, schema, **output_options):
        return schema, output_options


## Register a fake provider module for the factory to import.
def install_fake_provider(monkeypatch, module_name, class_name):
    provider_module = ModuleType(module_name)
    setattr(provider_module, class_name, FakeChatModel)
    monkeypatch.setitem(sys.modules, module_name, provider_module)


## Preserve support for the older Gemini environment variable names.
def test_gemini_legacy_environment_still_works(monkeypatch):
    install_fake_provider(
        monkeypatch,
        'langchain_google_genai',
        'ChatGoogleGenerativeAI',
    )
    monkeypatch.delenv('LLM_PROVIDER', raising=False)
    monkeypatch.delenv('LLM_MODEL', raising=False)
    monkeypatch.delenv('LLM_API_KEY', raising=False)
    monkeypatch.setenv('GEMINI_MODEL', 'legacy-model')
    monkeypatch.setenv('GOOGLE_API_KEY', 'legacy-key')

    chat_model = get_llm()

    assert chat_model.model_parameters['model'] == 'legacy-model'
    assert chat_model.model_parameters['google_api_key'] == 'legacy-key'


@pytest.mark.parametrize(
    (
        'provider_name',
        'module_name',
        'class_name',
        'model_name',
        'api_key',
    ),
    [
        (
            'openai',
            'langchain_openai',
            'ChatOpenAI',
            'gpt-test',
            'openai-key',
        ),
        (
            'claude',
            'langchain_anthropic',
            'ChatAnthropic',
            'claude-test',
            'claude-key',
        ),
        (
            'antigravity',
            'langchain_openai',
            'ChatOpenAI',
            'antigravity-test',
            'antigravity-key',
        ),
    ],
)
## Build each configured provider using the shared environment variables.
def test_configurable_providers(
    monkeypatch,
    provider_name,
    module_name,
    class_name,
    model_name,
    api_key,
):
    install_fake_provider(monkeypatch, module_name, class_name)
    monkeypatch.setenv('LLM_PROVIDER', provider_name)
    monkeypatch.setenv('LLM_MODEL', model_name)
    monkeypatch.setenv('LLM_API_KEY', api_key)
    monkeypatch.setenv('LLM_BASE_URL', 'https://api.example.test/v1')

    chat_model = get_llm()

    assert chat_model.model_parameters['model'] == model_name
    assert chat_model.model_parameters['api_key'] == api_key
    assert (
        chat_model.model_parameters['base_url']
        == 'https://api.example.test/v1'
    )


## Use Claude's compatible structured-output method.
def test_structured_output_selects_compatible_method(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'claude')
    _, structured_output_options = structured_output(
        FakeChatModel(),
        {'type': 'object'},
    )

    assert structured_output_options == {
        'method': 'function_calling',
        'include_raw': True,
    }


## Explain which setting is missing when provider configuration is incomplete.
def test_missing_provider_configuration_is_reported(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'openai')
    monkeypatch.delenv('LLM_MODEL', raising=False)
    monkeypatch.delenv('OPENAI_MODEL', raising=False)

    with pytest.raises(ValueError, match='Set LLM_MODEL'):
        get_llm()
