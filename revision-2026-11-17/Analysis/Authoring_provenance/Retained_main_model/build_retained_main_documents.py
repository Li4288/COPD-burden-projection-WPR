from pathlib import Path
from copy import deepcopy
import csv,json,hashlib,re,shutil
from docx import Document
from docx.shared import Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

B=Path.cwd();OLD=B/'output/JTD_submission_workup_20261112/Review_package'
O=B/'output/JTD_retained_main_model_20261112/Review_package';R=O/'Revised_documents'
E=B/'output/JTD_monotone_exposure_assessment_20261112'
assert not O.exists(),'Use a new output version; existing review files are preserved.'
shutil.copytree(OLD,O)
for name in ['submission_workup_validation.json','visual_review_record.json','SHA256SUMS.txt']:
    p=O/name
    if p.exists():p.rename(O/('before_direction_sensitivity_'+name))
EA=O/'Analysis/Exposure_constraint';EA.mkdir()
for p in E.iterdir():
    if p.is_file() and p.name not in {'workers.log','smoke_results.rds','SHA256SUMS.txt'}:shutil.copy2(p,EA/p.name)
for name in ['run_assessment.R','summarize_assessment.R']:
    p=EA/name;s=p.read_text(encoding='utf8')
    s=s.replace("normalizePath('output/JTD_submission_workup_20261112/Review_package/Analysis',winslash='/')","normalizePath('.',winslash='/')")
    s=s.replace("normalizePath('output/JTD_monotone_exposure_assessment_20261112',winslash='/')","normalizePath('Exposure_constraint',winslash='/')")
    s=s.replace("outfile='output/JTD_monotone_exposure_assessment_20261112/workers.log'","outfile='Exposure_constraint/workers.log'")
    p.write_text(s,encoding='utf8')
(EA/'RUN_FROM_ANALYSIS.md').write_text('Run from the parent Analysis directory:\n\nRscript Exposure_constraint/run_assessment.R\nRscript Exposure_constraint/summarize_assessment.R\n\nThese paths are relocated from the standalone experiment; statistical operations are unchanged. The review package contains all required input and archived benchmark files. Use a fresh Exposure_constraint/cache directory if changing the statistical code. Native intervals are conditional and not calibrated for 2050. The primary model is unchanged.\n',encoding='utf8')

ns={};exec((B/'tmp/strengthen_final_response.py').read_text(encoding='utf8').split('# Derive all new response numbers')[0],ns)
para,table,base_doc=ns['para'],ns['table'],ns['base_doc']
def rows(n):return list(csv.DictReader((E/n).open(encoding='utf-8-sig',newline='')))
metrics=rows('RMSE_change_vs_current.csv');coef=rows('coefficient_weighted_summary.csv')
counts=rows('reference_counts_change_2050.csv');contrasts=rows('scenario_contrasts_2050.csv')
bench=rows('all_benchmark_metrics.csv')
def pick(a,**kw):return next(x for x in a if all(str(x[k])==str(v) for k,v in kw.items()))
def mil(x):return f'{float(x)/1e6:,.3f}'
def fmt(x,n=2):return f'{float(x):,.{n}f}'
def col(p,red=False):
    for run in p.runs:run.font.color.rgb=RGBColor.from_string('C00000' if red else '000000')
def after(p,t,red=False):
    el=OxmlElement('w:p');p._p.addnext(el);q=Paragraph(el,p._parent);q.style='Normal'
    q.text=t;q.paragraph_format.space_after=Pt(7);q.paragraph_format.widow_control=True;col(q,red);return q
def replace(d,start,t,red=False):
    pp=[p for p in d.paragraphs if p.text.startswith(start)];assert len(pp)==1,(start,len(pp));pp[0].text=t;col(pp[0],red);return pp[0]
def reply_bounds(d,key):
    pp=d.paragraphs;i=next(i for i,p in enumerate(pp) if p.text.startswith(key+':'))
    response=next(p for p in pp[i+1:] if p.text=='Response');end=response._p.getnext()
    while end is not None and ''.join(end.xpath('.//w:t/text()'))!='Changes in the manuscript':end=end.getnext()
    assert end is not None;return response,end
