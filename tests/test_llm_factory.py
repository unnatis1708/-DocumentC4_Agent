import sys
from types import ModuleType

import pytest

from app.llm_factory import get_llm, structured_output


class FakeChat:
    def __init__(self, **kwargs):
        self.options = kwargs

    def with_structured_output(self, schema, **kwargs):
        return schema, kwargs


def install_fake_provider(monkeypatch, module_name, class_name):
    module = ModuleType(module_name)
    setattr(module, class_name, FakeChat)
    monkeypatch.setitem(sys.modules, module_name, module)


def test_gemini_legacy_environment_still_works(monkeypatch):
    install_fake_provider(
        monkeypatch, 'langchain_google_genai', 'ChatGoogleGenerativeAI')
    monkeypatch.delenv('LLM_PROVIDER', raising=False)
    monkeypatch.delenv('LLM_MODEL', raising=False)
    monkeypatch.delenv('LLM_API_KEY', raising=False)
    monkeypatch.setenv('GEMINI_MODEL', 'legacy-model')
    monkeypatch.setenv('GOOGLE_API_KEY', 'legacy-key')

    llm = get_llm()

    assert llm.options['model'] == 'legacy-model'
    assert llm.options['google_api_key'] == 'legacy-key'


@pytest.mark.parametrize(
    ('provider', 'module_name', 'class_name', 'model', 'key'),
    [
        ('openai', 'langchain_openai', 'ChatOpenAI', 'gpt-test', 'openai-key'),
        ('claude', 'langchain_anthropic', 'ChatAnthropic', 'claude-test', 'claude-key'),
        (
            'antigravity', 'langchain_openai', 'ChatOpenAI',
            'antigravity-test', 'antigravity-key',
        ),
    ],
)
def test_configurable_providers(monkeypatch, provider, module_name, class_name, model, key):
    install_fake_provider(monkeypatch, module_name, class_name)
    monkeypatch.setenv('LLM_PROVIDER', provider)
    monkeypatch.setenv('LLM_MODEL', model)
    monkeypatch.setenv('LLM_API_KEY', key)
    monkeypatch.setenv('LLM_BASE_URL', 'https://api.example.test/v1')

    llm = get_llm()

    assert llm.options['model'] == model
    assert llm.options['api_key'] == key
    assert llm.options['base_url'] == 'https://api.example.test/v1'


def test_structured_output_selects_compatible_method(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'claude')
    _, options = structured_output(FakeChat(), {'type': 'object'})
    assert options == {'method': 'function_calling', 'include_raw': True}


def test_missing_provider_configuration_is_reported(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'openai')
    monkeypatch.delenv('LLM_MODEL', raising=False)
    monkeypatch.delenv('OPENAI_MODEL', raising=False)

    with pytest.raises(ValueError, match='Set LLM_MODEL'):
        get_llm()
