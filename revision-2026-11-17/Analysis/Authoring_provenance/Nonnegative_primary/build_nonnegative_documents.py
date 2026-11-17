from pathlib import Path
from copy import deepcopy
import csv,json,re,shutil,math
from docx import Document
from docx.shared import Pt,RGBColor,Inches
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from PIL import Image

B=Path.cwd();OLD=B/'output/JTD_retained_main_model_20261112/Review_package'
P=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package';A=P/'Analysis';W=A/'Working';N=A/'Primary_nonnegative';S=W/'Supplement_32'
R=P/'Submission_documents';R.mkdir(exist_ok=True)
env={};exec((B/'tmp/strengthen_final_response.py').read_text(encoding='utf8').split('# Derive all new response numbers')[0],env)
para,table,base_doc=env['para'],env['table'],env['base_doc']
def rows(path):return list(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
def rd(name):
 p=N/name
 if not p.exists() and (N/'Crossed_sensitivity'/name).exists():p=N/'Crossed_sensitivity'/name
 return rows(p)
def pick(z,**kw):return next(x for x in z if all(str(x[k])==str(v) for k,v in kw.items()))
def f(x,n=2):return f'{float(x):,.{n}f}'
def m(x,n=3):return f(float(x)/1e6,n)
order=['Deaths','DALYs','Prevalence','Incidence'];human=dict(zip(order,['deaths','DALYs','prevalent cases','incident cases']))
t1=rows(W/'Table1_data.csv');reg={o:pick(t1,location='Study aggregate',outcome=o) for o in order};china={o:pick(t1,location='China',outcome=o) for o in order}
ar={o:pick(rd('abstract_ranges.csv'),outcome=o) for o in order}
metrics=rd('main_metrics.csv');bench=rd('all_benchmark_metrics.csv');ds=rd('diagnostic_summary.csv')
sex={o:pick(rows(W/'sex_reweight.csv'),outcome=o) for o in order};spi=rows(W/'dependence_and_sex_contrasts.csv')
dc={o:pick(rows(W/'decomposition.csv'),outcome=o) for o in order}
sc=rows(A/'Exposure_constraint/scenario_contrasts_2050.csv');sc=[x for x in sc if x['model']=='nonnegative_exposure']
sdi=rows(S/'derived/SDI_only_2050.csv');ssp=rows(W/'SSP_population_sensitivity.csv');cross=rd('Crossed_sensitivity/crossed_envelopes.csv')
poll=rd('added_exposure_comparison.csv');period=rows(W/'regional_periods.csv');coef=rows(A/'Exposure_constraint/coefficient_weighted_summary.csv')
def metric(o,origin=2018):return pick(metrics,outcome=o,origin=origin)
def scn(o,scenario,scope='32 locations'):return pick(sc,outcome=o,scenario=scenario,scope=scope)
def color(p,red=False):
 for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000' if red else '000000')
def settext(p,t,red=False):p.text=t;color(p,red)
def after(p,text,red=False,style='Normal'):
 e=OxmlElement('w:p');p._p.addnext(e);q=Paragraph(e,p._parent);q.style=style;q.text=text;q.paragraph_format.space_after=Pt(7);color(q,red);return q
def rep(d,prefix,text,red=False):
 p=next(p for p in d.paragraphs if p.text.startswith(prefix));settext(p,text,red);return p
def dropbreaks(d):
 for e in list(d.element.body.xpath('.//w:br[@w:type="page"] | .//w:pageBreakBefore')):e.getparent().remove(e)
 for e in list(d.element.body):
  if e.tag==qn('w:p') and not e.xpath('.//w:t | .//m:oMath | .//w:drawing | .//w:pict'):e.getparent().remove(e)
def replace_section(d,start,end,blocks,red=False):
 p=next(p for p in d.paragraphs if p.text==start);q=next(p for p in d.paragraphs if p.text==end)
 e=p._p.getnext()
 while e is not q._p:n=e.getnext();e.getparent().remove(e);e=n
 for text,style in blocks:
  z=para(d,text,style);q._p.addprevious(z._p);color(z,red)
 return p
method=("We use a direction-restricted ARIMAX model. We first fit the same non-seasonal ARIMA regression as before. If the exposure-index coefficient is nonnegative, the fit is retained. If it is negative, we remove that term, fixing its coefficient at zero, and re-estimate the other parameters with the same selected ARIMA order and intercept or drift specification. Each final fit supplies its own last training-year one-step innovation, which is added once to every future link-scale mean. A failed boundary refit uses an exposure-free random walk with drift and remains in the analysis. SDI coefficients are unrestricted. This is an explicit boundary-refit rule, not a global optimization over all constrained ARIMA models.")
direction=("Because the log and logit inverse links are increasing, a nonnegative coefficient on log(S) guarantees that a lower exposure index cannot raise the fitted forecast at a fixed future year, SDI, population, error path and innovation offset. A zero coefficient permits an unchanged forecast. This direction is imposed as a modeling assumption; it is not estimated evidence of a causal intervention effect. For prevalence, the monotonic assumption is exploratory because survival and ascertainment also affect the number of prevalent cases. Combined exposure and SDI paths can differ in either direction because SDI coefficients remain unrestricted.")
interval=("Future ranges are the 2.5th and 97.5th percentiles of conditional simulations on the fitted link scale, with the fitted parameters, training innovation and input paths held fixed. Prevalence draws use the logit inverse link. For deaths, simulated annual rates are censored at 100,000 per 100,000 before summing counts; deterministic centers are not clipped. This creates a point mass at the population boundary and prevents impossible simulated deaths. Raw uncensored ranges and boundary probabilities are also reported. This support rule does not calibrate coverage or repair an unstable fit. Table 1 uses 2,000 draws with seed 3222; Figure 1 uses 1,000 per year with seed 3221. Independent stratum errors are a working assumption; endpoint sensitivities use correlations 0, 0.5 and 1 with seed 3223. These conditional ranges omit parameter, constraint-selection, GBD and future-input uncertainty and are not calibrated for 2050.")
selection=("We retain ARIMAX to compare specified exposure and SDI trajectories, with population projections converting rates to counts. The exposure direction restriction is adopted for this scenario purpose, not because it minimizes RMSE. The univariate ETS benchmark used here does not directly accept these covariate paths, but its stronger historical performance remains relevant. We report all benchmark results and do not claim that the primary model is the most accurate general forecast. The direction rule was developed after earlier validation had been inspected, so the comparisons remain exploratory.")
validation=("The current primary model was evaluated after training through 2010, 2016 and 2018, giving 13-, seven- and five-year holdouts through 2023. At each origin, covariates, selected ARIMA orders, boundary decisions and final innovations used training data only. All 4,352 location–sex–age–outcome series were retained. We report population-weighted rate RMSE, interval coverage, horizon profiles, location results and every fallback. Comparators include the previous unrestricted revised ARIMAX, unmodified ARIMAX, ARIMA, ETS (22), drift and the adjusted SDI-only ablation. Earlier model-selection and 20–27-year stress tests concern previous unrestricted specifications; they are archived and are not presented as validation of the current primary model.")
five='In 2019–2023, primary-model population-weighted RMSE was '+', '.join(f(metric(o)['wRMSE']) for o in order)+' per 100,000 for deaths, DALYs, prevalence and incidence, respectively. Corresponding empirical coverage was '+', '.join(f(metric(o)['coverage_pct'],1)+'%' for o in order)+'.'
seven='In 2017–2023, the corresponding RMSE values were '+', '.join(f(metric(o,2016)['wRMSE']) for o in order)+'. ETS had lower RMSE for all four outcomes in this window; drift had the lowest errors for deaths and DALYs among the retained versions.'
long='Across 2011–2023, primary-model RMSE was '+', '.join(f(metric(o,2010)['wRMSE']) for o in order)+', with coverage of '+', '.join(f(metric(o,2010)['coverage_pct'],1)+'%' for o in order)+'. These results do not establish reliable 27-year accuracy (Tables S1–S2).'
zero=pick(coef,origin='2023',outcome='Deaths',model='nonnegative_exposure')
diag2023=[x for x in ds if x['origin']=='2023'];fallback=sum(int(x['fallback']) for x in diag2023)
diagtext=f"For the 2023-origin projections, {fallback} of 4,352 final fits used drift fallbacks, including {sum(int(x['boundary_failures']) for x in diag2023)} failed boundary refits. Across the four origins, 187 boundary refits failed and were retained. For future mortality, {zero['zero_n']} of 1,088 exposure coefficients were zero, representing {f(zero['zero_population_pct'])}% of the corresponding 2023 population weight. A zero coefficient removes that stratum’s modeled exposure response; it does not estimate a benefit (Tables S3 and S5)."
newdirec=f"No exposure-only decrease raised a forecast across all 4,352 series and 27 future years. With SDI and population fixed, the lower-exposure path changed regional 2050 counts by "+', '.join(f(float(scn(o,'exposure_only_lower')['change_pct']),2)+'%' for o in order)+f" for deaths, DALYs, prevalence and incidence, respectively. The previous unrestricted model instead gave a 9.46% increase in deaths. The change follows the imposed direction rule and is not causal validation (Tables S4–S5)."
sdtext='With exposure and population fixed, faster, reference and slower SDI paths give '+', '.join(m(pick(sdi,outcome='Deaths',scope='32 locations',scenario=k)['count']) for k in ['Faster SDI','Reference','Slower SDI'])+' million deaths in 2050 (Table S7).'
envdeath=pick(cross,scope='32 hybrid',outcome='Deaths');envchina=pick(cross,scope='China',outcome='Deaths')
crosstext=f"Across 45 crossed population–SDI–exposure combinations, 2050 deaths ranged from {m(envdeath['min_count'])} to {m(envdeath['max_count'])} million for the regional hybrid and {m(envchina['min_count'])} to {m(envchina['max_count'])} million for China. The 23 SSP-matched locations use SSP population paths; the other nine retain UN medium growth. Exposure and SDI paths use historical-slope assumptions, not SSP-specific joint development paths. These are assumption ranges, not probability intervals or a fully harmonized SSP analysis (Tables S8–S10)."
male=pick(spi,outcome='Deaths',rho='0',metric='difference_under_male_weights');female=pick(spi,outcome='Deaths',rho='0',metric='difference_under_female_weights')
sextext=f"The 2050 reference projection gives {m(sex['Deaths']['male'])} million male and {m(sex['Deaths']['female'])} million female deaths. Male DALYs are also higher ({m(sex['DALYs']['male'])} versus {m(sex['DALYs']['female'])} million). With male age weights applied to both sexes, the female-minus-male mortality contrast is {f(sex['Deaths']['residual_on_male_weights'],1)} per 100,000, with a conditional simulation range of {f(male['lower'],1)} to {f(male['upper'],1)}. With female weights it is {f(sex['Deaths']['residual_on_female_weights'],1)} ({f(female['lower'],1)} to {f(female['upper'],1)}). Both mortality ranges include zero; they neither establish intrinsic sex effects nor calibrated causal confidence intervals (Table S13)."
polltext=[]
for scope,label in [('25 matched locations','the 25 matched locations'),('SDI below 0.5','the four matched locations with 2023 SDI below 0.5')]:
 a=pick(poll,scope=scope,outcome='Deaths',model='risk4')
 text=f"For {label}, primary 2050 reference deaths were {f(a['count'],0)}. The archived unrestricted extra-exposure fits gave "
 text+='; '.join(f"{f(pick(poll,scope=scope,outcome='Deaths',model=md)['count'],0)} with {lab} ({float(pick(poll,scope=scope,outcome='Deaths',model=md)['percent_change']):+.1f}%)" for md,lab in [('risk4_pm','ambient particulate matter'),('risk4_hap','household air pollution'),('risk6','both additional exposures')])+'.'
 polltext.append(text)
pollscope='These comparisons vary both predictor coverage and the exposure-direction rule: the extra-exposure fits retain their earlier unrestricted specification. They are specification sensitivities, not exposure-attributable burdens or a pure omission experiment. The original same-rule extra-exposure comparisons are archived separately. No direction or magnitude of causal omission bias is identified (Table S11).'
paftxt='The empirical exposure index is a predictor, not a joint causal PAF. We report all ten ecological correlations among four SEVs and SDI, in annual levels and first differences across all 32 locations. Population time-series correlations do not identify individual joint exposure probabilities, outcome-specific interaction or mediation. The national four-risk PAF and its absolute causal bias direction remain unidentified. SDI is a contextual covariate, not a fifth attributable exposure.'
pafexternal='The external public NHANES benchmark included 7,095 US adults and two exposures. With the smoking–occupation product, the independent-minus-dependent fraction difference was −0.176 percentage points (95% bootstrap interval −0.572 to 0.083), equivalent to −35.7 airflow-obstruction cases per 100,000 (−117.2 to 17.7) at the same observed burden. The endpoint was prebronchodilator airflow obstruction, not confirmed COPD deaths or DALYs. The interval includes both bias directions. These results cannot be transported to China or Papua New Guinea (Table S16).'
unresolved='The current primary model has no matched 27-year external validation or calibrated 2050 interval. The earlier short-training stress tests and prior-error interval updates used unrestricted specifications, so they are retained as historical diagnostics only. A 34-year training series followed by a 27-year holdout would require 61 annual observations; the study has 34. We therefore retain 2050 as a conditional scenario endpoint and make no claim of validated long-range accuracy or a universal forecast expiry year.'
uncdiag=f"The uncensored mortality simulation was unstable, particularly for men aged 95 years and older in the Republic of Korea (2050 link-scale SE 4.31). Its regional raw Table 1 upper limit was {m(pick(rd('raw_vs_bounded_intervals.csv'),location='Study aggregate',outcome='Deaths')['upper_raw'])} million deaths. Applying the stated per-stratum population censoring gave {m(reg['Deaths']['nlo'])}–{m(reg['Deaths']['nhi'])} million. The raw result, boundary probabilities and support rule are disclosed in Table S14. Censoring enforces support; it does not establish a well-calibrated mortality distribution."

# Rewrite model-specific portions of both manuscripts while retaining original
# introduction, geographical details, editable equations and verified references.
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
 d=Document(OLD/'Revised_documents'/name);red='marked' in name
 rep(d,'Methods: GBD','Methods: GBD 2023 estimates informed conditional ARIMAX projections of mortality, DALYs, prevalence and incidence. We retained the exposure index, SDI and ARIMA structure, adding a nonnegative exposure-coefficient boundary-refit rule. We assessed temporal errors, interval coverage, benchmarks and covariate scenarios.',red)
 abst='Results: Relative to 2023, reference deaths increased by '+f(ar['Deaths']['pct'],1)+f"% (95% conditional simulation range, {f(ar['Deaths']['percent_lower'],1)}%–{f(ar['Deaths']['percent_upper'],1)}%); corresponding increases were "+'; '.join(f"{f(ar[o]['pct'],1)}% ({f(ar[o]['percent_lower'],1)}%–{f(ar[o]['percent_upper'],1)}%) for {human[o]}" for o in order[1:])+f". Adults aged 75 years or older accounted for {float(sex['Deaths']['share75'])*100:.0f}% of deaths and {float(sex['DALYs']['share75'])*100:.0f}% of DALYs. Male deaths were slightly higher than female deaths. Lowering exposure alone did not increase any forecast at fixed SDI and population. ETS had lower error in all four seven-year comparisons; interval coverage remained incomplete."
 rep(d,'Results: Relative',abst,red)
 rep(d,'Under the revised reference model',f"Under the direction-restricted ARIMAX reference model, absolute COPD counts increase from 2023 to 2050. Adults aged 75 years or older account for approximately {float(sex['Deaths']['share75'])*100:.0f}% of projected deaths and {float(sex['DALYs']['share75'])*100:.0f}% of DALYs. Exposure-only decreases do not raise predictions at fixed SDI and population. Accuracy varies across benchmarks and validation windows.",red)
 rep(d,'We projected adult COPD mortality','We projected adult COPD mortality, DALYs, prevalence and incidence for 2024–2050 using a direction-restricted ARIMAX model. The exposure index and SDI enter the regression; the final training innovation is added once on the fitted link scale. Earlier burden forecasts provide context (18,19). We retain the original covariate structure and add an explicit zero-boundary refit for negative exposure coefficients (20).',red)
 rep(d,'Future SDI trajectories', 'Future SDI trajectories were extrapolated on the logit scale with the same ten-year half-life. Lower-exposure paths were paired with faster SDI and higher-exposure paths with slower SDI. We also varied exposures and SDI separately. The exposure-only ordering follows the nonnegative coefficient rule; combined scenarios need not have the same ordering because SDI coefficients are unrestricted.',red)
 p=rep(d,'The regression is expressed above','The regression is expressed above in the original covariate units, with a nonnegative coefficient β₁ on log(S). The error term eₜ follows an ARIMA(p,d,q) process. We first selected p and q up to 2 and d up to 1 by a stepwise AICc search, without seasonal terms or likelihood approximation. Constant covariates were removed; a constant or drift was included when selected. The direction rule below retains this selected order.',red)
 rep(d,'We first obtained the original ARIMAX forecast',method,red)
 rep(d,'The projections describe conditional',direction+' We did not parameterize future pandemics, major policy changes, treatment innovations or abrupt economic shocks.',red)
 rep(d,'All future ranges are nominal',interval,red)
 blocks=[(validation,None),('We assess errors by horizon relative to the population-weighted mean observed rate. These descriptive ratios do not define a universal useful forecast horizon. All numerical forecasts, final-fit diagnostics and failures are supplied (Tables S1–S3).',None),('Sensitivity analyses','Heading 2'),('We compare the current restricted model with its previous unrestricted fit and retain all benchmark results. A separate adjusted SDI-only model receives its own final training innovation for the index-removal comparison. Additional pollution fits retain their earlier unrestricted specifications and are labeled accordingly. Auxiliary XGBoost and TreeSHAP analyses explain contemporaneous predictions and are not future causal models.',None),(crosstext,None),(paftxt,None),('Public NHANES 2007–2012 data supply an external two-exposure methodological benchmark. We compared observed joint exposure distributions with conditional independence at the same marginals, with and without a multiplicative exposure product, using 500 Rao–Wu rescaled survey-PSU bootstrap replicates. These US prebronchodilator results are not national COPD attribution estimates (Table S16). All analyses used R 4.3.3 and forecast 8.24.0 (20).',None)]
 replace_section(d,'Framework validation and performance assessment','Ethics and manuscript preparation',blocks,red)
 results=[('Overall trends','Heading 2'),(f"Under the direction-restricted reference path, deaths rise from {m(reg['Deaths']['n23'],2)} to {m(reg['Deaths']['n50'],2)} million and DALYs from {m(reg['DALYs']['n23'],2)} to {m(reg['DALYs']['n50'],2)} million by 2050. Prevalent and incident cases reach {m(reg['Prevalence']['n50'],2)} and {m(reg['Incidence']['n50'],2)} million. Adult-standardized mortality changes from {f(reg['Deaths']['asr23'],1)} to {f(reg['Deaths']['asr50'],1)} per 100,000; the DALY rate changes from {f(reg['DALYs']['asr23'],1)} to {f(reg['DALYs']['asr50'],1)}. Population composition adds {m(dc['Deaths']['composition'],2)} million deaths, population size adds {m(dc['Deaths']['size'],2)} million, and stratum-rate changes offset {m(abs(float(dc['Deaths']['rates'])),2)} million (Table 1; Figure 1; Table S6).",None),('National trends','Heading 2'),('China contributes '+', '.join(m(china[o]['n50'],2)+' million '+human[o] for o in order)+' in 2050. The corrected 2023 estimates for Fiji and Niue remain approximately 190.50 and 0.80 deaths. Nine sparse-data locations are pooled for individual future counts and excluded before ranking; all contribute to regional totals (Figures 2–3; Table 1; Table S15).',None),('Sex and age patterns','Heading 2'),(sextext,None),(f"Adults aged 75 years and older account for {float(sex['Deaths']['share75'])*100:.0f}% of deaths, {float(sex['DALYs']['share75'])*100:.0f}% of DALYs, {float(sex['Prevalence']['share75'])*100:.0f}% of prevalent cases and {float(sex['Incidence']['share75'])*100:.0f}% of incident cases in 2050 (Figure 4).",None),('SDI and temporal patterns','Heading 2'),('Higher 2023 SDI was ecologically associated with lower adult-standardized mortality (Spearman ρ = −0.82), DALY rates (−0.86), prevalence (−0.75) and incidence (−0.80). These associations do not identify individual exposure effects. '+sdtext,None),('Mortality and DALY rates fell by 4.68% and 4.33% annually in 2010–2019, versus 0.43% and 0.54% in 2019–2023. From the 2023 baseline to 2030, current reference projections imply annual changes of '+', '.join(f"{float(pick(period,outcome=o,period='2023–2030')['annual']):+.2f}% for {human[o]}" for o in order)+'. Historical comparisons and conditional projections have different evidentiary status (Figure 5).',None),('Model validation','Heading 2'),(five,None),(seven,None),(long,None),(diagtext,None),('Exposure direction and sensitivity','Heading 2'),(newdirec,None),(f"The combined lower-exposure/faster-SDI path gives {m(scn('Deaths','lower_exposure')['count'])} million deaths versus {m(reg['Deaths']['n50'])} million under reference. The exposure and SDI components are {f(pick(rows(S/'derived/scenario_aggregate.csv'),outcome='Deaths')['risk'],0)} and {f(pick(rows(S/'derived/scenario_aggregate.csv'),outcome='Deaths')['sdi'],0)} deaths (Table S6).",None),(crosstext,None),(*polltext[:1],None) if False else (polltext[0],None),(polltext[1],None),(pollscope,None),('Conditional uncertainty','Heading 2'),(uncdiag,None),(pafexternal,None)]
 replace_section(d,'Results','Discussion',results,red)
 p=rep(d,'The revised conditional reference model','The direction-restricted ARIMAX projects increasing absolute burden through 2050. Population composition is the largest positive decomposition component, and older adults account for most deaths and DALYs. The exposure-direction rule removes reverse exposure-only responses while retaining the study’s covariate and ARIMA structure. Exact totals, sex comparisons and location rankings have been recalculated.',red)
 p=rep(d,'Several limitations affect',selection+' '+unresolved,red)
 rep(d,'The empirical exposure index is a predictor',paftxt+' '+crosstext,red)
 rep(d,'We retained the revised ARIMAX specification', 'The nonnegative exposure rule prevents a smaller index from increasing the forecast when other inputs are fixed. It is an assumption about scenario behavior. A zero exposure coefficient suppresses a response and does not identify a protective effect. For prevalence, a nonnegative association is particularly tentative because mortality, survival and case detection also shape prevalence. We therefore report this direction assumption explicitly and do not interpret the scenario differences as intervention effects.',red)
 rep(d,'The direction restriction tests', 'Imposing the direction rule did not consistently improve prediction errors: only four of 12 outcome-by-window comparisons improved relative to the previous unrestricted revised model. We retain the full comparison, including stronger ETS and drift results. The rule was adopted to make exposure scenario interpretation consistent with the stated assumption, not to select favorable validation outcomes (Tables S1–S2).',red)
 rep(d,'Validation includes the original',interval,red)
 rep(d,'The seven-year error intervals',uncdiag,red)
 rep(d,'Previous forecasts differ','Previous forecasts differ in geography, age range, data vintage, method and horizon. Boers et al. projected global COPD prevalence to 2050 (7); Guo et al. used ARIMA for three countries to 2030 (8); Hu et al. used a Bayesian age-period-cohort model for China (9). Other work addressed China-specific DALYs and younger adults (10,11). Table S17 compares our current adult reference projections with published Foreman all-age death projections. Differences in input and coverage prevent treating agreement as validation.',red)
 share=100*float(china['Deaths']['n50'])/float(reg['Deaths']['n50'])
 p=next(p for p in d.paragraphs if p.text.startswith('China is projected to account'));settext(p,re.sub(r'approximately 83%',f'approximately {share:.0f}%',p.text),red)
 rep(d,'By 2050 the projected number of deaths','The current model gives very similar male and female absolute death counts, with male deaths slightly higher, while male DALYs also remain higher. Age structure and survival affect these comparisons (16). Common-age-weight mortality contrasts have lower female centers, but their conditional ranges include zero; the analysis does not establish an intrinsic sex difference (40). Household-air-pollution exposure and diagnostic disparities remain relevant clinical considerations (41–43). Attention to older women should therefore be supported by external evidence of diagnostic inequity alongside age-based care for both sexes, not a claim of excess female mortality in this model.',red)
 rep(d,'Absolute COPD counts increase','Absolute COPD counts increase through 2050 under the direction-restricted conditional ARIMAX model. Population composition is the largest positive decomposition component. A nonnegative exposure coefficient prevents reverse exposure-only responses at fixed SDI and population. Historical errors, benchmark rankings and undercoverage limit predictive claims; the scenarios do not identify causal intervention effects or validated 27-year accuracy.',red)
 p=next(p for p in d.paragraphs if p.text.startswith('Data Sharing Statement:'));settext(p,'Data Sharing Statement: GBD estimates came from https://vizhub.healthdata.org/gbd-results/. Population sources were UN WPP 2022 and SSP 2023; WHO weights and public NHANES files informed the stated analyses. The review package contains the current direction-restricted source, processed inputs, software versions, seeds, full forecasts, final-fit diagnostics, failed refits and reproduction checks. Earlier unrestricted analyses are archived with their scope identified. The earlier repository is https://github.com/Li4288/COPD-burden-projection-WPR. A public release containing the complete current revision and a DOI remains pending.',red)
 # Final legend labels are generated from the actual current outputs.
 for p in d.paragraphs:
  if p.text.startswith('Figure 1.'):settext(p,'Figure 1. Historical adult COPD counts (1990–2023) and direction-restricted conditional ARIMAX projections (2024–2050) in 32 locations. Panels show deaths, DALYs, prevalence and incidence in millions. The reference band is a 95% conditional simulation range with per-stratum death draws censored at the population bound. It omits major uncertainty sources and is not calibrated for 2050. Scenario names identify exposure and SDI inputs; contrasts are not intervention effects.',red)
  if p.text.startswith('Figure 4.'):settext(p,'Figure 4. Age- and sex-specific adult COPD counts in 1990, 2023 and 2050. Male counts appear on the left and female counts on the right. Future counts use the current direction-restricted ARIMAX reference projection.',red)
 dropbreaks(d);d.save(R/name)

# Complete reply letter; retain all 31 reviewer questions verbatim.
d=Document(OLD/'Revised_documents/Response_Letter.docx')
rep(d,'The revision retains','The revision retains the ARIMAX framework and adopts an explicit nonnegative exposure-coefficient boundary-refit rule as the current primary model. We have recalculated the reference forecasts, scenarios, figures, tables and sex comparisons. We report all benchmark results and explain where the evidence remains insufficient for causal attribution or long-range prediction. Thank you for helping us clarify these issues.')
def rb(key,texts,changes):
 pp=d.paragraphs;i=next(i for i,p in enumerate(pp) if p.text.startswith(key+':'));a=next(p for p in pp[i+1:] if p.text=='Response');e=a._p.getnext()
 while ''.join(e.xpath('.//w:t/text()'))!='Changes in the manuscript':n=e.getnext();e.getparent().remove(e);e=n
 for t in texts:e.addprevious(para(d,t)._p)
 nxt=e.getnext()
 while nxt is not None and not ''.join(nxt.xpath('.//w:t/text()')).strip():nxt=nxt.getnext()
 Paragraph(nxt,d._body).text=changes
pollreply=['Thank you for asking us to quantify the effect of the omitted exposures. We retain the public-input additional-exposure analyses and have recalculated comparisons against the new primary reference. Ambient particulate matter and household air pollution were available in 25 matched locations.',*polltext,pollscope,'The low-SDI subset comprises Cambodia, Papua New Guinea, Solomon Islands and Vanuatu. Table S11 also gives matched validation errors and identifies the original same-rule comparisons. We cannot infer causal omission bias from these predictive specification contrasts.']
responses={
'Comment 2':pollreply,'Question 1':pollreply,
'Comment 3':['Thank you for raising the dependence issue. The original description of the multiplicative scalar as a joint causal PAF was not justified, and we have removed that claim.',paftxt,pafexternal,'All ten annual-level and first-difference correlation pairs are supplied for every location, sex and age. The smoking–occupation median annual correlations were −0.493 in China and +0.700 in Papua New Guinea; first-difference medians were −0.126 and −0.010. These signs cannot determine national attribution bias. The original exposure-product regression is retained as an earlier predictive sensitivity, not a corrected PAF.',method,direction,'The requested national joint PAF remains unavailable because compatible joint individual exposures, outcome-specific risk/mediation assumptions and counterfactuals are missing. Public individual data or adequate joint-exposure tables could support such an analysis; private data are not inherently necessary. We disclose this unmet request explicitly.'],
'Comment 4':['Thank you for asking us to show the transformation and test the exposure index. The editable equations now give the full former log-rate chain: z = log(y/S) = log(y) − log(S), followed by log(y) = z + log(S). For a fixed linear log(S) regression, reconstruction adds log(S) once and changes its coefficient from γ to γ + 1. This identity is not asserted for logit prevalence.', 'The current model directly regresses the outcome on log(S) and SDI. It does not remove risk burden and then apply a second adjustment. Its training innovation is added once on the fitted link scale.',method,newdirec,'Table S12 compares the new full model with the adjusted SDI-only ablation; each receives its own training innovation. The results are mixed, so we retain the index for the conditional exposure scenario question and do not claim universal accuracy improvement or a causal PAF interpretation.'],
'Comment 5':['Thank you for requesting complete fitting diagnostics.',diagtext,'We recalculated selected orders and Ljung–Box diagnostics from each final restricted fit, rather than reusing the original unrestricted residual tests. Table S3 summarizes the results; every final-fit order, residual-test lag, degrees of freedom, P value, warning, failed boundary refit and drift fallback is supplied. Diagnostic concerns did not cause strata to be excluded.'],
'Comment 6':['Thank you for identifying the uncertainty missing from our original presentation.',interval,uncdiag,'Native empirical coverage of the current restricted model is reported in Tables S1–S2 and remains below 95%. Earlier prior-error interval updates concerned the previous unrestricted model and are not applied to this primary model or 2050. We do not claim a comprehensive uncertainty interval or successful long-range calibration.'],
'Comment 8':['Thank you for requesting broader benchmarks and interval assessment. We now use the direction-restricted ARIMAX as the primary conditional scenario model and report it against all retained benchmarks on the same targets, strata and weights.',method,five,seven,long,selection,'The direction rule improves RMSE in only four of 12 comparisons against the previous unrestricted revised model; all four five-year RMSE values increase. This trade-off is disclosed. No benchmark, stratum or outcome was removed to improve the ranking. The current model also remains below nominal interval coverage. The restricted Foreman-style mortality comparator is retained with its original limitations; it is not a reproduction of the full GBD forecasting system (Table S17).'],
'Comment 10':['Thank you for asking for an age-standardized counterfactual. We recalculated the complete comparison after adopting the direction restriction.',sextext,'Both mortality ranges now include zero. We have removed the previous claim that female absolute deaths exceed male deaths and do not claim evidence of an intrinsic female disadvantage.'],
'Comment 20':['Thank you for asking us to test socioeconomic assumptions. We recalculated both the separate and joint sensitivities using the new primary forecasts.',crosstext,sdtext,'All 45 crossed combinations are supplied, including the full per-stratum counts. These additions do not supply compatible SSP-specific exposure and SDI paths for every location. The reference is a common comparison baseline, not a demonstrated most likely planning forecast.'],
'Comment 21':['Thank you for asking for a clear denominator and intervals. The Abstract now uses the 2023 baseline and the recalculated percentage increases with explicitly conditional simulation ranges.',abst.replace('Results: ',''),sextext,'The ranges omit major uncertainty sources and do not establish calibrated 2050 coverage. The population censoring of death simulation draws is disclosed in Methods and Table S14.'],
'Comment 22':['Thank you for the style and display suggestions. We retained consistent American spelling and corrected the figure/table labels. The current primary results are now presented in Table 1, Figures 1–5, supplementary Figures S1–S17 and current Tables S1–S18. Earlier-model documents are archived separately and are not presented as current primary results. Every current panel has been regenerated where it depends on the changed primary model.'],
'Comment 23':['Thank you for specifying the reproducibility requirements. The review package now includes the current boundary-refit source, processed inputs, software versions, seeds, all candidate forecasts, final-fit diagnostics, warnings and fallbacks. The current refit reproduced all 931,328 archived restricted-candidate forecast rows, including means and standard errors, before its promotion to primary.', 'The analysis retains all 4,352 series at four origins and 187 boundary-fit failures. Forecasts are not selected by held-out RMSE. The new population-support simulation rule and its raw alternatives are separately recorded. The portable run instructions distinguish the current primary pipeline from archived earlier analyses.', 'The earlier public code-only candidate and repository do not contain this complete latest revision. A tagged public release and DOI remain pending; we do not claim that a local review archive satisfies that request.'],
'Question 2':['Thank you for specifying China and Papua New Guinea. We report those countries separately because your question names them; the correlation analysis covers all 32 locations.',paftxt,pafexternal,'Neither the ecological correlations nor the nonnegative exposure coefficient supplies a national corrected PAF or identifies whether an independent joint PAF is biased upward or downward in absolute COPD burden. We removed the unsupported joint-PAF interpretation and state this unmet request.'],
'Question 3':['Thank you for asking us to test the forecast horizon directly. The current restricted model has five-, seven- and 13-year evaluations with annual horizon errors, not a validated 27-year holdout matching the main training design.',five,seven,long,unresolved,'Horizon-normalized RMSE is reported against the weighted observed rate. There is no universal RMSE above which a point estimate becomes uninformative; that depends on the decision and acceptable error. The 2050 reference is retained to compare explicit assumptions, not as a validated most likely outcome. The exposure-direction rule resolves reverse scenario responses but does not establish long-horizon accuracy or interval calibration.'],
'Question 5':['Thank you for asking how the common-age-weight comparison should inform policy.',sextext,'Both-sex age-based care remains appropriate. Attention to diagnostic inequity among older women is supported by external clinical evidence, not an estimated excess female mortality effect from this model.'],
'Question 7':['Thank you for requesting joint ranges and the basis for the reference.',crosstext,sdtext,'The five population-only SSP variants also appear in Table S8. None is assigned a preferential probability or demonstrated 2050 accuracy. We disclose that the crossed paths are not a harmonized SSP system and do not complete that part of the request.']}
for key,texts in responses.items():rb(key,texts,'Methods, forecasting specification and validation; Results and Discussion; Table 1; Figures 1–5; current Supplementary Appendix Tables S1–S18, with archived earlier-model analyses identified separately.')
# Preserve citation/geography corrections, but update misleading superseded references.
for key in ['Comment 1','Comment 7','Comment 9','Comment 11','Comment 12','Comment 13','Comment 14','Comment 15','Comment 16','Comment 17','Comment 18','Comment 19','Question 4','Question 6','Question 8']:
 pp=d.paragraphs;i=next(i for i,p in enumerate(pp) if p.text.startswith(key+':'));j=next((j for j in range(i+1,len(pp)) if re.match(r'^(Comment|Question) \d+:',pp[j].text)),len(pp))
 for p in pp[i+1:j]:
  if p.text=='Response' or p.text=='Changes in the manuscript':continue
  t=p.text
  if 'Table S1' in t or 'Table S2' in t or 'Table S9' in t or 'Table S43' in t:
   t=re.sub(r'Tables? S\d+(?:[–—-]S?\d+)?','the current Supplementary Appendix',t)
  if key=='Comment 15' and 'In the sensitivity analysis' in t:t=t.replace('In the sensitivity analysis,','In the archived unrestricted sensitivity analysis,')
  if t!=p.text:settext(p,t)
dropbreaks(d);d.save(R/'Response_Letter.docx')

# Main table retains the established layout and suppression rule.
d=Document(OLD/'Revised_documents/Table_1.docx')
sparse=set(rows(S/'derived/pooled_locations.csv')[i]['location'] for i in range(9))
for i,t in enumerate(d.tables):
 o=order[i//2]
 t.rows[0].cells[2].text='2050 count (conditional 95% range)';t.rows[0].cells[4].text='2050 ASR (conditional 95% range)'
 for row in t.rows[1:]:
  loc=row.cells[0].text;r=pick(t1,location=loc,outcome=o)
  vals=[loc,f(r['n23'],1),'See note' if loc in sparse else f"{f(r['n50'],0)} ({f(r['nlo'],0)}–{f(r['nhi'],0)})",f(r['asr23'],1),f"{f(r['asr50'],1)} ({f(r['alo'],1)}–{f(r['ahi'],1)})",'—' if loc in sparse else f"{float(r['pct']):+.1f}",f"{100*(float(r['asr50'])/float(r['asr23'])-1):+.1f}"]
  for c,val in zip(row.cells,vals):
   c.text=val
   for p in c.paragraphs:
    p.paragraph_format.space_after=Pt(0)
    for run in p.runs:run.font.name='Times New Roman';run.font.size=Pt(8)
for p in d.paragraphs:
 if p.text.startswith('Adults aged'):p.text='Adults aged 15 years and older. ASR per 100,000. Current direction-restricted ARIMAX reference. Conditional ranges hold fitted parameters and inputs fixed; simulated annual death rates are censored at 100,000 before aggregation. Uncensored diagnostics are reported in Table S14. These ranges omit major uncertainty and are not calibrated for 2050. Separate future counts and changes are suppressed for nine sparse locations; all remain in aggregate totals.'
dropbreaks(d);d.save(R/'Table_1.docx')

# Current supplementary appendix with a new, internally consistent S1–S18 index.
d=base_doc(OLD/'Revised_documents/Supplementary_Appendix.docx')
para(d,'Supplementary methods and results','Title')
para(d,'Manuscript JTD-2026-3221. This appendix reports the current direction-restricted ARIMAX model. It supersedes the earlier primary-model appendix. All current Tables S1–S18 refer to the present refit. Earlier unrestricted stress tests, candidate comparisons and full external-data methods remain in the separately labeled archive.')
for title,texts in [('Primary specification',[method,direction]),('Validation and model choice',[validation,selection]),('Conditional simulations',[interval,uncdiag]),('Attribution and input limits',[paftxt,pafexternal,crosstext]),('Reproducibility',['Run the current Primary_nonnegative pipeline from Analysis as described in CURRENT_RUN_INSTRUCTIONS.md. Every final-fit diagnostic, prediction and fallback is retained. Software versions and simulation seeds accompany the code. The complete revised public release and DOI remain pending.'])]:
 para(d,title,'Heading 1')
 for t in texts:para(d,t)
def tab(k,title,headers,data,widths=None,note='',chunk=14):
 parts=[data[i:i+chunk] for i in range(0,len(data),chunk)] or [[]]
 for i,part in enumerate(parts):
  d.add_page_break();para(d,f'Table S{k} {title}'+(' continued' if i else ''),'Heading 1')
  if note:para(d,note)
  table(d,headers,part,widths)
# S1 all benchmark comparisons, all 12 outcome/window pairs.
data=[]
for origin in ['2018','2016','2010']:
 for o in order:
  data.append([origin,o,f(metric(o,int(origin))['wRMSE'])]+[f(pick(bench,origin=origin,outcome=o,model=md)['wRMSE']) for md in ['Previous unrestricted revised ARIMAX','arima','ets','drift']])
tab(1,'Matched temporal forecast errors',['Cutoff','Outcome','Primary','Previous','ARIMA','ETS','Drift'],data,[.55,.9,1,1,1,1,1],note='Population-weighted rate RMSE per 100,000. The 2018, 2016 and 2010 origins have five-, seven- and 13-year holdouts. All 1,088 strata per outcome and year are retained. Earlier outcomes were already inspected; this comparison is exploratory.')
data=[];hm=rd('main_horizon_metrics.csv');scaled=rd('Crossed_sensitivity/horizon_scaled_errors.csv') if (N/'Crossed_sensitivity/horizon_scaled_errors.csv').exists() else rd('horizon_scaled_errors.csv')
for origin in ['2018','2016','2010']:
 for o in order:
  for h in [1,5,7,13]:
   if h>2023-int(origin):continue
   a=pick(hm,origin=origin,outcome=o,horizon=h)
   z=pick(scaled,origin=origin,outcome=o,horizon=h)
   data.append([origin,o,h,f(a['wRMSE']),f(z['normalized_wRMSE_pct'],1),f(a['coverage_pct'],1)])
tab(2,'Forecast error by horizon',['Cutoff','Outcome','Year','wRMSE','Normalized %','Coverage %'],data,[.6,.95,.55,1.15,1.5,1.7],note='Normalized error divides population-weighted RMSE by the population-weighted mean observed rate. Coverage uses native conditional rate limits. These are diagnostics, not validated forecast-use thresholds.')
data=[[a['origin'],a['outcome'],a['fits'],a['fallback'],a['boundary_failures'],a['zero_exposure'],a['LB_pass']] for a in ds]
tab(3,'Final fitting diagnostics',['Cutoff','Outcome','Fits','Drift','Boundary failures','Zero β','LB pass'],data,[.6,.9,.65,.65,1.25,.8,1.6],note='Ljung–Box P values and model orders were recomputed from final fits. All 1,088 fits per outcome/origin had evaluable tests. LB pass means P >0.05, not proof of model validity. Full per-stratum warnings and residual-test settings accompany the numerical data.')
data=[]
for o in order:
 for ss in ['reference','exposure_only_lower','exposure_only_higher','sdi_only_faster','sdi_only_slower','lower_exposure','higher_exposure']:
  a=scn(o,ss);data.append([o,ss.replace('_',' '),m(a['count']),f(a['change_pct'])])
tab(4,'Regional scenarios in 2050',['Outcome','Input path','Millions','Change %'],data,[1.05,2.7,1.25,1.35],note='Each contrast uses the current model’s own reference and UN medium population. DALYs are millions of years. Exposure-only paths hold SDI and population fixed; combined paths include changed SDI.')
data=[]
for o in order:
 a=pick(coef,origin='2023',outcome=o,model='nonnegative_exposure');data.append([o,a['zero_n'],f(a['zero_population_pct']),a['boundary_failures']])
tab(5,'Zero exposure coefficients',['Outcome','Zero n','Population %','Boundary failures'],data,[1.2,1.3,1.8,2.05],note='Counts are among 1,088 future fits per outcome. Population weights use the corresponding outcome-specific 2023 denominators. A zero coefficient suppresses an exposure response. Both lower and higher exposure directions were checked in every future stratum-year; no reverse response occurred.')
data=[[o,m(dc[o]['size']),m(dc[o]['composition']),m(dc[o]['rates']),m(dc[o]['net'])] for o in order]
tab(6,'Count decomposition',['Outcome','Size','Composition','Rates','Net'],data,[1.05,1.3,1.4,1.3,1.3],note='Millions of counts, or million years for DALYs. Components average all six replacement orders. Exposure/SDI components of the combined lower-exposure/faster-SDI contrast are supplied in the numerical attachment.')
data=[[a['scope'],a['outcome'],a['scenario'],m(a['count']),f(a['percent'])] for a in sdi]
tab(7,'Alternative SDI trajectories',['Scope','Outcome','SDI path','Millions','Change %'],data,[1.15,.95,1.6,1.3,1.35],note='Exposure and population are fixed at reference. SDI coefficients are unrestricted; these are conditional associations.')
data=[[a['scope'],a['outcome'],'SSP'+a['scenario'],m(a['count'])] for a in ssp]
tab(8,'Population-only SSP sensitivities',['Scope','Outcome','Population','Millions'],data,[1.5,1.25,1.7,1.9],note='Reference disease rates are fixed. The regional hybrid includes 23 matched locations and nine with common UN medium growth.')
data=[[a['scope'],a['outcome'],m(a['min_count']),m(a['max_count'])] for a in cross]
tab(9,'Crossed scenario ranges',['Scope','Outcome','Minimum millions','Maximum millions'],data,[1.4,1.2,1.85,1.9],note='Five SSP population hybrids × three SDI paths × three exposure paths. Paths are not harmonized SSP-specific development/exposure assumptions. Ranges are not probability intervals.')
data=[[a['scope'],a['outcome'],a['population_path'],m(a['min_count']),m(a['max_count'])] for a in rd('Crossed_sensitivity/population_specific_envelopes.csv') if a['scope'] in ['China','32 hybrid']]
tab(10,'Ranges within each population path',['Scope','Outcome','Population','Min millions','Max millions'],data,[1.1,1,1.2,1.5,1.55],note='Each row spans all nine SDI/exposure combinations. Full 235,008 crossed stratum predictions and all 45 aggregate combinations are supplied.')
data=[[a['scope'],a['outcome'],a['model'],m(a['count']),f(a['percent_change'],1)] for a in poll]
tab(11,'Additional exposure specification sensitivity',['Scope','Outcome','Specification','Millions','Change %'],data,[1.45,.9,1.3,1.45,1.25],note=pollscope,chunk=10)
data=[];ab=rows(A/'Innovation/sdi_adjusted_validation.csv')
for o in order:data.append([o,f(metric(o)['wRMSE']),f(pick(ab,outcome=o,scope='pooled')['wRMSE'])])
tab(12,'Index removal comparison',['Outcome','Primary full model','Adjusted SDI only'],data,[1.5,2.35,2.5],note='2019–2023 population-weighted RMSE. Each model uses its own training innovation. Removing the exposure term also removes the direction restriction by construction. Results do not establish a universal accuracy advantage for the index.')
data=[[o,m(sex[o]['male']),m(sex[o]['female']),f(sex[o]['residual_on_male_weights'],1),f(sex[o]['residual_on_female_weights'],1)] for o in order]
tab(13,'Sex contrasts at common age weights',['Outcome','Male millions','Female millions','Female minus male M weights','Female minus male F weights'],data,[1,1.15,1.15,1.55,1.5],note=sextext)
raw=rd('raw_vs_bounded_intervals.csv');data=[[o,m(reg[o]['n50']),m(pick(raw,location='Study aggregate',outcome=o)['upper_raw']),m(reg[o]['nlo'])+'–'+m(reg[o]['nhi'])] for o in order]
tab(14,'Raw and support-bounded conditional ranges',['Outcome','Center millions','Raw upper millions','Bounded range millions'],data,[1,1.45,1.65,2.25],note=interval+' '+uncdiag)
data=[]
for o in order:
 a=sorted([a for a in t1 if a['outcome']==o and a['location'] not in sparse|{'Study aggregate'}],key=lambda a:-float(a['n50']))[:5]
 data.extend([[o,i+1,a['location'],m(a['n50']),f(a['asr50'],1)] for i,a in enumerate(a)])
tab(15,'Largest 2050 reference counts',['Outcome','Rank','Location','Millions','ASR'],data,[.9,.5,2.35,1.2,1.4],note='Nine sparse-data locations are excluded before ranking. ASR uses the adult WHO standard weights.')
tab(16,'External two exposure benchmark',['Endpoint','Sample n','Fraction difference pp','95% bootstrap range'],[['US airflow obstruction','7,095','−0.176','−0.572 to 0.083']], [1.7,.9,1.8,1.95],note=paftxt+' '+pafexternal+' Complete public-data processing and bootstrap methods are retained in the earlier-model archive; no US result is transported to study-location COPD burden.')
data=[]
for origin,val in [(2018,19.23),(2010,93.28)]:data.append([origin,'Deaths',f(metric('Deaths',origin)['wRMSE']),f(val)])
tab(17,'Restricted Foreman framework comparator',['Cutoff','Outcome','Current primary RMSE','Foreman style RMSE'],data,[.8,1,2.2,2.35],note='The internal comparator uses study inputs and omits parts of the full GBD system; it is not official IHME forecast validation. A separate CSV reports published all-age 2040 estimates beside current adult reference projections for all 23 individually reportable locations.')
checks=rows(A/'Exposure_constraint/checks.csv')+rd('candidate_reproduction_checks.csv')+rd('Crossed_sensitivity/checks.csv')
tab(18,'Numerical reproduction and direction checks',['Check','Passed'],[[a['check'],a['passed']] for a in checks],[5.35,1],note='Checks establish computational consistency and imposed scenario monotonicity; they do not establish causal effects, calibrated intervals or reviewer acceptance.',chunk=16)
dropbreaks(d);d.save(R/'Supplementary_Appendix.docx')

# Updated supplementary figure document, all panels supplied from current outputs.
d=base_doc(OLD/'Figures/Supplementary_Figures_S1-S17.docx')
para(d,'Supplementary figures S1 to S17','Title');para(d,'Current primary panels use the direction-restricted ARIMAX forecasts. Extra-exposure, period-indicator, XGBoost and TreeSHAP panels retain their stated auxiliary specifications. Reference forecasts, population and sparse-data reporting rules are consistent with Table 1.')
captions={1:'Period indicator sensitivity',2:'Additional pollution predictor validation',3:'Auxiliary TreeSHAP importance',4:'Auxiliary TreeSHAP contribution distributions',5:'Held out standardized rates',6:'Sex difference decomposition',7:'Scenario decomposition',8:'SDI input paths',9:'Regional standardized rate scenarios',10:'Regional reference counts by sex',11:'Crude rates in eligible locations',12:'Historical ecological SDI association',13:'Projected ecological SDI association',14:'Location reference counts',15:'Location reference counts by sex',16:'Location reference counts by age',17:'Forecasting specification sensitivity'}
for i in range(1,18):
 files=[S/f'fig/S{i:02d}.png'] if i not in [11,14,15,16] else [S/f'fig/S{i:02d}_{o}.png' for o in order]
 for j,p in enumerate(files):
  d.add_page_break();para(d,f'Figure S{i} '+captions[i]+(' '+order[j] if len(files)>1 else ''),'Heading 1')
  im=Image.open(p);width=min(6.35,7.75*im.width/im.height);d.add_picture(str(p),width=Inches(width))
  note='Rates are per 100,000 adults; counts are millions unless panel labels specify K or M. Values after 2023 are conditional forecasts, not validated realizations. Nine sparse locations are pooled in separate location count panels.'
  if i==1:note='The current restricted primary reference is compared with the earlier unrestricted period-indicator fit, set to zero after 2023. Both use their own training innovation. This varies model specifications and is not a causal pandemic comparison.'
  if i==2:note='2019–2023 population-weighted rate RMSE in the same 25 locations. Extra-exposure fits retain the earlier unrestricted specification. See Table S11 and numerical validation scores.'
  if i in [3,4]:note='The auxiliary XGBoost model uses contemporaneous inputs. SHAP contributions explain predictions on its fitted link scale and are not causal effects.'
  if i==5:note='Training ends in 2018. risk4 denotes the current direction-restricted primary model; arima, ets and drift are unchanged benchmarks. WHO adult standard weights are used.'
  para(d,note)
dropbreaks(d);d.save(R/'Supplementary_Figures_S1-S17.docx')

# Keep earlier results discoverable, with an unambiguous current submission set.
archive=P/'Earlier_model_documents';archive.mkdir(exist_ok=True)
if (P/'Revised_documents').exists():shutil.move(str(P/'Revised_documents'),str(archive/'Revised_documents'))
if (P/'Figures/Supplementary_Figures_S1-S17.docx').exists():shutil.move(str(P/'Figures/Supplementary_Figures_S1-S17.docx'),str(archive/'Supplementary_Figures_S1-S17.docx'))
for i in range(1,6):
 src=S/'Fig.2_regional.pdf' if i==2 else (S/f'Fig.{i}.pdf' if i in [1,3] else W/f'Fig.{i}.pdf');shutil.copy2(src,P/f'Figures/Fig.{i}.pdf')
manifest={'documents':[p.name for p in R.glob('*.docx')],'main_model':'Direction-restricted boundary-refit ARIMAX','table1':t1,'all_31_questions_preserved':True,'primary_reference_changed':True,'supplementary_tables':'Current S1–S18; older S1–S56 only in explicitly archived documents','causal_PAF_unresolved':True,'calibrated_2050_unresolved':True}
(N/'document_sources.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print('Six current submission documents authored. Earlier primary documents archived.')
