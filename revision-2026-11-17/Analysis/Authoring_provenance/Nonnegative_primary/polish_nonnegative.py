from pathlib import Path
from docx import Document
from docx.shared import RGBColor
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
import csv
B=Path.cwd();P=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package';R=P/'Submission_documents'
title='Future burden of chronic obstructive pulmonary disease in the Western Pacific Region by 2050'
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
 d=Document(R/name);red='marked' in name
 def replace(p,t):
  p.text=t
  for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000' if red else '000000')
 if d.paragraphs[0].text!=title:
  p=d.paragraphs[0].insert_paragraph_before(title,style='Title')
  for r in p.runs:r.font.color.rgb=RGBColor(0,0,0)
 in_discussion=False
 for p in d.paragraphs:
  if p.text=='Discussion':in_discussion=True
  if p.text.startswith('For the former log-rate formulation'):
   replace(p,'For the former log-rate formulation, the equations below show the reconstruction. Here z is the adjusted log rate and γ is its fitted coefficient on log(S). For that fixed unconstrained regression, reconstruction gives β₁ = γ + 1. This algebra explains the former representation; it does not imply equivalence to the new boundary refit. The current model fits the outcome directly, with a separately fitted logit model for prevalence.')
  if not in_discussion and p.text.startswith('The empirical exposure index is a predictor') and ' Across 45 crossed ' in p.text:
   replace(p,p.text.split(' Across 45 crossed ')[0])
  if in_discussion and p.text.startswith('Future ranges are the 2.5th'):
   replace(p,'The reported ranges condition on fitted parameters and future inputs. They omit parameter estimation, boundary-selection, GBD and input-path uncertainty. Residual dependence across strata is also uncertain. Empirical coverage was below the nominal 95% in the current holdouts, so these ranges should not be interpreted as calibrated 2050 prediction intervals.')
  if in_discussion and p.text.startswith('The uncensored mortality simulation was unstable'):
   replace(p,'The boundary refit also produced unstable mortality uncertainty in the oldest male stratum in the Republic of Korea. Censoring simulated death rates at the population bound prevents impossible draws but creates a point mass and does not correct the underlying distribution. The raw diagnostics remain available. More suitable bounded mortality models and additional long-term observations would be needed to assess this limitation.')
 d.save(R/name)
# Supply the matched validation scores actually cited in the response.
env={};exec((B/'tmp/strengthen_final_response.py').read_text(encoding='utf8').split('# Derive all new response numbers')[0],env)
d=Document(R/'Supplementary_Appendix.docx')
if not any(p.text.startswith('Table S11 Matched additional exposure validation') for p in d.paragraphs):
 anchor=next(p for p in d.paragraphs if p.text.startswith('Table S12'))
 p=env['para'](d,'Table S11 Matched additional exposure validation continued','Heading 1');anchor._p.addprevious(p._p)
 p=env['para'](d,'Population-weighted RMSE per 100,000 in 2019–2023 in the same 25 matched locations. The primary model uses the direction restriction; additional-exposure fits retain their earlier unrestricted specification.');anchor._p.addprevious(p._p)
 rr=list(csv.DictReader((P/'Analysis/Primary_nonnegative/matched_added_exposure_validation.csv').open(encoding='utf-8-sig')))
 t=env['table'](d,['Outcome','Specification','RMSE'],[[r['outcome'],r['model'],f"{float(r['wRMSE']):.2f}"] for r in rr],[1.1,3.9,1.35]);anchor._p.addprevious(t._tbl)
d.save(R/'Supplementary_Appendix.docx')
d=Document(R/'Response_Letter.docx')
where={
 'Comment 2':'Methods, Sensitivity analyses; Results, Exposure direction and sensitivity; Discussion; Table S11 and Figure S2.',
 'Comment 3':'Methods, exposure index and Sensitivity analyses; Discussion; Table S16; full ecological correlation files and public-data benchmark in the analysis archive.',
 'Comment 4':'Methods, exposure index and ARIMAX projection; Results, Exposure direction and sensitivity; Tables S4–S5 and S12.',
 'Comment 5':'Methods, ARIMAX projection; Results, Model validation; Table S3 and full per-stratum final-fit diagnostics.',
 'Comment 6':'Methods, conditional simulations; Results, Conditional uncertainty; Discussion; Table 1, Tables S1–S2 and S14; Figure 1 legend.',
 'Comment 8':'Methods, validation; Results, Model validation; Discussion; Tables S1–S3 and S17; Figure S5.',
 'Comment 10':'Abstract; Results, Sex and age patterns; Discussion; Table S13 and Figure 4.',
 'Comment 20':'Methods, Sensitivity analyses; Results, SDI and temporal patterns and Exposure direction and sensitivity; Tables S7–S10.',
 'Comment 21':'Abstract, Methods and Results; Table 1 and Tables S13–S14.',
 'Comment 22':'Main and supplementary figure legends; Table 1; current Tables S1–S18.',
 'Comment 23':'Data Sharing Statement; current run instructions; Primary_nonnegative source, inputs, predictions and final-fit diagnostics.',
 'Question 1':'Methods, Sensitivity analyses; Results, Exposure direction and sensitivity; Table S11 and Figure S2.',
 'Question 2':'Methods, exposure index and Sensitivity analyses; Discussion; Table S16 and full ecological correlation files.',
 'Question 3':'Methods, validation; Results, Model validation; Discussion; Tables S1–S2 and annual horizon diagnostics.',
 'Question 5':'Abstract; Results, Sex and age patterns; Discussion; Table S13.',
 'Question 7':'Methods, Sensitivity analyses; Results, Exposure direction and sensitivity; Tables S7–S10.'}
key=None;in_response=False;next_change=False
for p in d.paragraphs:
 import re
 hit=re.match(r'^((?:Comment|Question) \d+):',p.text)
 if hit:key=hit.group(1);in_response=False
 if p.text=='Response':in_response=True
 elif p.text=='Changes in the manuscript':next_change=True
 elif next_change and p.text.strip():
  if key in where:p.text=where[key]
  next_change=False
 elif in_response:
  if key=='Comment 9':p.text=p.text.replace('Tables S9–S10','Table S15')
  if key=='Comment 12':p.text=p.text.replace('Previous COPD forecasts vary','Previous forecasts differ')
d.save(R/'Response_Letter.docx')
print('Polished model explanation and supplied cited matched validation scores.')
