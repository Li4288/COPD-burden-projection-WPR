from pathlib import Path
from copy import deepcopy
import csv,json,re,shutil
from docx import Document
from docx.shared import Pt,RGBColor,Inches
from docx.oxml.ns import qn

B=Path.cwd();OLD=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package';P=B/'output/JTD_ARIMAX_restored_revision_20261113/Review_package';D=P/'Submission_documents';A=P/'Analysis';N=A/'Restoration_20261113'
env={};exec((B/'tmp/strengthen_final_response.py').read_text(encoding='utf8').split('# Derive all new response numbers')[0],env)
para,table,base_doc=env['para'],env['table'],env['base_doc']

def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
poll=read(N/'same_specification_pollution_2050.csv');val=read(N/'same_specification_pollution_validation.csv')
fm=read(N/'foreman_style_2016_metrics.csv')[0]
primary=read(A/'Primary_nonnegative/main_metrics.csv')
def pick(rr,**kw):return next(r for r in rr if all(str(r[k])==str(v) for k,v in kw.items()))
def fmt(x,n=1):return f'{float(x):,.{n}f}'
def plain(p,t):
 p.text=t
 for r in p.runs:r.font.color.rgb=RGBColor(0,0,0)
def edit_indices(d,changes):
 ps=list(d.paragraphs)
 for i,t in changes.items():
  p=ps[i]
  if t is None:p._p.getparent().remove(p._p)
  else:plain(p,t)
def clear_breaks(d):
 for el in d.element.body.xpath('.//w:pageBreakBefore | .//w:br[@w:type="page"]'):el.getparent().remove(el)
 for s in d.sections:
  ln=s._sectPr.find(qn('w:lnNumType'))
  if ln is not None:s._sectPr.remove(ln)
def style_cleanup(d):
 for name in ['Title','Heading 1','Heading 2','Heading 3']:
  if name in d.styles:d.styles[name].font.color.rgb=RGBColor(0,0,0)
 for p in d.paragraphs:
  if p.style.name in ['Title','Heading 1','Heading 2','Heading 3']:
   for r in p.runs:r.font.color.rgb=RGBColor(0,0,0)
 clear_breaks(d)

title='Future burden of chronic obstructive pulmonary disease in 32 selected Western Pacific locations by 2050'
abstract=('Results: Relative to the 2023 baseline, reference counts increased by 107.0% for deaths, 60.9% for DALYs, 90.8% for prevalent cases and 83.1% for incident cases by 2050. Adults aged 75 years or older accounted for 88% of deaths and 72% of DALYs. Male deaths were slightly higher than female deaths. Five-year RMSE was lower than ARIMA and ETS for all four outcomes, but performance varied across validation windows and benchmarks. Coverage remained below 95%; calibrated 2050 intervals were not established.')
choice=('We retained ARIMAX because the study compares conditional projections under specified exposure and SDI trajectories. The regression directly accepts these inputs, while population projections convert rates to counts. In the five-year holdout, ARIMAX had lower RMSE than ARIMA and ETS for all four outcomes. Performance varied across windows and benchmarks, including better ETS results in the seven-year holdout and lower drift errors for some outcomes (Table S1). This supports a distinction between the scenario purpose and forecast accuracy; it does not establish overall model superiority. The direction rule was developed after earlier validation results had been inspected, so these comparisons are exploratory.')
horizon=('The current model has no 27-year validation matching the main training design and no calibrated 2050 prediction interval. Earlier short-training stress tests and interval updates concern unrestricted specifications and remain archived as such. Only 34 annual observations are available. A separate 27-year test after a full 34-year training period would require 61 observations. We therefore retain 2050 as a conditional scenario endpoint rather than a validated most likely outcome. Horizon-specific errors are reported without assigning a universal forecast expiry year.')
sim=('Conditional simulations were retained as diagnostics in Table S14. They hold fitted parameters, the final training innovation and input paths fixed and omit parameter, model-selection, GBD and future-input uncertainty. Uncensored mortality draws were unstable; censoring them at the population bound enforces support but does not calibrate the distribution. For this reason, Table 1 and Figure 1 now show conditional centers and scenario paths without a 2050 probability interval. The appendix records the raw and censored alternatives, seeds, cross-stratum dependence assumptions and empirical holdout coverage.')
sex=('The 2050 reference projection gives 1.247 million male and 1.240 million female deaths, and 18.737 versus 17.582 million DALYs. After applying the same age weights to both sexes, female-minus-male mortality centers are -26.5 per 100,000 with male weights and -33.0 with female weights. Conditional simulation ranges are retained as diagnostics in Table S13; they are not calibrated confidence intervals. These projections do not establish an intrinsic sex effect or a statistically confirmed female disadvantage.')
poll_desc=[]
for scope,label in [('25 matched locations','the 25 matched locations'),('SDI below 0.5','the four matched locations with 2023 SDI below 0.5')]:
 r=pick(poll,scope=scope,outcome='Deaths',model='risk4')
 parts=[]
 for md,lab in [('risk4_pm','ambient particulate matter'),('risk4_hap','household air pollution'),('risk6','both additional exposures')]:
  q=pick(poll,scope=scope,outcome='Deaths',model=md);parts.append(fmt(q['count'],0)+' with '+lab+' ('+f'{float(q["percent_change"]):+.1f}'+'%)')
 poll_desc.append('Under the same unrestricted fitting rule, the four-risk 2050 reference was '+fmt(r['count'],0)+' deaths in '+label+', compared with '+'; '.join(parts)+'.')
