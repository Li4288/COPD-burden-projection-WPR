from pathlib import Path
import json,datetime,hashlib
B=Path.cwd();O=B/'output/JTD_practical_validation_20261112';A=O/'Analysis/Practical_validation';A.mkdir(parents=True,exist_ok=True)
plan={
 'created_before_new_results_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'purpose':'Test seven-year forecasts and empirical error intervals without selecting a preferred result or claiming 27-year calibration.',
 'source_package':'JTD_long_horizon_validation_20261110',
 'origins':[2002,2009,2016], 'training_start':1990, 'horizons':list(range(1,8)),
 'outcomes':['Deaths','DALYs','Prevalence','Incidence'], 'all_series':4352,
 'models':['original','innovation_correction','arima','ets','drift'],
 'fit_rules':'Reuse unchanged fit_one and training-only covariate extrapolation from previous package; original and innovation-adjusted ARIMAX share one fit. No model modifications or fitted tuning parameters.',
 'primary_assessment':'2016 origin, all seven years 2017-2023. Additional 2009 origin assessment uses 2002 errors only.',
 'empirical_intervals':'Within model, outcome and horizon, use signed linked-scale forecast errors from earlier origins whose full seven-year holdouts ended at or before the assessed origin. Weighted empirical 2.5th and 97.5th percentiles, equal total weight per calibration origin and population weights within each. Intervals are mu+min(q025,0) and mu+max(q975,0), inverse-linked. Centers stay unchanged. Use no Gaussian SE scaling. Intersect intervals with the physical rate support (lower bound zero; upper 100000 only for deaths and prevalence); report support adjustments and any invalid centers, without clipping centers.',
 'weights':'Prior-error interval construction uses historical populations no later than the forecast origin. Assessment populations weight metrics only.',
 'metrics':['wRMSE','normalized_wRMSE_pct','signed_bias_pct','weighted_coverage_pct','mean_interval_width','width_relative_to_observed_mean_pct','95pct_interval_score','normalized_interval_score_pct'],
 'diagnostics':['all strata retained','finite rates and bounds','rates beyond population','fallback counts','location-level coverage','assessment excluding China using fixed global error quantiles','separate error center bias and interval width'],
 'comparisons':'Compare all models using unchanged windows and weights. No model selected using 2017-2023 outcomes. Preserve previous all-model selection rule which chose ETS on three earlier five-year origins. Summarize model-choice tradeoffs instead of declaring universal superiority.',
 'potential_future':'No replacement of main forecasts in this experiment. Seven-year intervals can inform a 2030-oriented revision if justified, but are not transferred to 2050. Future intervals for any model require the corresponding refit through 2023.',
 'limits':'All outcomes come from one retrospective GBD release. Prior model comparisons have already been inspected, some assessment years overlap previously used windows. This is exploratory historical evaluation, not untouched validation, preregistration or distribution-free conformal inference. Two prior origins cannot establish transportable nominal coverage. Population weights do not turn dependent strata into independent subjects.',
}
(A/'analysis_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf8')
print(str(A))
