from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
p=Path('output/JTD_adjusted_model_revision_20261110/Revised_documents/Supplementary_Appendix.docx');d=Document(p)
def put(p,t):
 for el in list(p._p):
  if el.tag!=qn('w:pPr'):p._p.remove(el)
 p.add_run(t)
for pp in list(d.paragraphs):
 t=pp.text
 if t.startswith('We combined the available age-eligible exposures'):
  put(pp,'The index uses age-eligible risks. Smoking starts at age 30 and ozone at age 25. An unavailable or age-ineligible risk contributes no term. The formula and all four numerical risk weights are given below and in the main Methods.')
 elif t.startswith('The regression is expressed above in the original covariate units'):
  put(pp,'The regression is g(y_t) = alpha + beta_1 log(S_t) + beta_2 SDI_t + e_t, where g is the log link for mortality, DALYs and incidence, and the logit of prevalence as a proportion. The error e_t follows an ARIMA(p,d,q) process. We searched p and q up to 2 and d up to 1 using stepwise AICc, without seasonal terms or likelihood approximation. A constant or drift was included when selected; constant covariates were removed. Failed or non-convergent fits used a random walk with drift as a fallback.')
 elif t.startswith('For deaths, pooled 2019–2023 population-weighted RMSE'):
  put(pp,'Outcome-specific point errors and empirical interval coverage are reported in Tables S4–S7 and S36–S40. The same location, age, sex and population weights are used across models. All outcomes improved relative to the unmodified model in the pooled 2019–2023 assessment, while drift remained better for deaths and DALYs.')
 elif t.startswith('The replacement assessment was fixed'):
  prev=pp._p.getprevious()
  if prev is not None and prev.tag==qn('w:p') and prev.xpath('.//w:br[@w:type="page"]'):prev.getparent().remove(prev)
 elif t.startswith('Thank you for the reproducibility suggestions.'):
  put(pp,t.replace('Thank you for the reproducibility suggestions. ',''))
d.save(p)
print('Appendix regression notation and prose corrected')