poll_note=('These auxiliary comparisons use the same unrestricted ARIMAX fitting rule and matched locations for the four-risk reference and additional-predictor fits. They are separate from the direction-restricted primary model. Differences reflect refitting a predictive model and do not identify attributable burden or the causal direction of omission bias. The low-SDI subset comprises Cambodia, Papua New Guinea, Solomon Islands and Vanuatu (Table S11).')
foreman=('The added restricted Foreman-style mortality comparator was evaluated on the same 7,616 location-sex-age-year targets in 2017–2023. Population-weighted RMSE was '+fmt(fm['wRMSE'],2)+' per 100,000, versus 31.61 for the primary model; corresponding conditional coverage was '+fmt(fm['coverage_pct'],2)+'% versus 79.98%. This is an internal comparison using study inputs and a restricted architecture, not a reproduction or external validation of the full GBD forecasting system (Table S17).')

main=Document(OLD/'Submission_documents/Revised_Manuscript.docx')
p25=main.paragraphs[25].text.split(' We fixed the geographic scope')[0]
p25+=' We analyzed a fixed set of 32 selected locations throughout the historical and projection periods. The selection is stated explicitly below and is not presented as complete WHO regional coverage. Hong Kong SAR and Macao SAR were not modeled as separate series.'
p26=main.paragraphs[26].text.split(' The matching file')[0]
p26+=' Source names and matching identifiers accompany the analysis. The exact treatment of Hong Kong SAR and Macao SAR within the China source burden series remains unresolved; the alternative China population-boundary sensitivity changes only demographic growth and cannot establish the source burden boundary.'
changes={
 0:title,4:abstract,
 25:p25,26:p26,
 49:sim,
 61:'We retained all model benchmarks and compared the full primary model with an adjusted SDI-only ablation, using each fit\'s own final training innovation. Additional pollution sensitivities compare unrestricted four-risk and added-predictor fits under the same fitting rule in 25 matched locations. They are reported separately from the direction-restricted primary model. Auxiliary XGBoost and TreeSHAP analyses explain contemporaneous predictions and are not future causal models.',
 62:'We crossed five population paths, three SDI trajectories and three exposure trajectories. The 23 SSP-matched locations use SSP population paths; nine others retain UN medium growth. SDI and exposure assumptions are based on historical slopes, rather than harmonized SSP-specific pathways. We report the full 45-combination assumption range without assigning probabilities (Tables S8–S10).',
 65:'A separate public NHANES two-exposure methodological example is retained only in the supplement (Table S16). Its US prebronchodilator endpoint is not a substitute for national COPD attribution. All statistical analyses used R 4.3.3 and forecast 8.24.0 (20).',
 74:sex,
 81:'In 2019–2023, primary-model population-weighted RMSE was 16.79, 196.88, 233.98 and 16.06 per 100,000 for deaths, DALYs, prevalence and incidence, respectively. Each was lower than the corresponding ARIMA and ETS error. Conditional interval coverage was 71.8%, 74.1%, 77.5% and 78.1%, below the nominal 95% for every outcome. Drift had lower RMSE for deaths and DALYs (Tables S1–S2).',
 90:poll_desc[0],91:poll_desc[1],92:poll_note,
 94:'The uncensored 2050 mortality simulation was unstable, particularly for men aged 95 years and older in the Republic of Korea (link-scale SE 4.31). Its regional upper limit was 437.779 million deaths. Censoring annual stratum death rates at the population bound reduced the diagnostic range to 2.229–3.014 million but created a boundary mass. These simulations are disclosed in Table S14 and are not used as a calibrated interval in Table 1 or Figure 1.',
 95:None,
 99:choice,
 100:'The empirical exposure index is a predictor rather than a joint causal PAF. SEV is not binary exposure prevalence, and SDI is a contextual covariate. Population correlations and predictive product terms do not identify individual joint exposures, outcome-specific interaction or mediation. National four-risk fractions and their absolute attribution bias remain unidentified from these inputs. The US example is confined to Table S16. Likewise, the crossed sensitivity does not supply harmonized SSP-specific exposure and development pathways.',
 104:horizon,
 106:'Empirical undercoverage and unstable mortality simulations limit the precision of these long-term extrapolations. The raw and support-censored diagnostic ranges omit major sources of uncertainty and are not presented as calibrated 2050 intervals. A bounded mortality model and additional long-term observations would be needed to reassess these limitations.',
 107:main.paragraphs[107].text.replace('Table S17 compares our current adult reference projections with published Foreman all-age death projections. Differences in input and coverage prevent treating agreement as validation.','The internal Foreman-style mortality comparison uses the same historical targets (Table S17). Its seven-year RMSE is 30.46 versus 31.61 for the primary model, with coverage of 83.55% versus 79.98%. It omits parts of the full GBD system. Published all-age 2040 projections are supplied separately for context; differences in age coverage and inputs prevent treating agreement as validation.'),
 111:'The model gives similar male and female absolute death counts, with male deaths slightly higher; male DALYs also remain higher. Age structure and survival affect these comparisons (16). Common-age-weight mortality centers are lower in females, but uncalibrated scenario simulations do not establish a statistically significant or intrinsic sex difference (40). Household-air-pollution exposure and diagnostic disparities remain relevant clinical considerations (41–43). Attention to older women should be supported by external evidence of diagnostic inequity alongside age-based care for both sexes.',
 180:'Figure 1. Historical adult COPD counts (1990–2023) and conditional direction-restricted ARIMAX scenarios (2024–2050) in 32 selected locations. Panels show deaths, DALYs, prevalence and incidence in millions. Lines show conditional centers. Lower-exposure and higher-exposure paths are paired with faster and slower SDI, respectively. No calibrated 2050 prediction interval is claimed. Scenario contrasts are not causal intervention effects.'
}
edit_indices(main,changes);style_cleanup(main);main.save(D/'Revised_Manuscript.docx')
marked=Document(D/'Revised_Manuscript.docx')
oldtexts={p.text for p in Document(OLD/'Submission_documents/Revised_Manuscript.docx').paragraphs}
for p in marked.paragraphs:
 if p.text and p.text not in oldtexts and p.style.name not in ['Title','Heading 1','Heading 2','Heading 3']:
  for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000')
