import pytest
from app.llm_factory import invoke_structured

class Fake:
    def __init__(self, response): self.response=response
    def invoke(self, messages): return self.response

def test_parsed():
    assert invoke_structured(Fake({'parsed': {'x': 1}, 'parsing_error': None}), []) == {'x': 1}

def test_parse_error():
    with pytest.raises(ValueError, match='parsing failed'):
        invoke_structured(Fake({'parsed': None, 'parsing_error': ValueError('secret')}), [])

def test_missing_parsed():
    with pytest.raises(ValueError, match='not an object'):
        invoke_structured(Fake({'parsed': None}), [])
