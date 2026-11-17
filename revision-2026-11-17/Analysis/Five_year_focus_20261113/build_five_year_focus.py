from pathlib import Path
from copy import deepcopy
import csv,json,re,hashlib,shutil
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor,Pt,Inches
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from lxml import etree
B=Path.cwd();OLD=B/'output/JTD_ARIMAX_restored_revision_20261113/Review_package';P=B/'output/JTD_ARIMAX_five_year_focus_20261113/Review_package';D=P/'Submission_documents';A=P/'Analysis';N=A/'Five_year_focus_20261113'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def find(rows,**kw):return next(r for r in rows if all(str(r[k])==str(v) for k,v in kw.items()))
def text(p,t):
    for e in list(p._p):
        if e.tag!=qn('w:pPr'):p._p.remove(e)
    r=p.add_run(t);r.font.color.rgb=RGBColor(0,0,0)
def replace(d,prefix,t):
    ps=[p for p in d.paragraphs if p.text.startswith(prefix)];assert len(ps)==1,(prefix,len(ps));text(ps[0],t)
def after(p,t,style=None):
    from docx.text.paragraph import Paragraph
    e=OxmlElement('w:p');p._p.addnext(e);q=Paragraph(e,p._parent);q.style=style or p.style;text(q,t);return q
def remove(p):p._p.getparent().remove(p._p)
poll=read(N/'restricted_pollution_2050.csv');val=read(N/'restricted_pollution_validation.csv');fm=read(N/'foreman_all_origins_metrics.csv');bench=read(N/'five_year_benchmark_summary.csv')
def pollution_description(scope,label):
    ref=find(poll,scope=scope,outcome='Deaths',model='risk4')
    s=f'In {label}, the four-risk reference gave {float(ref["count"]):,.0f} deaths in 2050. Adding ambient particulate matter, household air pollution, or both gave '
    bits=[]
    for md in ['risk4_pm','risk4_hap','risk6']:
        r=find(poll,scope=scope,outcome='Deaths',model=md);bits.append(f'{float(r["count"]):,.0f} ({float(r["percent_change"]):+.1f}%)')
    return s+', '.join(bits[:-1])+', and '+bits[-1]+', respectively.'
