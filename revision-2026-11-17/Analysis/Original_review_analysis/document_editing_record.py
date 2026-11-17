from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile
import json,re,shutil,hashlib
import pandas as pd
from lxml import etree
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement,parse_xml
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE

BASE=Path.cwd();OUT=BASE/'output/JTD_full_revision_20261110'
DOC=OUT/'Revised_documents';DOC.mkdir(parents=True,exist_ok=True)
PAF=BASE/'output/PAF_32locations_revision_20261110'
PREV=BASE/'output/JTD-2026-3221_主模型验证版_20261109/上传文件'
AUD=BASE/'tmp/full_revision/interval_audit'
NATIVE=pd.read_csv(AUD/'interval_audit_pooled.csv')
FACT=pd.read_csv(AUD/'exploratory_interval_scale_factors.csv')
CAL=pd.read_csv(AUD/'exploratory_interval_scale_results.csv')
REG=pd.read_csv(PAF/'forecast/regional_2050_comparisons.csv')
COR=pd.read_csv(PAF/'forecast/regional_correlation_summary.csv')
SPARSE={'American Samoa','Cook Islands','Marshall Islands','Nauru','Niue','Northern Mariana Islands','Palau','Tokelau','Tuvalu'}

def normalize(d,size=11):
 for s in d.sections:
  s.page_width=Inches(8.27);s.page_height=Inches(11.69)
  s.top_margin=s.bottom_margin=Inches(.7);s.left_margin=s.right_margin=Inches(.78)
  for el in list(s._sectPr.findall(qn('w:lnNumType'))):s._sectPr.remove(el)
 for name in ['Normal','Title','Heading 1','Heading 2','Heading 3']:
  if name not in d.styles:d.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
  st=d.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
  if name!='Normal':st.font.bold=True
  st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'SimSun')
  st.font.size=Pt(size if name=='Normal' else 16 if name=='Title' else 12 if name=='Heading 1' else 11)
  st.paragraph_format.line_spacing=1.05;st.paragraph_format.space_after=Pt(6)
 for p in d.paragraphs:
  p.paragraph_format.line_spacing=1.05;p.paragraph_format.space_after=Pt(6)
  p.paragraph_format.widow_control=True
  for r in p.runs:
   r.font.name='Times New Roman';r.font.size=Pt(size);r.font.color.rgb=RGBColor(0,0,0)
 for part in [d.element,d.styles.element]:
  for e in list(part.iter(qn('w:pBdr'))):e.getparent().remove(e)
  for e in part.iter(qn('w:color')):
   e.set(qn('w:val'),'000000')
   for attr in ['themeColor','themeTint','themeShade']:
    if e.get(qn('w:'+attr)) is not None:del e.attrib[qn('w:'+attr)]
 for t in d.tables:
  old=t._tbl.tblPr.find(qn('w:tblBorders'))
  if old is not None:t._tbl.tblPr.remove(old)
  b=OxmlElement('w:tblBorders')
  for name in ['top','left','bottom','right','insideH','insideV']:
   e=OxmlElement('w:'+name);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');b.append(e)
  t._tbl.tblPr.append(b)
  for ri,row in enumerate(t.rows):
   if ri==0 and row._tr.get_or_add_trPr().find(qn('w:tblHeader')) is None:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
   for c in row.cells:
    c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    if ri==0:
     shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EDEDED');c._tc.get_or_add_tcPr().append(shade)
    for p in c.paragraphs:
     p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
     for r in p.runs:r.font.name='Times New Roman';r.font.color.rgb=RGBColor(0,0,0)
 return d

def newdoc(title):
 d=normalize(Document());d.add_heading(title,0);return d
def addp(d,text,style=None):return d.add_paragraph(text,style)
def addh(d,text):return d.add_heading(text,1)
def page(d,title):d.add_page_break();addh(d,title)
def table(d,headers,rows,widths):
 t=d.add_table(rows=1,cols=len(headers));t.autofit=False;t.style='Table Grid'
 for i,w in enumerate(widths):t.columns[i].width=Inches(w)
 for c,txt in zip(t.rows[0].cells,headers):c.text=str(txt)
 for row in rows:
  for c,txt in zip(t.add_row().cells,row):c.text=str(txt)
 for ri,row in enumerate(t.rows):
  row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  for ci,c in enumerate(row.cells):
   c.width=Inches(widths[ci])
   for p in c.paragraphs:
    p.alignment=0 if ci==0 else 2
    for r in p.runs:r.font.size=Pt(9.2);r.bold=ri==0
 addp(d,'');return t
def replace(p,text):
 p.clear();p.add_run(text);return p
def insert_after(p,text,style=None):
 el=OxmlElement('w:p');p._p.addnext(el);q=Paragraph(el,p._parent)
 if style:q.style=style
 q.add_run(text);return q
def red(p):
 for r in p.runs:r.font.color.rgb=RGBColor(190,0,0)
def contents(p):return ''.join(p._p.xpath('.//w:t/text() | .//m:t/text()'))
def subxml(el,changes):
 e=deepcopy(el)
 for t in e.iter(qn('w:t')):
  if t.text:
   for a,b in changes.items():t.text=t.text.replace(a,b)
 return e

def math_after(p,text):
 q=insert_after(p,'');q.alignment=1
 op=OxmlElement('m:oMathPara');om=OxmlElement('m:oMath');r=OxmlElement('m:r');t=OxmlElement('m:t');t.text=text;r.append(t);om.append(r);op.append(om);q._p.append(op)
 return q

