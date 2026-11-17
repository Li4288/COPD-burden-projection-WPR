from pathlib import Path
from copy import deepcopy
import csv, json, re
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

B=Path.cwd();O=B/'output/JTD_long_horizon_validation_20261110';R=O/'Revised_documents';A=O/'Analysis/Long_horizon'
# Reuse style helpers only, before any previous pass's authoring statements.
src=(B/'tmp/strengthen_final_response.py').read_text(encoding='utf8')
ns={};exec(src.split('# Derive all new response numbers')[0],ns)
para,table,base_doc=ns['para'],ns['table'],ns['base_doc']
def rows(n):return list(csv.DictReader((A/n).open(encoding='utf-8-sig',newline='')))
ends=rows('endpoint_metrics.csv');factors=rows('interval_update_factors.csv');updates=rows('interval_update_2023_metrics.csv');widths=rows('interval_width_diagnostics.csv');reg=rows('regional_endpoint_conditional_intervals.csv')
order=['Deaths','DALYs','Prevalence','Incidence']
def get(rs,**kw):return next(x for x in rs if all(x[k]==str(v) for k,v in kw.items()))
def f(v,n=2):return f'{float(v):,.{n}f}'
def sci(v):return f'{float(v):.2e}'
def point(d,p,t,red=False):
    p.text=t
    for run in p.runs:run.font.color.rgb=RGBColor.from_string('C00000' if red else '000000')
def insert_after(p,t,red=False):
    e=OxmlElement('w:p');p._p.addnext(e)
    from docx.text.paragraph import Paragraph
    z=Paragraph(e,p._parent);z.style='Normal';z.paragraph_format.space_after=Pt(7);z.paragraph_format.widow_control=True
    point(None,z,t,red);return z
def replace_prefix(d,start,t,red=False):
    matches=[p for p in d.paragraphs if p.text.startswith(start)]
    assert len(matches)==1,(start,len(matches))
    point(d,matches[0],t,red);return matches[0]
def append_section(d,title,texts):
    d.add_page_break();para(d,title,'Heading 1')
    for t in texts:para(d,t)

native=[get(ends,origin=1996,model='innovation_correction',outcome=o) for o in order]
up=[get(updates,outcome=o) for o in order]
fac=[get(factors,outcome=o) for o in order]
native_cov=', '.join(f(x['coverage_pct'])+'%' for x in native)
new_cov=', '.join(f(x['coverage_pct'])+'%' for x in up)
rmse=', '.join(f(x['wRMSE']) for x in native)
mult=', '.join(f(x['multiplier'],1) for x in fac)
method=('We added historical projections from training cutoffs in 1996, 2000 and 2003, giving 27-, 23- and 20-year holdouts through 2023. The training series contain 7, 11 and 14 annual observations, respectively. The revised and unmodified ARIMAX models, ARIMA, ETS and drift used the same targets and training-only covariate extrapolation. All 4,352 strata were retained. These are short-training stress tests, not replications of the 34-year training period used for the 2050 projections (Table S44).')
cal_method=('We also assessed an exploratory interval update for the revised 1996-origin forecasts. Within each outcome, the population-weighted 95th percentile of |g(y) − μ|/SE in 2016–2022 (horizons 20–26) determined a single scale multiplier, with a minimum of one, relative to 1.96. We multiplied the original link-scale standard errors by this fixed factor and assessed 2023 (horizon 27) separately. Forecast centers were unchanged. The 2023 errors were not used to choose factors. Because the update uses observations after 1996, its adjusted interval is not an interval that could have been issued in 1996. Dependent years and strata provide no distribution-free coverage guarantee (Table S45).')
result=(f'At the 27-year endpoint, revised-model population-weighted RMSE was {rmse} per 100,000 for deaths, DALYs, prevalence and incidence; corresponding native nominal-95% coverage was {native_cov}. Simpler benchmarks also undercovered; the revised model was not consistently best. Four mortality centers exceeded 100,000 per 100,000 at the endpoint, with 20 such revised-model rows across the full 27-year path. They were retained as extrapolation failures. Neither longer holdouts nor numerical convergence established reliable long-range prediction (Table S44).')
cal_result=(f'The interval-update multipliers were {mult} for deaths, DALYs, prevalence and incidence. On the separate 2023 endpoint, coverage became {new_cov}, while point errors were unchanged. The population-weighted mean mortality interval width rose from {f(get(widths,model="innovation_correction",outcome="Deaths")["mean_width"])} to {sci(get(widths,model="interval_update_diagnostic",outcome="Deaths")["mean_width"])} per 100,000; 285 mortality upper bounds exceeded the population bound. This indicates an unusably wide adjustment rather than successful practical calibration (Table S45).')
regional=('At the 27-year endpoint, the revised regional counts overestimated retrospective GBD totals by '+', '.join(f(x['signed_bias_pct'],1)+'%' for x in native)+' for deaths, DALYs, prevalence and incidence. None of the four regional conditional intervals contained its GBD total, under either independent stratum errors or a perfectly shared Gaussian error (Table S46). This is one regional endpoint per outcome, not an estimate of repeated regional 95% coverage.')
limits=('The added long holdouts use only 7–14 training years and overlap in their evaluation periods. The 1996 origin supplies one 27-year endpoint; its strata are dependent and all outcomes come from one retrospective GBD release. The specification was fixed before this follow-up but had been developed after earlier validation was inspected. The interval update uses later observed errors and improves pooled endpoint coverage at the cost of extreme widths; it neither repairs point forecasts nor establishes transferable 2050 calibration. No factor from Tables S30 or S45 is applied to the main 2050 projections. Those ranges remain conditional and uncalibrated for 27-year accuracy (Tables S44–S47).')

