import logging
import argparse,json,sys,subprocess,shutil,tempfile
from pathlib import Path
from dotenv import load_dotenv
from .documents import load_document
from .agent import build_reviewer
from .architecture_review import build_architecture_reviewer
from .pipeline import build_pipeline
from .generators import diagrams,report
ROOT=Path(__file__).resolve().parents[1]
def read(p): return (ROOT/p).read_text(encoding='utf-8')
def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    p=argparse.ArgumentParser(); p.add_argument('--architecture',type=Path,required=True); p.add_argument('--standards',type=Path,required=True); p.add_argument('--output',type=Path,default=Path('outputs')); p.add_argument('--skip-mermaid-render',action='store_true',help='Development only: skip actual Mermaid parser/render check'); a=p.parse_args()
    try:
        load_dotenv(ROOT/'.env'); s1=json.loads(read('schemas/input_assessment.schema.json')); s2=json.loads(read('schemas/architecture_review.schema.json'))
        g=build_pipeline(build_reviewer(read('requirements/input_review_requirements.md'),s1),build_architecture_reviewer(read('requirements/architecture_review_requirement.md'),read('templates/review.md'),s2),s1,s2)
        result=g.invoke({'documents':{'architecture':load_document(a.architecture),'standards':load_document(a.standards)},'metadata':{'architecture_document':a.architecture.name,'standards_document':a.standards.name}})
        if result.get('errors') or result.get('review_errors'): print('Validation failed; no new outputs published.',file=sys.stderr); return 1
        d1,d2=diagrams(result['review']); files={'input_assessment.json':json.dumps(result['assessment'],indent=2,ensure_ascii=False),'review.md':report(result['review'],result['assessment']),'architecture.mmd':d1,'architecture_container.mmd':d2}
        with tempfile.TemporaryDirectory() as tmp:
            for name,content in files.items(): (Path(tmp)/name).write_text(content,encoding='utf-8')
            if not a.skip_mermaid_render:
                cli=shutil.which('mmdc') or shutil.which('mmdc.cmd')
                if not cli: raise RuntimeError('Install Mermaid CLI or explicitly use --skip-mermaid-render')
                for name in ('architecture.mmd','architecture_container.mmd'): subprocess.run([cli,'-i',str(Path(tmp)/name),'-o',str(Path(tmp)/(name+'.svg'))],check=True,timeout=120,capture_output=True)
            a.output.mkdir(parents=True,exist_ok=True)
            for name in files: shutil.copyfile(Path(tmp)/name,a.output/name)
        print('Saved outputs to',a.output); return 0
    except Exception as e: print('Execution failed:',type(e).__name__,file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
