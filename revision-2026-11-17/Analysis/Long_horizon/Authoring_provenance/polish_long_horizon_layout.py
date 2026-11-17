from pathlib import Path
from docx import Document

root=Path('output/JTD_long_horizon_validation_20261110/Revised_documents')
major={'Abstract','Introduction','Methods','Results','Discussion','References','Figure legends'}
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
    d=Document(root/name)
    for p in d.paragraphs:
        for br in p._p.xpath('.//w:br[@w:type="page"]'):
            br.getparent().remove(br)
        p.paragraph_format.page_break_before=p.text in major and p.text!='Abstract'
    d.save(root/name)
