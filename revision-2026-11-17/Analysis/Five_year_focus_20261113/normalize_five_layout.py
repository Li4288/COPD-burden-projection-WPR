from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH
P=Path('output/JTD_ARIMAX_five_year_focus_20261113/Review_package/Submission_documents')
names=['Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Response_Letter.docx','Supplementary_Appendix.docx']
for n in names:
 d=Document(P/n)
 for p in list(d.paragraphs):
  breaks=p._p.xpath('.//w:br[@w:type="page"]')
  if breaks and not p._p.xpath('.//w:t | .//m:oMath | .//w:drawing'):
   p._p.getparent().remove(p._p);continue
  for e in breaks:e.getparent().remove(e)
  for e in p._p.xpath('./w:pPr/w:pageBreakBefore'):e.getparent().remove(e)
 if n=='Supplementary_Appendix.docx':
  for ri,row in enumerate(d.tables[26].rows):
   for ci,c in enumerate(row.cells):
    pr=c._tc.get_or_add_tcPr();shd=pr.find(qn('w:shd'))
    if shd is None:shd=OxmlElement('w:shd');pr.append(shd)
    shd.set(qn('w:fill'),'DBE5F1' if ri==0 else ('F3F5F7' if ri%2==0 else 'FFFFFF'))
    for p in c.paragraphs:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 d.save(P/n)
 q=Path('tmp/five_year_focus_qa')/Path(n).stem
 assert q.resolve().is_relative_to(Path('tmp/five_year_focus_qa').resolve())
 for f in q.iterdir():
  if f.is_file():f.unlink()
print('Removed obsolete manual pagination and aligned the new coverage column.')
