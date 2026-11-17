from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
import shutil
B=Path.cwd();O=B/'output/JTD_adjusted_model_revision_20261110';p=O/'Revised_documents/Response_Letter.docx';d=Document(p)
active=False;n=0
for el in list(d.element.body):
 t=''.join(el.xpath('.//w:t/text()'))
 if t.startswith('Comment 8:'):active=True
 elif t.startswith('Comment 9:'):active=False
 if active and el.tag==qn('w:p') and el.xpath('.//w:br[@w:type="page"]'):
  el.getparent().remove(el);n+=1
d.save(p)
shutil.copy2(B/'tmp/finish_adjusted_response.py',O/'Analysis/Authoring_provenance/finish_adjusted_response.py')
print('Removed',n,'obsolete internal breaks in response 8')
for i,t in enumerate(Document(O/'Revised_documents/Supplementary_Tables_S1-S22.docx').tables):
 if 15<=i<=47:print(i,len(t.rows),[c.text for c in t.rows[0].cells])