marked.save(D/'Revised_Manuscript_marked.docx')

# Preserve all 31 reviewer questions verbatim, while shortening repeated responses.
letter=Document(OLD/'Submission_documents/Response_Letter.docx')
lc={
 3:'On behalf of all authors, thank you for your comments on our manuscript, “'+title+'” (JTD-2026-3221). We have revised the manuscript and checked the tables and figures. Changes in the marked manuscript are shown in red. Our responses are provided below.',
 4:'We retained the ARIMAX framework for conditional exposure and SDI scenarios and made the nonnegative exposure rule explicit. The revised text distinguishes the purpose of this model from comparative forecast accuracy. All historical benchmark results remain available. We also corrected the matched pollution comparison and moved uncalibrated 2050 ranges out of the main displays.',
 14:'Thank you for asking us to quantify the sensitivity to these omitted exposures. We compared the four-risk reference with models adding ambient particulate matter, household air pollution, or both, using the same unrestricted fitting rule in 25 matched locations. This auxiliary analysis is reported separately from the direction-restricted primary model.',
 15:poll_desc[0],16:poll_desc[1],18:poll_note,
 19:'Table S11 gives all four outcomes and the matched 2019–2023 validation. Mortality RMSE was 16.59 for the unrestricted four-risk model, 17.75 after adding ambient particulate matter and 25.95 after adding household air pollution. These results do not establish a consistent accuracy gain or identify causal omission bias.',
 25:'Thank you for raising this concern. The original description of the scalar as a joint population-attributable fraction was not justified. We have removed that interpretation and now describe it as an empirical exposure index in a predictive regression.',
 26:'We provide all ten correlations among the four SEVs and SDI for annual levels and first differences within location, sex and age across all 32 locations. The median smoking–occupation correlations were -0.493 in China and +0.700 in Papua New Guinea; first-difference medians were -0.126 and -0.010. These population time-series correlations do not identify individual co-exposure or biological interaction.',
 27:'A corrected national four-risk PAF requires compatible joint exposure distributions, outcome-specific combined-risk functions, mediation assumptions and a counterfactual. These inputs are unavailable in the current study, so we cannot report a corrected national PAF or determine the direction of its absolute burden bias. Public individual data or sufficiently detailed joint-exposure tables could support that analysis; private data are not inherently required.',
 28:'The separate US NHANES example remains in Table S16 as a methodological illustration only. It concerns two exposures and prebronchodilator airflow obstruction and cannot supply national COPD death or DALY fractions for the study locations.',
 29:'Retaining the index in ARIMAX does not require interpreting it as a causal PAF. Its coefficient is estimated for prediction. The nonnegative exposure rule specifies scenario direction when other inputs are fixed; it does not identify an intervention effect or repair missing joint-exposure data.',
 31:None,32:None,
 34:'Methods, exposure index and Sensitivity analyses; Discussion; Table S16 and the complete ecological correlation files.',
 38:'Thank you for asking us to clarify the algebra. The editable equations now show the former log-rate chain: z = log(y/S) = log(y) − log(S), followed by log(y) = z + log(S). For a fixed unconstrained regression that also includes log(S), reconstruction adds that term once and changes its coefficient from γ to γ + 1. This identity does not apply to logit prevalence.',
 39:'The current model fits the outcome directly using log(S) and SDI, with ARIMA errors. It does not remove an attributable burden and then add it a second time. The final training innovation is added once on the fitted link scale.',
 40:'We retain the original covariates and ARIMA selection. If the fitted exposure coefficient is negative, we fix it at zero and refit the remaining parameters using the same selected order and intercept or drift. Failed boundary refits use an exposure-free drift fallback and remain in the analysis. Methods and Table S3 give the full rule and diagnostics.',
 42:'Table S12 compares the full model with an adjusted SDI-only ablation, each using its own final training innovation. Results are mixed. The index is retained to address exposure scenarios; we do not claim that it always improves accuracy or estimates a causal PAF.',
 57:'Thank you for identifying the missing sources of uncertainty. We agree that the original intervals could be read as more comprehensive than the calculations support.',
 58:sim,
 60:'The raw regional 2050 mortality upper limit was 437.779 million deaths. A population support bound reduced the diagnostic range to 2.229–3.014 million, but this operation does not fix the unstable distribution or demonstrate coverage. We therefore do not use that range as a main prediction interval.',
 61:'Tables S1–S2 report empirical holdout coverage, which is below nominal 95%. Table S14 retains the simulation diagnostics transparently. Full propagation of GBD, parameter and future-input uncertainty, and calibrated 2050 intervals, remain unavailable. We state that limitation rather than relabeling the diagnostic range as comprehensive uncertainty.',
 63:'Methods, conditional simulations; Results, Conditional uncertainty; Discussion; Table 1; Tables S1–S2 and S14; Figure 1 and its legend.',
 74:'Thank you for suggesting broader benchmarks and interval assessment. We report the five-year comparison in the main response and retain complete five-, seven- and 13-year results in Tables S1–S2. All comparisons use matched targets, strata and population weights.',
 76:'In 2019–2023, ARIMAX achieved lower population-weighted RMSE than ARIMA and ETS for all four outcomes: 16.79 for deaths, 196.88 for DALYs, 233.98 for prevalence and 16.06 for incidence, per 100,000. Corresponding conditional coverage was 71.8%, 74.1%, 77.5% and 78.1%. Drift had lower death and DALY RMSE. The full rankings vary across validation windows.',
 77:foreman,
 78:'We retained ARIMAX because it directly incorporates the exposure and SDI paths central to the conditional scenario question. This is the reason for its primary role, rather than a claim that it consistently has the lowest RMSE. The univariate ETS benchmark remains relevant to forecast accuracy and is fully reported.',
 79:'The direction rule was adopted after earlier results had been examined, and its comparisons remain exploratory. It did not consistently improve accuracy relative to the unrestricted revised model. We have revised the Methods and Discussion to state these trade-offs and the incomplete interval coverage.',
 80:None,81:None,
 154:'Thank you for asking us to define the geography precisely. The Methods now list all 32 selected locations and the analysis includes a source-name crosswalk. The same fixed set is used throughout the historical and projection periods. We refer to selected locations and do not claim complete WHO regional coverage or equate GBD units with WHO member states.',
 155:'Hong Kong SAR and Macao SAR were not modeled as separate series. Their exact treatment within the China source burden series has not been verified. Anchoring future population to the 2023 burden denominator does not resolve that source-boundary issue.',
 172:'Thank you for asking us to clarify the denominator, uncertainty and sex comparison. The Abstract now explicitly uses 2023 as the baseline and reports the recalculated conditional centers.',
 173:abstract.removeprefix('Results: '),174:sex,
 175:'We cannot attach a calibrated 2050 interval from the available analysis. The unstable conditional simulations are disclosed in Table S14 and removed from the Abstract, Table 1 and Figure 1. The 45-combination scenario range in Tables S8–S10 is an assumption range, not a confidence interval. We state this remaining limitation explicitly.',
 182:'Thank you for the style and display suggestions. We checked the supplementary citations against the delivered files. The current package contains Table 1, Figures 1–5, Tables S1–S18 and Figures S1–S17. Earlier analyses are labeled separately. Figure 1 and Table 1 retain the current ARIMAX centers; the matched pollution figure and table now use a common fitting rule.',
 189:'The analysis retains all 4,352 series and records 187 failed boundary refits across four origins. Full benchmark results are retained. The raw and support-censored simulations remain diagnostic exports. Run instructions distinguish the primary pipeline, the current presentation update and earlier auxiliary specifications.',
 196:'Thank you for this request. We added the exposures in auxiliary unrestricted ARIMAX fits and compared them against a four-risk reference using the same fitting rule and matched locations. This avoids attributing a simultaneous change in coefficient restrictions to the added exposures.',
 197:poll_desc[0],199:poll_desc[1],200:poll_note,
 201:'These are refitted predictive contrasts rather than marginal causal contributions. Table S11 reports all outcomes and matched validation scores. The results do not determine the causal burden attributable to either omitted exposure.',
 207:'Thank you for specifying China and Papua New Guinea. The correlation analysis covers all 32 locations; we provide these two national summaries because they are named in your question.',
 208:'Median smoking–occupation annual correlations were -0.493 in China and +0.700 in Papua New Guinea; first-difference medians were -0.126 and -0.010. SDI is a contextual covariate, not a fifth attributable exposure. These ecological correlations cannot identify individual joint exposure probabilities or the direction of national attribution bias.',
 209:'Neither a predictive interaction term nor a nonnegative exposure coefficient supplies the missing national joint PAF. The external US two-exposure example in Table S16 is methodological only and cannot be transported to national COPD deaths or DALYs.',
 210:'We have withdrawn the unsupported joint-PAF interpretation. A corrected national fraction and its absolute bias direction remain unidentified without compatible joint exposures, outcome-specific interaction or mediation assumptions and a counterfactual. We state this remaining limitation explicitly.',
 217:'Thank you for asking us to examine the usable forecast horizon. We report annual errors and coverage for five-, seven- and 13-year historical evaluations in Tables S1–S2. The current model has not undergone a 27-year validation matching the main training design.',
 218:'The five-year population-weighted RMSE values are 16.79, 196.88, 233.98 and 16.06 per 100,000 for deaths, DALYs, prevalence and incidence. At the longer 13-year evaluation, they increase to 80.04, 988.23, 821.53 and 55.43, while coverage falls to 46.8%, 49.9%, 11.8% and 17.7%. The complete intermediate-window and benchmark results remain in the supplement.',
 219:None,
 220:'These errors and undercoverage do not support a claim of accurate or calibrated 2050 forecasts. We removed probability intervals from the main 2050 displays and retain the underlying simulations only as diagnostics in Table S14.',
 221:horizon,
 222:'There is no universal RMSE cutoff at which a point estimate becomes uninformative; usefulness depends on the decision and acceptable error. To make the evidence assessable, Table S2 reports RMSE relative to the population-weighted observed rate at each reported horizon. The 2050 paths remain explicit assumption comparisons rather than validated planning targets.',
 224:'Methods, validation and conditional simulations; Results, Model validation; Discussion; Tables S1–S2 and S14; Table 1 and Figure 1.'
}
edit_indices(letter,lc);style_cleanup(letter);letter.save(D/'Response_Letter.docx')

