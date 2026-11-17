from pathlib import Path
from copy import deepcopy
import json,shutil,sys
import pandas as pd
from docx import Document

B=Path.cwd();A=B/'output/JTD_model_selection_20261110'
OUT=B/'output/JTD_model_selection_revision_20261110'
D=OUT/'Revised_documents';D.mkdir(parents=True,exist_ok=True)
OLD=B/'output/JTD_full_revision_20261110'
for p in (OLD/'Revised_documents').glob('*.docx'):shutil.copy2(p,D/p.name)
env={'__name__':'selection_revision_helpers'}
exec(compile((B/'tmp/full_revision/build_full_revision.py').read_text(encoding='utf8'),'revision_helpers','exec'),env)
env['OUT']=OUT;env['DOC']=D
labels=json.loads((A/'model_labels.json').read_text())
scores=pd.read_csv(A/'all_scores.csv');selected=pd.read_csv(A/'selected_models.csv')
ranking=pd.read_csv(A/'selection_ranking.csv');ratios=pd.read_csv(A/'paired_cluster_rmse_ratios.csv')
future=pd.read_csv(A/'regional_2050_comparison.csv');influence=pd.read_csv(A/'leave_one_location_out_ratios.csv')
results=json.loads((A/'evidence_summary.json').read_text())
order=['Deaths','DALYs','Prevalence','Incidence']

def result_sentences():
 lines=[]
 for o in order:
  a=next(a for a in results if a['outcome']==o);m=a['selected_covariate']
  lines.append(f'For {o.lower()}, the selected covariate specification was {labels[m].lower()}. Its 2019–2023 population-weighted RMSE was {a[m]:.2f} per 100,000, compared with {a["original"]:.2f} for the original model, {a["arima"]:.2f} for ARIMA, {a["ets"]:.2f} for ETS and {a["drift"]:.2f} for drift.')
 return lines
method=('We added an exploratory model-selection analysis using three five-year development windows: 2004–2008, 2009–2013 and 2014–2018, with training ending in 2003, 2008 and 2013. All 32 locations, both sexes and 17 age groups were retained for every outcome. The fixed list contained 14 specifications retaining the exposure index and SDI, plus four benchmarks. Candidate changes covered the last training innovation, damped covariate trends, a 15-year training window, fixed ARIMA(0,1,0) errors, ridge regression of first differences and equal-weight combinations with drift. Each outcome selected one index-containing specification by the mean of its development-window population-weighted rate RMSE divided by drift RMSE. We also selected across all 18 models using the same rule, allowing ARIMA, ETS, drift or SDI alone to be preferred. All covariate projections and corrections used training data only. We then evaluated the selected specifications in 2019–2023 without changing the candidate list or selection rule. This extension followed inspection of earlier 2019–2023 results and is therefore exploratory. Tables S31–S35 report development scores, final errors, paired location-cluster bootstrap comparisons, location influence and endpoint sensitivity.')
selection_text=' '.join(result_sentences())
innovation_values=[]
for o in order:
 a=scores[(scores.origin==2018)&(scores.outcome==o)].set_index('model')
 innovation_values.append(f'{a.loc["innovation_correction","wRMSE"]:.2f} for {o.lower()}')
innovation_text=('The prespecified diagnostic candidate adding the final training innovation reduced 2019–2023 population-weighted RMSE to '+', '.join(innovation_values)+'. Its errors were lower than ARIMA and ETS for all four outcomes, although drift remained better for deaths and DALYs. This candidate was not selected by the earlier development windows. We report its improvement as a window-specific exploratory finding, not as evidence that the original uncorrected model is best or that the correction is consistently superior (Table S32).')
scope=('The original exposure-index model remains the reference for the specified exposure and SDI scenarios. That choice serves the conditional question of how the same fitted relationship behaves under different inputs; it does not designate the model as the most accurate forecast of future realized burden. We report the development-selected alternatives alongside it and interpret endpoint differences as model sensitivity. All candidate specifications and the full benchmark results are retained, including unsuccessful changes. The original model is therefore not selected on the claim that it minimizes retrospective RMSE, and its scenario coefficients are not interpreted as causal intervention effects.')
longterm=('The additional comparison evaluates horizons of one to five years. Lower errors over those years do not establish accuracy or interval coverage at 27 years. We retain the original 2010-origin analysis through 2023 and the native interval audit. The paired location-cluster bootstrap intervals describe variation across the 32 study locations and do not remove prior inspection, serial dependence, common GBD modeling error or model-selection uncertainty. No short-horizon error estimate is treated as calibration of the 2050 endpoint.')
fut_lines=[]
for o in order:
 sub=future[future.outcome==o]
 original=float(sub[sub.model=='original'].iloc[0].number)
 models=selected[selected.outcome==o].model.unique()
 vals=[float(sub[sub.model==m].iloc[0].number) for m in models]
 fut_lines.append(f'{o}: {min(vals)/1e6:.3f}–{max(vals)/1e6:.3f} million under the development-selected alternatives versus {original/1e6:.3f} million under the original conditional model.')