# The original equations are retained as editable native Word math.
original=Document(BASE/'Manuscript(11.10)修订.docx')
changes={
3:'Results: Relative to 2023, reference-scenario deaths, DALYs, prevalent cases and incident cases increased by 106% (92% to 125%), 65% (56% to 77%), 91% (88% to 96%), and 85% (80% to 93%), respectively, by 2050. Parentheses give nominal 95% conditional model prediction intervals, which omit important uncertainty sources and showed substantial undercoverage in retrospective testing. Adults aged 75 years or older accounted for 87% of projected deaths and 73% of DALYs. Female deaths exceeded male deaths, while male DALYs remained higher. Annual declines in adult-standardized mortality slowed from 4.68% in 2010–2019 to 0.43% in 2019–2023; the reference projection indicated a 1.28% annual decline over 2023–2030.',
4:'Conclusions: Absolute COPD burden increased across the evaluated projection specifications as population composition changed. The magnitude of the increase remains sensitive to model and input assumptions. The historical period comparisons do not identify a causal COVID-19 effect, and retrospective validation does not establish reliable 27-year prediction.',
8:'Absolute COPD burden is projected to increase from 2023 to 2050 across the five evaluated forecasting specifications. Within the reference model, age-standardized mortality and DALY rates decline, while prevalence and incidence rates remain broadly stable. Adults aged 75 years or older account for approximately 87% of projected deaths and 73% of DALYs. Forecast magnitudes and conditional intervals require caution because temporal validation showed substantial errors and undercoverage.',
26:'We projected COPD mortality, DALYs, prevalence and incidence among adults aged 15 years and older in the 32 included locations for 2024–2050. A regression with ARIMA errors incorporated an empirical exposure index and SDI (20). Earlier burden-forecasting studies provide context for combining demographic and risk trajectories (18,19). We evaluated alternative covariate paths, compared simpler forecasting specifications, and reported both rates and counts. The covariate model is retained to describe conditional trajectories; it was not the most accurate model in the evaluated holdouts.',
27:'Projection of risk exposures and construction of the exposure index',
38:'The projections describe conditional trajectories under fitted historical relationships and specified future covariates. Scenario ordering is determined by the estimated regression coefficients and need not follow the ordering of exposure levels. We did not parameterize future pandemics, abrupt policy changes, major economic shocks or treatment innovations. These changes could alter the projected relationships.',
39:'For the reference path, the central aggregate sums stratum counts on the inverse-link point trajectory. We simulated Gaussian conditional forecast errors independently across strata on the link scale and calculated quantiles after aggregation (1,000 draws per year for Figure 1 and 2,000 at the Table 1 endpoint). The resulting nominal 95% conditional model prediction intervals hold coefficients, GBD source estimates, exposure and SDI paths, and population fixed. They omit parameter, input, model-selection and cross-stratum dependence uncertainty. They therefore do not represent comprehensive uncertainty intervals. We also report a 2050 sensitivity assuming cross-stratum error correlations of 0, 0.5 and 1; these are assumed error correlations, not empirical risk-factor correlations.',
47:'We trained through 2018 and forecast 2019–2023 across the same 32 locations, two sexes, 17 age groups and four outcomes. Covariates were extrapolated from training data only. The benchmarks were ARIMA without covariates, exponential smoothing (ETS) (22), drift and SDI-only regression with ARIMA errors. We calculated rate-scale population-weighted RMSE and empirical coverage at each horizon and for pooled years. A 2010 cutoff additionally evaluated horizons 1–13 (Table S4). For mortality, a restricted implementation of Foreman et al. (18) used a fixed risk offset, piecewise SDI regression, age-specific time trends and a residual random walk. This is an internal comparison of methods and omits components of the full GBD framework (Table S17). Exploratory comparisons evaluate matched five-year windows after both cutoffs and alternative forecasts to 2050 (Figure S17 and Tables S19–S22).',
48:'We retained all strata and recorded selected ARIMA orders, Ljung–Box lag and degrees of freedom, residual-test P values, warnings and fallback status. Residual flags did not trigger deletion. We audited target and population matching, link and inverse-link coverage, and standard-error reconstruction. We also independently refitted one deterministically chosen series from each location at each cutoff and compared its native forecast limits with the stored limits (64 refits; Table S29). Neither numerical agreement nor short-horizon validation establishes 27-year predictive calibration.',
68:'At the fifth held-out year, mortality wRMSE was 26.35 per 100,000 under four-risk ARIMAX, 24.46 under ARIMA, 34.91 under ETS and 11.85 under drift. ARIMAX coverage at that horizon was 71.5% for deaths, 76.4% for DALYs, 64.7% for prevalence and 68.4% for incidence. There were 20 drift fallbacks among the 4,352 final reference fits and 22 at the 2018 origin. Over all five held-out years, removing the exposure index while retaining SDI reduced mortality wRMSE from 31.49 to 17.05. No primary-model superiority was established. The Foreman-style mortality comparator had lower pooled error after the 2018 cutoff (19.23 versus 31.49), but higher error after 2010 (93.28 versus 88.19). Both had incomplete interval coverage (Table S17).',
70:'This study describes conditional COPD projections for 32 selected Western Pacific locations through 2050. Across the five evaluated forecasting specifications, absolute counts increased for all four outcomes and changing population composition was the largest positive decomposition component. The estimated size of the increase differed substantially across specifications. Under the reference covariate model, China contributed the largest projected count, while PNG had among the highest age-standardized rates. Older age groups accounted for most deaths and DALYs. Projected female deaths exceeded male deaths, while male DALYs remained higher. These scenario-specific findings require interpretation alongside the observed forecast errors and interval undercoverage.',
71:'Several limitations affect these projections. First, GBD estimates are modeled and data availability, diagnostic practices and death registration differ across locations. All historical years were taken from the same GBD 2023 source series; we did not splice GBD 2019, 2021 and 2023 releases. This avoids a mechanical change of release within the time series but cannot exclude retrospective changes in GBD estimation or the underlying data. Second, the retained covariate model did not have the lowest pooled five-year error for any outcome at either cutoff. Its native nominal 95% intervals substantially undercovered held-out estimates, and the independent refits reproduced this result. The exploratory interval-scale assessment improved later-window coverage by widening intervals markedly; it does not calibrate 2050 or establish a nominal coverage guarantee. Third, historical regressions may not persist under future changes in exposure, treatment, population, health systems or policy. The 2050 values are therefore conditional scenario outputs. Their apparent precision should not be interpreted as validated long-range accuracy.',
77:'Planning should consider the common finding of increasing absolute burden together with the wide variation in model magnitudes. Accessible spirometry, inhaled therapies, pulmonary rehabilitation, smoking cessation and coordinated care for older adults remain relevant service priorities (23,24,46). In the Lung Health Study, sustained cessation was associated with slower lung-function decline than continued smoking among people with mild-to-moderate COPD (47). Projecting initiation, relapse and product switching would require longitudinal exposure and risk data. Country-specific prevention can address tobacco, household fuel and occupational exposure alongside access to diagnosis and treatment (26,36,37). Attention to older women is supported by their projected numbers and evidence of diagnostic disparities (42,43); the projections do not establish greater intrinsic female risk or justify excluding men of the same age. Symptom- and exposure-based case finding should extend beyond active smokers. Maintaining essential respiratory care during health-system disruptions is also relevant (44,48). These priorities are supported by clinical and public-health evidence; the fitted scenario contrasts do not quantify intervention effects.',
79:'Across the five evaluated forecasting specifications, absolute COPD counts increased through 2050 and population composition was the largest positive contributor. The magnitude varied substantially, and the retained covariate model showed limited retrospective accuracy and interval calibration. The projections can inform discussion of demographic pressures and service needs when considered alongside alternative models and inputs. They do not establish causal effects of risk reduction, development or COVID-19, and the year-2050 central values and intervals have not been validated at a 27-year horizon.',
85:'Data Sharing Statement: Disease burden and risk-exposure estimates were obtained from GBD Results (https://vizhub.healthdata.org/gbd-results/). Population data came from UN World Population Prospects 2022 and the SSP 2023 population projections; WHO standard population weights were used for age standardization. The public NHANES files and their source manifest accompany the external benchmark. Revised scripts, study inputs, package versions, diagnostic records, seeds and numerical results are supplied in the review attachments. The earlier repository is https://github.com/Li4288/COPD-burden-projection-WPR. The revised analysis has not yet been archived as a tagged public release with a DOI.'
}
extra={
23:[('The 32 included locations were American Samoa, Australia, Brunei Darussalam, Cambodia, China, Cook Islands, Fiji, Guam, Indonesia, Japan, Kiribati, Lao People\'s Democratic Republic, Malaysia, Marshall Islands, Micronesia (Federated States of), Mongolia, Nauru, New Zealand, Niue, Northern Mariana Islands, Palau, Papua New Guinea, Philippines, Republic of Korea, Samoa, Singapore, Solomon Islands, Tokelau, Tonga, Tuvalu, Vanuatu and Viet Nam. The matching file records exclusions and official GBD identifiers. The GBD hierarchy alone does not establish the inclusion of Hong Kong SAR and Macao SAR within the China burden series; the alternative China population-boundary sensitivity addresses only the demographic component of this ambiguity.',None)],
24:[('For individual future-count reporting, we pooled American Samoa, Cook Islands, Marshall Islands, Nauru, Niue, Northern Mariana Islands, Palau, Tokelau and Tuvalu. These locations include the small-population settings identified by the reviewer and locations with fewer than 20 estimated adult COPD deaths in 2023. All still contribute to the 32-location totals. We excluded them before rankings and retained unpooled model output only in numerical files for reproducibility. This reporting rule does not establish the reliability of estimates in the remaining locations.',None)],
48:[('Prediction interval assessment','Heading 2'),('The interval-scale assessment was exploratory because the earlier holdout results had already been examined. For each outcome, we calculated the population-weighted 95th percentile of absolute link-scale forecast errors divided by their forecast standard errors, using only the 2010-origin horizons 1–5 (2011–2015). We divided this critical value by the nominal Gaussian critical value and constrained the resulting multiplier to be at least one. We applied the fixed outcome-specific multipliers to 2018-origin horizons 1–5 without retuning on that window. We report native and widened interval coverage and widths (Table S30). Serial dependence, pooling across strata and prior inspection of the validation data preclude a prospective or conformal coverage guarantee. We did not apply these factors to the 27-year endpoint or alter the 2050 intervals.',None)],
50:[('Exposure dependence and predictor structure','Heading 2'),('We calculated all ten pairwise ecological correlations among the four SEVs and SDI within location, sex and age, using annual levels and first differences. Across all 32 locations, we compared the original index plus SDI, SDI alone, separate transformed exposure terms plus SDI, and separate terms with a smoking × occupation product plus SDI. The original fitting, covariate projection, fallback and population rules were retained at the 2010, 2018 and 2023 origins (52,224 fits). The product term tests predictive structure; it does not estimate a causal interaction or joint PAF. The numerical files retain all location-specific outputs; individual future counts for the nine sparse-data locations remain suppressed in the displayed tables (Tables S23–S26).',None),('As an external methodological benchmark, public NHANES 2007–2012 individual data were used to compare two-exposure fractions under the observed joint distribution of smoking and occupational exposure and conditional independence with the same marginals. Outcome models included or omitted a multiplicative prevalence interaction. The endpoint was prebronchodilator airflow obstruction, not confirmed postbronchodilator COPD, mortality or DALYs. We used 500 Rao–Wu rescaled survey-PSU bootstrap replicates. These estimates were not transported to the study locations or used to attribute their COPD burden (Tables S27–S28; Supplementary Appendix).',None)],
68:[('Interval audit and exploratory scale assessment','Heading 2'),('The audit of 313,344 validation rows found no disagreement between link-scale and rate-scale coverage. Native forecast limits were reproduced by 64 independent refits. For the primary model, pooled native coverage after the 2010 cutoff was 29.4% for deaths, 37.6% for DALYs, 10.8% for prevalence and 14.6% for incidence; after 2018, it was 64.7%, 69.4%, 65.4% and 67.4%, respectively (Table S29). The exploratory scale multipliers were 4.27 for deaths, 4.02 for DALYs, 8.80 for prevalence and 12.74 for incidence. In 2019–2023, coverage of the widened intervals was 97.8%, 98.0%, 99.9% and 100.0%, respectively. Weighted mean widths increased from 14.9 to 68.6 deaths, 230.3 to 969.3 DALYs, 245.9 to 2,203.8 prevalent cases and 17.1 to 243.9 incident cases per 100,000. These findings show the cost of wider short-horizon intervals, without validating the 2050 endpoint (Table S30).',None),('Sensitivity to model and scenario assumptions','Heading 2'),('Across the five forecasting specifications, 2050 projected deaths ranged from 2.12 to 5.62 million, with 2.47 million under the retained covariate model; all four absolute outcomes increased from 2023 (Figure S17 and Tables S20–S21). With the four transformed risks entered separately, 2050 totals changed by +2.79% for deaths, −4.04% for DALYs, −7.16% for prevalence and −11.21% for incidence. Adding the smoking × occupation product did not consistently improve validation: 2010-origin pooled mortality wRMSE increased from 88.19 in the original model to 2,367.15, and Palau had extrapolated annual mortality above 100,000 per 100,000. The raw product-model results were retained for reproducibility and were not adopted as corrected forecasts (Tables S23–S26).',None),('The pandemic-indicator specification gave 2.69 million deaths in 2050 versus 2.47 million under reference. The lower-exposure/faster-SDI path also gave 2.69 million; its contrast with reference partitioned into +224,598 deaths for exposure and −4,373 for SDI. The unconstrained regression therefore did not order scenarios as causal benefits of exposure reduction. When only SDI changed, deaths were 2.468, 2.473 and 2.979 million under faster, reference and slower growth. With reference rates fixed, the five SSP population paths gave 1.63–2.35 million deaths for China and 2.01–2.87 million for the 32-location hybrid. These separate demographic and SDI sensitivities are not a fully harmonized SSP analysis (Tables S13–S16).',None),('In the external benchmark, 7,095 US adults aged 40–79 years had complete primary data. Fractions under the model including the product were 41.29% under conditional independence and 41.46% under the observed joint distribution. The independent-minus-dependent contrast was −0.176 percentage points (95% bootstrap interval −0.572 to 0.083), corresponding to −35.7 airflow-obstruction cases per 100,000 at a fixed observed endpoint burden (−117.2 to 17.7). This imprecise comparison does not identify the direction of causal attribution bias in the study locations (Tables S27–S28).',None)],
71:[('The empirical exposure index is a predictor, not a joint causal PAF. SEV is not binary exposure prevalence, and SDI is a contextual covariate rather than a fifth attributable exposure. Ecological correlations and predictive product terms do not identify individual joint exposure probabilities or outcome-specific interaction and mediation. Corrected four-risk fractions for China and PNG therefore remain unidentified from the study inputs. The external US two-exposure benchmark illustrates the calculation using a different endpoint and cannot supply the missing national causal estimates. Likewise, varying SSP population and SDI separately does not constitute a harmonized projection of population, development and all exposures under each SSP.',None)],
142:[('Native forecast intervals showed substantial undercoverage in retrospective testing and omit important uncertainty sources. The exploratory short-horizon interval multipliers were not applied to this 2050 band.',None)]
}

