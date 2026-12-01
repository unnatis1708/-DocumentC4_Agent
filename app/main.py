## Purpose: Run input review and save its validated assessment.
import argparse
import json
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv
from jsonschema import Draft202012Validator

from .agent import build_reviewer
from .documents import load_document
from .graph import build_graph


PROJECT_ROOT = Path(__file__).resolve().parents[1]


## Parse command-line options and run the standalone input review.
def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s | %(message)s',
    )

    ## Collect the architecture, standards, and output file paths.
    parser = argparse.ArgumentParser(
        description='Agent 1: architecture input review')
    parser.add_argument('--architecture', type=Path, required=True)
    parser.add_argument('--standards', type=Path, required=True)
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('outputs/input_assessment.json'),
    )
    args = parser.parse_args()

    try:
        ## Load project settings, requirements, schemas, and source documents.
        load_dotenv(PROJECT_ROOT / '.env')
        assessment_schema = json.loads(
            (PROJECT_ROOT / 'schemas/input_assessment.schema.json')
            .read_text(encoding='utf-8')
        )
        Draft202012Validator.check_schema(assessment_schema)

        input_requirements = (
            PROJECT_ROOT / 'requirements/input_review_requirements.md'
        ).read_text(encoding='utf-8')
        documents = {
            'architecture': load_document(args.architecture),
            'standards': load_document(args.standards),
        }
        metadata = {
            'architecture_document': args.architecture.name,
            'standards_document': args.standards.name,
        }
        input_reviewer = build_reviewer(
            input_requirements,
            assessment_schema,
        )
        workflow_result = build_graph(
            input_reviewer,
            assessment_schema,
        ).invoke({
            'documents': documents,
            'metadata': metadata,
        })

        ## Stop before writing output if assessment validation failed.
        if workflow_result['errors']:
            print(
                'Assessment failed validation; no output written.',
                file=sys.stderr,
            )
            return 1

        ## Write through a temporary file so incomplete output is not published.
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary_output_path = args.output.with_suffix('.tmp')
        temporary_output_path.write_text(
            json.dumps(
                workflow_result['assessment'],
                indent=2,
                ensure_ascii=False,
            ),
            encoding='utf-8',
        )
        temporary_output_path.replace(args.output)

        print(f'Saved {args.output}')
        return 0
    except Exception as exc:
        print(f'Execution failed: {type(exc).__name__}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
