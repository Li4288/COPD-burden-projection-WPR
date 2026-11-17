from pathlib import Path
from copy import deepcopy
import csv,json,re
from docx import Document
from docx.shared import Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

B=Path.cwd();O=B/'output/JTD_practical_validation_20261112';R=O/'Revised_documents';A=O/'Analysis/Practical_validation'
ns={};exec((B/'tmp/strengthen_final_response.py').read_text(encoding='utf8').split('# Derive all new response numbers')[0],ns)
para,table,base_doc=ns['para'],ns['table'],ns['base_doc']
def rows(n):return list(csv.DictReader((A/n).open(encoding='utf-8-sig',newline='')))
def get(rs,**kw):return next(x for x in rs if all(x[k]==str(v) for k,v in kw.items()))
def f(v,n=2):return f'{float(v):,.{n}f}'
def color(p,red):
    for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000' if red else '000000')
def insert_after(p,t,red=False):
    e=OxmlElement('w:p');p._p.addnext(e);z=Paragraph(e,p._parent);z.style='Normal';z.paragraph_format.space_after=Pt(7);z.paragraph_format.widow_control=True;z.text=t;color(z,red);return z
def replace_prefix(d,start,text,red=False):
    pp=[p for p in d.paragraphs if p.text.startswith(start)];assert len(pp)==1,(start,len(pp));pp[0].text=text;color(pp[0],red);return pp[0]
order=['Deaths','DALYs','Prevalence','Incidence'];labels={'original':'Original ARIMAX','innovation_correction':'Revised ARIMAX','arima':'ARIMA','ets':'ETS','drift':'Drift'}
pool=rows('pooled_metrics.csv');end=rows('endpoint_metrics.csv');hor=rows('horizon_metrics.csv');ex=rows('excluding_China_metrics.csv')
evidence=json.loads((A/'evidence_summary.json').read_text())
def joined(field,n=2,suffix=''):return ', '.join(f(x[field],n)+suffix for x in evidence)
methods=('We added seven-year holdouts after training through 2002, 2009 and 2016, with 13, 20 and 27 annual training observations. Each used all 4,352 series and the same five forecast versions. For the 2009 and 2016 origins, we also constructed empirical rate intervals from signed forecast errors at the same horizon in earlier, fully completed holdouts. Within model, outcome and horizon, we used population-weighted 2.5th and 97.5th error percentiles on the fitted link scale, with equal total weight per calibration origin. Intervals retained the forecast center and were intersected with the physical rate support. Coverage, width and the 95% interval score were assessed on subsequent years; lower scores indicate better performance. The 2016 assessment uses only error information available by 2016. These exploratory comparisons do not provide guaranteed 95% coverage or calibrated regional count intervals (Tables S48–S50).')
point_result=('In the seven-year 2017–2023 window, revised-model population-weighted RMSE was '+joined('wRMSE')+' per 100,000 for deaths, DALYs, prevalence and incidence, compared with '+joined('ets_wRMSE')+' for ETS. The revised model improved on the unmodified model for all four outcomes, but ETS had lower error for all four in this window (Table S48).')
interval_result=('For the revised model in 2017–2023, prior-error intervals increased pooled population-weighted coverage from '+joined('native_coverage',2,'%')+' to '+joined('empirical_coverage',2,'%')+' for deaths, DALYs, prevalence and incidence. Mean widths rose from '+joined('native_width')+' to '+joined('empirical_width')+' per 100,000. Pooled interval scores improved by '+joined('score_improvement_pct',1,'%')+'. At year 7 alone, coverage was '+joined('endpoint_empirical_coverage',2,'%')+'; the mortality interval score worsened from '+f(evidence[0]['endpoint_native_score'])+' to '+f(evidence[0]['endpoint_empirical_score'])+'. No support intersection altered a revised-model interval in this assessment. These results show partial improvement, not reliable nominal coverage at every horizon (Tables S49–S50).')
limits=('The seven-year error intervals are a separate diagnostic and are not applied to the 2050 figures or Table 1. Two earlier origins inform the 2016 assessment; the strata remain dependent and the target is one retrospective GBD release. Earlier validation results had already been inspected. A matching 34-year training period followed by a 27-year holdout would require 61 annual observations, whereas this study has 34. The 20–27-year short-training stress tests therefore remain informative about failure under those conditions but do not reproduce the main training design. We retain 2050 as a conditional scenario endpoint and do not claim validated 27-year accuracy, calibrated 2050 intervals or a universal forecast expiry year.')
model_choice=('We retain the revised ARIMAX model as the common reference for conditional exposure and SDI scenarios because it preserves those study predictors and improves on the unmodified specification overall. This is a choice for scenario comparison, not the winner of a general forecasting competition. The earlier development rule selected ETS, and ETS also had lower RMSE for all four outcomes in the added 2017–2023 window. The 2019–2023 ranking was different, with lower revised-model RMSE than ARIMA and ETS for all four outcomes but lower drift errors for deaths and DALYs. We therefore report alternative-model projections alongside the reference, assign it no preferential probability or accuracy for 2050, and do not interpret its exposure coefficients or scenario contrasts as causal intervention effects.')

