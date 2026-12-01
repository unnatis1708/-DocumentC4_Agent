## Purpose: Run both review agents and publish the assessment and diagrams.
import argparse
import json
import logging
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

from .agent import build_reviewer
from .architecture_review import build_architecture_reviewer
from .documents import load_document
from .generators import diagrams, report
from .pipeline import build_pipeline


PROJECT_ROOT = Path(__file__).resolve().parents[1]


## Read project configuration and requirement files as UTF-8 text.
def read_project_file(relative_path):
    return (PROJECT_ROOT / relative_path).read_text(encoding='utf-8')


## Parse inputs, run the workflow, and publish its validated results.
def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s | %(message)s',
    )

    ## Collect input document paths and output options from the command line.
    parser = argparse.ArgumentParser()
    parser.add_argument('--architecture', type=Path, required=True)
    parser.add_argument('--standards', type=Path, required=True)
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('outputs'),
    )
    parser.add_argument(
        '--skip-mermaid-render',
        action='store_true',
        help='Development only: skip actual Mermaid parser/render check',
    )
    args = parser.parse_args()

    try:
        ## Load project settings and build both reviewers.
        load_dotenv(PROJECT_ROOT / '.env')

        assessment_schema = json.loads(
            read_project_file('schemas/input_assessment.schema.json'))
        review_schema = json.loads(
            read_project_file('schemas/architecture_review.schema.json'))

        input_requirements = read_project_file(
            'requirements/input_review_requirements.md')
        architecture_requirements = read_project_file(
            'requirements/architecture_review_requirement.md')
        review_template = read_project_file('templates/review.md')

        input_reviewer = build_reviewer(
            input_requirements,
            assessment_schema,
        )
        architecture_reviewer = build_architecture_reviewer(
            architecture_requirements,
            review_template,
            review_schema,
        )
        review_pipeline = build_pipeline(
            input_reviewer,
            architecture_reviewer,
            assessment_schema,
            review_schema,
        )

        ## Load both source documents and pass them through the review workflow.
        documents = {
            'architecture': load_document(args.architecture),
            'standards': load_document(args.standards),
        }
        metadata = {
            'architecture_document': args.architecture.name,
            'standards_document': args.standards.name,
        }
        workflow_result = review_pipeline.invoke({
            'documents': documents,
            'metadata': metadata,
        })

        ## Stop without publishing files if either review failed validation.
        if workflow_result.get('errors') or workflow_result.get('review_errors'):
            print(
                'Validation failed; no new outputs published.',
                file=sys.stderr,
            )
            return 1

        ## Prepare the assessment, report, and C4 diagram source files.
        context_diagram, container_diagram = diagrams(
            workflow_result['review'])
        output_files = {
            'input_assessment.json': json.dumps(
                workflow_result['assessment'],
                indent=2,
                ensure_ascii=False,
            ),
            'review.md': report(
                workflow_result['review'],
                workflow_result['assessment'],
            ),
            'architecture.mmd': context_diagram,
            'architecture_container.mmd': container_diagram,
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            ## Stage every output before publishing any of them.
            for file_name, content in output_files.items():
                (temporary_path / file_name).write_text(
                    content,
                    encoding='utf-8',
                )

            ## Optionally parse and render Mermaid files before publishing.
            if not args.skip_mermaid_render:
                mermaid_cli = (
                    shutil.which('mmdc')
                    or shutil.which('mmdc.cmd')
                )
                if not mermaid_cli:
                    raise RuntimeError(
                        'Install Mermaid CLI or explicitly use '
                        '--skip-mermaid-render')

                diagram_files = (
                    'architecture.mmd',
                    'architecture_container.mmd',
                )
                for file_name in diagram_files:
                    diagram_path = temporary_path / file_name
                    rendered_path = temporary_path / f'{file_name}.svg'
                    subprocess.run(
                        [
                            mermaid_cli,
                            '-i',
                            str(diagram_path),
                            '-o',
                            str(rendered_path),
                        ],
                        check=True,
                        timeout=120,
                        capture_output=True,
                    )

            ## Copy staged files to the requested output directory.
            args.output.mkdir(parents=True, exist_ok=True)
            for file_name in output_files:
                shutil.copyfile(
                    temporary_path / file_name,
                    args.output / file_name,
                )

        print('Saved outputs to', args.output)
        return 0
    except Exception as exc:
        print('Execution failed:', type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
