from pathlib import Path
from docx import Document
root=Path('output/JTD_nonnegative_primary_revision_20261113/Review_package/Submission_documents')
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
 d=Document(root/name)
 for e in list(d.element.body.xpath('.//w:br[@w:type="page"] | .//w:pageBreakBefore')):e.getparent().remove(e)
 for e in list(d.element.body):
  if e.tag.endswith('}p') and not e.xpath('.//w:t | .//m:oMath | .//w:drawing | .//w:pict'):e.getparent().remove(e)
 d.save(root/name)