pd25=pollution_description('25 matched locations','the 25 matched locations');pdlo=pollution_description('SDI below 0.5','the four matched locations with 2023 SDI below 0.5')
pollnote='All four specifications use the same training-only covariate extrapolation, ARIMA selection, nonnegative four-risk index rule, boundary-refit fallback and final-innovation adjustment as the primary model. The additional PM2.5 and household-pollution terms enter as separate logit-SEV predictors with unrestricted coefficients. The low-SDI subset is Cambodia, Papua New Guinea, Solomon Islands and Vanuatu. Differences are conditional refitted predictions, not marginal attributable burden or the causal direction of omission bias.'
polval='In the matched 2019–2023 evaluation, mortality RMSE was '+', '.join(f'{float(find(val,outcome="Deaths",model=md)["wRMSE"]):.2f}' for md in ['risk4','risk4_pm','risk4_hap','risk6'])+' per 100,000 for the four-risk reference, plus PM2.5, plus household pollution, and plus both, respectively. Table S11 reports all four outcomes and conditional coverage; complete failure records accompany the analysis files.'
five='In the 2019–2023 holdout, population-weighted RMSE was 16.79, 196.88, 233.98 and 16.06 per 100,000 for deaths, DALYs, prevalence and incidence, respectively. Each was lower than the corresponding ARIMA and ETS error. Drift performed better for deaths and DALYs (15.69 and 191.38). Conditional interval coverage for ARIMAX was 71.8%, 74.1%, 77.5% and 78.1%, below the nominal 95%.'
foreman='For the same 5,440 mortality targets in 2019–2023, the restricted Foreman-style comparator had RMSE 19.23 per 100,000 and conditional coverage 80.58%, compared with 16.79 and 71.84% for ARIMAX. ARIMAX therefore had lower point error but lower coverage in this comparison. This internal, mortality-only comparator omits parts of the full GBD forecasting system (Table S17).'
choice='ARIMAX was retained to compare outcomes under specified exposure and SDI trajectories, with population paths used to convert rates to counts. It directly accepts the covariates required for this question. The five-year results support its use as a conditional scenario model, but do not establish the best general forecast: drift has lower mortality and DALY error, and longer-window rankings differ. ETS and drift remain accuracy benchmarks. Other covariate models could also address the scenario question; this study has not established that ARIMAX is uniquely preferable.'
design='We focus the main presentation on the most recent five-year holdout: training in 1990–2018 and prediction for 2019–2023. This uses the longest training history among the evaluated holdouts. The choice of presentation window was made during revision, after the earlier validation results had been inspected, and is not a prespecified independent confirmation. At each origin, outcome fitting, covariate slopes, scaling, ARIMA selection, boundary decisions and the innovation offset used training years only. Held-out GBD estimates and population weights were used for evaluation, not predictor extrapolation or fitting. All 4,352 series were retained. Full seven- and 13-year comparisons remain in Tables S1–S2 as horizon diagnostics.'
offset='The final one-step training innovation is an additional empirical level adjustment to the ARIMA forecast, not a necessary part of the inverse transformation or an estimate of removed risk. The unadjusted and unrestricted alternatives are reported in the analysis archive and Tables S1 and S12. On the rate scale, we report the back-transformed link-scale center; we do not apply a lognormal mean correction or interpret it as a fully integrated predictive expectation.'
horizon='The five-year evaluation assesses near-term historical performance and cannot establish 27-year accuracy. We retain 2050 only as the endpoint of explicitly specified exposure, SDI and population scenarios. It should not be interpreted as a calibrated most likely outcome or a fixed service target. Longer-window diagnostics show deterioration and different model rankings (Tables S1–S2). A 27-year holdout within the available 34-year series would leave only seven training observations and would assess a different fitting design; no matching long-horizon validation is available.'
abstract='Results: Relative to the 2023 baseline, the 2050 reference scenario increased deaths by 107.0%, DALYs by 60.9%, prevalent cases by 90.8% and incident cases by 83.1%. Adults aged 75 years or older accounted for 88% of projected deaths and 72% of DALYs. Five-year RMSE was lower than ARIMA and ETS for all four outcomes; drift performed better for deaths and DALYs. ARIMAX conditional coverage ranged from 71.8% to 78.1%. Calibrated 2050 prediction intervals were not established.'
main=Document(OLD/'Submission_documents/Revised_Manuscript.docx')
changes={
'Methods: GBD 2023':'Methods: GBD 2023 estimates informed ARIMAX projections of mortality, DALYs, prevalence and incidence among adults aged 15 years and older. The model included a four-risk exposure index and SDI, with a nonnegative index-coefficient rule. We emphasized the 2019–2023 holdout comparison with ARIMA, ETS, drift and a restricted Foreman-style mortality model, and examined alternative exposure, development and population paths.',
'Results: Relative':abstract,
'Conclusions: Absolute':'Conclusions: Under the stated ARIMAX assumptions, absolute COPD burden increases through 2050, largely reflecting population composition. The projections support comparison of conditional scenarios and identify older adults as a major source of future care needs. Historical validation does not establish universal model superiority, causal intervention effects or calibrated 27-year accuracy.',
'Under the direction-restricted ARIMAX reference model':'Under the direction-restricted ARIMAX reference model, absolute COPD counts increase from 2023 to 2050, with adults aged 75 years or older accounting for approximately 88% of deaths and 72% of DALYs. In the five-year holdout, ARIMAX had lower RMSE than ARIMA and ETS for all four outcomes; drift performed better for deaths and DALYs. Exposure-only decreases do not raise projections when SDI and population are held fixed.',
'The current primary model was evaluated':design,
'We assess errors by horizon':'We calculated population-weighted rate RMSE and coverage of the nominal 95% conditional intervals on identical location–sex–age–year targets. Comparators were ARIMA, ETS (22), random walk with drift, the earlier ARIMAX variants and an SDI-only ablation. A restricted Foreman-style architecture was assessed for mortality on the same targets. Full scores, normalized errors by horizon, fitting diagnostics and failures are supplied in Tables S1–S3, S12 and S17. No universal useful-horizon cutoff is inferred from these descriptive ratios.',
'We retained all model benchmarks':'We compared the primary model with an adjusted SDI-only ablation, retaining each fit’s own final training innovation. In 25 locations with both pollution inputs, we fitted models adding ambient PM2.5, household air pollution or both, using the same four-risk direction rule and all other fitting steps as the primary model. Added pollutant coefficients were unrestricted. We report five-year matched errors, coverage and 2050 reference differences for all four outcomes. Earlier unrestricted pollution comparisons remain archived. Auxiliary XGBoost and TreeSHAP analyses describe contemporaneous predictive associations rather than future causal effects.',
'In 2019–2023, primary-model':five+' Results are reported in Tables S1–S2.',
'In 2017–2023, the corresponding':foreman,
'Across 2011–2023, primary-model':'The additional temporal-origin evaluations remain in Tables S1–S2. Their errors, coverage and rankings vary with forecast horizon and training history, so the five-year comparison should not be extrapolated to 2050.',
'Under the same unrestricted fitting rule, the four-risk 2050 reference was 2,418':pd25,
'Under the same unrestricted fitting rule, the four-risk 2050 reference was 25,658':pdlo,
'These auxiliary comparisons use the same unrestricted':pollnote+' '+polval,
'We retained ARIMAX because':choice+' The direction rule was developed after earlier validation results had been inspected; these comparisons are exploratory.',
'Imposing the direction rule did not consistently':'The direction rule was adopted to make exposure scenario behavior consistent with an explicit assumption, rather than to minimize validation error. It does not consistently improve RMSE relative to the unrestricted revised model (Table S1). The five-year presentation retains all accuracy benchmarks, and the complete longer-window results remain in the supplement.',
'The current model has no 27-year validation':horizon,
'Previous forecasts differ':'Previous forecasts differ in geography, age range, data vintage, method and horizon. Boers et al. projected global COPD prevalence to 2050 (7); Guo et al. used ARIMA for three countries to 2030 (8); Hu et al. used a Bayesian age-period-cohort model for China (9). Other work addressed China-specific DALYs and younger adults (10,11). The restricted Foreman-style comparison uses identical study mortality targets and inputs: five-year RMSE was 19.23 versus 16.79 for ARIMAX, while coverage was 80.58% versus 71.84% (Table S17). It is not a reproduction of the full GBD framework. Published all-age 2040 projections are retained only for context because differences in ages and inputs prevent direct validation.',
'China is projected to account for approximately 81%':next(p.text for p in main.paragraphs if p.text.startswith('China is projected to account')).replace('approximately 81% of projected COPD deaths in the WPR','approximately 81% of projected COPD deaths across the 32 included locations'),
'The direction-restricted ARIMAX projects increasing':'The direction-restricted ARIMAX reference scenario gives increasing absolute COPD burden through 2050. Population composition is the largest positive decomposition component, and older adults account for most deaths and DALYs. The exposure-direction rule prevents a lower index from raising a projection when other inputs are fixed. These findings are conditional on the specified model and input paths.',
'Absolute COPD counts increase through':'Under the stated exposure, SDI and population paths, the ARIMAX reference scenario gives increasing absolute COPD burden through 2050, with population composition contributing most to the increase. The five-year comparison provides evidence on recent historical performance, while conditional coverage and longer-window checks limit claims of precision. These scenarios can inform discussion of possible service needs; their differences are not causal intervention effects or validated 27-year forecasts.'
}
for pre,t in changes.items():replace(main,pre,t)
p=next(p for p in main.paragraphs if p.text.startswith('We use a direction-restricted ARIMAX model.'))
after(p,offset)
for p in main.paragraphs:
    if 'age-standardised' in p.text: text(p,p.text.replace('age-standardised','age-standardized'))