def reply(d,key,paragraphs,changes,insert_tables=None):
    pp=d.paragraphs;i=next(i for i,p in enumerate(pp) if p.text.startswith(key+':'))
    response=next(p for p in pp[i+1:] if p.text=='Response')
    change=next(p for p in pp[pp.index(response)+1:] if p.text=='Changes in the manuscript') if False else None
    change=response._p.getnext()
    while change is not None and ''.join(change.xpath('.//w:t/text()'))!='Changes in the manuscript':change=change.getnext()
    assert change is not None,key
    el=response._p.getnext()
    while el is not change:
        nxt=el.getnext();el.getparent().remove(el);el=nxt
    for j,text in enumerate(paragraphs):
        p=para(d,text);change.addprevious(p._p)
        if insert_tables and j in insert_tables:
            headers,data,widths=insert_tables[j];t=table(d,headers,data,widths);change.addprevious(t._tbl)
            # The table helper creates an empty tail paragraph; it carries no text.
    nxt=change.getnext()
    while nxt is not None and not ''.join(nxt.xpath('.//w:t/text()')).strip():nxt=nxt.getnext()
    assert nxt is not None
    p=Paragraph(nxt,d._body);p.text=changes;color(p,False)

d=Document(R/'Response_Letter.docx')
replace_prefix(d,'The revision reports model comparisons and interval coverage,','The revision reports model comparisons and interval coverage, clarifies the exposure index, and adds seven-year validation, prior-error interval diagnostics, long-horizon stress tests and pollution-exposure sensitivities. We retain the study structure and 2050 scenario endpoint, while making the limits of model choice and long-range accuracy explicit. The responses below give the completed analyses and remaining limitations, with section and table locations in the revised files.')
reply(d,'Comment 6',[
 'Thank you for identifying the uncertainty missing from our original interpretation. Future ranges are now labeled nominal 95% conditional model prediction intervals. They hold fitted coefficients, the added training innovation, GBD estimates, population and future SDI/exposure paths fixed; they are not comprehensive uncertainty intervals.',
 'We report empirical coverage rather than relying on this label. Revised-model native coverage in 2019–2023 was 68.9%, 73.8%, 76.9% and 77.5% for deaths, DALYs, prevalence and incidence; coverage across 2011–2023 was 32.9%, 38.8%, 11.5% and 15.3%. These values are below 95% and are disclosed in the manuscript.',
 'We added a separate assessment of intervals based on errors from earlier, completed forecasts. For forecasts issued at the 2016 origin, all interval-construction errors came from the 2002 and 2009 origins and ended by 2016. We used the same model, outcome and horizon, population weights within each earlier origin and equal total weights across origins. No 2017–2023 error was used to construct these intervals (Tables S48–S50).',
 interval_result,
 'The earlier 27-year update in Table S45 used errors observed in 2016–2022 after the original 1996 forecast. Its near-95% pooled endpoint coverage came with extreme widths, including a mean mortality width of 1.99e+26 per 100,000. It was neither an interval issuable in 1996 nor a practically successful calibration. The new prior-error analysis is a different, shorter-horizon diagnostic; neither adjustment is transferred to 2050.',
 'Regional conditional ranges still aggregate simulated stratum counts before taking quantiles. Assumed cross-stratum error correlations of 0, 0.5 and 1 are sensitivities, not estimated dependence. The empirical marginal rate intervals are not summed to manufacture a regional 95% interval. We retain the conditional label and explicitly state that practical 27-year calibration remains unestablished.'
], 'Abstract; Methods, conditional intervals and validation; Results; Discussion; Table 1 and figure legends; Tables S4–S7, S29–S30 and S36–S50.')

