from pathlib import Path
from docx import Document
from docx.shared import RGBColor
P=Path('output/JTD_ARIMAX_five_year_focus_20261113/Review_package/Submission_documents')
old='Table S11 reports all four outcomes, conditional coverage and failed fits.'
new='Table S11 reports all four outcomes and conditional coverage; complete failure records accompany the analysis files.'
extra='The four-risk specification maintains a common exposure set across the 32 included locations at eligible ages. Compatible added-pollution inputs assembled for this analysis cover 25 locations; retaining the four-risk primary specification preserves the fixed study scope and does not imply that the omitted exposures are unimportant. '
def put(p,t,red=False):
 for e in list(p._p):
  if not e.tag.endswith('}pPr'):p._p.remove(e)
 r=p.add_run(t)
 if red:r.font.color.rgb=RGBColor.from_string('C00000')
for n in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Response_Letter.docx']:
 d=Document(P/n)
 for p in d.paragraphs:
  t=p.text.replace(old,new)
  if p.text.startswith('We compared the primary model with an adjusted SDI-only ablation,'):
   t=t.replace('In 25 locations with both pollution inputs,',extra+'In 25 locations with both pollution inputs,')
  if p.text.startswith('Thank you for asking us to quantify the effect of the omitted pollution predictors.'):
   t=t+' '+extra.strip()
  if t!=p.text:put(p,t,red='marked' in n)
 d.save(P/n)
print('Clarified common-exposure scope and exact location of failure records.')
