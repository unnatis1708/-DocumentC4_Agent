import json
from pathlib import Path
from app.llm_factory import provider_schema


def test_provider_schema():
    for path in (Path(__file__).resolve().parents[1]/'schemas').glob('*.json'):
        original=json.loads(path.read_text())
        before=json.dumps(original)
        adapted=provider_schema(original)
        assert '$ref' not in json.dumps(adapted)
        assert adapted['required']==original['required']
        assert json.dumps(original)==before