main.save(D/'Revised_Manuscript.docx')
# Mark complete changed paragraphs; preserve native equation XML and unchanged formatting.
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def pt(p):return ''.join(etree.XPath('.//w:t/text() | .//m:t/text()',namespaces=NS)(p._p))
before={pt(p) for p in Document(OLD/'Submission_documents/Revised_Manuscript.docx').paragraphs}
previous_red=set()
for p in Document(OLD/'Submission_documents/Revised_Manuscript_marked.docx').paragraphs:
    if any(r.font.color.rgb is not None and str(r.font.color.rgb).upper() in ['C00000','FF0000','B91C1C'] for r in p.runs):previous_red.add(pt(p))
marked=Document(D/'Revised_Manuscript.docx')
for p in marked.paragraphs:
    if pt(p) and (pt(p) not in before or pt(p) in previous_red):
        for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000')
marked.save(D/'Revised_Manuscript_marked.docx')

# Replace response prose while retaining all reviewer questions verbatim.
letter=Document(OLD/'Submission_documents/Response_Letter.docx')
replace(letter,'We retained the ARIMAX framework','We retained ARIMAX for comparisons under specified exposure and SDI assumptions. The main presentation now focuses on the 2019–2023 holdout; complete longer-window results remain in the supplement. We also repeated the pollution sensitivity using the primary model’s fitting rule, completed the matched five-year Foreman-style comparison, and clarified the limits of the 2050 projections.')
replies={
'Comment 2:':[
'Thank you for asking us to quantify the effect of the omitted pollution predictors. We have now repeated this analysis using the same four-risk coefficient restriction, ARIMA selection, fallback rule and innovation adjustment as the primary model. The comparison includes all four specifications in the same 25 locations, evaluated on 2019–2023 and projected to 2050.',pd25,pdlo,polval,
'The added pollution terms are separate predictors, not additional terms in a causal PAF. Their coefficients are unrestricted. These results quantify how conditional projections change when the predictors are added; they cannot identify the causal direction of omission bias or the burden attributable to either pollutant. Table S11 and Figure S2 give the matched results and diagnostics.'],
'Comment 3:':[
'Thank you for raising this concern. We agree that the original joint-PAF interpretation was unsupported and have withdrawn it throughout the manuscript. The scalar is now defined as an empirical exposure index in a predictive regression. Its product form does not supply a causal joint fraction, and SDI is a separate contextual covariate.',
'We report all ten pairwise correlations among the four SEVs and SDI, both in annual levels and first differences, within location, sex and age across all 32 locations. Median smoking–occupation correlations were −0.493 in China and +0.700 in Papua New Guinea; first-difference medians were −0.126 and −0.010. These ecological time-series correlations cannot identify individual co-exposure or biological interaction.',
'A corrected national four-risk PAF and its absolute-burden bias require compatible joint exposure distributions, outcome-specific risk functions, mediation assumptions and a counterfactual. Those inputs are not available here. We therefore cannot provide the requested national corrected fractions or bias direction. The public US two-exposure example in Table S16 illustrates the method but is not transported to China or Papua New Guinea. Public individual or detailed joint-exposure data could support the requested analysis; private data are not inherently required.',
'We have consequently removed attributable-burden claims. ARIMAX uses the index as a predictor; the nonnegative coefficient rule specifies scenario direction at fixed SDI and population and does not identify intervention effects.'],
'Comment 4:':[
'Thank you for asking us to show the transformation clearly. The Methods now give the complete former chain: z = log(y/S) = log(y) − log(S), followed by log(y) = z + log(S). In a fixed unconstrained regression containing log(S), reconstruction adds the term once and changes its coefficient from γ to γ + 1. This identity concerns log rates and does not apply to logit prevalence.',
'The revised model fits log rates directly, and logit prevalence separately, with log(S) and SDI as predictors. It does not remove and restore a causal attributable burden. Negative index coefficients are fixed at zero by refitting the remaining parameters with the selected ARIMA order. Failed boundary refits use an exposure-free drift fallback and remain in the analysis.',
'We also distinguish the final training-innovation adjustment from this algebra: it is an additional empirical level adjustment to the forecast, not a necessary inverse-transform step. Each fit supplies its own offset, which is added once. We report the unadjusted and unrestricted alternatives and the SDI-only ablation, rather than claiming that every revision improves accuracy.',
'No exposure-only decrease raised a prediction in the 4,352 series over 27 future years when SDI and population were fixed. Table S12 provides the requested index-removal benchmark; Tables S4–S5 show the imposed direction check. Neither establishes a causal PAF or a universal accuracy gain.'],
'Comment 6:':[
'Thank you for identifying these omitted sources of uncertainty. The original ranges should not have been presented as comprehensive uncertainty intervals.',
'We now report empirical coverage of nominal 95% conditional intervals alongside RMSE. In the five-year holdout, ARIMAX coverage was 71.8%, 74.1%, 77.5% and 78.1% for deaths, DALYs, prevalence and incidence, respectively. These are coverage measurements, not evidence of satisfactory calibration.',
'For 2050, the mortality simulations had an unstable upper tail. Population-support censoring imposed a physical bound but did not calibrate the distribution. We have therefore removed probability intervals from the Abstract, Table 1 and Figure 1. Table S14 retains the raw and bounded diagnostics, seeds and cross-stratum assumptions. Parameters, GBD posterior draws and future-input uncertainty were not propagated; a calibrated 2050 interval remains unavailable. Scenario ranges are explicitly identified as comparisons of assumptions, not confidence intervals.'],
'Comment 8:':[
'Thank you for suggesting broader benchmarks and coverage assessment. We now present the five-year comparison using training through 2018 and prediction for 2019–2023. ARIMA, ETS, drift and ARIMAX use matched strata, target years and population weights. Tables S1–S2 retain the complete longer-window results.',five,foreman,
'We retain ARIMAX because the study compares specified exposure and SDI paths. These variables can enter its regression directly, whereas the reported univariate benchmarks do not encode those scenario changes. This supports the model’s role in this study, not a claim that it has the lowest error among every suitable model. Drift’s better mortality and DALY errors and the different longer-window rankings remain disclosed.',
'The five-year focus was chosen for presentation during revision; the direction rule was also developed after earlier results had been inspected. We describe the comparisons as exploratory and do not call them independent confirmation or evidence of calibrated 2050 accuracy.'],
'Comment 10:':[
'Thank you for requesting this counterfactual comparison. We applied male and female age weights to both sets of age-specific rates after pooling locations within age bands. Under the 2050 reference scenario, male and female deaths were 1.247 and 1.240 million; DALYs were 18.737 and 17.582 million.',
'Female-minus-male mortality centers were −26.5 per 100,000 under male age weights and −33.0 under female weights. The corresponding conditional simulation ranges were −53.0 to 20.5 and −68.7 to 22.6 (Table S13). Because these ranges are not calibrated confidence intervals, we cannot use them to establish significance, equivalence or an intrinsic sex effect.',
'We removed the claim of excess female absolute mortality and the implication that age composition proves equal intrinsic risk. The clinical discussion supports age-based care for both sexes; attention to diagnostic inequity among older women relies on external evidence rather than a significant female excess estimated by this model.'],
'Comment 20:':[
'Thank you for requesting alternatives to the historical SDI path. We now report SDI-only sensitivity, five population-only SSP variants, and all 45 crossed population–SDI–exposure combinations for the current primary model.',
'At fixed exposure and population, faster, reference and slower SDI paths gave 2.484, 2.487 and 2.890 million deaths in 2050. Across the 45 combinations, deaths ranged from 1.900 to 3.774 million for the 32-location hybrid and 1.510 to 3.067 million for China (Tables S7–S10).',
'These are transparent input sensitivities, not a fully harmonized SSP system: 23 locations have matched SSP population paths, nine retain UN medium growth, and exposure/SDI paths use historical-slope assumptions. We have removed any implication that the reference is a demonstrated most likely planning path. The remaining lack of compatible SSP-specific exposure and SDI trajectories is stated explicitly.'],
'Comment 21:':[
'Thank you for asking us to reconcile the baseline, uncertainty and sex comparison. The Abstract now gives 2023 as the denominator year. The 2050 reference increases are 107.0%, 60.9%, 90.8% and 83.1% for deaths, DALYs, prevalent cases and incident cases, respectively.',
'The recalculated reference gives 1.247 million male and 1.240 million female deaths, with 18.737 versus 17.582 million DALYs. We corrected the earlier claim that female deaths and DALYs exceed male totals. Age-standardized comparisons are reported separately in Table S13 and do not establish an intrinsic sex difference.',
'We cannot attach calibrated 2050 probability intervals from the available analysis. The Abstract now identifies these as conditional projections, reports the five-year coverage limitation, and avoids presenting scenario ranges as uncertainty intervals. Raw and bounded interval diagnostics remain in Table S14.'],
'Comment 22:':[
'Thank you for these suggestions. We removed the informal wording, checked “age-standardized” spelling and numeric ranges, and matched the supplementary citations to the delivered files. The package contains Table 1, Figures 1–5, Tables S1–S18 and Figures S1–S17.',
'The updated Table S11 and Figure S2 now use the primary fitting rule for all compared pollution specifications. Table S17 includes matched five-year RMSE and coverage for ARIMAX and the restricted Foreman-style mortality comparator.'],
'Comment 23:':[
'Thank you for specifying the reproducibility requirements. The local review archive contains the current source, processed inputs, full forecasts, seeds, recorded software versions, scenario parameters, final-fit diagnostics and failures. Run instructions separate the primary pipeline, the new matched pollution sensitivity and the restricted Foreman-style comparison from earlier analyses.',
'The primary refit reproduced all 931,328 archived restricted-candidate forecast rows, including means and standard errors. This update leaves primary forecasts and existing benchmark scores unchanged and adds reproduction checks for the matched comparisons.',
'A tagged public release and DOI for the complete current revision have not yet been established. We identify this as an outstanding release requirement; the local archive is not presented as fulfilling the public-publication request.'],
'Question 1:':[
'Thank you for asking for numerical sensitivity. We have now added ambient PM2.5, household air pollution and both as separate predictors, with the same four-risk direction rule and all other fitting steps as the primary model. We compare the same 25 locations, and separately the four matched locations with SDI below 0.5.',pd25,pdlo,polval,
'These results measure specification sensitivity of conditional forecasts. The added pollutant coefficients are unrestricted, and a change after refitting is not a marginal causal contribution or an estimate of attribution bias. All four outcomes, coverage and fallback records are supplied in Table S11 and its numerical files.'],
'Question 3:':[
'Thank you for asking us to define what the validation can support. The main presentation now focuses on the most recent five-year holdout (2019–2023). Its population-weighted RMSE values were 16.79, 196.88, 233.98 and 16.06 per 100,000 for deaths, DALYs, prevalence and incidence; conditional coverage was 71.8%, 74.1%, 77.5% and 78.1%. These results describe near-term historical performance, not 27-year accuracy.',
'We have retained the complete seven- and 13-year errors, coverage and benchmark comparisons in Tables S1–S2. They show deterioration and changing rankings. There is no decision-independent RMSE threshold at which a central estimate becomes uninformative; the normalized error profiles make the observed deterioration assessable without assigning an unsupported expiry year.',
'Within the available 34-year series, a 27-year holdout would leave seven years for training and would test a different fitting design. No 27-year validation matching the main design or calibrated 2050 prediction interval is available. We therefore retain 2050 as a conditional scenario endpoint, not a validated most likely forecast. We removed main-display probability intervals, distinguish assumption ranges from uncertainty intervals, and state that planning should consider alternative paths and update projections as new data become available.'],
'Question 5:':[
'Thank you for asking how the common-age-weight results should inform policy. With male age weights applied to both sexes, the female-minus-male mortality center was −26.5 per 100,000; with female age weights it was −33.0. Their conditional simulation ranges were −53.0 to 20.5 and −68.7 to 22.6, respectively (Table S13).',
'These are diagnostic simulations rather than calibrated confidence intervals. We cannot establish that a residual sex effect is statistically distinguishable, nor infer equivalence from the ranges crossing zero. We removed the claim of an intrinsic female disadvantage. The revised discussion supports age-based care for both sexes; diagnostic inequity among older women is discussed using external clinical evidence.'],
'Question 7:':[
'Thank you for asking why a planner should use the reference path. We use it as a common baseline for comparing specified assumptions, not as a demonstrated most likely 2050 outcome.',
'At fixed population and exposure, faster, reference and slower SDI paths produced 2.484, 2.487 and 2.890 million deaths. Across the 45 population–SDI–exposure combinations, the range was 1.900–3.774 million for the 32-location hybrid and 1.510–3.067 million for China. Tables S8–S10 also report each population-only SSP variant and the complete crossed results.',
'Only population paths are SSP-matched for 23 locations; nine retain UN medium growth. The SDI and exposure assumptions are not harmonized SSP-specific trajectories. We therefore do not label these as complete SSP1–SSP5 joint forecasts or assign probabilities to them. A fully harmonized system remains outside the available inputs.']
}
for key,paras in replies.items():
    ps=letter.paragraphs;start=next(i for i,p in enumerate(ps) if p.text.startswith(key));end=next((i for i in range(start+1,len(ps)) if re.match(r'^(Comment|Question) \d+:',ps[i].text)),len(ps))
    a=next(i for i in range(start+1,end) if ps[i].text in ['Response','Reply']);z=next(i for i in range(a+1,end) if ps[i].text=='Changes in the manuscript')
    anchor=ps[a];style=ps[a+1].style
    for p in ps[a+1:z]:remove(p)
    for t in paras:anchor=after(anchor,t,style)
