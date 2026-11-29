import logging
import argparse
import json
import sys
from pathlib import Path
from dotenv import load_dotenv
from jsonschema import Draft202012Validator
from .documents import load_document
from .agent import build_reviewer
from .graph import build_graph

ROOT = Path(__file__).resolve().parents[1]

def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    parser = argparse.ArgumentParser(description='Agent 1: architecture input review')
    parser.add_argument('--architecture',type=Path,required=True)
    parser.add_argument('--standards',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=Path('outputs/input_assessment.json'))
    args = parser.parse_args()
    try:
        load_dotenv(ROOT/'.env')
        schema = json.loads((ROOT/'schemas/input_assessment.schema.json').read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
        requirements = (ROOT/'requirements/input_review_requirements.md').read_text(encoding='utf-8')
        docs = {'architecture':load_document(args.architecture),'standards':load_document(args.standards)}
        metadata = {'architecture_document':args.architecture.name,'standards_document':args.standards.name}
        result = build_graph(build_reviewer(requirements,schema),schema).invoke({'documents':docs,'metadata':metadata})
        if result['errors']:
            print('Assessment failed validation; no output written.',file=sys.stderr)
            return 1
        args.output.parent.mkdir(parents=True,exist_ok=True)
        temp = args.output.with_suffix('.tmp')
        temp.write_text(json.dumps(result['assessment'],indent=2,ensure_ascii=False),encoding='utf-8')
        temp.replace(args.output)
        print(f'Saved {args.output}')
        return 0
    except Exception as exc:
        print(f'Execution failed: {type(exc).__name__}',file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