# Preserve reviewer questions verbatim; add factual evidence within existing replies.
d=Document(R/'Response_Letter.docx')
replace_prefix(d,'The revision reports the full model comparisons', 'The revision reports model comparisons and interval coverage, clarifies the exposure index, and adds long-horizon stress tests, an interval-update diagnostic and additional pollution-exposure projections. We have narrowed interpretations where the data do not identify causal attribution or reliable long-range prediction. The responses below report completed analyses and explain the remaining limitations, with section and table locations in the revised files.')
p=replace_prefix(d,'The earlier widening exercise in Tables S29–S30', 'We have now added a separate interval-update diagnostic for the revised model. '+cal_method+' '+cal_result+' The earlier widening analysis in Tables S29–S30 concerns the unmodified model. Neither set of factors is applied to the main 2050 intervals. We retain the conditional label and explicitly state that practical long-range calibration was not achieved.')
replace_prefix(d,'Abstract; Methods, conditional intervals and validation;', 'Abstract; Methods, conditional intervals and validation; Results; Discussion; Table 1 and figure legends; Tables S4–S7, S29–S30, S36–S42 and S44–S47.')
p=replace_prefix(d,'In pooled 2019–2023 evaluation,', next(p.text for p in d.paragraphs if p.text.startswith('In pooled 2019–2023 evaluation,')))
insert_after(p,method+' '+result+' Full endpoint comparisons and fit diagnostics are supplied; we have not used the new stress tests to claim universal model superiority or to select a replacement model.')
replace_prefix(d,'Thank you for asking when the projections cease', 'Thank you for asking us to test the projection horizon directly. We have added 27-, 23- and 20-year historical holdouts and an interval-update diagnostic (Tables S44–S47), in addition to the existing 1–13-year profiles. '+method)
replace_prefix(d,'There is therefore no defensible universal year', result+' '+regional)
p=replace_prefix(d,'The adjustment was developed after the initial validation', cal_method)
p=insert_after(p,cal_result)
p=insert_after(p,'The exclusion-of-China sensitivity further shows heterogeneity: the updated 2023 coverage was '+', '.join(f(get(rows('interval_update_excluding_China.csv'),outcome=o)['coverage_pct'])+'%' for o in order)+', respectively (Table S47). We therefore do not interpret pooled coverage near 95% as proof of calibration across locations.')
p=insert_after(p,'There is no universal RMSE threshold that makes a point estimate uninformative; this requires a specified decision and acceptable error. The long-horizon results support cautious conditional scenario use and show why narrow 2050 intervals cannot imply precise forecasts. '+limits)
replace_prefix(d,'Methods, Framework validation and performance assessment; Results, Model validation; Discussion, limitations;', 'Methods, Framework validation and performance assessment; Results, Model validation; Discussion, limitations; Supplementary Appendix; Tables S36–S47; full long-horizon forecasts, fit diagnostics, regional simulations and interval-update results.')
d.save(R/'Response_Letter.docx')

