from app.evidence import catalog, hydrate_assessment, hydrate_standards
from app.validation import validate_assessment
from test_validation import fixture, schema


def test_catalog_resolves_exact_source():
    data, docs = fixture()
    ev = data['extracted_facts'][0]['evidence'][0]
    ev.update(location='wrong', excerpt='A0001')
    hydrate_assessment(data, catalog(docs))
    assert not validate_assessment(data, schema, docs)


def test_unknown_id_rejected():
    data, docs = fixture()
    data['extracted_facts'][0]['evidence'][0]['excerpt'] = 'A9999'
    hydrate_assessment(data, catalog(docs))
    assert validate_assessment(data, schema, docs)


def test_standard_id_resolves_original_row():
    entries = catalog({'standards': {'S1': '| BP-01 | Define scope. |'}})
    data = {'findings': [{'standard_id':'BP-01','standard_location':'wrong','standard_excerpt':'wrong'}]}
    hydrate_standards(data, entries)
    assert data['findings'][0]['standard_excerpt'] == '| BP-01 | Define scope. |'
    assert data['findings'][0]['standard_location'] == 'S1'
