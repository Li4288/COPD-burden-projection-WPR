from pathlib import Path
import runpy,sys
ns=runpy.run_path('tmp/full_revision/render_revision.py',run_name='qa_helpers')
qa=Path('tmp/reviewer_final_pass_qa');qa.mkdir(exist_ok=True)
ns['process'].__globals__['QA']=qa
root=Path('output/JTD_review_response_strengthened_20261110/Revised_documents')
files=sys.argv[1:] or ['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx','Additional_Horizon_Exposure_Tables_S41-S43.docx']
for name in files:ns['process'](root/name)
