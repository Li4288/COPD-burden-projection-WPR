from pathlib import Path
from copy import deepcopy
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import shutil

B=Path.cwd();O=B/'output/JTD_adjusted_model_revision_20261110';D=O/'Revised_documents'
p=D/'Supplementary_Tables_S1-S22.docx';d=Document(p)
def put(pp,t):
 for el in list(pp._p):
  if el.tag!=qn('w:pPr'):pp._p.remove(el)
 pp.add_run(t)
for pp in d.paragraphs:
 t=pp.text
 if 'S8' in t and 'Sensitivity to a second residual random walk' in t:
  put(pp,t.replace('Sensitivity to a second residual random walk','Revised versus unmodified forecast'))
 elif t.startswith('Post hoc comparison adds the last training residual'):
  put(pp,'The revised forecast adds the final training-year one-step innovation on the link scale to the unmodified ARIMAX forecast. No second adjustment is applied. Percentages show strata with strictly lower errors under the revised model. Delta MAPE is revised minus unmodified, in percentage points. This exploratory comparison follows inspection of earlier validation results.')
 elif t.startswith('Matched years 1–5 after each cutoff.'):
  put(pp,t+' SDI-only rows retain the unmodified benchmark; Table S16 gives the fair ablation with each model receiving its own final training innovation.')
# Split the long S18 table across two clearly labelled pages.
caption=next(pp for pp in d.paragraphs if pp.text.startswith('Table S18.'))
desc=caption._p.getnext();node=desc.getnext()
while node is not None and node.tag!=qn('w:tbl'):
 nxt=node.getnext()
 if node.tag==qn('w:p') and node.xpath('.//w:br[@w:type="page"]'):node.getparent().remove(node)
 node=nxt
assert node is not None
rows=node.findall(qn('w:tr'));assert len(rows)==24,len(rows)
second=deepcopy(node)
for rr in list(second.findall(qn('w:tr')))[1:17]:second.remove(rr)
for rr in rows[17:]:node.remove(rr)
br=OxmlElement('w:p');r=OxmlElement('w:r');x=OxmlElement('w:br');x.set(qn('w:type'),'page');r.append(x);br.append(r)
node.addnext(br);cap2=deepcopy(caption._p);br.addnext(cap2)
for x in cap2.xpath('.//w:t'):x.text=x.text+' continued'
cap2.addnext(deepcopy(desc));cap2.getnext().addnext(second)
d.save(p)
# Correct the portable plotting instructions without recopying the analysis.
readme=O/'Analysis/RUN_ANALYSES.md'
old='run Working/Supplement_32/code/main_maps_rates.R, figure2_insets.py and figure3_ranked_rates.py from Working/Supplement_32'
new='run code/main_maps_rates.R (Figures 1 and 3) and figure2_insets.py (Figure 2) from Working/Supplement_32'
assert old in readme.read_text(encoding='utf8')
readme.write_text(readme.read_text(encoding='utf8').replace(old,new),encoding='utf8')
pack=B/'tmp/package_adjusted_analysis.py';t=pack.read_text(encoding='utf8');assert old in t
pack.write_text(t.replace(old,new),encoding='utf8')
for name in ['polish_adjusted_appendix.py','final_adjusted_cleanup.py','package_adjusted_analysis.py']:
 shutil.copy2(B/'tmp'/name,O/'Analysis/Authoring_provenance'/name)
print('Corrected S8 descriptions and S19 benchmark labels, split S18, corrected plotting README')
