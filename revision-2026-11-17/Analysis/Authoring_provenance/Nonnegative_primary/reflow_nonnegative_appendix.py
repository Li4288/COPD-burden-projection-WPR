from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
p=Path('output/JTD_nonnegative_primary_revision_20261113/Review_package/Submission_documents/Supplementary_Appendix.docx');d=Document(p)
for e in list(d.element.body.xpath('.//w:br[@w:type="page"] | .//w:pageBreakBefore')):e.getparent().remove(e)
for el in list(d.element.body):
 if el.tag==qn('w:p') and not el.xpath('.//w:t | .//w:drawing | .//m:oMath'):el.getparent().remove(el)
for t in d.tables:
 e=t._tbl.getprevious()
 if e is not None and e.tag==qn('w:p'):
  from docx.text.paragraph import Paragraph
  Paragraph(e,d._body).paragraph_format.keep_with_next=True
d.save(p)