fut_text=' '.join(fut_lines)+' All development-selected alternatives still projected higher absolute counts in 2050 than in 2023, although their magnitudes differed substantially. This supports the direction of increasing service demand across these specifications, rather than the precision of a single endpoint estimate.'

# Preserve the main conditional projection, but make the rationale and competing
# accuracy-oriented estimates explicit in all linked documents.
env['changes'][26]=('We projected COPD mortality, DALYs, prevalence and incidence among adults aged 15 years and older in the 32 included locations for 2024–2050. A regression with ARIMA errors incorporated an empirical exposure index and SDI (20). Earlier burden-forecasting studies provide context for combining demographic and risk trajectories (18,19). The reference specification addresses conditional exposure and SDI scenarios within one fitted relationship. We separately evaluate forecasting accuracy using simpler benchmarks and development-selected alternatives; the reference is not designated the best forecast of realized burden on the basis of RMSE.')
env['extra'][48].extend([('Exploratory selection of forecasting specifications','Heading 2'),(method,None)])
env['extra'][68].extend([('Exploratory model selection and endpoint sensitivity','Heading 2'),(selection_text,None),(innovation_text,None),(fut_text+' The full comparisons are in Tables S31–S35.',None)])
env['extra'][71].extend([(scope,None),(longterm,None)])
env['changes'][79]=('Across the original five forecasting specifications, absolute COPD counts increased through 2050 and population composition was the largest positive contributor. The new development-selected alternatives provide an additional check of forecast magnitude. The original exposure-index specification serves conditional scenario comparisons and is not claimed to minimize prediction error. Model choice, input assumptions and interval undercoverage limit precise long-range forecasts. Neither the scenario contrasts nor the historical period comparisons identify causal effects of risk reduction, development or COVID-19, and the 2050 endpoint has not been validated at a 27-year horizon.')
env['replies']['C8']=[
 'Thank you for asking us to strengthen the model comparison. We have added a model-selection analysis, rather than relying on the original three-model table to justify the reference specification.',
 'We retained ARIMA, ETS, drift and SDI-only benchmarks, as well as the restricted Foreman-style mortality comparison already reported in Table S17. The additional analysis compared a fixed set of 14 covariate specifications with four benchmarks using the same 32 locations, strata, outcomes and population weights. Selection used only the three five-year windows ending in 2008, 2013 and 2018. The selected specifications were then evaluated in 2019–2023 without retuning. Because the earlier results for that period were already known, we describe this extension as exploratory (Tables S31–S32).',
 *result_sentences(),
 innovation_text,
 'We also provide descriptive paired location-cluster bootstrap intervals for RMSE ratios and repeat the comparison after leaving out each location in turn (Tables S33–S34). All candidate results are supplied. An improved or combined specification is named separately and is not described as the original model.',
 scope,
 'The projected 2050 totals under the development-selected alternatives are reported beside the original totals in Table S35. '+fut_text,
 'The existing benchmark coverage results remain reported in Tables S5, S17, S19 and S29. Point-error optimization does not resolve the native interval undercoverage, and we do not claim calibrated intervals for the new candidates or a validated 27-year forecast.'
]
env['replies']['Q3']=[
 'Thank you for asking what forecast horizon our validation supports. We now distinguish the choice of a forecasting specification from its supported prediction horizon.',
 'The additional selection analysis uses three earlier five-year windows ending by 2018. Its subsequent 2019–2023 comparison reports errors at each of horizons one to five and over all five years for all 32 locations. The full horizon scores accompany Tables S31–S32. This analysis was added after the earlier evaluation results had been examined and is exploratory.',
 selection_text,
 innovation_text,
 'The original 2010-origin analysis evaluates horizons one to 13 and remains reported in Tables S4 and S29. These historical test periods overlap and are not independent replications. Native 95% interval coverage remains below nominal; the exploratory short-horizon widening exercise in Table S30 has not been applied to 2050.',
 scope,
 longterm
]
env['locators']['C8']=['Methods, Exploratory selection of forecasting specifications; Results, Exploratory model selection and endpoint sensitivity; Discussion; Tables S17–S22, S29–S30 and S31–S35.']
env['locators']['Q3']=['Methods and Results, exploratory model selection; Discussion, reference-model purpose and forecast horizon; Tables S4–S7, S29–S30 and S31–S35; complete horizon scores in the numerical attachment.']
env['build_manuscript'](False);env['build_manuscript'](True);env['build_letter']()