# Synchronized manuscript editions. Preserve native equations and prior red text.
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
    d=Document(R/name);red='marked' in name
    p=next(p for p in d.paragraphs if p.text.startswith('To describe error relative to outcome scale,'))
    p=insert_after(p,method,red);insert_after(p,cal_method,red)
    p=next(p for p in d.paragraphs if p.text.startswith('In the 2010-origin validation,'))
    p=insert_after(p,result,red);p=insert_after(p,cal_result,red);insert_after(p,regional,red)
    replace_prefix(d,'Validation covers one to five years at four origins', 'Validation includes the original five-year and 13-year windows and the additional 20–27-year short-training stress tests. '+limits+' Conditional intervals omit estimation uncertainty in the added training innovation, other parameter and input uncertainty, common GBD error, model-selection uncertainty and dependence across strata.',red)
    d.save(R/name)

d=Document(R/'Supplementary_Appendix.docx')
replace_prefix(d,'Manuscript JTD-2026-3221.', 'Manuscript JTD-2026-3221. This appendix describes the revised ARIMAX forecast, validation and scenario analyses. Tables S1–S22 use the revised main model; Tables S23–S35 preserve the original dependence, interval and candidate analyses with their scope identified; Tables S36–S43 document the preceding follow-up. Tables S44–S47 add 20–27-year short-training stress tests and an exploratory interval update.')
replace_prefix(d,'Validation covers one to five years at four origins', 'Validation includes the original five-year and 13-year windows and the additional long-horizon stress tests. '+limits)
append_section(d,'Long horizon stress tests and interval updating',[method,cal_method,
 'The analysis plan was recorded before obtaining these results. The 52,224 actual fitting operations comprise three origins × 4,352 strata × four fitted specifications. The original and revised ARIMAX forecasts share each ARIMAX fit. The five forecast variants yield 1,523,200 held-out rate predictions. For the 2003 origin, all 20 previously stored model-by-outcome five-year RMSE values were reproduced to numerical tolerance. This verifies implementation consistency, not independent predictive validity.',
 result,cal_result,regional,
 'For each outcome, the interval-update calibration set has 7,616 stratum-years (1,088 strata × seven years), and the assessment set has 1,088 strata in 2023. Population weights estimate adult-population-weighted coverage; correlated stratum-years must not be treated as independent subjects. There was no clipping of rates or intervals to make these diagnostics pass. Updated mortality upper bounds exceeded 100,000 in 285 strata, representing 7.12% of adult population weight. DALY and incidence bounds are not assessed against a one-person prevalence bound.',
 'Regional endpoint intervals reproduce the production aggregation rule: 2,000 Gaussian link-scale draws per stratum, inversion and summation of counts before quantiles. The diagnostic uses observed held-out populations as fixed assessment inputs. Independent stratum errors and a rank-one shared Gaussian error are distinct assumed sensitivities; neither estimates actual cross-stratum dependence. Random seeds and full bounds are supplied in regional_endpoint_conditional_intervals.csv.',
 'After excluding China from assessment, the original global update factors were held fixed. The updated endpoint coverage was '+', '.join(f(get(rows('interval_update_excluding_China.csv'),outcome=o)['coverage_pct'])+'%' for o in order)+'. These are sensitivity summaries, not leave-one-location-out recalibration or an independent location-level validation.',
 'ARIMAX fallbacks numbered 0, 2 and 44 at the 1996, 2000 and 2003 origins; ARIMA fallbacks numbered 0, 10 and 3. ETS and drift had no fitting fallbacks. Diagnostics and all failed extrapolations remain available. Zero fitting failures at an origin does not mean that seven annual observations support stable long-term inference.',limits])