def append_reply(d,key,texts):
    _,end=reply_bounds(d,key)
    for t in texts:end.addprevious(para(d,t)._p)
def replace_reply(d,key,texts,changes):
    response,end=reply_bounds(d,key);el=response._p.getnext()
    while el is not end:nxt=el.getnext();el.getparent().remove(el);el=nxt
    for t in texts:end.addprevious(para(d,t)._p)
    nxt=end.getnext()
    while nxt is not None and not ''.join(nxt.xpath('.//w:t/text()')).strip():nxt=nxt.getnext()
    p=Paragraph(nxt,d._body);p.text=changes;col(p)
def add_change(d,key,t):
    _,end=reply_bounds(d,key);el=end.getnext()
    while el is not None and not ''.join(el.xpath('.//w:t/text()')).strip():el=el.getnext()
    p=Paragraph(el,d._body);p.text=p.text.rstrip('.')+'; '+t;col(p)

method=('We added an exploratory sensitivity imposing a nonnegative exposure-index coefficient. An original fit with a nonnegative coefficient was retained. If its coefficient was negative, we set that term to zero and re-estimated the remaining parameters with the same selected ARIMA order and mean or drift specification. This was a boundary refit, not a new global search over constrained ARIMA models. We applied each fit’s own final training innovation once. Boundary-fit failures used an explicit exposure-free drift fallback and remained in the analysis. SDI coefficients were unrestricted. We assessed all 4,352 series after training through 2010, 2016, 2018 and 2023, using the same targets, covariate projection rules and population weights. The future sensitivity used the main UN medium population path and seven covariate paths. Earlier validation outcomes had already been inspected, so this assessment remains exploratory (Tables S53–S56).')
direction=('With SDI and population held fixed, no exposure-only decrease raised a forecast in the nonnegative-coefficient candidate across all strata and future years. In the primary model, lowering exposure alone increased regional 2050 deaths by 9.46% relative to its reference; the candidate gave a 5.69% decrease relative to its own reference. The candidate’s reference death total was 2.487 million, 2.83% above the primary 2.419 million. Its other reference totals changed by −0.32% for DALYs, −0.40% for prevalence and −1.62% for incidence. These are contrasts between model specifications and covariate assumptions, not attributable effects (Tables S55–S56).')
tradeoff=('The candidate lowered RMSE in four of the 12 outcome-by-window comparisons. In 2019–2023, RMSE increased by 1.2%, 0.4%, 6.9% and 3.0% for deaths, DALYs, prevalence and incidence, respectively. In 2017–2023, the corresponding changes were +2.3%, +1.1%, +3.7% and −5.9%. In 2011–2023 they were −6.2%, −6.2%, +4.2% and −0.3%. For the 2023-origin mortality fits, 355 of 1,088 exposure coefficients were zero, representing 63.23% of the corresponding population weight. Across the four origins, 187 boundary refits failed and used the stated drift fallback. All candidate future centers were finite, nonnegative and within the stated death/prevalence bounds (Tables S53–S55).')
selection=('We retained the revised ARIMAX specification as the primary model for comparing conditional exposure and SDI trajectories, with population projections used to obtain counts. It estimates historical associations without imposing a coefficient direction. The univariate ETS benchmark used here forecasts the outcome history and does not directly accept the specified exposure and SDI paths. Its stronger performance in some windows remains relevant to predictive uncertainty. We report all benchmark rankings and alternative-model projections, and make no claim that the primary model minimizes general forecasting error or has preferential accuracy in 2050.')
constraint_limit=('The direction restriction tests an additional modeling assumption. It removes reverse exposure-only responses, but a zero coefficient also removes that stratum’s exposure response. Because accuracy did not improve consistently, we report this candidate as a sensitivity and retain the primary specification. Neither specification identifies causal intervention effects. For prevalence, changes in incidence, survival and ascertainment further limit a simple causal interpretation of the coefficient. The primary model’s reverse responses therefore remain a limitation; they are not evidence that reducing harmful exposure increases COPD burden.')