old5=[['Deaths','31.49','16.59','18.19','22.95','15.69'],['DALYs','408.19','196.18','213.05','262.57','191.38'],['Prevalence','428.15','218.91','342.49','284.76','265.28'],['Incidence','19.46','15.59','17.07','20.83','17.53']]
new7=[[o]+[f(get(pool,origin=2016,outcome=o,model=md,method='native_conditional')['wRMSE']) for md in labels] for o in order]
reply(d,'Comment 8',[
 'Thank you for asking us to compare additional benchmarks and assess calibration. We report the original and revised ARIMAX forecasts, ARIMA, ETS, drift and a restricted Foreman-style mortality comparator, using matched targets, strata and population weights.',
 'The revised forecast adds the final training-year one-step innovation once on the fitted link scale. ARIMA already conditions on historical errors, so this is an empirical model modification, not correction of a demonstrated coding error. It was developed after earlier validation had been inspected and remains exploratory.',
 'Pooled 2019–2023 population-weighted RMSE per 100,000 (Table S5):',
 'The revised model had lower error than the original, ARIMA and ETS for all four outcomes in this window, while drift remained better for deaths and DALYs. Across four five-year origins, 14 of 16 outcome comparisons improved over the original; pooled 13-year improvements were smaller (Tables S36–S40).',
 'We added three seven-year windows with cutoffs in 2002, 2009 and 2016. Pooled 2017–2023 population-weighted RMSE per 100,000 (Table S48):',
 'In this seven-year window, ETS had lower error than the revised model for all four outcomes; drift had the lowest errors for deaths and DALYs among these five versions. We report this ranking alongside the favorable five-year result. No candidates, strata or outcomes were removed on the basis of their scores.',
 'We assessed coverage, width and interval score as well as RMSE. Prior-error intervals improved pooled revised-model coverage in 2017–2023 to '+joined('empirical_coverage',2,'%')+', but endpoint coverage and mortality interval score did not establish reliable calibration (Tables S49–S50). The 20–27-year stress tests also showed substantial errors and extrapolation failures (Tables S44–S47).',
 'The restricted Foreman-style mortality comparator had wRMSE 19.23 in 2019–2023 and 93.28 in 2011–2023, versus 16.59 and 85.34 for the revised model. Its five-year coverage was higher, 80.6% versus 68.9%. It omits parts of the full GBD system and is not a reproduction of official GBD forecasting; we make no claim of superiority over that approach (Table S17).',
 model_choice,
 'All comparisons are exploratory historical evaluations using a retrospective GBD release. Overlap with already inspected years prevents describing them as an untouched confirmatory test.'
], 'Methods, forecasting specification and validation; Results, Model validation and sensitivity analyses; Discussion; Tables S4–S8, S16–S22 and S31–S50; complete candidate forecasts and diagnostics.',{2:(['Outcome','Original','Revised','ARIMA','ETS','Drift'],old5,[.95,1.08,1.08,1.08,1.08,1.08]),4:(['Outcome','Original','Revised','ARIMA','ETS','Drift'],new7,[.95,1.08,1.08,1.08,1.08,1.08])})

