## Purpose: Test successful and failed structured model responses.
import pytest

from app.llm_factory import invoke_structured


## Fake model returns prepared responses without making an API call.
class FakeStructuredModel:
    def __init__(self, structured_response):
        self.structured_response = structured_response

    def invoke(self, messages):
        return self.structured_response


## A valid parsed object is returned to the caller.
def test_parsed():
    structured_response = {
        'parsed': {'x': 1},
        'parsing_error': None,
    }

    assert invoke_structured(
        FakeStructuredModel(structured_response),
        [],
    ) == {'x': 1}


## A parsing error is surfaced as a clear exception.
def test_parse_error():
    structured_response = {
        'parsed': None,
        'parsing_error': ValueError('secret'),
    }

    with pytest.raises(ValueError, match='parsing failed'):
        invoke_structured(
            FakeStructuredModel(structured_response),
            [],
        )


## A response without a parsed object is rejected.
def test_missing_parsed():
    structured_response = {'parsed': None}

    with pytest.raises(ValueError, match='not an object'):
        invoke_structured(
            FakeStructuredModel(structured_response),
            [],
        )