# Main table: original conditional centers preserved; no uncalibrated 2050 probability ranges.
t=Document(OLD/'Submission_documents/Table_1.docx')
for p in t.paragraphs:
 if p.text.startswith('Adults aged'):
  plain(p,'Adults aged 15 years and older. ASR per 100,000 using adult WHO weights. Conditional direction-restricted ARIMAX reference centers are shown; calibrated 2050 prediction intervals are unavailable. Raw and support-censored simulation diagnostics appear in Table S14. Separate future counts and count changes are suppressed for nine sparse locations; all contribute to aggregate totals.')
for tb in t.tables:
 for j in [2,4]:
  c=tb.rows[0].cells[j];plain(c.paragraphs[0],'2050 count' if j==2 else '2050 ASR')
 for row in tb.rows[1:]:
  for j in [2,4]:
   c=row.cells[j]
   if ' (' in c.text:plain(c.paragraphs[0],c.text.split(' (')[0])
style_cleanup(t);t.save(D/'Table_1.docx')

# Appendix retains every historical benchmark, including the seven-year evaluation.
ap=Document(OLD/'Submission_documents/Supplementary_Appendix.docx')
ac={
 1:'Manuscript JTD-2026-3221. This appendix reports the direction-restricted ARIMAX primary model, full temporal benchmarks and sensitivity analyses. Tables S1–S18 refer to the specifications stated in their notes. Earlier unrestricted stress tests and complete external-data methods remain in the analysis archive.',
 7:choice,
 9:'Conditional simulation diagnostics',
 10:'The following simulation ranges are diagnostics, rather than calibrated 2050 prediction intervals. The main Table 1 and Figure 1 show conditional centers without probability bands. The archived Table 1 diagnostic used 2,000 draws and seed 3222; the archived annual Figure 1 diagnostic used 1,000 draws per year and seed 3221. Death rates in the bounded alternative were censored at 100,000 before aggregation; deterministic centers were unchanged. Prevalence used the logit inverse link. Fitted parameters, the final training innovation and input paths were fixed. Independent stratum errors were a working assumption; endpoint alternatives used correlations 0, 0.5 and 1 with seed 3223. Parameter, model-selection, GBD and future-input uncertainty were omitted.',
 11:'Uncensored 2050 mortality simulations were unstable, particularly for men aged 95 years and older in the Republic of Korea (link-scale SE 4.31). The raw regional upper limit was 437.779 million deaths; support censoring gave a diagnostic range of 2.229–3.014 million. The support rule creates a boundary mass and does not establish coverage or repair the distribution (Table S14).',
 74:poll_note,
 77:poll_note,
 79:poll_note,
 82:poll_note,
 84:'Population-weighted rate RMSE per 100,000 in 2019–2023 in the same 25 locations. The four-risk reference, ambient-PM addition and household-pollution addition all use the same unrestricted ARIMAX fitting rule. These are auxiliary specifications, separate from the direction-restricted primary model.',
 89:sex,
 91:sim+' The archived diagnostic exports use seeds 3222 for the 2,000-draw endpoint and 3221 for the annual 1,000-draw display. They remain available for reproduction and are not main-table intervals.',
 101:'The internal comparator uses study inputs and a restricted architecture, omitting parts of the full GBD system. It is not official IHME forecast validation. All comparisons use matched targets. Conditional coverage is additionally reported for the newly matched 2016-origin evaluation (7,616 targets); earlier rows retain their previously reported RMSE comparison. Published all-age 2040 estimates are supplied separately beside current adult projections for context.'
}
edit_indices(ap,ac)
specnames={'risk4':'Four risks unrestricted','risk4_pm':'Plus ambient PM','risk4_hap':'Plus household pollution','risk6':'Plus both exposures'}
data=[]
for sc in ['25 matched locations','SDI below 0.5']:
 for o in ['Deaths','DALYs','Prevalence','Incidence']:
  for md in ['risk4','risk4_pm','risk4_hap','risk6']:
   r=pick(poll,scope=sc,outcome=o,model=md)
   data.append([sc,o,specnames[md],fmt(float(r['count'])/1e6,3),f'{float(r["percent_change"]):+.2f}'])