reply(d,'Question 3',[
 'Thank you for asking us to test the forecast horizon directly. We now report errors by horizon in the original 1–13-year assessment, three added seven-year windows and the 20–27-year short-training stress tests (Tables S41–S50). We retain 2050 as a conditional scenario endpoint and have removed any implication that it is supported by a validated 27-year accuracy guarantee.',
 'Normalized wRMSE is 100 times population-weighted rate RMSE divided by the population-weighted mean held-out rate. It summarizes stratum-rate errors, not a regional count percentage error. At year 7 of the 2016-origin assessment, it was '+', '.join(f(get(end,origin=2016,model='innovation_correction',outcome=o,method='native_conditional')['normalized_wRMSE_pct'],1)+'%' for o in order)+' for deaths, DALYs, prevalence and incidence. Full annual profiles show how error develops rather than treating one pooled score as evidence for every horizon (Tables S48–S50).',
 'In the 2010-origin assessment, normalized wRMSE first exceeded the descriptive 20% reference in year 2 for deaths and DALYs, year 8 for prevalence and year 9 for incidence, remaining above it through year 13. These 10%, 20% and 30% references were chosen for description during revision, not validated clinical or planning thresholds. There is no universal RMSE at which a point estimate becomes uninformative; that depends on the decision and acceptable error (Tables S41–S42).',
 'The new prior-error interval assessment uses only earlier, fully completed seven-year holdouts to construct intervals for subsequent years. '+interval_result,
 'The 1996-origin 27-year endpoint had revised-model wRMSE 504.67, 3,895.42, 2,517.15 and 199.51 per 100,000, and native coverage of 0.75%, 0.29%, 0.08% and 0.05%. Four endpoint mortality centers exceeded the population bound; these failures were retained. Regional totals were overestimated by 101.0%, 89.0%, 27.1% and 32.0%, and no regional conditional interval contained its target under either independent or perfectly shared Gaussian stratum errors (Tables S44–S46).',
 'The later-error 27-year interval update in Table S45 reached near-95% pooled endpoint coverage only with unusably wide bounds; it did not improve point forecasts. The shorter-horizon prior-error method avoids multiplying very small model standard errors by extreme factors, but its remaining undercoverage and worse year-7 mortality interval score also prevent a claim of full calibration.',
 limits,
 'Accordingly, the study compares conditional trajectories and their sensitivity to model and input assumptions. We do not present 2050 as a uniquely most likely forecast, recommend using its narrow conditional ranges as complete planning uncertainty, or claim a validated useful horizon of 27 years.'
], 'Methods, Framework validation and performance assessment; Results, Model validation; Discussion, limitations; Tables S36–S50; full historical predictions, prior-error quantiles, interval scores and location summaries.')

replace_prefix(d,'Tables S23–S30 retain the original unmodified-model dependence', 'Tables S23–S30 retain the original unmodified-model dependence and interval analyses; S31–S35 report all original candidates; S36–S40 report the revised-model assessment; S41–S43 add horizon profiles and pollution-exposure projections; S44–S47 report long-horizon stress tests and the later-error interval update. Tables S48–S50 add seven-year model comparisons and intervals constructed from earlier completed forecast errors. The supplementary figure document contains S1–S17. Sparse-data locations remain excluded before displayed rankings and separate future counts remain suppressed.')
d.save(R/'Response_Letter.docx')

for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
    d=Document(R/name);red='marked' in name
    p=next(p for p in d.paragraphs if p.text.startswith('We also assessed an exploratory interval update'))
    insert_after(p,methods,red)
    p=next(p for p in d.paragraphs if p.text.startswith('At the 27-year endpoint, the revised regional counts'))
    p=insert_after(p,point_result,red);insert_after(p,interval_result,red)
    replace_prefix(d,'We use the revised model as the common reference for conditional exposure and SDI scenarios',model_choice,red)
    p=next(p for p in d.paragraphs if p.text.startswith('Validation includes the original five-year and 13-year windows'))
    insert_after(p,limits,red)
    # Highlight the central accuracy limitation without changing the study endpoint.
    p=next(p for p in d.paragraphs if p.text.startswith('Conclusions:'))
    p.text='Conclusions: Absolute burden increased across evaluated model specifications, with magnitudes sensitive to model and input assumptions. The estimates are conditional scenarios; historical comparisons did not establish consistent model superiority or reliable 27-year accuracy. Exposure scenarios and historical period comparisons do not identify causal effects.';color(p,red)
    major={'Abstract','Introduction','Methods','Results','Discussion','References','Figure legends'}
    for p in d.paragraphs:
        for br in p._p.xpath('.//w:br[@w:type="page"]'):br.getparent().remove(br)
        p.paragraph_format.page_break_before=p.text in major and p.text!='Abstract'
    d.save(R/name)

