## Purpose: Test assessment validation and source document loading.
import json
from pathlib import Path

from app.documents import load_document
from app.validation import validate_assessment


## Load the same assessment schema used by the application.
schema = json.loads(
    (
        Path(__file__).resolve().parents[1]
        / 'schemas/input_assessment.schema.json'
    ).read_text()
)


## Build a valid assessment and its matching source documents for test cases.
def fixture():
    source_documents = {
        'architecture': {
            'S1': 'Spark processes Bronze data.',
        },
        'standards': {},
    }
    assessment = {
        'metadata': {
            'architecture_document': 'a.md',
            'standards_document': 'b.md',
        },
        'assessment_summary': {
            'status': 'sufficient',
            'summary': 'Documented processing',
        },
        'extracted_facts': [{
            'fact_id': 'F1',
            'category': 'technology',
            'subject': 'Spark',
            'statement': 'Spark processes Bronze data.',
            'source': None,
            'target': None,
            'evidence': [{
                'document_id': 'architecture',
                'location': 'S1',
                'excerpt': 'Spark processes Bronze data.',
            }],
        }],
        'missing_details': [],
        'clarifying_questions': [],
    }
    return assessment, source_documents


## Accept assessment data that follows the schema and cites real text.
def test_valid():
    assessment, source_documents = fixture()
    assert not validate_assessment(assessment, schema, source_documents)


## Reject evidence text that does not appear in the source document.
def test_fake_evidence():
    assessment, source_documents = fixture()
    assessment['extracted_facts'][0]['evidence'][0]['excerpt'] = 'Kafka'
    assert validate_assessment(assessment, schema, source_documents)


## Reject duplicate fact identifiers.
def test_duplicate_fact():
    assessment, source_documents = fixture()
    assessment['extracted_facts'] *= 2
    assert validate_assessment(assessment, schema, source_documents)


## Check that document headings are included in loaded section names.
def test_loader(tmp_path):
    document_path = tmp_path / 'a.md'
    document_path.write_text('# Design\nSpark processes data.')
    loaded_sections = load_document(document_path)
    assert 'Spark processes data.' in loaded_sections['S1: Design']


## Reject a clarifying question that refers to a missing gap.
def test_bad_question():
    assessment, source_documents = fixture()
    assessment['clarifying_questions'] = [{
        'question_id': 'Q1',
        'gap_id': 'G9',
        'question': 'Which technology?',
    }]
    assert validate_assessment(assessment, schema, source_documents)