actual=[r for tb in ap.tables[22:26] for r in tb.rows[1:]];assert len(actual)==len(data)
for row,values in zip(actual,data):
 for c,v in zip(row.cells,values):plain(c.paragraphs[0],v)
vv=[]
for o in ['Deaths','DALYs','Prevalence','Incidence']:
 for md in ['risk4','risk4_pm','risk4_hap']:
  r=pick(val,outcome=o,model=md);vv.append([o,specnames[md],fmt(r['wRMSE'],2)])
for row,values in zip(ap.tables[26].rows[1:],vv):
 for c,v in zip(row.cells,values):plain(c.paragraphs[0],v)

# S17 keeps the existing historical comparisons and adds the matched intermediate origin.
oldtable=ap.tables[33]
holder=base_doc(OLD/'Submission_documents/Supplementary_Appendix.docx')
rows17=[]
for cut,primary_rmse,foreman_rmse in [('2018','16.79','19.23'),('2016','31.61',fmt(fm['wRMSE'],2)),('2010','80.04','93.28')]:
 rows17.append([cut,'Deaths',primary_rmse,foreman_rmse,'79.98' if cut=='2016' else 'Not added',fmt(fm['coverage_pct'],2) if cut=='2016' else 'Not added'])
nt=table(holder,['Cutoff','Outcome','Primary RMSE','Foreman RMSE','Primary coverage %','Foreman coverage %'],rows17,[.55,.65,1.08,1.08,1.49,1.49])
oldtable._tbl.addprevious(deepcopy(nt._tbl));oldtable._tbl.getparent().remove(oldtable._tbl)
style_cleanup(ap);ap.save(D/'Supplementary_Appendix.docx')

