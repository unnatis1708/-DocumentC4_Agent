import logging
from .llm_factory import safe_error
logger = logging.getLogger(__name__)
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .validation import validate_assessment
from .architecture_review import validate_review

class State(TypedDict,total=False):
    documents:dict
    metadata:dict
    assessment:dict
    review:dict
    errors:list[str]
    review_errors:list[str]
    attempts:int
    review_attempts:int


def build_pipeline(agent1,agent2,schema1,schema2,max_attempts=3):
    def first(s):
        try:
            a=agent1(s); a['metadata']=s['metadata']; errors=validate_assessment(a,schema1,s['documents'])
        except Exception as e: a={}; errors=[safe_error(e)]
        logger.info('Agent 1 attempt %s: %s',s.get('attempts',0)+1,errors or 'validated')
        return {'assessment':a,'errors':errors,'attempts':s.get('attempts',0)+1}
    def second(s):
        try:
            r=agent2(s); errors=validate_review(r,schema2,s)
        except Exception as e: r={}; errors=[safe_error(e)]
        logger.info('Agent 2 attempt %s: %s',s.get('review_attempts',0)+1,errors or 'validated')
        return {'review':r,'review_errors':errors,'review_attempts':s.get('review_attempts',0)+1}
    g=StateGraph(State); g.add_node('input_review',first); g.add_node('architecture_review',second); g.add_edge(START,'input_review')
    g.add_conditional_edges('input_review',lambda s: ('input_review' if s['attempts']<max_attempts else END) if s['errors'] else 'architecture_review',{'input_review':'input_review','architecture_review':'architecture_review',END:END})
    g.add_conditional_edges('architecture_review',lambda s:'architecture_review' if s['review_errors'] and s['review_attempts']<max_attempts else END,{'architecture_review':'architecture_review',END:END})
    return g.compile()