d=Document(R/'Response_Letter.docx')
replace(d,'The revision clarifies the exposure index,','The revision retains the revised ARIMAX specification as the primary conditional scenario model. We clarify why this model serves the exposure and SDI comparisons, report all benchmark results, and add a sensitivity that restricts the exposure coefficient to be nonnegative. We have revised the interpretation wherever the evidence does not support causal attribution, consistent predictive superiority or calibrated long-range uncertainty. Each response identifies the analyses completed and any remaining limits.')
append_reply(d,'Comment 3',[
    'We also examined whether a nonnegative exposure coefficient changes the scenario interpretation. The primary model can predict a higher burden under a lower exposure path because it estimates unconstrained historical associations. The added boundary-refit sensitivity removes that reverse exposure-only response at fixed SDI and population, but does not estimate a joint PAF, interaction effect or national attribution bias (Tables S53–S56). We have kept these predictive and causal questions separate.'
]);add_change(d,'Comment 3','direction-restriction sensitivity in Tables S53–S56.')
append_reply(d,'Comment 4',[
    'To clarify the scenario direction, we additionally refitted negative exposure coefficients at the zero boundary while re-estimating the other parameters. Merely lowering exposure under the primary model increased regional 2050 deaths by 9.46%; the constrained candidate gave a 5.69% decrease, each relative to its own reference and with SDI and population fixed. The candidate’s reference total was 2.487 million rather than 2.419 million (Tables S53–S56).',
    'This sensitivity shows that the reverse response comes from the fitted association, not from counting the exposure index twice in the reconstruction. The nonnegative candidate did not consistently improve held-out error. We therefore retain the primary conditional scenario specification, report the direction sensitivity, and do not interpret either set of contrasts as causal benefits or harms of reducing exposure.'
]);add_change(d,'Comment 4','Methods, Results and Discussion; Tables S53–S56.')
replace(d,'We retain the revised ARIMAX model as the common reference for conditional exposure and SDI scenarios',selection)
append_reply(d,'Comment 8',[
    'We also tested whether a nonnegative exposure coefficient would improve the model while preventing reverse exposure-only responses. The candidate used the same selected ARIMA orders, training-only covariates and final-innovation procedure, with negative exposure terms refitted at zero. It lowered RMSE in four of 12 comparisons; all four five-year errors increased, by 1.2%–6.9%. The seven-year ranking still favored ETS over the candidate for all four outcomes (Table S53). This gives no consistent accuracy basis for replacing the primary model with that candidate.',
    'We retain the full candidate results, including zero exposure coefficients, 187 boundary-fit failures with drift fallbacks and the effects on future counts. The choice of the primary model is tied to the stated conditional scenario objective and the full comparison, rather than a claim that it won every validation. The added sensitivity does not resolve the primary model’s counterintuitive exposure responses or the long-horizon calibration limits (Tables S53–S56).'
]);add_change(d,'Comment 8','additional model-structure sensitivity in Tables S53–S56.')
append_reply(d,'Question 2',[
    'The new nonnegative-coefficient sensitivity addresses the direction of predictive exposure responses only. It cannot turn SEV correlations into individual joint-exposure probabilities or provide the requested corrected national PAFs. Those causal estimates and their absolute bias directions remain unavailable from our inputs (Tables S53–S56).'
]);add_change(d,'Question 2','Tables S53–S56 clarify the separate predictive direction question.')
append_reply(d,'Question 3',[
    'We retain the primary ARIMAX model and 2050 endpoint to compare how specified future covariate and population assumptions affect the projected burden. The added coefficient-direction sensitivity provides another check on model dependence: its regional 2050 reference death total changed by +2.83%, while its held-out errors improved in only four of 12 comparisons (Tables S53–S56). These results quantify an additional source of uncertainty; they do not validate a 27-year horizon. The discussion therefore treats 2050 as a conditional comparison endpoint and calls for updating the projections as new data become available.'
]);add_change(d,'Question 3','model-dependence sensitivity in Tables S53–S56.')
for key in ['Comment 20','Question 7']:
    append_reply(d,key,[
        'A separate direction-restriction sensitivity under the main UN medium population path is now reported in Tables S53–S56. It prevents exposure-only decreases from raising predictions at fixed SDI, but changes the fitted reference and does not consistently lower validation error. It does not replace the primary model, the 45 crossed combinations, or the missing harmonized SSP-specific exposure and SDI inputs.'
    ]);add_change(d,key,'Tables S53–S56 report the separate direction-restriction sensitivity.')