def build_manuscript(marked=False):
 d=Document(BASE/'Manuscript(11.10)修订.docx');pars=list(d.paragraphs);changed=[]
 for i,txt in changes.items():replace(pars[i],txt);changed.append(pars[i])
 for p in d.paragraphs:
  if p.text.startswith('This study used publicly available GBD and population data.'):
   replace(p,p.text.replace('GBD and population data','GBD, population and de-identified NHANES data'));changed.append(p)
 # Preserve native equations in paragraphs 29–36 and 42. Add explicit causal scope.
 for i,items in extra.items():
  anchor=pars[i]
  for txt,style in items:anchor=insert_after(anchor,txt,style);changed.append(anchor)
 anchor=insert_after(pars[31],'For the former log-rate formulation, the full reconstruction can be written as follows. Here z is the adjusted log rate and γ is its fitted coefficient for log(S). This identity explains the coefficient shift; the current direct model is the equation below, with β₁ = γ + 1. The logit-prevalence model is fitted separately.');changed.append(anchor)
 for line in ['zₜ = log(yₜ / Sₜ) = α + γ log(Sₜ) + β₂ SDIₜ + eₜ',
              'ŷₜ = Sₜ exp(ẑₜ)',
              'log(ŷₜ) = α + (γ + 1) log(Sₜ) + β₂ SDIₜ + êₜ']:
  anchor=math_after(anchor,line);changed.append(anchor)
 # Fix word choice consistently without touching mathematical elements.
 for p in d.paragraphs:
  for r in p.runs:
   r.text=r.text.replace('second-hand smoke','secondhand smoke').replace('model-based 95% prediction intervals','nominal 95% conditional model prediction intervals')
 normalize(d)
 for p in d.paragraphs:
  if p.text and len(p.text)<100 and p.text in {'Abstract','Introduction','Methods','Results','Discussion','Conclusions','References','Figure legends'}:p.style='Heading 1'
 # Automatic Word line numbers; replies use stable sections and table labels.
 for s in d.sections:
  el=OxmlElement('w:lnNumType');el.set(qn('w:countBy'),'1');el.set(qn('w:start'),'1');el.set(qn('w:restart'),'continuous');el.set(qn('w:distance'),'180');s._sectPr.append(el)
 if marked:
  for p in changed:red(p)
 dest=DOC/('Revised_Manuscript_marked.docx' if marked else 'Revised_Manuscript.docx');d.save(dest)
 return d

