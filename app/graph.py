## Purpose: Run input review, validation, and bounded retries.
import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .llm_factory import safe_error
from .validation import validate_assessment


logger = logging.getLogger(__name__)


## Data passed between review and validation steps.
class ReviewState(TypedDict, total=False):
    documents: dict
    metadata: dict
    assessment: dict
    errors: list[str]
    attempts: int


def build_graph(reviewer, schema, max_attempts=3):
    ## Ask the model for an assessment and record any execution errors.
    def review(state):
        attempt_number = state.get('attempts', 0) + 1
        try:
            assessment = reviewer(state)
            if not isinstance(assessment, dict):
                raise ValueError('Expected structured object')
            assessment['metadata'] = state['metadata']
            return {
                'assessment': assessment,
                'attempts': attempt_number,
                'errors': [],
            }
        except Exception as exc:
            return {
                'assessment': {},
                'attempts': attempt_number,
                'errors': [safe_error(exc)],
            }

    ## Check the assessment against its schema and source documents.
    def validate(state):
        validation_errors = state['errors'] or validate_assessment(
            state['assessment'],
            schema,
            state['documents'],
        )
        logger.info(
            'Agent 1 attempt %s: %s',
            state['attempts'],
            validation_errors or 'validated',
        )
        return {'errors': validation_errors}

    ## Retry the review only when errors remain and attempts are available.
    def route_after_validation(state):
        should_retry = (
            bool(state['errors'])
            and state['attempts'] < max_attempts
        )
        return 'review' if should_retry else END

    ## Connect the steps and compile them into a runnable workflow.
    workflow_graph = StateGraph(ReviewState)
    workflow_graph.add_node('review', review)
    workflow_graph.add_node('validate', validate)
    workflow_graph.add_edge(START, 'review')
    workflow_graph.add_edge('review', 'validate')
    workflow_graph.add_conditional_edges(
        'validate',
        route_after_validation,
        {
            'review': 'review',
            END: END,
        },
    )

    return workflow_graph.compile()