appendix=Document(D/'Supplementary_Appendix.docx')
env['page'](appendix,'Exploratory selection of forecasting specifications')
env['addp'](appendix,method)
for txt in [
 'The original, unmodified model was independently matched to its stored 2018-origin predictions before scoring. The first floating-point implementation was corrected to use the same risk-index summation as the original code; the discarded computation did not inform candidate selection. The complete final prediction matrix contains 1,566,720 rows: 4,352 series, four origins, 18 models and five years. Missing or difficult strata were not removed.',
 'The ridge candidates regress first differences of the linked rate on standardized first differences of SDI and log exposure index. Drift is unpenalized; covariate coefficients receive fixed ridge penalties 1, 10 or 100. Predictions start at the last observed training rate on the link scale. Full-history and 15-year versions are compared. These candidates use a 0.9 damped trend for the projected covariates. They are modified forecasting specifications, not the original automatic ARIMAX model.',
 'The additional innovation correction adds only the final training innovation to the original linked forecast. This diagnostic does not reproduce an unavailable historical author script. The equal-weight combinations average linked forecasts and are labeled as ensembles. The 15-year automatic model extrapolates covariates from the same 15-year training window. Fixed ARIMA(0,1,0) candidates use the original covariate path, with and without drift. All unsuccessful fits retain the explicit drift fallback.',
 'For each outcome and model, the selection score is the arithmetic mean of its population-weighted RMSE divided by the corresponding drift RMSE across the three development origins. We selected both within the 14 covariate candidates and across all 18 models. We did not select the lowest final-period error after viewing the new final scores. The candidate list and scoring rule were written before the new computation; the earlier final-period scores were already known.',
 'The location bootstrap uses 5,000 paired resamples of the 32 locations with seed 20261110, retaining all ages, sexes and five years in each sampled location. We report percentile intervals for the selected-to-benchmark RMSE ratio. These intervals are descriptive and do not adjust for the exploratory choice of analysis. The leave-one-location-out assessment recalculates the same final-period metric after omitting each location, without changing the selected model.',
 selection_text,innovation_text,scope,fut_text,longterm]:env['addp'](appendix,txt)
env['normalize'](appendix);appendix.save(D/'Supplementary_Appendix.docx')

doc=env['newdoc']('Additional model selection tables')
env['addp'](doc,'Supplement to manuscript JTD-2026-3221')
env['addp'](doc,'Tables S31–S35 report the exploratory extension of model selection. The original conditional exposure and SDI model is retained as the scenario reference; the selected alternatives are evaluated separately. All rates and RMSE values are per 100,000 adults.')
for oi,o in enumerate(order):
 env['page'](doc,'Table S31 Development selection '+o)
 env['addp'](doc,'Mean of candidate/drift population-weighted RMSE ratios across five-year windows ending in 2008, 2013 and 2018. Lower is better. Selection does not use the newly computed 2019–2023 score. The extension followed earlier inspection of that period and is exploratory.')
 a=ranking[ranking.outcome==o].sort_values('selection_score')
 rows=[]
 for _,r in a.iterrows():
  scopes=selected[(selected.outcome==o)&(selected.model==r.model)].scope.tolist()
  rows.append([labels[r.model],f'{r.selection_score:.3f}',', '.join('covariate set' if s=='covariate_candidates' else 'all models' for s in scopes) or '—'])
 env['table'](doc,['Model','Selection score','Selected within'],rows,[3.6,1,1.9])