d.save(R/'Supplementary_Appendix.docx')

# New numerical supplement. Each main table begins on a separate page.
d=base_doc(R/'Additional_Horizon_Exposure_Tables_S41-S43.docx')
para(d,'Long horizon forecast assessment','Title')
para(d,'Tables S44 to S47','Subtitle')
para(d,'Historical stress tests and a separate interval-update diagnostic for the revised ARIMAX forecast. These results do not establish calibrated 2050 prediction intervals.')
labels={'original':'Original ARIMAX','innovation_correction':'Revised ARIMAX','arima':'ARIMA','ets':'ETS','drift':'Drift'}
for j,origin in enumerate([1996,2000,2003]):
    if j:d.add_page_break()
    para(d,f'Table S44 Endpoint comparisons Training through {origin}','Heading 1')
    para(d,f'Forecast endpoint 2023; horizon {2023-origin} years; {origin-1989} annual training observations. Each outcome has 1,088 location–sex–age rates. Rate errors are per 100,000.')
    data=[]
    for o in order:
        for md in labels:
            z=get(ends,origin=origin,model=md,outcome=o)
            data.append([o,labels[md],f(z['wRMSE']),f(z['normalized_wRMSE_pct'],1),f(z['relative_absolute_error_pct'],1),f(z['signed_bias_pct'],1),f(z['coverage_pct'])])
    table(d,['Outcome','Model','wRMSE','Normalized RMSE %','Relative absolute error %','Signed bias %','Coverage %'],data,[.75,1.15,.75,.9,1,.85,.85])
    para(d,'Normalized RMSE = 100 × wRMSE / population-weighted observed mean rate. Relative absolute error and signed bias divide weighted absolute or signed rate errors by weighted observed burden. Coverage uses the native nominal 95% stratum interval. These are dependent strata and retrospective GBD targets; normalized RMSE is not a regional count percentage error.')
    para(d,'The 1996 revised mortality forecasts had four population-bound violations at the endpoint and 20 rows over the full path. All were retained. No model is best for every outcome; none of these native intervals approaches 95% endpoint coverage. The full horizon profiles, all fitting diagnostics and excluding-China sensitivity are supplied in the numerical files.')
d.add_page_break();para(d,'Table S45 Separate endpoint assessment of interval updating','Heading 1')
para(d,'Revised 1996-origin centers held fixed. Factors use only 2016–2022 errors; assessment uses 2023. This is an interval updated with later information, not an interval issued in 1996.')
data=[]
for o in order:
    n=get(ends,origin=1996,model='innovation_correction',outcome=o);u=get(updates,outcome=o);a=get(factors,outcome=o);w=get(widths,model='interval_update_diagnostic',outcome=o)
    data.append([o,f(n['coverage_pct']),f(a['multiplier'],1),f(u['coverage_pct']),sci(w['mean_width']),f(w['weighted_median_width'],1)])