# Replies retain each original reviewer question verbatim and remove obsolete
# screenshots, page numbers and line references from the previous manuscript.
src_letter=Document(BASE/'Response Letter（11.10）.docx');blocks=[];cur=None;mode=None
for p in src_letter.paragraphs:
 text=p.text.strip()
 if re.match(r'^(Comment|Question) \d+:',text):
  if cur:blocks.append(cur)
  kind='C' if text.startswith('Comment') else 'Q';num=int(re.search(r'\d+',text).group());cur={'key':kind+str(num),'heading':text,'question':[],'reply':[]};mode='question'
 elif cur and re.match(r'^Reply \d+:',text):mode='reply'
 elif cur and text=='Changes in the text:':mode='locations'
 elif cur and text and mode in ['question','reply']:cur[mode].append(text)
if cur:blocks.append(cur)
assert len(blocks)==31
replies={b['key']:b['reply'] for b in blocks}

replies['C3']=[
'Thank you for raising this concern. We agree that the multiplicative expression cannot establish a joint causal population-attributable fraction. We now describe it as an empirical exposure index for prediction. SDI is a contextual predictor, not an additional attributable exposure.',
'We calculated all pairwise correlations among the four SEVs and SDI within location, sex and age across all 32 study locations, using annual levels and first differences. The complete ecological correlation tables accompany the numerical supplement. These time-series associations do not identify individual joint exposure probabilities.',
'We also compared the original index plus SDI, SDI alone, separate transformed exposures plus SDI, and separate terms with a smoking × occupation product plus SDI. The comparison covered all 4,352 study series at three training origins using the original fitting and projection rules. With separate terms, 2050 totals changed by +2.79% for deaths, −4.04% for DALYs, −7.16% for prevalence and −11.21% for incidence. The product did not consistently improve temporal validation and generated implausible mortality extrapolations in Palau. We report the failure and retain the raw output, without adopting it as corrected burden (Tables S23–S26).',
'As an external methodological check, we used public NHANES individual data for 7,095 US adults aged 40–79. We compared the observed conditional joint distribution of smoking and occupational exposure with conditional independence, retaining the same marginals and outcome model. With the product term, the model-based fractions were 41.29% and 41.46%, respectively under independence and observed dependence. The independent-minus-dependent difference was −0.176 percentage points (95% bootstrap interval −0.572 to 0.083). At a fixed observed endpoint burden, the contrast was −35.7 airflow-obstruction cases per 100,000 (−117.2 to 17.7). This comparison is imprecise and compatible with both directions (Tables S27–S28).',
'This benchmark concerns two exposures and US prebronchodilator airflow obstruction, not four-risk COPD deaths or DALYs in the study locations. Compatible national joint exposure information and endpoint-specific combined-risk assumptions are not available in our inputs. We therefore cannot claim a corrected national joint PAF or establish the direction of causal bias in absolute COPD burden. We have revised the interpretation and stated this remaining limitation explicitly.'
]
replies['C4']=[
'Thank you for asking us to show the transformation and quantify its contribution. The Methods now give the index formula, the identity log(y/S) = log(y) − log(S), and the direct regression equation. For a positive rate modeled on the log scale, dividing by S subtracts log(S), while reconstruction adds it once. If the adjusted outcome is also regressed on log(S), the coefficient in the reconstructed log-rate equation is shifted by one. This algebra does not establish causal risk removal.',
'We use the direct outcome regression to make the fitted relationship clear. Deaths, DALYs and incidence use log rates; prevalence uses the logit of the proportion and does not use a log-rate division argument. The error term is explained in the text as an ARIMA process.',
'We ran the requested index-removal comparison while retaining SDI and all other fitting rules. Over the same 2019–2023 validation rows, mortality wRMSE was 17.05 per 100,000 without the index and 31.49 with it. Across all 32 locations, the SDI-only model projected 2.65 million deaths in 2050 versus 2.47 million under the index model (+7.18%). Separate-risk and product specifications are also reported (Tables S16 and S23–S26). These results do not establish improved predictive accuracy from including the index. We retain it for conditional covariate scenarios, with the benchmark results and causal limitations stated clearly.'
]
replies['C6']=[
'Thank you for pointing out that the intervals could be mistaken for comprehensive uncertainty intervals. We label them nominal 95% conditional model prediction intervals and state that coefficients, GBD estimates, covariate trajectories and population are held fixed. Simulated stratum counts are aggregated before quantiles are calculated. Neither the label nor the calculation implies validated 95% long-range coverage.',
'We audited 313,344 validation rows, checked coverage on both the link and rate scales, and independently refitted one series from each location at each cutoff. The 64 native refits reproduced the stored means, standard errors and interval limits. The low coverage therefore remains a model limitation, rather than a rate-scale transformation error (Table S29).',
'We added an exploratory interval-scale assessment. Outcome-specific multipliers were estimated from 2011–2015 errors after the 2010 cutoff and applied unchanged to 2019–2023 forecasts after the 2018 cutoff. Coverage then increased from 64.7% to 97.8% for deaths, 69.4% to 98.0% for DALYs, 65.4% to 99.9% for prevalence and 67.4% to 100.0% for incidence, with substantially wider intervals (Table S30). Both windows had previously been examined, so this is a retrospective diagnostic, without a prospective or conformal guarantee. We have not transferred these multipliers to 2050 or claimed that its intervals are calibrated.'
]
replies['C8']=[
'Thank you for requesting additional benchmarks and coverage. We added drift, SDI-only and a restricted implementation of the Foreman et al. mortality framework, and report both horizon-specific and pooled errors and coverage. All internal comparisons use matched strata, outcome estimates, population weights and training-only covariate projections.',
'At the fifth held-out year after the 2018 cutoff, mortality wRMSE was 26.35 per 100,000 for four-risk ARIMAX, 24.46 for ARIMA, 34.91 for ETS and 11.85 for drift. ARIMAX coverage was 71.5%. Over the entire five-year window, ARIMAX mortality wRMSE was 31.49 and coverage was 64.7%. These pooled results differ from the fifth-year results.',
'The Foreman-style comparator uses a fixed four-risk offset, location–age intercepts, age-specific time trends, a piecewise SDI effect and a residual random walk. Its pooled mortality wRMSE was 19.23 after the 2018 cutoff versus 31.49 for ARIMAX, with coverage of 80.6% versus 64.7%. After the 2010 cutoff, ARIMAX had lower pooled error (88.19 versus 93.28). Neither achieved nominal pooled coverage. The implementation omits full GBD risk, mediation, intervention and reconciliation components; it is an internal comparison of methods, not validation against official IHME predictions (Table S17).',
'We separately report the published 2040 death projections for all 23 locations eligible for individual display. The published table contains all-age 2016 and 2040 values, rather than the adult annual strata required to score our held-out years. Differences in age coverage, data vintage and population prevent treating agreement as external validation (Table S18).',
'The exploratory matched five-year comparisons after both cutoffs show that the primary model did not have the smallest pooled error for any outcome. Across the five specifications, 2050 deaths ranged from 2.12 to 5.62 million, while all four absolute outcomes increased. We report this structural sensitivity and retain the original model for conditional exposure and SDI comparisons, without claiming predictive superiority (Figure S17 and Tables S19–S22). The new interval audit and short-horizon scale assessment are reported in Tables S29–S30; neither validates a 27-year forecast.'
]
replies['Q2']=[
'Thank you for asking specifically about China and Papua New Guinea (PNG). We provide their results separately while addressing the general dependence concern across all 32 study locations.',
'The median smoking–occupation correlations in annual levels were −0.493 in China and +0.700 in PNG; in annual changes, they were −0.126 and −0.010. These ecological time-series correlations cannot identify how the two exposures occur together in individuals. SDI is a contextual covariate, not another attributable exposure.',
'In the prediction sensitivity analysis, China had 2,067,706 projected deaths in 2050 under the original index model and 1,557,166 with separate terms and their product (−24.69%). PNG had 9,191 and 10,644 deaths, respectively (+15.81%). These contrasts describe predictive specifications, not corrected attributable deaths or evidence that independence causally overestimates one country and underestimates the other. The same unconstrained product specification showed serious extrapolation failures elsewhere, as reported in Tables S23–S26.',
'We cannot derive validated corrected four-risk PAFs for either country from the available inputs. That calculation requires compatible exposure distributions and an identified or assumed joint dependence model, endpoint-specific risk functions, combined-risk assumptions and a defined counterfactual. The external NHANES two-exposure comparison illustrates the method but cannot supply national COPD PAFs. We have removed the joint-PAF interpretation from the prediction index and explicitly acknowledge that the requested country-specific causal attribution remains unresolved.'
]
replies['Q3']=[
'Thank you for asking what forecast horizon the evidence supports. We evaluated horizons 1–5 after training through 2018 and horizons 1–13 after training through 2010. We now distinguish errors for each horizon, pooled windows and year-five results (Tables S4–S7 and S19). The two historical test windows overlap and are not independent replications.',
'For mortality, drift had lower weighted RMSE than the primary covariate model at every horizon from one to five after the 2018 cutoff. At year five, the primary error was 26.35 per 100,000 versus 11.85 for drift, with primary interval coverage of 71.5%. Over all 13 years after the 2010 cutoff, primary mortality wRMSE was 88.19 and native coverage was 29.4% (Table S29). These findings do not validate a 27-year extrapolation.',
'No prespecified decision-loss or accuracy threshold was available to define a universal point at which all projections become uninformative. We therefore do not manufacture such a cutoff. The 2050 estimates are presented as conditional scenario outputs alongside the alternative-model range. The exploratory short-horizon interval scaling in Table S30 does not extend validation beyond the tested horizon and is not applied to the 2050 endpoint.'
]
replies['C20']=[
'Thank you for requesting socioeconomic scenarios. We added separate SDI and SSP population sensitivities and now state exactly which inputs each analysis changes.',
'With exposures, population and fitted coefficients held fixed, faster, reference and slower SDI paths gave 2.468, 2.473 and 2.979 million deaths in 2050 across the 32 locations. China had 2.068, 2.068 and 2.555 million, respectively (Table S14). The SDI paths are historical-slope sensitivities, not SSP-specific SDI projections.',
'With reference disease rates held fixed, SSP1–SSP5 population paths were applied to 23 matched locations; the other nine retained common UN medium growth. The resulting death range was 1.63–2.35 million for China and 2.01–2.87 million for the 32-location hybrid. Table S15 also reports DALYs, prevalence and incidence. These are demographic sensitivities and do not estimate an SSP-specific SDI effect.',
'Figure 1 identifies both exposure and SDI paths. The lower-exposure/faster-SDI path gives 2.69 million deaths versus 2.47 million under reference; its model contrast partitions into +224,598 deaths for exposure and −4,373 for SDI (Table S13). The unconstrained regression does not establish intervention benefits.',
'A fully harmonized SSP analysis would require compatible country-specific population, SDI and exposure trajectories under each SSP. We have not obtained that joint input system and do not describe the separate sensitivities as a complete SSP implementation. The historical-trend path is a common reference, with no probability or demonstrated preferential 2050 accuracy assigned to it.'
]
replies['Q7']=replies['C20'].copy();replies['Q7'][0]='Thank you for asking about the SSP range and the choice of reference. We report the available demographic and SDI sensitivities separately and do not recommend the reference path as the most likely future.'
replies['C19']=[
'Thank you for asking us to clarify the geography. The Methods now list all 32 included locations explicitly, and the geographic crosswalk records source names, official IDs and excluded units. We use the fixed WHO regional scope after the 2025 transfer of Indonesia throughout the analysis and refer to included locations rather than equating them with WHO member states.',
'China and Taiwan are distinct level-3 entries in the GBD hierarchy, while the study matches the WHO list directly. Hong Kong SAR and Macao SAR were not added as separate series. The hierarchy alone does not establish the China burden boundary. We state this ambiguity and retain a sensitivity that changes China’s population growth denominator; it does not resolve the source burden boundary.'
]
replies['C21']=[
'Thank you for asking us to clarify the baseline, intervals and sex comparisons. The Abstract now specifies 2023 as the denominator year and labels the reported ranges as nominal 95% conditional model prediction intervals. It also states that important uncertainty sources are omitted and retrospective coverage was below nominal. These intervals should not be read as comprehensive uncertainty ranges.',
'The Abstract and Results consistently report more projected deaths in females and more DALYs in males. The common-age-weight comparison is in the Results, with conditional intervals and a caution against interpreting the contrast as intrinsic susceptibility. The period comparisons remain descriptive, and the Abstract does not imply a causal pandemic breakpoint.'
]
replies['C22']=[
'Thank you for the wording and display suggestions. We use American “age-standardized” consistently, removed the informal wording and checked numeric ranges. The main figure legends identify outcomes, units, included locations and historical versus projected years. The Figure 1 legend now also states the calibration limits of the reference band.',
'The existing supplementary displays are Figures S1–S17 and Tables S1–S22. The additional dependence, predictor-structure and interval analyses are Tables S23–S30 in the companion additional-tables file. The Supplementary Appendix identifies both table files, and all new table references have been matched to their labels. Sparse-data locations remain excluded before rankings; their individual future counts are also suppressed in the new displayed comparisons, with raw numerical output retained for reproducibility.'
]
replies['C23']=[
'Thank you for the reproducibility suggestions. The review attachments contain the revised code, input manifest, numerical outputs, model diagnostics and installed R package versions. The original interval simulations use seeds 3221, 3222 and 3223; the alternative-model endpoint simulation uses 3224; the external NHANES PSU bootstrap uses 20261110. The interval audit and empirical scale factors are deterministic. Scenario parameters and training cutoffs are recorded in the scripts and Supplementary Appendix.',
'We have not deposited the revised analysis as a public tagged release with a DOI. The Data Sharing Statement distinguishes the earlier GitHub repository from the revised review attachments. We do not claim that the reviewer’s archival-release request has already been fulfilled.'
]
replies['Q5']=[
'Thank you for asking whether the sex difference remains after age adjustment and how it should inform policy. Under the reference 2050 scenario, female deaths total 1.27 million versus 1.21 million in males, while male DALYs total 19.09 million versus 18.05 million in females.',
'Applying the male age distribution to both sets of rates gave a female-minus-male death-rate contrast of −20.0 per 100,000, with a conditional model interval of −36.9 to −0.7. Under the female distribution, the contrast was −22.1, with an interval of −43.3 to +2.5. Thus one conditional contrast excludes zero and the other does not. These intervals omit major uncertainty components and are not calibrated causal confidence intervals.',
'We do not interpret these findings as excess intrinsic female risk. The policy discussion supports age- and need-based care for both sexes, with attention to older women because of their numbers and documented diagnostic disparities. It does not recommend giving female sex priority over chronological age or clinical need.'
]
replies['Q4']=[
'Thank you for raising this alternative explanation. All historical years in the analysis came from the same GBD 2023 source series; we did not splice GBD 2019, 2021 and 2023 releases. This avoids a mechanical release change within the historical series.',
'A consistent retrospective release does not exclude revisions in estimation methods, historical inputs, ascertainment or reporting. We therefore cannot separate those influences from COVID-19 using the present period comparison. The Methods and Discussion now state this limit, and we make no causal attribution of the observed slowdown to the pandemic.'
]

