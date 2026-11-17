from pathlib import Path
import runpy,json,sys
ns=runpy.run_path('tmp/full_revision/render_revision.py',run_name='qa_helpers')
qa=Path('tmp/practical_qa');qa.mkdir(exist_ok=True)
ns['process'].__globals__['QA']=qa
root=Path('output/JTD_practical_validation_20261112/Revised_documents')
names=sys.argv[1:] or ['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx','Seven_Year_Validation_Tables_S48-S50.docx']
for name in names:ns['process'](root/name)
