from pathlib import Path
import runpy,sys
ns=runpy.run_path('tmp/full_revision/render_revision.py',run_name='qa_helpers')
qa=Path('tmp/long_horizon_qa');qa.mkdir(exist_ok=True)
ns['process'].__globals__['QA']=qa
root=Path('output/JTD_long_horizon_validation_20261110/Revised_documents')
files=sys.argv[1:] or ['Long_Horizon_Assessment_Tables_S44-S47.docx','Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx']
for name in files:ns['process'](root/name)