append_reply(d,'Comment 23',[
    'The new coefficient-direction sensitivity is supplied with source code, all 1,862,656 candidate forecast rows, fit diagnostics, unchanged benchmark scores and 13 numerical checks in Analysis/Exposure_constraint. Both current-model means and standard errors reproduce the archived reference exactly before the constraint is assessed. These review attachments extend the preceding local code candidate; a public release containing the complete revision and a DOI remains pending.'
]);add_change(d,'Comment 23','Analysis/Exposure_constraint source, predictions, diagnostics and checks.')
append_reply(d,'Comment 24',[]) if any(p.text.startswith('Comment 24:') for p in d.paragraphs) else None
# Update existing supplement inventory without changing the reviewer text.
for p in d.paragraphs:
    if p.text.startswith('Tables S23–S30 retain the original unmodified-model dependence'):
        p.text=p.text.replace('The supplementary figure document contains','Tables S53–S56 report the nonnegative exposure-coefficient sensitivity while the primary model is retained. The supplementary figure document contains')
    if p.text.startswith('Main figure legends; Supplementary Appendix; Figures S1–S17; Tables S1–S52'):
        p.text=p.text.replace('Tables S1–S52','Tables S1–S56').replace('and S51–S52 documents','S51–S52 and S53–S56 documents')
d.save(R/'Response_Letter.docx')

for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
    d=Document(R/name);red='marked' in name
    p=next(p for p in d.paragraphs if p.text.startswith('This study aims to project COPD mortality'))
    p.text=p.text.replace('This study aims to project COPD mortality, DALYs, prevalence, and incidence across 32 selected locations in the WPR from 2024 to 2050.','This study compares conditional projections of COPD mortality, DALYs, prevalence and incidence across 32 selected locations in the WPR from 2024 to 2050 under specified exposure, SDI and population assumptions.')
    p.text=p.text.replace('this study aims to provide evidence to support targeted COPD prevention, chronic disease management, and long-term health-system planning in the WPR.','this study describes possible future service demands and the sensitivity of those projections to modeling assumptions in the WPR.')
    col(p,red)
    p=next(p for p in d.paragraphs if p.text.startswith('We calculated all ten pairwise ecological correlations'))
    after(p,method,red)
    p=next(p for p in d.paragraphs if p.text=='Sensitivity of future projections')
    p=after(p,direction,red);after(p,tradeoff,red)
    replace(d,'We retain the revised ARIMAX model as the common reference for conditional exposure and SDI scenarios',selection,red)
    p=next(p for p in d.paragraphs if p.text==selection);after(p,constraint_limit,red)
    p=next(p for p in d.paragraphs if p.text.startswith('Data Sharing Statement:'))
    p.text=p.text.replace('The revised candidate has not yet been published as a tagged public release with a DOI.','The added direction-restriction source, forecasts and diagnostics accompany the review package. A public release containing the complete revision and a DOI remains pending.');col(p,red)
    for b in list(d.element.body.xpath('.//w:br[@w:type="page"] | .//w:pageBreakBefore')):b.getparent().remove(b)
    for el in list(d.element.body):
        if el.tag==qn('w:p') and not el.xpath('.//w:t | .//m:oMath | .//w:drawing | .//w:pict'):el.getparent().remove(el)
    d.save(R/name)

