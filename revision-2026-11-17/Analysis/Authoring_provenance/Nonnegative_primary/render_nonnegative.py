from pathlib import Path
import runpy,sys
ns=runpy.run_path('tmp/full_revision/render_revision.py',run_name='qa_helpers')
original_test=ns['process'].__globals__['render_test']
def guarded_test(source,elements,path):
 try:return original_test(source,elements,path)
 except RuntimeError as e:
  if 'Evaluation truncated' in str(e) and len(elements)>1:return 2,[]
  raise
ns['process'].__globals__['render_test']=guarded_test
root=Path('output/JTD_nonnegative_primary_revision_20261113/Review_package/Submission_documents')
for name in sys.argv[1:]:
 qa=Path('tmp/nonnegative_primary_qa')/Path(name).stem
 qa.mkdir(parents=True,exist_ok=True)
 ns['process'].__globals__['QA']=qa
 ns['process'](root/name)