letter.save(D/'Response_Letter.docx')

ap=Document(OLD/'Submission_documents/Supplementary_Appendix.docx')
replace(ap,'The current primary model was evaluated',design)
replace(ap,'We retained ARIMAX because',choice+' '+foreman+' The direction rule and presentation focus were adopted during revision after earlier results had been inspected.')
p=next(p for p in ap.paragraphs if p.text.startswith('We use a direction-restricted ARIMAX model.'));after(p,offset)
for p in ap.paragraphs:
    if p.text.startswith('These auxiliary comparisons use the same unrestricted'):text(p,pollnote)
replace(ap,'Population-weighted rate RMSE per 100,000 in 2019–2023 in the same 25 locations.','Population-weighted rate RMSE per 100,000 and conditional coverage in 2019–2023 for the same 25 locations (850 strata per outcome; 4,250 targets per specification). All four specifications use the primary model’s four-risk boundary rule; added pollutant coefficients are unrestricted. All failures and fallback strata are retained. These are exploratory predictive sensitivities.')
replace(ap,'The internal comparator uses study inputs','The restricted internal comparator uses study inputs and omits parts of the official GBD framework. All rows use matched location–sex–age–year mortality targets, with 5,440, 7,616 and 14,144 targets for the 2018, 2016 and 2010 origins. Both models’ RMSE and native conditional coverage are reported for every origin. The main text emphasizes the five-year comparison. Published all-age 2040 figures remain a separate contextual comparison, not external validation.')
labels={'risk4':'Four risks primary','risk4_pm':'Plus ambient PM','risk4_hap':'Plus household pollution','risk6':'Plus both exposures'}
values=[]
for sc in ['25 matched locations','SDI below 0.5']:
    for out in ['Deaths','DALYs','Prevalence','Incidence']:
        for md in ['risk4','risk4_pm','risk4_hap','risk6']:
            r=find(poll,scope=sc,outcome=out,model=md);values.append([sc,out,labels[md],f'{float(r["count"])/1e6:,.3f}',f'{float(r["percent_change"]):+.2f}'])