d=Document(R/'Supplementary_Appendix.docx')
replace(d,'Manuscript JTD-2026-3221.','Manuscript JTD-2026-3221. This appendix describes the primary revised ARIMAX specification and its validation and sensitivity analyses. Tables S1–S22 use that main model. Tables S23–S35 retain the earlier dependence, interval and model-selection analyses with their scope identified. Tables S36–S43 document the preceding follow-up, S44–S47 report long-horizon stress tests, S48–S50 report seven-year comparisons, and S51–S52 report crossed population, SDI and exposure assumptions. Tables S53–S56 add a nonnegative exposure-coefficient sensitivity. This candidate does not replace the primary model.')
replace(d,'We retain the revised ARIMAX model as the common reference for conditional exposure and SDI scenarios',selection)
para(d,'Nonnegative exposure coefficient sensitivity','Heading 1');para(d,method);para(d,direction);para(d,tradeoff);para(d,constraint_limit)
para(d,'For the log and logit links used here, the inverse link is increasing. A nonnegative coefficient on the exposure index therefore prevents a lower index from increasing the forecast when the fitted error path, innovation offset, SDI and population are held fixed. In boundary fits the exposure term is omitted, making its coefficient exactly zero while re-estimating the other parameters. This guarantees weak model monotonicity under that assumption; it does not require a strictly lower burden or identify a causal effect. Changes over calendar time can still reflect population growth, aging and other predictors.')
para(d,'The analysis retains all 17,408 original fits and any boundary refits across four cutoffs, with 1,862,656 forecast rows across both versions. The baseline means and standard errors reproduce the stored forecasts exactly. Thirteen numerical checks assess unique rows, complete future populations, coefficient signs, fixed SDI in exposure-only comparisons, and agreement between scenario differences and fitted covariate contributions. The largest discrepancy in that last check was 1.60 × 10⁻¹⁴ on the fitted link scale. No forecast center was clipped. The native conditional intervals omit uncertainty from estimating parameters, choosing the model or imposing the boundary and have not been calibrated for 2050.')
para(d,'The separate files give every reference and scenario count, coefficient and fallback, and all benchmark errors. For comparisons with the constrained candidate, Table S53 retains ETS and drift; the numerical attachment also retains ARIMA and the unmodified ARIMAX. Table S54 shows how many coefficients are zero and the associated population weights, Table S55 gives reference-count changes, and Table S56 separates exposure-only from combined exposure/SDI contrasts. Each model’s percentage contrast uses its own reference count. The constrained sensitivity uses UN medium population and does not recompute all 45 SSP-population combinations.')
for b in list(d.element.body.xpath('.//w:br[@w:type="page"] | .//w:pageBreakBefore')):b.getparent().remove(b)
for el in list(d.element.body):
    if el.tag==qn('w:p') and not el.xpath('.//w:t | .//m:oMath | .//w:drawing | .//w:pict'):el.getparent().remove(el)
d.save(R/'Supplementary_Appendix.docx')

d=base_doc(R/'Crossed_Sensitivity_Tables_S51-S52.docx')
para(d,'Exposure coefficient direction sensitivity','Title')
para(d,'Tables S53–S56 assess an exploratory nonnegative exposure-coefficient candidate while retaining the current revised ARIMAX as the primary model. An admissible fit is retained; a negative exposure term is refitted at zero with the same selected ARIMA structure. The analysis re-estimates other parameters and retains failures. It does not identify causal effects or calibrated 2050 uncertainty.')
para(d,'Table S53 Forecast error by validation window','Heading 1')
data=[]
for origin,label in [('2018','5-year\n2019–2023'),('2016','7-year\n2017–2023'),('2010','13-year\n2011–2023')]:
    for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
        m=pick(metrics,origin=origin,outcome=outcome);e=pick(bench,origin=origin,outcome=outcome,model='ets');dr=pick(bench,origin=origin,outcome=outcome,model='drift')
        data.append([label,outcome,fmt(m['baseline']),fmt(m['nonnegative_exposure']),fmt(e['wRMSE']),fmt(dr['wRMSE']),f"{float(m['change_pct']):+.1f}"])