# Stable locators use final section names and verified table IDs instead of
# invented page/line ranges that would change with Word pagination.
locators={
'C1':['Introduction, opening paragraph; Methods, Data sources and processing; Results, Overall trends.'],
'C2':['Methods, Sensitivity analyses; Supplementary Appendix, Particulate exposure sensitivity; Table S11.'],
'C3':['Methods, Exposure dependence and predictor structure; Results, Sensitivity to model and scenario assumptions; Discussion, limitations; Tables S23–S28.'],
'C4':['Methods, construction of the exposure index and ARIMAX projection; Table S16; Tables S23–S26.'],
'C5':['Methods, Framework validation and performance assessment; Tables S3 and S22; numerical per-stratum diagnostics.'],
'C6':['Methods, interval construction and Prediction interval assessment; Results, Interval audit and exploratory scale assessment; Figure 1 legend; Tables S29–S30.'],
'C7':['Methods, Temporal trend analysis using AAPC; Abstract; Table S2.'],
'C8':['Methods, Framework validation and performance assessment; Results, Model validation and sensitivity analyses; Tables S17–S22 and S29–S30.'],
'C9':['Methods, Data sources and processing, sparse-data rule; Results, National trends; Table 1; Figure 3 legend.'],
'C10':['Methods, Decomposition analysis; Results, Sex- and age-specific trends; Discussion, sex-specific interpretation.'],
'C11':['Methods, Temporal trend analysis using AAPC; Results, Temporal patterns; Figure 5 and its legend; Table S2.'],
'C12':['Discussion, paragraph beginning “Previous COPD forecasts vary”.'],
'C13':['Discussion, country-specific paragraph; references 26 and 34–35.'],
'C14':['Discussion, pandemic-period paragraph; reference 45.'],
'C15':['Methods, Sensitivity analyses; Discussion, pandemic-period paragraph; Figure S1.'],
'C16':['Discussion, service-planning paragraph; reference 47.'],
'C17':['Discussion, country-specific and pandemic-period paragraphs; references 34–39 and 44.'],
'C18':['References 5, 12 and 31.'],
'C19':['Methods, Data sources and processing, explicit location list; geographic_crosswalk.csv; China boundary sensitivity.'],
'C20':['Methods, Sensitivity analyses; Results, SDI and model sensitivity; Discussion, limitations; Tables S13–S15.'],
'C21':['Abstract; Results, Sex- and age-specific trends; Methods, interval construction.'],
'C22':['Main figure legends; Supplementary Appendix; Figures S1–S17; Tables S1–S22 and S23–S30.'],
'C23':['Data Sharing Statement; Supplementary Appendix, reproducibility; code and numerical attachments.'],
'Q1':['Methods, Sensitivity analyses; Supplementary Appendix, Particulate exposure sensitivity; Table S11.'],
'Q2':['Methods, Exposure dependence and predictor structure; Discussion, limitations; Tables S23–S28; ecological correlation files.'],
'Q3':['Methods, Framework validation and Prediction interval assessment; Results, validation and interval audit; Discussion; Tables S4–S7, S19 and S29–S30.'],
'Q4':['Methods, Data sources and processing; Discussion, limitations and pandemic-period interpretation.'],
'Q5':['Results, Sex- and age-specific trends; Discussion, sex-specific interpretation and service planning.'],
'Q6':['Discussion, pandemic-period paragraph; Supplementary Appendix, Limits of the prevalence interpretation.'],
'Q7':['Methods, Sensitivity analyses; Results, SDI and model sensitivity; Discussion; Tables S13–S15.'],
'Q8':['Methods, sparse-data reporting rule; Results, National trends; Table 1; Figure 3; Supplementary Appendix.']}

