from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import pandas as pd
B=Path.cwd();O=B/'output/JTD_adjusted_model_revision_20261110';D=O/'Revised_documents';A=B/'output/JTD_innovation_followup_20261110'
def replace(p,text):
 for ch in list(p._p):
  if ch.tag!=qn('w:pPr'):p._p.remove(ch)
 p.add_run(text)
def addafter(p,text):
 el=OxmlElement('w:p');p._p.addnext(el)
 from docx.text.paragraph import Paragraph
 r=Paragraph(el,p._parent);r.style=p.style;replace(r,text);return r
# Distinguish a single year from a pooled five-year score.
p=D/'Supplementary_Tables_S1-S22.docx';d=Document(p);h=pd.read_csv(A/'main_horizon_metrics.csv')
for row in d.tables[45].rows[1:]:
 if row.cells[0].text=='2023 only' and row.cells[1].text=='Revised ARIMAX':
  z=h[(h.outcome=='Deaths')&(h.origin==2018)&(h.horizon==5)].iloc[0]
  row.cells[3].text=f'{z.wRMSE:.2f}';row.cells[4].text=f'{z.wcoverage:.1f}%'
  for c in row.cells[3:]:
   for pp in c.paragraphs:
    for r in pp.runs:r.font.name='Times New Roman';r.font.size=Pt(8.5)
d.save(p)
# Compact the repeated Table 1 footnote so it stays with the table.
p=D/'Table_1.docx';d=Document(p)
for pp in list(d.paragraphs):
 if pp.text.startswith('Adults aged 15 years'):
  replace(pp,'Adults aged 15 years and older; ASR per 100,000. Revised forecasts include the final training innovation. Ranges are nominal 95% conditional model prediction intervals with fixed inputs and innovation; major uncertainty sources are omitted, and 2050 coverage is unvalidated. Individual future counts and changes are suppressed for nine sparse-data locations (See note; —); all contribute to the aggregate.')
  prev=pp._p.getprevious()
  if prev is not None and prev.tag==qn('w:p') and prev.xpath('.//w:br[@w:type="page"]'):
   prev.getparent().remove(prev)
d.save(p)
p=D/'Response_Letter.docx';d=Document(p)
for pp in d.paragraphs:
 t=pp.text
 if t.startswith('The revised model improved 14 of the 16'):
  addafter(pp,'We also retained the restricted Foreman-style mortality comparator (Table S17). Its pooled wRMSE was 19.23 in 2019–2023 and 93.28 in 2011–2023, compared with 16.59 and 85.34 for the revised model. However, its 2019–2023 interval coverage was higher (80.6% versus 68.9%). This comparator uses the available study inputs and omits components of the full GBD forecasting framework; it is not a reproduction of the complete GBD model. We therefore report its results without claiming that we outperform GBD forecasting.')
 if t.startswith('Methods, interval construction and Prediction interval assessment;'):
  replace(pp,'Methods, ARIMAX projection and Framework validation and performance assessment; Results, Model validation and sensitivity analyses; Figure 1 legend; Table 1; Tables S4–S7, S29–S30 and S36–S40.')
 elif 'Results, SDI and model sensitivity;' in t:
  replace(pp,t.replace('Results, SDI and model sensitivity;','Results, The relationship between COPD burden and SDI and Sensitivity of future projections;'))
 elif t.startswith('Main figure legends; Supplementary Appendix; Figures S1–S17;'):
  replace(pp,'Main figure legends; Supplementary Appendix; Figures S1–S17; Tables S1–S40.')
 elif t.startswith('In the prediction sensitivity analysis, China had '):
  replace(pp,t+' These are the original unmodified predictor-structure comparisons, retained separately from the revised main forecast.')
d.save(p)
print('Corrected single-year metric, kept table footnotes with tables and expanded the benchmark reply.')
