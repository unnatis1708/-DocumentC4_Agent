## Purpose: Test how evidence references are resolved and checked.
from app.evidence import catalog, hydrate_assessment, hydrate_standards
from app.validation import validate_assessment
from test_validation import fixture as create_assessment_fixture
from test_validation import schema as assessment_schema


## Check that a known source can repair an incorrect evidence location.
def test_catalog_resolves_exact_source():
    assessment, source_documents = create_assessment_fixture()
    evidence_reference = (
        assessment['extracted_facts'][0]['evidence'][0]
    )
    evidence_reference.update(location='wrong', excerpt='A0001')
    evidence_entries = catalog(source_documents)

    hydrate_assessment(assessment, evidence_entries)

    assert not validate_assessment(
        assessment,
        assessment_schema,
        source_documents,
    )


## Check that unknown evidence identifiers fail assessment validation.
def test_unknown_id_rejected():
    assessment, source_documents = create_assessment_fixture()
    evidence_reference = (
        assessment['extracted_facts'][0]['evidence'][0]
    )
    evidence_reference['excerpt'] = 'A9999'
    evidence_entries = catalog(source_documents)

    hydrate_assessment(assessment, evidence_entries)

    assert validate_assessment(
        assessment,
        assessment_schema,
        source_documents,
    )


## Check that a standard reference resolves to its original source row.
def test_standard_id_resolves_original_row():
    evidence_entries = catalog({
        'standards': {
            'S1': '| BP-01 | Define scope. |',
        },
    })
    review_data = {
        'findings': [{
            'standard_id': 'BP-01',
            'standard_location': 'wrong',
            'standard_excerpt': 'wrong',
        }],
    }

    hydrate_standards(review_data, evidence_entries)

    assert (
        review_data['findings'][0]['standard_excerpt']
        == '| BP-01 | Define scope. |'
    )
    assert review_data['findings'][0]['standard_location'] == 'S1'