table(d,['Window','Outcome','Primary ARIMAX','Restricted candidate','ETS','Drift','RMSE change %'],data,[.78,.88,.95,1.02,.91,.91,.90])
para(d,'Values are population-weighted rate RMSE per 100,000 using the same held-out targets, strata and weights. The change is candidate versus primary ARIMAX; negative values indicate lower error. Each outcome has 1,088 strata per year. The candidate improved four of 12 comparisons. All four five-year errors increased. ARIMA and unmodified ARIMAX are also retained in the numerical attachment; no benchmark was removed. Earlier validation years had already been inspected, so these are exploratory comparisons.')

d.add_page_break();para(d,'Table S54 Coefficients and fitting diagnostics','Heading 1')
para(d,'The first table describes fits trained through 2023 for future projections. Population percentages use each outcome’s own 2023 source denominators. Zero coefficients mean that the stratum has no modeled exposure response.')
data=[]
for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
    a=pick(coef,origin='2023',outcome=outcome,model='baseline');b=pick(coef,origin='2023',outcome=outcome,model='nonnegative_exposure')
    data.append([outcome,a['negative_n'],fmt(a['negative_population_pct']),b['zero_n'],fmt(b['zero_population_pct']),b['boundary_failures']])
table(d,['Outcome','Primary negative n','Negative population %','Candidate zero n','Zero population %','Boundary failures'],data,[.95,1.02,1.13,1.02,1.15,1.08])
para(d,'Each outcome has 1,088 fits. The candidate includes original fits with nonnegative coefficients, zero-boundary refits and declared exposure-free drift fallbacks. Original fallbacks and originally absent or zero coefficients can also contribute to zero-coefficient counts. A zero boundary is an assumption-based refit, not an estimated positive exposure effect.')
data=[]
for origin,label in [('2010','13-year validation'),('2016','7-year validation'),('2018','5-year validation'),('2023','Future scenarios')]:
    a=[x for x in coef if x['origin']==origin and x['model']=='nonnegative_exposure']
    data.append([origin,label,str(sum(int(x['fits']) for x in a)),str(sum(int(x['boundary_refits']) for x in a)),str(sum(int(x['boundary_failures']) for x in a)),str(sum(int(x['original_fallbacks']) for x in a))])
table(d,['Training cutoff','Assessment','Original fits','Boundary refits','Boundary failures','Original fallbacks'],data,[.9,1.3,1.0,1.0,1.1,1.15])
para(d,'Across cutoffs there were 17,408 original fits and 187 boundary failures. Failures were retained using a random walk with drift. Full original warnings and boundary errors are supplied. Native conditional intervals do not include parameter or constraint-selection uncertainty. This sensitivity does not establish causal validity or 2050 interval calibration.')

d.add_page_break();para(d,'Table S55 Reference counts in 2050','Heading 1')
para(d,'Both specifications use their fitted reference covariate paths and the same UN medium population assumptions. Counts are in millions. These are fixed-model conditional projections; no preferential accuracy is assigned to either specification.')
data=[]
for scope,label in [('32 locations','32 locations'),('China','China')]:
    for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
        a=pick(counts,scope=scope,outcome=outcome)
        data.append([label,outcome,mil(a['baseline']),mil(a['nonnegative_exposure']),f"{float(a['change_pct']):+.2f}"])
table(d,['Scope','Outcome','Primary ARIMAX','Restricted candidate','Change %'],data,[1.15,1.1,1.35,1.4,1.35])
para(d,'Changing the exposure-coefficient rule also re-estimates the remaining parameters and training innovation; the differences cannot be attributed to one exposure. All candidate future centers were finite and nonnegative, and death and prevalence rates stayed within 100,000 per 100,000. Those checks do not establish long-range accuracy. The primary model, original main figures and Table 1 values are retained.')

d.add_page_break();para(d,'Table S56 Exposure scenario direction in 2050','Heading 1')
para(d,'Values are percentage changes in 32-location counts relative to each model’s own reference scenario. Exposure-only comparisons hold SDI and population fixed. The combined path lowers exposure and accelerates SDI. The candidate’s reference changes under refitting, as shown in Table S55.')
data=[]
for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
    a=pick(contrasts,scope='32 locations',outcome=outcome,model='baseline',scenario='exposure_only_lower')
    b=pick(contrasts,scope='32 locations',outcome=outcome,model='nonnegative_exposure',scenario='exposure_only_lower')
    c=pick(contrasts,scope='32 locations',outcome=outcome,model='nonnegative_exposure',scenario='lower_exposure')
    data.append([outcome,f"{float(a['change_pct']):+.2f}",f"{float(b['change_pct']):+.2f}",f"{float(c['change_pct']):+.2f}"])
