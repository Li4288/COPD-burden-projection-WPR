from pathlib import Path
import runpy,sys
ns=runpy.run_path('tmp/full_revision/render_revision.py',run_name='qa_helpers')
root=Path('output/JTD_retained_main_model_20261112/Review_package/Revised_documents')
for name in sys.argv[1:]:
    qa=Path('tmp/retained_main_qa')/Path(name).stem;qa.mkdir(parents=True,exist_ok=True)
    ns['process'].__globals__['QA']=qa
    ns['process'](root/name)