for row,vs in zip([r for t in ap.tables[22:26] for r in t.rows[1:]],values):
    for c,v in zip(row.cells,vs):text(c.paragraphs[0],v)
# Keep the existing table's widths and expand it to include both-pollutant fits and coverage.
tb=ap.tables[26]
tb.add_column(Inches(1.0))
for c,v in zip(tb.rows[0].cells,['Outcome','Specification','RMSE','Coverage %']):text(c.paragraphs[0],v)
while len(tb.rows)<17:tb.add_row()
vrows=[]
for out in ['Deaths','DALYs','Prevalence','Incidence']:
    for md in ['risk4','risk4_pm','risk4_hap','risk6']:
        r=find(val,outcome=out,model=md);vrows.append([out,labels[md],f'{float(r["wRMSE"]):.2f}',f'{float(r["coverage_pct"]):.2f}'])
for row,vs in zip(tb.rows[1:],vrows):
    for c,v in zip(row.cells,vs):text(c.paragraphs[0],v)
widths=[1.0,2.45,1.1,1.1]
for row in tb.rows:
    for c,w in zip(row.cells,widths):c.width=Inches(w)
for col,w in zip(tb.columns,widths):col.width=Inches(w)
for row in ap.tables[33].rows[1:]:
    cut=row.cells[0].text;r=find(fm,origin=cut);p=find(read(A/'Primary_nonnegative/all_benchmark_metrics.csv'),origin=cut,outcome='Deaths',model='Primary direction-restricted ARIMAX')
    vs=[cut,'Deaths',f'{float(p["wRMSE"]):.2f}',f'{float(r["wRMSE"]):.2f}',f'{float(p["coverage_pct"]):.2f}',f'{float(r["coverage_pct"]):.2f}']
    for c,v in zip(row.cells,vs):text(c.paragraphs[0],v)
