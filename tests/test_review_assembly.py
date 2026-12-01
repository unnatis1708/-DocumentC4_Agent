## Purpose: Test review evidence and relationship assembly for diagrams.
from pathlib import Path

from app.architecture_review import assemble_diagrams, standard_catalog
from app.documents import load_document


## Check that the catalog includes every sample standard with its source text.
def test_all_sample_standards():
    standards_by_section = load_document(
        Path('sample_documents/best_practices.md'))
    standards_by_id = standard_catalog(standards_by_section)

    expected_standard_ids = {
        f'BP-{number:02d}'
        for number in range(1, 23)
    }
    assert set(standards_by_id) == expected_standard_ids
    assert all(
        standard_id in entry['excerpt']
        for standard_id, entry in standards_by_id.items()
    )


## Keep diagram edges tied to assigned node IDs and skip unknown endpoints.
def test_directed_edges_use_assigned_node_ids():
    diagram_nodes = [
        {'name': 'Source'},
        {'name': 'Target'},
    ]
    diagram_data = {
        'context': {
            'nodes': [dict(node) for node in diagram_nodes],
        },
        'container': {
            'nodes': [dict(node) for node in diagram_nodes],
        },
    }
    extracted_facts = [
        {
            'source': 'Source',
            'target': 'Target',
            'statement': 'Feeds target',
            'fact_id': 'F001',
        },
        {
            'source': 'Target',
            'target': 'Absent',
            'statement': 'Other',
            'fact_id': 'F002',
        },
    ]

    assemble_diagrams(diagram_data, extracted_facts)

    expected_relationships = [{
        'source': 'n1',
        'target': 'n2',
        'label': 'Feeds target',
        'fact_ids': ['F001'],
    }]
    for diagram_type in diagram_data:
        assert (
            diagram_data[diagram_type]['relationships']
            == expected_relationships
        )


## Use the document section as an ID when a standard has no explicit ID.
def test_section_fallback():
    standards_by_section = {'S1': 'Define access.'}
    assert standard_catalog(standards_by_section) == {
        'S1': {
            'location': 'S1',
            'excerpt': 'Define access.',
        },
    }