d=Document(R/'Supplementary_Appendix.docx')
p=next(p for p in d.paragraphs if p.text.startswith('Manuscript JTD-2026-3221.'));p.text+=' Tables S48–S50 add seven-year model comparisons and prior-error interval diagnostics.'
d.add_page_break();para(d,'Seven year forecasts and intervals from earlier errors','Heading 1')
for t in [methods,
 'For each calibration origin, model, outcome and horizon, weights sum to one across the 1,088 location–sex–age strata; earlier origins receive equal total weight. The weighted quantile is the first ordered error reaching the stated cumulative weight. If e = g(y) − mu, lower and upper bounds are g inverse of [mu + min(Q0.025(e), 0)] and [mu + max(Q0.975(e), 0)]. Centers are unchanged. The observed populations used to construct errors and weights end no later than the assessment origin. Future assessment populations are used only to summarize performance.',
 'Intervals are intersected with nonnegative rate support and, only for mortality and prevalence, the upper bound of 100,000 per 100,000. Forecast centers are not clipped or omitted. Raw bounds, adjusted bounds, invalid centers, invalid intervals and support adjustments are retained. No revised-model interval was altered by the support intersection in the 2017–2023 assessment. Incidence and DALY rates are not constrained by the one-person prevalence bound.',
 'The interval score for a nominal central 95% interval [L, U] is (U − L) + 40 max(L − y, 0) + 40 max(y − U, 0). We compute its population-weighted mean on the rate scale. Lower scores reward narrower intervals and penalize failures to cover. Neither this score nor pooled coverage guarantees conditional calibration by location, sex, age or horizon.',
 point_result,interval_result,
 'At the 2009 origin, prior-error intervals use the completed 2002–2009 holdout only; at the 2016 origin, they use the completed 2002–2009 and 2009–2016 holdouts. Thus, the assessment periods are 2010–2016 and 2017–2023. The forecasts were specified before this new computation, but some years had already been inspected in earlier model evaluations. This is exploratory historical assessment, not an untouched confirmatory test or a distribution-free conformal guarantee.',
 'The new pipeline completed 52,224 fits and 456,960 held-out prediction rows across three origins, all 4,352 series and five forecast versions. Two ARIMAX versions share each fit. The full CSV and RDS files give all model, outcome, horizon and location results, fit failures and an assessment excluding China with the global prior-error quantiles held fixed. Excluding China at assessment does not constitute leave-one-location-out interval construction.',
 model_choice,limits]:para(d,t)
d.save(R/'Supplementary_Appendix.docx')

d=base_doc(R/'Long_Horizon_Assessment_Tables_S44-S47.docx')
para(d,'Seven year forecasting and prior error intervals','Title');para(d,'Tables S48 to S50','Subtitle')
para(d,'Added historical comparisons retain every model and stratum. These results supplement the 2050 conditional scenario analysis and do not establish calibrated 27-year prediction intervals.')
for j,origin in enumerate([2002,2009,2016]):
    if j:d.add_page_break()
    para(d,f'Table S48 Seven year comparisons Training through {origin}','Heading 1')
    para(d,f'Assessment years {origin+1}–{origin+7}; {origin-1989} annual training observations. Each outcome includes 1,088 strata per year and 7,616 stratum-years. Native intervals below are intersected with physical rate support; raw bounds are retained in the numerical data.')
    data=[]
    for o in order:
        for md in labels:
            z=get(pool,origin=origin,model=md,outcome=o,method='native_conditional')
            data.append([o,labels[md],f(z['wRMSE']),f(z['normalized_wRMSE_pct'],1),f(z['signed_bias_pct'],1),f(z['coverage_pct']),f(z['interval_score'])])
    table(d,['Outcome','Model','wRMSE','Normalized RMSE %','Signed bias %','Coverage %','Interval score'],data,[.8,1.2,.8,.9,.8,.9,.95])
    para(d,'Errors, widths and interval scores use rates per 100,000. Normalized RMSE = 100 × population-weighted RMSE / population-weighted observed mean rate. Signed bias divides the weighted signed rate error by weighted observed burden; it is a separate measure from normalized RMSE. All years and strata remain in the analysis.')
    para(d,'In 2017–2023, the revised ARIMAX model improved on the original for every outcome, while ETS had lower RMSE for all four outcomes. Drift had the lowest RMSE for deaths and DALYs among these five versions. Window-dependent rankings do not establish universal superiority. Earlier all-candidate selection results remain in Tables S31–S35.')
