import logging
from .llm_factory import safe_error
logger = logging.getLogger(__name__)
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .validation import validate_assessment

class ReviewState(TypedDict, total=False):
    documents: dict
    metadata: dict
    assessment: dict
    errors: list[str]
    attempts: int


def build_graph(reviewer, schema, max_attempts=3):
    def review(state):
        attempts = state.get('attempts',0)+1
        try:
            result = reviewer(state)
            if not isinstance(result, dict):
                raise ValueError('Expected structured object')
            result['metadata'] = state['metadata']
            return {'assessment':result,'attempts':attempts,'errors':[]}
        except Exception as exc:
            return {'assessment':{},'attempts':attempts,'errors':[safe_error(exc)]}
    def validate(state):
        errors = state['errors'] or validate_assessment(state['assessment'],schema,state['documents'])
        logger.info('Agent 1 attempt %s: %s', state['attempts'], errors or 'validated')
        return {'errors':errors}
    def route(state):
        return 'review' if state['errors'] and state['attempts'] < max_attempts else END
    graph = StateGraph(ReviewState)
    graph.add_node('review',review)
    graph.add_node('validate',validate)
    graph.add_edge(START,'review')
    graph.add_edge('review','validate')
    graph.add_conditional_edges('validate',route,{'review':'review',END:END})
    return graph.compile()
