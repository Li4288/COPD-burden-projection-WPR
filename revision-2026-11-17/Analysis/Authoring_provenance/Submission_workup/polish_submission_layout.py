from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from docx.shared import RGBColor
R=Path('output/JTD_submission_workup_20261112/Review_package/Revised_documents')
for name in ['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx']:
 d=Document(R/name)
 for p in d.paragraphs:
  if p.text.startswith('Across the 45 crossed combinations, 2050 deaths ranged from'):
   p.text=p.text.replace('ranged from','ranged across',1)
   p.text=p.text.replace('ranged from 31.285','ranged across 31.285')
   for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000' if 'marked' in name else '000000')
 if name!='Response_Letter.docx':
  for b in list(d.element.body.xpath('.//w:br[@w:type="page"] | .//w:pageBreakBefore')):b.getparent().remove(b)
  # Remove empty paragraph shells left by previous pagination.
  for el in list(d.element.body):
   if el.tag==qn('w:p') and not el.xpath('.//w:t | .//m:oMath | .//w:drawing | .//w:pict'):
    el.getparent().remove(el)
 d.save(R/name)
print('Removed inherited forced pagination from running text; preserved equations and tables.')