for o in order:
 env['page'](doc,'Table S32 Final evaluation '+o)
 env['addp'](doc,'Training through 2018 and evaluation in 2019–2023. Each row uses the same 5,440 stratum-year observations. These are pooled five-year errors. Selection used earlier windows; the final period was not an untouched confirmatory test.')
 a=scores[(scores.origin==2018)&(scores.outcome==o)].sort_values('wRMSE')
 rows=[[labels[r.model],f'{r.wRMSE:.2f}',f'{r.RMSE:.2f}',f'{r.wMAE:.2f}'] for _,r in a.iterrows()]
 env['table'](doc,['Model','Weighted RMSE','Unweighted RMSE','Weighted MAE'],rows,[3.2,1.1,1.1,1.1])
env['page'](doc,'Table S33 Paired location bootstrap comparisons')
env['addp'](doc,'Selected covariate candidate divided by comparator RMSE in 2019–2023. Ratios below one favor the selected candidate. Percentile intervals use 5,000 paired location-cluster resamples and are descriptive, without adjustment for prior inspection or model selection.')
for o in order:
 a=ratios[(ratios.outcome==o)&(ratios.scope=='covariate_candidates')]
 env['addh'](doc,o+' selected '+labels[a.iloc[0].selected_model])
 rows=[[labels[r.benchmark],f'{r.ratio:.3f}',f'{r.lower:.3f} to {r.upper:.3f}'] for _,r in a.iterrows()]
 env['table'](doc,['Comparator','RMSE ratio','Descriptive 95% interval'],rows,[3.2,1.2,2.1])
env['page'](doc,'Table S33 Diagnostic innovation correction')
env['addp'](doc,'This candidate was fixed before the new computation but was not chosen by the earlier development windows. Its final-period improvement is an exploratory diagnostic. Ratios below one favor the corrected candidate. Intervals use the same paired location-cluster resamples; they do not establish confirmatory superiority.')
rows=[]
for o in order:
 for _,r in ratios[(ratios.outcome==o)&(ratios.scope=='diagnostic_innovation')&(ratios.benchmark.isin(['arima','ets','drift']))].iterrows():
  rows.append([o,labels[r.benchmark],f'{r.ratio:.3f}',f'{r.lower:.3f} to {r.upper:.3f}'])
env['table'](doc,['Outcome','Comparator','RMSE ratio','Descriptive 95% interval'],rows,[1.1,2.2,1,2.2])
env['page'](doc,'Table S34 Influence of individual locations')
env['addp'](doc,'Range of selected-covariate/comparator RMSE ratios after leaving out each of the 32 locations in turn. No location is omitted in the main comparison; the selected candidate remains fixed. Values below one favor the selected candidate.')
rows=[]
for o in order:
 for m in ['original','arima','ets','drift','sdi']:
  a=influence[(influence.outcome==o)&(influence.benchmark==m)]
  rows.append([o,labels[m],f'{a.ratio.min():.3f} to {a.ratio.max():.3f}'])
env['table'](doc,['Outcome','Comparator','Range of RMSE ratios'],rows,[1.1,3.1,2.3])
env['page'](doc,'Table S35 Sensitivity of the 2050 totals')
env['addp'](doc,'Millions of deaths, DALYs or cases. All specifications use the same population projection and adult strata. Selection uses earlier five-year windows. This table compares model centers and does not supply calibrated prediction intervals or identify causal effects. Individual sparse-location counts are not displayed.')
rows=[]
for o in order:
 for _,r in future[future.outcome==o].iterrows():
  sc=selected[(selected.outcome==o)&(selected.model==r.model)].scope.tolist()
  role='Original scenario reference' if r.model=='original' else '/'.join('Selected covariate' if s=='covariate_candidates' else 'Selected all models' for s in sc)
  rows.append([o,labels[r.model],f'{r.number/1e6:.3f}',f'{r.percent_difference:+.1f}%',role])
env['table'](doc,['Outcome','Model','2050 millions','vs original','Role'],rows,[.8,2.2,.8,.8,1.9])
env['normalize'](doc);doc.save(D/'Additional_Model_Selection_Tables_S31-S35.docx')
(OUT/'model_selection_text.json').write_text(json.dumps({'methods':method,'results':selection_text,'scope':scope,'future':fut_text,'horizon':longterm},indent=2),encoding='utf8')
print('Created five revised documents in',D)