table(d,['Outcome','Native coverage %','SE multiplier','Updated coverage %','Updated mean width','Updated median width'],data,[.85,1,1,1.1,1.2,1.1])
para(d,'All widths are rates per 100,000. For each outcome, the factor is max[1, Qw,0.95{|g(actual) − μ| / SE} / 1.959964], using 7,616 calibration stratum-years. The weighted empirical quantile is the first ordered score reaching 95% cumulative population weight. No 2023 endpoint score enters the factor. Forecast centers and point RMSE are unchanged.')
para(d,'The native mean mortality width was 1.99 per 100,000. Updated mortality upper limits exceeded 100,000 per 100,000 in 285 of 1,088 strata (7.12% of adult-population weight). Extremely large means reflect the exponential inverse link; median widths are also given to show skew. No clipping or trimming was performed.')
para(d,'Near-nominal pooled coverage alone does not establish useful calibration. The update uses already observed late-horizon errors and yields extreme bounds. It has no demonstrated transfer to a new 27-year forecast or a regional count interval and is not applied to the 2050 results.')
d.add_page_break();para(d,'Table S46 Regional endpoint conditional intervals','Heading 1')
para(d,'Revised model. Observed populations held fixed; 2,000 independent-stratum Gaussian simulations aggregated before quantiles. Counts are rounded independently; differences use unrounded values.')
data=[]
for origin in [1996,2000,2003]:
    for o in order:
        z=get(reg,origin=origin,model='innovation_correction',outcome=o,assumed_error_rho=0)
        data.append([str(2023-origin),o,f(z['observed_count'],0),f(z['center_count'],0),f(z['bias_pct'],1),f(z['lower'],0)+' to '+f(z['upper'],0),'Yes' if z['covers']=='TRUE' else 'No'])
table(d,['Years ahead','Outcome','Observed GBD count','Forecast center','Bias %','Native conditional interval','Contains target'],data,[.6,.8,1,1,.6,1.5,.75])
para(d,'The same diagnostic with a perfectly shared Gaussian error (ρ = 1) also failed to contain every endpoint target shown here. This imposed dependence is not an estimated correlation. Full bounds for both assumptions and both ARIMAX versions are in regional_endpoint_conditional_intervals.csv.')
para(d,'These are three overlapping historical endpoints per outcome, all evaluated in 2023, not three independent realizations of a 27-year forecast. A failure to contain the target is a diagnostic event; it does not estimate repeated regional coverage from one endpoint. None of the interval-update factors in Table S45 is used in these regional simulations.')
d.add_page_break();para(d,'Table S47 Endpoint sensitivity excluding China','Heading 1')
para(d,'1996-origin revised model, 2023 endpoint; 1,054 retained strata per outcome. The interval-update factors from Table S45 are held fixed; China is excluded from assessment only.')
data=[]
ex=rows('endpoint_metrics_excluding_China.csv');ux=rows('interval_update_excluding_China.csv')
for o in order:
    n=get(ex,origin=1996,model='innovation_correction',outcome=o);u=get(ux,outcome=o)
    data.append([o,f(n['wRMSE']),f(n['signed_bias_pct'],1),f(n['coverage_pct']),f(u['coverage_pct']),sci(u['mean_interval_width'])])
table(d,['Outcome','wRMSE','Signed bias %','Native coverage %','Updated coverage %','Updated mean width'],data,[.9,1,.85,1.05,1.1,1.35])
para(d,'Rate errors and widths are per 100,000. This prespecified assessment sensitivity shows that pooled coverage can mask geographic differences. It is not a recalibration that excludes China from fitting the multipliers, and it is not a leave-one-location-out validation.')
para(d,'Fit diagnostics: at origins 1996, 2000 and 2003, ARIMAX fallbacks were 0, 2 and 44; ARIMA fallbacks were 0, 10 and 3; ETS and drift had no fitting fallbacks. All 52,224 fits, 1,523,200 held-out predictions, failures and location-level endpoint summaries are retained.')
para(d,limits)
d.save(R/'Long_Horizon_Assessment_Tables_S44-S47.docx')

manifest={'edited_docx':['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx','Long_Horizon_Assessment_Tables_S44-S47.docx'],'tables':['S44','S45','S46','S47'],'new_analyses':['20–27 year short-training historical stress tests','2016–2022 interval update separately assessed in 2023','Regional endpoint conditional-interval diagnostics','Excluding-China assessment sensitivity'],'main_forecasts_unchanged':True}
(A/'revision_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'native_27year_coverage':native_cov,'updated_coverage':new_cov,'edited_docs':len(manifest['edited_docx'])},ensure_ascii=False))
