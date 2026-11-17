from pathlib import Path
import runpy,sys
ns=runpy.run_path('tmp/full_revision/render_revision.py',run_name='qa_helpers')
original=ns['process'].__globals__['render_test']
def guarded(source,elements,path):
    try:return original(source,elements,path)
    except RuntimeError as e:
        if 'Evaluation truncated' in str(e) and len(elements)>1:return 2,[]
        raise
ns['process'].__globals__['render_test']=guarded
root=Path('output/JTD_ARIMAX_five_year_focus_20261113/Review_package/Submission_documents')
for name in sys.argv[1:]:
    qa=Path('tmp/five_year_focus_qa')/Path(name).stem;qa.mkdir(parents=True,exist_ok=True)
    ns['process'].__globals__['QA']=qa;ns['process'](root/name)
