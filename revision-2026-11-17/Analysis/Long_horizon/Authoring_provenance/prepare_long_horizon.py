from pathlib import Path
import shutil, json

b=Path.cwd()
old=b/'output/JTD_review_response_strengthened_20261110'
out=b/'output/JTD_long_horizon_validation_20261110'
assert not out.exists(), 'Preserve prior and current packages'
shutil.copytree(old,out)
for n in ['SHA256SUMS.txt','final_document_validation.json','visual_review_record.json']:
    p=out/n
    if p.exists(): p.rename(p.with_name('previous_pass_'+n))
a=out/'Analysis/Long_horizon'
a.mkdir()
plan={
    'purpose':'Assess long-horizon point error and interval coverage; exploratory recalibration with a separate final-year assessment',
    'data_release':'Retrospective GBD 2023, annual 1990 through 2023',
    'origins':[1996,2000,2003],
    'horizons':[27,23,20],
    'training_year_counts':[7,11,14],
    'series':4352,
    'models':['original','innovation_correction','arima','ets','drift'],
    'forecast_inputs':'Training years only for outcome fits, covariate extrapolation and final innovation',
    'metric_weights':'Held-out population, used for assessment only',
    'recalibration':{
        'model':'innovation_correction', 'origin':1996,
        'calibration_years':list(range(2016,2023)), 'calibration_horizons':list(range(20,27)),
        'assessment_year':2023, 'assessment_horizon':27,
        'rule':'For each outcome, c=max(1,weighted_quantile(abs(link(actual)-mu)/se,0.95)/qnorm(0.975)); hold centers fixed and replace se by c*se',
        'quantile':'First score at which cumulative normalized population weight is at least 0.95',
        'selection':'No tuning, model selection or main-forecast replacement based on these diagnostics',
        'scope':'Exploratory temporal interval-update diagnostic. Earlier calibration years are later than the 1996 forecast origin; the adjusted interval is not a forecast issued in 1996. Correlated strata and years do not provide distribution-free coverage guarantees.'
    },
    'limitations':['Only seven annual training observations at the 27-year origin','Historical years share one retrospective GBD release','Main specification was chosen after previous validation inspection','One observed 27-year endpoint, with dependent strata, is not repeated independent 27-year validation','No automatic transfer of recalibration factors to 2050 or regional count intervals'],
    'saved_before_results':True
}
(a/'analysis_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf8')
print(out)
