from pathlib import Path
from app.architecture_review import standard_catalog, assemble_diagrams
from app.documents import load_document


def test_all_sample_standards():
    standards = load_document(Path('sample_documents/best_practices.md'))
    entries = standard_catalog(standards)
    assert set(entries) == {f'BP-{i:02d}' for i in range(1, 23)}
    assert all(k in v['excerpt'] for k,v in entries.items())


def test_directed_edges_use_assigned_node_ids():
    nodes = [{'name':'Source'}, {'name':'Target'}]
    data = {'context':{'nodes':[dict(n) for n in nodes]}, 'container':{'nodes':[dict(n) for n in nodes]}}
    facts = [{'source':'Source','target':'Target','statement':'Feeds target','fact_id':'F001'}, {'source':'Target','target':'Absent','statement':'Other','fact_id':'F002'}]
    assemble_diagrams(data,facts)
    for key in data:
        assert data[key]['relationships'] == [{'source':'n1','target':'n2','label':'Feeds target','fact_ids':['F001']}]


def test_section_fallback():
    assert standard_catalog({'S1':'Define access.'}) == {'S1':{'location':'S1','excerpt':'Define access.'}}