def build_letter():
 d=newdoc('Response to the editor and reviewers')
 addp(d,'Manuscript JTD-2026-3221')
 addp(d,'Dear Editor and Reviewers,')
 addp(d,'On behalf of all authors, thank you for reviewing our manuscript, “Future burden of chronic obstructive pulmonary disease in the Western Pacific Region by 2050.” We have revised the manuscript and added analyses to address the comments. Changes made in this revision are shown in red in the marked manuscript.')
 addp(d,'The revisions clarify the exposure index, expand the benchmark and dependence analyses, and report the limits of retrospective prediction and interval coverage. Where the data cannot identify a requested causal quantity, we explain that limitation. The responses below give the corresponding sections and supplementary tables in the revised files; obsolete page and line numbers have been removed.')
 for b in blocks:
  key=b['key'];d.add_page_break();addh(d,b['heading'])
  for s in b['question']:addp(d,s)
  addh(d,'Response')
  for s in replies[key]:addp(d,s)
  addh(d,'Changes in the manuscript')
  for s in locators[key]:addp(d,s)
 normalize(d);d.save(DOC/'Response_Letter.docx')

def build_appendix():
 d=Document(PREV/'06_文字附录/Supplementary Appendix.docx')
 normalize(d)
 for p in d.paragraphs:
  if p.text.startswith('Alternative-model 2050 intervals use'):
   replace(p,p.text+' The listed point is the sum of inverse-link forecast centers, whereas interval limits are quantiles of summed simulated counts. With large log-scale errors, the resulting distribution can be highly skewed: for ETS deaths and DALYs, even the lower aggregate simulation quantile exceeds the listed point. These unstable long-range simulation ranges are reported for transparency and should not be treated as reliable uncertainty estimates.')
  p.paragraph_format.page_break_before=False
  for br in list(p._p.xpath('.//w:br[@w:type="page"]')):br.getparent().remove(br)
 replace(d.paragraphs[1],'Figures S1–S17 accompany this text. Tables S1–S22 are provided in the existing supplementary-tables file; Tables S23–S30 are provided in the additional-tables file. The numerical attachments contain all stratum-level diagnostics, ecological correlations and unpooled model output.')
 # Break up long inherited sections at meaningful headings for reading and QA.
 for p in d.paragraphs:
  if p.text in ['Particulate exposure sensitivity','Auxiliary XGBoost and TreeSHAP','Population sensitivity across the five SSPs','Mortality comparison using the Foreman framework','Additional verification of the retained ARIMAX model']:
   p.paragraph_format.page_break_before=True;p.style='Heading 1'
 # Add study-wide and external methods from the audited 32-location supplement.
 supp=Document(PAF/'Supplementary_analysis_all_32_locations.docx')
 changes_ref={'Table F1':'Table S23','Table F2':'Table S24','Table F3':'Table S25','Table F4':'Table S26','Table E1':'Table S27','Table E2':'Table S28'}
 page(d,'Exposure dependence and the full study comparison')
 for p in supp.paragraphs:
  txt=p.text
  if txt.startswith('We compared four specifications') or txt.startswith('The analysis included 4,352') or txt.startswith('All ten pairwise correlations') or txt.startswith('The original index is an empirical predictor'):
   addp(d,txt)
 addp(d,'Tables S23–S26 report the regional totals, validation, conditioning and location comparisons. The nine sparse-data locations remain included in sums but have individual displayed forecasts suppressed. Raw unpooled values are retained in numerical files for checking extrapolation failures, not as reportable country forecasts. In particular, the product specification generated implausible mortality above 100,000 per 100,000 in Palau. We neither clipped that output nor adopted it as a corrected primary forecast.')
 addp(d,'The median smoking–occupation correlation in levels was −0.493 in China and +0.700 in PNG; first-difference medians were −0.126 and −0.010. These ecological values do not identify individual joint exposures. Neither the four-risk national PAF nor its causal bias direction is identified by these inputs.')
 page(d,'External individual data benchmark')
 groups=json.loads((PAF/'templates/external_benchmark_sections.json').read_text(encoding='utf8'))
 for el in groups[0][3:]:d.element.body.sectPr.addprevious(subxml(parse_xml(el),changes_ref))
 page(d,'External benchmark results and uncertainty')
 for el in groups[1]:
  e=parse_xml(el)
  if e.tag==qn('w:tbl'):continue
  txt=''.join(e.xpath('.//w:t/text()'))
  if txt.startswith('Table E'):continue
  d.element.body.sectPr.addprevious(subxml(e,changes_ref))
 addp(d,'Tables S27–S28 give the primary fractions and definition sensitivities. This cross-sectional US two-exposure analysis is an external method example. It cannot be applied to COPD deaths or DALYs in the study locations.')
 page(d,'Prediction interval audit')
 addp(d,'We checked all 313,344 rows across the two validation origins and four predictor specifications. There were no missing targets or populations, nonpositive denominators, invalid standard errors, inconsistent link-versus-rate coverage decisions, or intervals that failed to contain their own point trajectory. Sixty-four independent primary-model refits, one deterministic series per location at each cutoff, reproduced the stored link means, standard errors and native forecast limits. The selection spans all outcomes, both sexes and the adult age groups; it is a computational check, not another independent forecast-validation sample.')
 addp(d,'The final interval audit and Tables S4–S7, S17, S19 and S29 use the same canonical primary predictions as the 32-location predictor comparison. The earlier supplementary validation implementation had small numerical differences in some fitted predictions, with larger differences for a few 2010-origin fits. We retained that comparison in prior_supplement_predictions_check.csv and reconciled the displayed primary metrics to the canonical predictions. Coverage also uses the exact Gaussian 0.975 quantile, whereas earlier display code used 1.96. These changes do not remove the substantial undercoverage. The numerical files report every horizon and the checks against prior results.')
 addp(d,'For 2010-origin horizons 1–13, primary native coverage was 29.4% for deaths, 37.6% for DALYs, 10.8% for prevalence and 14.6% for incidence. For 2018-origin horizons 1–5 it was 64.7%, 69.4%, 65.4% and 67.4%. These are population-weighted stratum-level coverage summaries. They do not measure or establish coverage of the regional summed count.')
 page(d,'Exploratory short horizon interval scaling')
 addp(d,'This additional analysis followed inspection of earlier validation results. It estimates a scale factor from the 2010-origin horizons 1–5 only, corresponding to 2011–2015, and evaluates it on 2018-origin horizons 1–5, corresponding to 2019–2023. For each outcome, the calibration score is the absolute link-scale error divided by the forecast standard error. The critical value is its population-weighted 95th percentile; the scale factor is this value divided by the nominal Gaussian critical value, bounded below by one. The score quantile uses the first value whose cumulative normalized weight reaches 0.95. Point predictions and model fitting are unchanged.')
 addp(d,'The fixed factors were 4.27 for deaths, 4.02 for DALYs, 8.80 for prevalence and 12.74 for incidence. In the later window, coverage rose to 97.8%, 98.0%, 99.9% and 100.0%, respectively. Weighted average rate-scale widths increased substantially, as reported in Table S30. High later-window coverage can reflect conservative intervals; it does not establish equivalence to a calibrated 95% predictive distribution.')
 addp(d,'The earlier and later windows were already known when this diagnostic was designed. Serial dependence, pooled geographic strata and differing forecast origins preclude a prospectively independent or distribution-free coverage guarantee. Only five-year scale behavior is evaluated. We do not extrapolate the factors to 2050, aggregate the widened intervals as if their cross-stratum dependence were known, or replace the conditional sex-comparison intervals with causal confidence intervals. A validated long-horizon uncertainty model remains unavailable.')
 page(d,'Reproducibility and remaining scope limits')
 addp(d,'The revised numerical and code attachments include the native interval checks, deterministic refits, short-horizon scale factors, full 32-location predictor comparison, external bootstrap outputs and source manifests. The interval-scale scripts are deterministic. Original simulation seeds are 3221–3223, alternative-model endpoint seed 3224, and external bootstrap seed 20261110. Recorded package versions are included. The earlier plans and subsequent scope extension are retained to distinguish originally specified and exploratory work.')
 addp(d,'Corrected national four-risk joint PAFs remain unidentified from these inputs. Fully harmonized SSP population, SDI and exposure trajectories have not been supplied. The current revised code has not been deposited as a tagged public release with a DOI. These limitations are stated in the response letter and manuscript and are not treated as completed analyses.')
 addp(d,'Public source definitions: https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2011/DataFiles/OCQ_G.htm and https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2011/DataFiles/SPX_G.htm. Survey bootstrap method: Rao JNK, Wu CFJ. Resampling inference with complex survey data. J Am Stat Assoc 1988;83:231–241. The manifest records the official URLs and SHA-256 checksums for all downloaded NHANES inputs.')
 normalize(d);d.save(DOC/'Supplementary_Appendix.docx')