sf=Document(OLD/'Submission_documents/Supplementary_Figures_S1-S17.docx')
plain(sf.paragraphs[8],'2019–2023 population-weighted rate RMSE in the same 25 locations. The four-risk reference and both added-predictor models use the same unrestricted ARIMAX fitting rule. These auxiliary models are separate from the direction-restricted primary model (Table S11).')
for p in sf.paragraphs:
 if p.text.startswith('Rates are per'):
  plain(p,p.text+' Any displayed simulation range is a conditional diagnostic, not a calibrated 2050 confidence or prediction interval (Tables S13–S14).')
picp=sf.paragraphs[7]
embed=picp._p.xpath('.//a:blip/@r:embed');assert len(embed)==1
sf.part.related_parts[embed[0]]._blob=(N/'S02_same_specification.png').read_bytes()
style_cleanup(sf);sf.save(D/'Supplementary_Figures_S1-S17.docx')

# Preserve the current presentation recipe and prevent a rerun from silently restoring old displays.
shutil.copy2(B/'tmp/restore_analysis.R',N/'restore_analysis.R')
shutil.copy2(B/'tmp/build_arimax_restored.py',N/'build_arimax_restored_provenance.py')
instructions=(A/'CURRENT_RUN_INSTRUCTIONS.md').read_text(encoding='utf8')
instructions+='\n\n## Restoration presentation update on 13 November 2026\n\nThe authoritative delivery is Submission_documents and Figures in this restored package. Primary forecast centers and all benchmark scores are unchanged from the nonnegative ARIMAX package. After the original numerical pipeline, run `Rscript Restoration_20261113/restore_analysis.R` from Analysis. This regenerates main Figure 1 without uncalibrated probability bands and exports the same-rule pollution sensitivity and S02 image. The current Word table shows centers only. Raw and support-censored ranges remain diagnostic exports and must not be silently reintroduced as calibrated 2050 intervals. The matched 2016-origin Foreman outputs and their generating-code provenance are in Restoration_20261113. Document builders retain workspace-specific paths and are provenance, not statistical entry points.\n'
(A/'CURRENT_RUN_INSTRUCTIONS.md').write_text(instructions,encoding='utf8')
print('Six ARIMAX documents updated; 2050 centers and full benchmark scores preserved.')
