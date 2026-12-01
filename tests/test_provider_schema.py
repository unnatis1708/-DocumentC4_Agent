## Purpose: Check that schemas are adapted for providers without losing required fields.
import json
from pathlib import Path

from app.llm_factory import provider_schema


## Ensure provider schemas remove references without changing the source schema.
def test_provider_schema():
    schemas_directory = Path(__file__).resolve().parents[1] / 'schemas'
    for schema_path in schemas_directory.glob('*.json'):
        original_schema = json.loads(schema_path.read_text())
        original_schema_json = json.dumps(original_schema)
        provider_compatible_schema = provider_schema(original_schema)

        assert '$ref' not in json.dumps(provider_compatible_schema)
        assert (
            provider_compatible_schema['required']
            == original_schema['required']
        )
        assert json.dumps(original_schema) == original_schema_json