def build_additional_tables():
 # Retain the verified table XML and re-label its actual captions.
 src=Document(PAF/'Supplementary_analysis_all_32_locations.docx')
 d=newdoc('Additional supplementary tables S23 to S30')
 addp(d,'JTD-2026-3221  |  Adults aged 15 years and older in the 32 included locations')
 addp(d,'These tables extend Tables S1–S22. They report sensitivity to predictor structure, an external US two-exposure benchmark, and retrospective interval checks. Predictive differences do not identify corrected national attributable fractions. Raw product-model extrapolation failures are retained and flagged, with individual future-count reporting suppressed in the nine sparse-data locations.')
 all_tables=list(src.tables)
 assert len(all_tables)==7
 captions=[
 ('Table S23 Summed annual burden in 2050', 'Counts are annual deaths, DALYs, prevalent cases or incident cases. Parentheses give percentage difference from the index model, not uncertainty limits. † flags a total containing implausible mortality extrapolations in Palau; this product-model total is not an admissible corrected forecast.'),
 ('Table S24 Temporal validation across all 32 locations','Population-weighted rate RMSE per 100,000. The 2010 origin pools 13 years and the 2018 origin five years. Model labels refer to the index plus SDI, SDI alone, separate transformed risks plus SDI, and separate risks with a smoking × occupation product plus SDI.'),
 ('Table S25 Fallbacks and predictor conditioning','There were 4,352 fits per origin and specification. Counts give drift fallbacks. Condition numbers refer to the standardized predictor matrix and intercept. Numerical convergence does not establish reliable extrapolation.'),
 ('Table S26 Location mortality comparisons A','All 32 locations are listed alphabetically across two pages. Percentages compare annual 2050 deaths with the index model. Individual future counts and differences are suppressed in the nine sparse-data locations; all still contribute to study totals. Raw outputs are in the numerical files.'),
 ('Table S26 Location mortality comparisons B','Continuation in alphabetical order. Suppressed is a reporting decision, not a missing numerical fit. The raw product-model Palau mortality exceeded 100,000 per 100,000 and was rejected as a plausible forecast. No location was deleted to improve totals.'),
 ('Table S27 External two exposure fractions','NHANES 2007–2012, 7,095 complete cases aged 40–79. The endpoint is prebronchodilator airflow obstruction. Parentheses give percentile 95% PSU-bootstrap intervals; pp denotes percentage points. These are not national COPD mortality or DALY PAFs.'),
 ('Table S28 External definition sensitivities','Independent-minus-dependent model-based fraction contrasts in percentage points. Different definitions and complete-case subsets are used. Intervals are percentile 95% PSU-bootstrap intervals. These results do not establish a universal bias direction.')]
 for i,(title,note) in enumerate(captions):
  page(d,title);addp(d,note)
  el=deepcopy(all_tables[i]._tbl)
  if i in [3,4]:
   for row in el.findall(qn('w:tr'))[1:]:
    cells=row.findall(qn('w:tc'));name=''.join(cells[0].xpath('.//w:t/text()'))
    if name in SPARSE:
     for c in cells[1:]:
      for child in list(c):
       if child.tag!=qn('w:tcPr'):c.remove(child)
      p=OxmlElement('w:p');r=OxmlElement('w:r');t=OxmlElement('w:t');t.text='Suppressed';r.append(t);p.append(r);c.append(p)
  d.element.body.sectPr.addprevious(el)
  if i==1:
   addp(d,'Native interval coverage for all four specifications is reported in interval_audit_pooled.csv. For the index model, pooled coverage after 2010 was 29.4% for deaths, 37.6% for DALYs, 10.8% for prevalence and 14.6% for incidence; after 2018 it was 64.7%, 69.4%, 65.4% and 67.4%, respectively.')
  if i==5:
   addp(d,'With the product term, the independent-minus-dependent contrast at a fixed observed endpoint burden was −35.7 cases per 100,000 (−117.2 to 17.7). Its interval includes both directions. Complete methods, support checks, convergence and bootstrap failures are reported in the Supplementary Appendix.')
 page(d,'Table S29 Audit of native primary model intervals')
 addp(d,'Exact Gaussian critical values were used. These summaries pool stratum-year observations using observed population weights. They are not coverage probabilities for a regional summed forecast. The two historical windows overlap.')
 rows=[]
 for origin in [2010,2018]:
  for o in ['Deaths','DALYs','Prevalence','Incidence']:
   a=NATIVE[(NATIVE.origin==origin)&(NATIVE.model=='risk4')&(NATIVE.outcome==o)].iloc[0]
   rows.append([origin,o,int(a.n),f'{a.wRMSE:,.2f}',f'{a.coverage*100:.1f}%'])
 table(d,['Origin','Outcome','Rows','wRMSE','Native coverage'],rows,[.6,1.3,1,1.4,1.7])
 addp(d,'Across all specifications, 313,344 validation rows passed target/population, standard-error, inverse-link and coverage consistency checks. Sixty-four independent refits, one chosen series per location at each cutoff, reproduced native forecast limits. Details and maximum numerical differences are retained in the numerical audit files.')
 page(d,'Table S30 Exploratory interval scale assessment')
 addp(d,'Factors use only 2010-origin horizons 1–5 (2011–2015) and are applied unchanged to 2018-origin horizons 1–5 (2019–2023). Design followed inspection of earlier validation. These are widened model intervals with no nominal or conformal coverage guarantee. No factors were applied to 2050.')
 rows=[]
 for o in ['Deaths','DALYs','Prevalence','Incidence']:
  f=FACT[FACT.outcome==o].iloc[0];a=CAL[(CAL.origin==2018)&(CAL.outcome==o)].iloc[0]
  rows.append([o,f'{f.inflation:.2f}',f'{a.native_coverage*100:.1f}%',f'{a.scaled_coverage*100:.1f}%',f'{a.native_mean_width:,.1f}',f'{a.scaled_mean_width:,.1f}'])
 table(d,['Outcome','Scale factor','Native coverage','Widened coverage','Native width','Widened width'],rows,[1.1,.8,1,1,1,1.1])
 addp(d,'Widths are population-weighted mean upper-minus-lower differences in rates per 100,000. Each outcome has 5,440 calibration rows and 5,440 later-window evaluation rows. The large widths and high later-window coverage indicate conservative scaling in this window, not proof of a calibrated long-range forecast.')
 normalize(d);d.save(DOC/'Additional_Supplementary_Tables_S23-S30.docx')

