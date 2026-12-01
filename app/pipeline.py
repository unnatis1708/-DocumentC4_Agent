## Purpose: Run both review agents with validation and bounded retries.
import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .architecture_review import validate_review
from .llm_factory import safe_error
from .validation import validate_assessment


logger = logging.getLogger(__name__)


## Shared information passed between the two review agents.
class State(TypedDict, total=False):
    documents: dict
    metadata: dict
    assessment: dict
    review: dict
    errors: list[str]
    review_errors: list[str]
    attempts: int
    review_attempts: int


## Connect input review and architecture review into one workflow.
def build_pipeline(agent1, agent2, schema1, schema2, max_attempts=3):
    input_reviewer = agent1
    architecture_reviewer = agent2
    assessment_schema = schema1
    review_schema = schema2

    ## Extract facts, attach document metadata, and validate the assessment.
    def review_input_documents(state):
        try:
            assessment = input_reviewer(state)
            assessment['metadata'] = state['metadata']
            validation_errors = validate_assessment(
                assessment,
                assessment_schema,
                state['documents'],
            )
        except Exception as exc:
            assessment = {}
            validation_errors = [safe_error(exc)]

        attempt_number = state.get('attempts', 0) + 1
        logger.info(
            'Agent 1 attempt %s: %s',
            attempt_number,
            validation_errors or 'validated',
        )
        return {
            'assessment': assessment,
            'errors': validation_errors,
            'attempts': attempt_number,
        }

    ## Review the architecture and validate findings and diagrams.
    def review_architecture(state):
        try:
            review = architecture_reviewer(state)
            validation_errors = validate_review(
                review,
                review_schema,
                state,
            )
        except Exception as exc:
            review = {}
            validation_errors = [safe_error(exc)]

        attempt_number = state.get('review_attempts', 0) + 1
        logger.info(
            'Agent 2 attempt %s: %s',
            attempt_number,
            validation_errors or 'validated',
        )
        return {
            'review': review,
            'review_errors': validation_errors,
            'review_attempts': attempt_number,
        }

    ## Retry input review when validation fails and attempts remain.
    def route_after_input_review(state):
        if not state['errors']:
            return 'architecture_review'
        if state['attempts'] < max_attempts:
            return 'input_review'
        return END

    ## Retry architecture review when validation fails and attempts remain.
    def route_after_architecture_review(state):
        if (
            state['review_errors']
            and state['review_attempts'] < max_attempts
        ):
            return 'architecture_review'
        return END

    ## Connect both review stages and compile the workflow.
    workflow_graph = StateGraph(State)
    workflow_graph.add_node('input_review', review_input_documents)
    workflow_graph.add_node('architecture_review', review_architecture)
    workflow_graph.add_edge(START, 'input_review')
    workflow_graph.add_conditional_edges(
        'input_review',
        route_after_input_review,
        {
            'input_review': 'input_review',
            'architecture_review': 'architecture_review',
            END: END,
        },
    )
    workflow_graph.add_conditional_edges(
        'architecture_review',
        route_after_architecture_review,
        {
            'architecture_review': 'architecture_review',
            END: END,
        },
    )

    return workflow_graph.compile()