# Normalize modified table fonts and cell padding after text replacement.
for tb in ap.tables[22:27]+[ap.tables[33]]:
    for ri,row in enumerate(tb.rows):
        for c in row.cells:
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr=c._tc.get_or_add_tcPr();mar=tcpr.find(qn('w:tcMar'))
            if mar is None:mar=OxmlElement('w:tcMar');tcpr.append(mar)
            for edge in ['top','left','bottom','right']:
                e=mar.find(qn('w:'+edge))
                if e is None:e=OxmlElement('w:'+edge);mar.append(e)
                e.set(qn('w:w'),'65');e.set(qn('w:type'),'dxa')
            borders=tcpr.find(qn('w:tcBorders'))
            if borders is None:borders=OxmlElement('w:tcBorders');tcpr.append(borders)
            for edge in ['top','left','bottom','right']:
                e=borders.find(qn('w:'+edge))
                if e is None:e=OxmlElement('w:'+edge);borders.append(e)
                for k,v in [('val','single'),('sz','4'),('color','D9D9D9')]:e.set(qn('w:'+k),v)
            for p in c.paragraphs:
                for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(9);r.bold=ri==0
ap.save(D/'Supplementary_Appendix.docx')
sf=Document(OLD/'Submission_documents/Supplementary_Figures_S1-S17.docx')
replace(sf,'2019–2023 population-weighted rate RMSE in the same 25 locations.','2019–2023 population-weighted rate RMSE in the same 25 locations. All four specifications retain the primary model’s nonnegative four-risk index rule and fitting procedure. Added PM2.5 and household-pollution coefficients are unrestricted. Table S11 gives conditional coverage and all outcome results; complete fitting diagnostics accompany the numerical files.')
pic=sf.paragraphs[7];emb=pic._p.xpath('.//a:blip/@r:embed');assert len(emb)==1
sf.part.related_parts[emb[0]]._blob=(N/'S02_restricted.png').read_bytes();sf.save(D/'Supplementary_Figures_S1-S17.docx')

instructions=A/'CURRENT_RUN_INSTRUCTIONS.md'
instructions.write_text(instructions.read_text(encoding='utf8')+'\n\n## Five-year presentation and matched sensitivity update\n\nThe current documents emphasize training in 1990–2018 and holdout in 2019–2023. This presentation choice was made in revision, not prespecified. Complete seven- and 13-year results remain in Tables S1–S2. No primary forecast or earlier benchmark score was changed. After the primary pipeline and restoration display update, run `Rscript Five_year_focus_20261113/restricted_pollution_focus.R`, `Rscript Five_year_focus_20261113/five_year_comparators.R`, and `Rscript Five_year_focus_20261113/pollution_display.R`. The first uses the primary four-risk boundary-refit rule with unrestricted additional pollution terms; it retains all 20,400 added-predictor fits and failures and uses training-only inputs. The second reproduces matched restricted Foreman mortality scores at all three historical origins. The third regenerates current Figure S2. Earlier unrestricted pollution outputs remain archived and should not be substituted for current Table S11.\n',encoding='utf8')
shutil.copy2(B/'tmp/build_five_year_focus.py',N/'build_five_year_focus_provenance.py')
print('Updated five documents; existing forecasts and complete historical scores retained.')