d.add_page_break();para(d,'Table S49 Prior error intervals for the revised model','Heading 1')
para(d,'2016-origin assessment. Interval construction uses only 2002- and 2009-origin forecast errors whose complete seven-year holdouts ended by 2016. N denotes the native conditional interval; E denotes the empirical prior-error interval. Forecast centers and RMSE are identical between the two.')
for title,rs in [('Pooled years 2017 to 2023',pool),('Year 7 alone 2023',end)]:
    para(d,title,'Heading 2');data=[]
    for o in order:
        n=get(rs,origin=2016,model='innovation_correction',outcome=o,method='native_conditional');e=get(rs,origin=2016,model='innovation_correction',outcome=o,method='prior_empirical_error')
        data.append([o,f(n['coverage_pct']),f(e['coverage_pct']),f(n['mean_width']),f(e['mean_width']),f(n['interval_score']),f(e['interval_score'])])
    table(d,['Outcome','Coverage N %','Coverage E %','Mean width N','Mean width E','Score N','Score E'],data,[.85,.85,.85,1,1,.9,.9])
para(d,'The population-weighted interval score is (U − L) + 40 max(L − y, 0) + 40 max(y − U, 0); lower is better. Widths and scores are rates per 100,000. Pooled scores improved for all outcomes, but the year-7 mortality score worsened and its coverage remained 81.55%. Pooled improvement is not proof of reliable coverage at every horizon.')
para(d,'The empirical method uses signed linked-scale error quantiles rather than multiplying the model standard error. Each historical origin receives equal total weight, with population weights within origin. Bounds retain the center and are intersected with physical support; no revised-model bound changed under this rule in the 2017–2023 assessment. No new intervals are transferred to Table 1 or the 2050 figures.')
d.add_page_break();para(d,'Table S50 Revised model coverage by forecast horizon','Heading 1')
para(d,'2016-origin forecasts assessed in 2017–2023. Empirical intervals use the same prior-error rule as Table S49. Normalized RMSE is a stratum-rate error measure, not a regional percentage count error.')
data=[]
for o in order:
    for h in range(1,8):
        n=get(hor,origin=2016,model='innovation_correction',outcome=o,method='native_conditional',horizon=h);e=get(hor,origin=2016,model='innovation_correction',outcome=o,method='prior_empirical_error',horizon=h)
        data.append([o,str(h),f(n['normalized_wRMSE_pct'],1),f(n['coverage_pct']),f(e['coverage_pct']),f(e['mean_width']),f(e['interval_score'])])
table(d,['Outcome','Years ahead','Normalized RMSE %','Native coverage %','Empirical coverage %','Empirical mean width','Empirical score'],data,[.8,.6,.9,1,1,1.05,1])
para(d,'Coverage and scores vary by horizon. At year 7, empirical coverage remained below 95% for all four outcomes. Dependent strata and two historical calibration origins provide no guaranteed nominal coverage. Lower scores favor a narrower interval that still covers well; they do not validate 2050 accuracy.')
d.add_page_break();para(d,'Table S50 Assessment sensitivity excluding China','Heading 1')
para(d,'Continuation. The global prior-error quantiles remain fixed; China is removed from assessment only. Values pool 2017–2023. Each outcome retains 1,054 strata and 7,378 stratum-years.')
data=[]
for o in order:
    n=get(ex,origin=2016,model='innovation_correction',outcome=o,method='native_conditional');e=get(ex,origin=2016,model='innovation_correction',outcome=o,method='prior_empirical_error')
    data.append([o,f(n['wRMSE']),f(n['coverage_pct']),f(e['coverage_pct']),f(e['mean_width']),f(e['interval_score'])])
table(d,['Outcome','wRMSE','Native coverage %','Empirical coverage %','Empirical mean width','Empirical score'],data,[.9,1,1.1,1.1,1.15,1.1])
para(d,'This is an assessment sensitivity, not leave-one-location-out calibration. Location-specific coverage and all five models are supplied in the numerical files. Pooled coverage can mask geographic differences; the excluding-China prevalence coverage is '+f(get(ex,origin=2016,model='innovation_correction',outcome='Prevalence',method='prior_empirical_error')['coverage_pct'])+'%.')
para(d,limits)
d.save(R/'Seven_Year_Validation_Tables_S48-S50.docx')
manifest={'edited_docx':['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx','Seven_Year_Validation_Tables_S48-S50.docx'],'tables':['S48','S49','S50'],'primary_endpoint':2050,'main_forecasts_unchanged':True,'no_claim_of_complete_calibration':True}
(A/'revision_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('Updated five DOCX; retained 2050 main forecasts.')