table(d,['Outcome','Primary lower exposure only %','Candidate lower exposure only %','Candidate lower exposure and faster SDI %'],data,[1.0,1.7,1.7,1.95])
para(d,'Across all 29,376 stratum-years per outcome, a lower exposure index never raised the candidate forecast at fixed SDI and population. Higher exposure never lowered it. The candidate permits an unchanged prediction when the exposure coefficient is zero. This check compares scenarios at the same future year; it does not imply that burden falls over calendar time despite population growth or aging.')
para(d,'SDI coefficients remain unrestricted. Consequently, combined exposure and SDI changes are not guaranteed to preserve the exposure-only ordering in every stratum. Imposing an exposure direction does not identify an intervention effect. Prevalence also depends on survival, mortality and ascertainment, which this single-equation regression does not separate. The primary model’s reverse responses remain visible as an interpretation limit; they are not evidence that reducing exposure causes harm.')
para(d,'The numerical attachment preserves all 1,862,656 prediction rows across both versions, every fitted coefficient and fallback, and all seven future covariate paths. Thirteen numerical checks passed, including exact archived baseline reproduction and scenario differences matching fitted covariate contributions to within 1.60 × 10⁻¹⁴ on the link scale. The sensitivity uses the main UN medium population path and does not supply harmonized SSP-specific exposure paths.')
d.save(R/'Exposure_Direction_Tables_S53-S56.docx')

notes='''# 保留现有主模型的本轮返修说明

本版保留现有修订ARIMAX主模型、2050年主结果、原Table 1和主图。新增非负暴露系数候选仅作为敏感性分析，表S53—S56与其他补充表一并提供。返修信仍完整保留31条原审稿问题，并同步更新正文清稿、标红稿和补充说明。

回复的依据是条件情景研究目的：主模型用于输入明确的暴露和SDI路径，人口用于转成数量。ETS、ARIMA及漂移基准的好结果全部保留，不能宣称主模型全面最优。约束候选在12项比较中只有4项RMSE更低；不能以方向更符合预期为由声称准确性更高。

主模型中“单独降低暴露反而预测更多死亡”的现象仍然存在。非负约束候选消除了这个模型方向问题，但没有替换主模型，所以不能在回复中写成“主模型已解决反向响应”。本版明确量化这一局限，并报告约束后的结果、零系数和失败回退。

国家四风险因果联合PAF及绝对归因偏差方向、完全协调的SSP路径、2050年区间校准、精确地理边界等现有缺口仍在。补充分析不等于这些要求已全部满足。公开代码DOI仍待完成；新约束分析的源代码和结果已随本评审包提供，公开发布应包含本轮新增脚本。

这是在保留主模型前提下尽量完整且与证据一致的回复，不是编辑或审稿人接受的保证。请按期刊系统类别上传正文、回复及图表；不要将整个含作者分析资料的工作包作为正文附件。渲染图像仅用于内部检查，交付Word没有评估水印。
'''
(O/'先读我_保留主模型与回复边界.md').write_text(notes,encoding='utf8')
with (O/'Analysis/RUN_ANALYSES.md').open('a',encoding='utf8') as f:f.write('\n\n## Nonnegative exposure coefficient sensitivity\n\nRun `Rscript Exposure_constraint/run_assessment.R` then `Rscript Exposure_constraint/summarize_assessment.R` from Analysis. Source paths have been relocated without statistical changes. This candidate does not replace the primary model; see Tables S53–S56 and the recorded exploratory plan.\n')
prov=O/'Analysis/Authoring_provenance/Retained_main_model';prov.mkdir(parents=True)
shutil.copy2(Path(__file__),prov/Path(__file__).name)
print('Five documents updated; existing primary numerical outputs preserved.')