def build_table1():
 d=Document(PREV/'05_主表_Word/Table 1.docx')
 for p in d.paragraphs:
  if 'Future intervals condition' in p.text:
   replace(p,p.text.replace('Future intervals condition on model parameters, covariates and population.','Future ranges are nominal 95% conditional model prediction intervals, holding parameters, covariates and population fixed. They omit major uncertainty sources and have not been calibrated at 2050; retrospective coverage was below nominal.'))
 # Keep the inherited page and table dimensions to preserve the dense main table.
 for p in d.paragraphs:
  for r in p.runs:r.font.color.rgb=RGBColor(0,0,0)
 for e in list(d.element.iter(qn('w:pBdr'))):e.getparent().remove(e)
 d.save(DOC/'Table_1.docx')

def build_existing_tables():
 d=Document(PREV/'07_补充图与补充表/Supplementary Tables S1-S22.docx')
 for p in d.paragraphs:
  if 'seed 3224' in p.text:
   replace(p,p.text+' Points sum inverse-link centers; limits are quantiles of summed draws. ETS deaths and DALYs have highly skewed, unstable simulation ranges whose lower limit exceeds the listed point; these are not reliable long-range uncertainty estimates.')
 m=pd.read_csv(AUD/'canonical_primary_metrics.csv')
 lm=pd.read_csv(AUD/'canonical_primary_metrics_by_location.csv')
 cm=pd.read_csv(AUD/'canonical_primary_metrics_cumulative.csv')
 def setmetrics(row,heads,a):
  for c,h in zip(row.cells,heads):
   if h in ['wRMSE','wMAE','wMAPE','RMSE','MAE','MAPE']:c.text=f'{a[h]:,.2f}'
   elif h=='Coverage (%)':c.text=f'{a.coverage:.2f}'
   elif h=='Weighted coverage (%)':c.text=f'{a.wcoverage:.2f}'
 for ti in range(23,34):
  t=d.tables[ti];heads=[c.text for c in t.rows[0].cells]
  for row in t.rows[1:]:
   o=row.cells[0].text
   if ti==23:
    if row.cells[1].text!='ARIMAX':continue
    a=m[(m.origin==2018)&(m.outcome==o)].iloc[0]
   elif ti<32:a=lm[(lm.location==row.cells[1].text)&(lm.outcome==o)].iloc[0]
   else:a=cm[(cm.horizon==int(row.cells[-1].text))&(cm.outcome==o)].iloc[0]
   setmetrics(row,heads,a)
 t=d.tables[22]
 heads=[c.text for c in t.rows[0].cells]
 for row in t.rows[1:]:
  o=row.cells[0].text;origin=int(row.cells[1].text)
  a=m[(m.outcome==o)&(m.origin==origin)].iloc[0]
  for c,h in zip(row.cells,heads):
   if h in ['wRMSE','wMAE','wMAPE','RMSE','MAE','MAPE']:c.text=f'{a[h]:,.2f}'
   elif h=='Coverage (%)':c.text=f'{a.coverage:.2f}'
   elif h=='Weighted coverage (%)':c.text=f'{a.wcoverage:.2f}'
 t=d.tables[45]
 for row in t.rows[1:]:
  if row.cells[1].text=='Primary' and row.cells[0].text in ['2011–2023','2019–2023']:
   origin=2010 if row.cells[0].text=='2011–2023' else 2018
   a=NATIVE[(NATIVE.origin==origin)&(NATIVE.model=='risk4')&(NATIVE.outcome=='Deaths')].iloc[0]
   row.cells[3].text=f'{a.wRMSE:.2f}';row.cells[4].text=f'{100*a.coverage:.1f}%'
 first5=pd.read_csv(AUD/'interval_audit_pooled_first5.csv')
 for ti,o in zip(range(47,51),['Deaths','DALYs','Prevalence','Incidence']):
  for row in d.tables[ti].rows[1:]:
   if row.cells[1].text=='Four-risk ARIMAX':
    origin=int(row.cells[0].text);a=first5[(first5.origin==origin)&(first5.model=='risk4')&(first5.outcome==o)].iloc[0]
    row.cells[2].text=f'{a.wRMSE:.2f}';row.cells[3].text=f'{100*a.coverage:.1f}'
 for p in d.paragraphs:
  if p.text.startswith('Table S4.'):
   p=insert_after(p,'Primary metrics use the canonical index-model predictions retained for the full-study audit. The numerical comparison with the previous supplementary implementation is supplied; substantive undercoverage remains. Exact Gaussian critical values are used for the audited primary intervals.')
   break
 d.save(DOC/'Supplementary_Tables_S1-S22.docx')

if __name__=='__main__':
 build_manuscript(False);build_manuscript(True);build_letter();build_appendix();build_additional_tables();build_table1();build_existing_tables()
 print('Created seven complete revised Word documents in',DOC)
