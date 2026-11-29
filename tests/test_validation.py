import json
from pathlib import Path
from app.validation import validate_assessment
from app.documents import load_document

schema = json.loads((Path(__file__).resolve().parents[1]/'schemas/input_assessment.schema.json').read_text())

def fixture():
    docs = {'architecture':{'S1':'Spark processes Bronze data.'},'standards':{}}
    data = {'metadata':{'architecture_document':'a.md','standards_document':'b.md'},'assessment_summary':{'status':'sufficient','summary':'Documented processing'},'extracted_facts':[{'fact_id':'F1','category':'technology','subject':'Spark','statement':'Spark processes Bronze data.','source':None,'target':None,'evidence':[{'document_id':'architecture','location':'S1','excerpt':'Spark processes Bronze data.'}]}],'missing_details':[],'clarifying_questions':[]}
    return data,docs

def test_valid():
    data,docs=fixture()
    assert not validate_assessment(data,schema,docs)

def test_fake_evidence():
    data,docs=fixture()
    data['extracted_facts'][0]['evidence'][0]['excerpt']='Kafka'
    assert validate_assessment(data,schema,docs)

def test_duplicate_fact():
    data,docs=fixture()
    data['extracted_facts']*=2
    assert validate_assessment(data,schema,docs)

def test_loader(tmp_path):
    p=tmp_path/'a.md'; p.write_text('# Design\nSpark processes data.')
    assert 'Spark processes data.' in load_document(p)['S1: Design']

def test_bad_question():
    data,docs=fixture()
    data['clarifying_questions']=[{'question_id':'Q1','gap_id':'G9','question':'Which technology?'}]
    assert validate_assessment(data,schema,docs)
