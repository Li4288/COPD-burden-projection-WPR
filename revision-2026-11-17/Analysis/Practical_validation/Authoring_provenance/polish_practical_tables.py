from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

p=Path('output/JTD_practical_validation_20261112/Revised_documents/Seven_Year_Validation_Tables_S48-S50.docx')
d=Document(p);t=d.tables[5];rows=list(t._tbl.findall(qn('w:tr')));assert len(rows)==29
t2=deepcopy(t._tbl)
for tr in list(t2.findall(qn('w:tr')))[1:15]:t2.remove(tr)
for tr in rows[15:]:t._tbl.remove(tr)
pb=OxmlElement('w:p');r=OxmlElement('w:r');br=OxmlElement('w:br');br.set(qn('w:type'),'page');r.append(br);pb.append(r)
t._tbl.addnext(pb)
h=OxmlElement('w:p');pb.addnext(h);hp=Paragraph(h,d._body);hp.style='Heading 1';hp.text='Table S50 Continued Prevalence and incidence'
h.addnext(t2)
d.save(p)
print('Table S50 continued with repeated headers after the first two outcomes.')
