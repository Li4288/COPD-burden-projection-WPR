from pathlib import Path
from docx import Document
from docx.shared import Pt,Inches,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
P=Path('output/JTD_ARIMAX_restored_revision_20261113/Review_package/Submission_documents')
d=Document(P/'Table_1.docx');widths=[2.4,1.55,1.55,1.10,1.10,1.35,1.35]
for t in d.tables:
 t.autofit=False
 for c,w in zip(t.columns,widths):c.width=Inches(w)
 pr=t._tbl.tblPr
 for el in list(pr):
  if el.tag in [qn('w:tblW'),qn('w:tblBorders')]:pr.remove(el)
 tw=OxmlElement('w:tblW');tw.set(qn('w:type'),'dxa');tw.set(qn('w:w'),str(round(sum(widths)*1440)));pr.append(tw)
 borders=OxmlElement('w:tblBorders')
 for side in ['top','left','bottom','right','insideH','insideV']:
  e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
 pr.append(borders)
 for i,row in enumerate(t.rows):
  for j,(c,w) in enumerate(zip(row.cells,widths)):
   c.width=Inches(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   cp=c._tc.get_or_add_tcPr()
   for el in list(cp):
    if el.tag==qn('w:tcMar'):cp.remove(el)
   mar=OxmlElement('w:tcMar')
   for side in ['top','left','bottom','right']:
    e=OxmlElement('w:'+side);e.set(qn('w:w'),'65');e.set(qn('w:type'),'dxa');mar.append(e)
   cp.append(mar)
   for p in c.paragraphs:
    p.alignment=WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0
    for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(9.5);r.font.bold=(i==0);r.font.color.rgb=RGBColor(0,0,0)
d.save(P/'Table_1.docx')
print('Main table typography standardized; values unchanged.')
