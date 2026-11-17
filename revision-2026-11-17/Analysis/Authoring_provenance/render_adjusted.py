from pathlib import Path
import runpy,sys
ns=runpy.run_path('tmp/full_revision/render_revision.py',run_name='qa_helpers')
q=Path('tmp/adjusted_model_qa');q.mkdir(exist_ok=True)
ns['process'].__globals__['QA']=q
root=Path('output/JTD_adjusted_model_revision_20261110')
names=sys.argv[1:]
files=([root/n for n in names] if names else list((root/'Revised_documents').glob('*.docx'))+[root/'Figures/Supplementary_Figures_S1-S17.docx'])
for p in files:ns['process'](p)
