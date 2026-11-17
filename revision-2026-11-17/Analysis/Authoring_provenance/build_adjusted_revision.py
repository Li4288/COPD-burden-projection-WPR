from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile
import json,re,shutil
import pandas as pd
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

B=Path.cwd();A=B/'output/JTD_innovation_followup_20261110'
OUT=B/'output/JTD_adjusted_model_revision_20261110';D=OUT/'Revised_documents';D.mkdir(exist_ok=True)
W=OUT/'Analysis/Working';OLD=B/'output/JTD_model_selection_revision_20261110'
F=OUT/'Figures';F.mkdir(exist_ok=True)
S=W/'Supplement_32';SPARSE={'American Samoa','Cook Islands','Marshall Islands','Nauru','Niue','Northern Mariana Islands','Palau','Tokelau','Tuvalu'}

prefix=(B/'output/JTD_model_selection_20261110/code/build_revision.py').read_text(encoding='utf8').split("\nenv['build_manuscript'](False)")[0]
prefix=prefix.replace("OUT=B/'output/JTD_model_selection_revision_20261110'","OUT=B/'output/JTD_adjusted_model_revision_20261110'")
ns={'__name__':'adjusted_helpers'};exec(compile(prefix,'selection_helpers','exec'),ns);env=ns['env'];env['DOC']=D;env['OUT']=OUT
order=['Deaths','DALYs','Prevalence','Incidence'];human={'Deaths':'deaths','DALYs':'DALYs','Prevalence':'prevalent cases','Incidence':'incident cases'}
read=lambda f:pd.read_csv(f)
t1=read(W/'Table1_data.csv');reg=t1[t1.location=='Study aggregate'].set_index('outcome');china=t1[t1.location=='China'].set_index('outcome')
native=read(A/'holdout_metrics.csv');main=read(A/'main_metrics.csv');horiz=read(A/'main_horizon_metrics.csv');bench=read(A/'benchmarks_2018.csv')
fullbench=read(A/'benchmarks_full_horizon.csv');bfirst=read(A/'benchmarks_first_five.csv')
future=read(A/'regional_2050.csv');diag=read(A/'diagnostics.csv');periods=read(W/'regional_periods.csv');sex=read(W/'sex_reweight.csv').set_index('outcome')
dep=read(W/'decomposition.csv').set_index('outcome');sdi=read(S/'derived/SDI_only_2050.csv');sc=read(S/'derived/scenario_aggregate.csv').set_index('outcome')
ssp=read(W/'SSP_population_sensitivity.csv');sexpi=read(W/'dependence_and_sex_contrasts.csv')
abl=read(A/'sdi_adjusted_validation.csv');ablf=read(A/'sdi_adjusted_2050.csv').set_index('outcome')
allfive=read(B/'output/JTD_model_selection_20261110/all_scores.csv')
def n(o,origin=2018,model='innovation_correction',window='all'):
 return native[(native.outcome==o)&(native.origin==origin)&(native.model==model)&(native.window==window)].iloc[0]
def m(o,origin=2018):return main[(main.outcome==o)&(main.origin==origin)].iloc[0]
def b(o,model):return bench[(bench.outcome==o)&(bench.model==model)].iloc[0]
def path(o,scenario,scope='32 locations'):
 return sdi[(sdi.outcome==o)&(sdi.scenario==scenario)&(sdi.scope==scope)].iloc[0]
def future_n(o,scenario,model='innovation_correction'):
 return future[(future.outcome==o)&(future.scenario==scenario)&(future.model==model)].iloc[0].number
def annual(o,period='2023–2030'):return periods[(periods.outcome==o)&(periods.period==period)].iloc[0].annual
def sex_interval(metric):return sexpi[(sexpi.outcome=='Deaths')&(sexpi.rho==0)&(sexpi.metric==metric)].iloc[0]
def sp(scope):
 a=ssp[(ssp.outcome=='Deaths')&(ssp.scope==scope)]['count'];return a.min()/1e6,a.max()/1e6

formula='ĝ(yₜ₊ₕ) = ĝ₀(yₜ₊ₕ) + êₜ'
method=('The revised ARIMAX forecast adds the final training-year one-step innovation to the original forecast on its fitted link scale. This same fixed offset is applied at every future horizon and to every covariate scenario within a stratum. It is estimated using training data only; no held-out outcome is used. The exposure index, SDI paths, automatic ARIMA fitting and drift fallback are otherwise unchanged. The original ARIMA forecast already accounts for historical errors, so this additional offset is an empirical model modification, not a necessary correction of a coding error. We assessed it after inspecting the initial validation results and describe the revision as exploratory.')
selection=('We compared 18 fixed specifications using the same 32 locations, both sexes, 17 age groups, population weights and outcome transformations. Three five-year windows ending in 2008, 2013 and 2018 supplied development scores; 2019–2023 supplied a subsequent, previously inspected evaluation. The earlier development rule selected ETS across all candidates and ridge variants within the covariate set. It did not select the innovation adjustment. For the requested follow-up, we fixed the adjustment formula and assessed its four five-year windows, the full 2011–2023 holdout and all future scenario centers before updating the main scenario model. The assessment plan and complete candidate results are supplied. This follow-up does not turn the 2019–2023 period into an untouched independent test (Tables S31–S40).')
accuracy=' '.join(f'For {human[o]}, pooled 2019–2023 population-weighted RMSE was {n(o).wRMSE:.2f} per 100,000 with the revised model, compared with {n(o,model="original").wRMSE:.2f} for the unmodified model, {b(o,"arima").wRMSE:.2f} for ARIMA, {b(o,"ets").wRMSE:.2f} for ETS and {b(o,"drift").wRMSE:.2f} for drift.' for o in order)
long_results=' '.join(f'For {human[o]}, 2011–2023 pooled wRMSE changed from {n(o,2010,"original").wRMSE:.2f} to {n(o,2010).wRMSE:.2f}.' for o in order)
coverage='Native population-weighted interval coverage in 2019–2023 was '+', '.join(f'{100*n(o).coverage:.1f}% for {human[o]}' for o in order)+'. Across 2011–2023, the corresponding values were '+', '.join(f'{100*n(o,2010).coverage:.1f}%' for o in order)+', respectively. Coverage remained below the nominal 95% level.'
purpose=('We use the revised model as the common reference for conditional exposure and SDI scenarios because it retains the study predictors and improves on the unmodified model across the assessed windows overall. It is not designated the best general forecast of realized future burden. The revised model had lower 2019–2023 point RMSE than ARIMA and ETS for all four outcomes, while drift remained better for deaths and DALYs. The earlier-window rankings and descriptive bootstrap intervals do not establish consistent superiority. Alternative-model projections are therefore reported alongside the main scenario results, and the exposure coefficients are not interpreted as causal intervention effects.')
limit=('Validation covers one to five years at four origins and one to 13 years at the 2010 origin. These windows overlap, use one retrospective GBD release and were already inspected during model development. They do not establish 27-year accuracy. The conditional intervals treat the added training innovation as fixed and omit its estimation uncertainty, other parameter and input uncertainty, common GBD error, model-selection uncertainty and dependence across strata. The exploratory widening analysis in Table S30 concerns the unmodified model and is not applied to the revised 2050 forecasts.')
endpoint='The revised 2050 reference totals were '+', '.join(f'{reg.loc[o].n50/1e6:.3f} million {human[o]}' for o in order)+'. Relative to the unmodified specification, they changed by '+', '.join(f'{100*(reg.loc[o].n50/future_n(o,"reference","original")-1):+.2f}%' for o in order)+', respectively. All four remained above the 2023 baseline.'
interval_note=('All future ranges are nominal 95% conditional model prediction intervals. They hold the added training innovation, fitted coefficients, exposure and SDI trajectories, GBD estimates and population fixed. Stratum counts are aggregated before simulation quantiles are taken. These ranges omit major uncertainty sources and have not been calibrated at a 27-year horizon.')

ch=env['changes'];ex=env['extra']
ch[2]='Methods: We used GBD 2023 estimates to project adult COPD mortality, DALYs, prevalence and incidence in 32 Western Pacific locations through 2050. The revised ARIMAX model incorporated an empirical exposure index, SDI and a final training-year innovation adjustment. We compared temporal validation, alternative models and conditional covariate scenarios.'
ch[3]='Results: Reference deaths, DALYs, prevalent cases and incident cases increased from 2023 to 2050 by '+', '.join(f'{reg.loc[o].pct:.0f}%' for o in order)+', respectively. Adults aged 75 years or older accounted for '+f'{100*sex.loc["Deaths"].share75:.0f}% of deaths and {100*sex.loc["DALYs"].share75:.0f}% of DALYs. Female deaths exceeded male deaths; male DALYs remained higher. The revised model reduced 2019–2023 population-weighted RMSE for all outcomes compared with the unmodified model. Prediction intervals remained substantially undercovered in retrospective testing.'
ch[4]='Conclusions: Absolute COPD burden increased across the evaluated model specifications as population composition changed. Forecast magnitudes remain sensitive to model and input assumptions. The projections are conditional scenarios; retrospective validation does not establish reliable 27-year prediction or causal effects of exposure reduction or COVID-19.'
ch[8]=f'Under the revised reference model, absolute COPD burden increases from 2023 to 2050. Adults aged 75 years or older account for approximately {100*sex.loc["Deaths"].share75:.0f}% of projected deaths and {100*sex.loc["DALYs"].share75:.0f}% of DALYs. Retrospective errors improve relative to the unmodified model, but interval undercoverage and variation across model specifications limit precise long-range forecasting.'
ch[26]='We projected adult COPD mortality, DALYs, prevalence and incidence for 2024–2050. A regression with ARIMA errors incorporated an empirical exposure index and SDI (20), with a final training-year innovation adjustment in the revised forecast. Earlier burden forecasts provide context for combining demographic and covariate trajectories (18,19). The main specification addresses conditional exposure and SDI scenarios. We compare its accuracy and long-range outputs with the unmodified specification, simpler benchmarks and development-selected alternatives.'
ch[37]='We first obtained the original ARIMAX forecast on the fitted link scale, then added the final training-year one-step innovation. We applied the same offset to each future year and covariate scenario within the stratum and inverted the link to obtain rates. No second residual model was fitted. This empirical forecast adjustment was evaluated separately from the unmodified ARIMAX model, with all strata retained.'
ch[39]=interval_note+' Figure 1 uses 1,000 Gaussian draws per year and Table 1 uses 2,000 endpoint draws, with simulations on the fitted link scale and independent stratum errors as a working assumption. We also report endpoint sensitivities with assumed cross-stratum error correlations of 0, 0.5 and 1. These assumptions concern forecast errors, not empirical correlations among risk exposures.'
ch[47]='We evaluated the revised and unmodified models using identical targets, strata and population weights. Five-year holdouts followed training through 2003, 2008, 2013 and 2018; a 2010 cutoff also evaluated all 13 years through 2023. All future covariates and the innovation adjustment used training data only. Benchmarks included ARIMA without covariates, ETS (22), drift and SDI-only ARIMAX. For the index-removal analysis, we applied the same innovation adjustment to SDI-only forecasts. A restricted Foreman-style mortality comparator used the study inputs and omitted components of the full GBD framework (Table S17).'
ch[48]='We retained all 4,352 location–sex–age–outcome series and recorded model orders, residual-test settings, warnings and drift fallbacks. We report population-weighted rate RMSE and empirical interval coverage by outcome, location and horizon. The original unmodified forecasts were reproduced exactly at the 2010, 2018 and 2023 origins before comparison. Forecast rows and all candidate results are supplied. These checks assess computational consistency, not independent predictive validity.'
ex[48]=[('Revision of the forecasting specification','Heading 2'),(method,None),(formula,None),(selection,None)]
ch[50]='A 2020–2023 indicator, set to zero after training, was fitted as a sensitivity using the same innovation adjustment. In 25 matched locations, additional ambient particulate and household air-pollution predictors were assessed using their own final training innovations. Auxiliary XGBoost and TreeSHAP models used contemporaneous predictors and address a different question from forecasting unknown future covariates. Population-only SSP sensitivities held the revised reference disease rates fixed, applied five WIC2023 population paths in 23 matched locations and common UN growth in the other nine. These are separate demographic sensitivities, not a fully harmonized population–SDI–exposure SSP analysis (49).'
ch[56]=f'Under the revised reference path, deaths rise from {reg.loc["Deaths"].n23/1e6:.2f} to {reg.loc["Deaths"].n50/1e6:.2f} million and DALYs from {reg.loc["DALYs"].n23/1e6:.2f} to {reg.loc["DALYs"].n50/1e6:.2f} million by 2050. Prevalent and incident cases reach {reg.loc["Prevalence"].n50/1e6:.2f} and {reg.loc["Incidence"].n50/1e6:.2f} million. Adult-standardized mortality falls from {reg.loc["Deaths"].asr23:.1f} to {reg.loc["Deaths"].asr50:.1f} per 100,000 and the DALY rate from {reg.loc["DALYs"].asr23:.1f} to {reg.loc["DALYs"].asr50:.1f}. Prevalence changes from {reg.loc["Prevalence"].asr23:.1f} to {reg.loc["Prevalence"].asr50:.1f} and incidence from {reg.loc["Incidence"].asr23:.1f} to {reg.loc["Incidence"].asr50:.1f}. Population composition adds {dep.loc["Deaths"].composition/1e6:.2f} million deaths, population size adds {dep.loc["Deaths","size"]/1e6:.2f} million and stratum-rate changes offset {abs(dep.loc["Deaths"].rates)/1e6:.2f} million. Counts increase under all three joint covariate paths (Table 1; Figures 1, S7 and S9).'
ch[58]='China contributes '+', '.join(f'{china.loc[o].n50/1e6:.2f} million {human[o]}' for o in order)+' in the revised 2050 reference scenario. Historical 2023 estimates for Fiji (190.50 deaths) and Niue (0.80 deaths) are fractional GBD estimates and match their own location IDs. Individual future counts remain suppressed for the nine sparse-data locations; all contribute to regional totals.'
mi=sex_interval('difference_under_male_weights');fi=sex_interval('difference_under_female_weights')
sextext=f'The revised reference projection gives {sex.loc["Deaths"].female/1e6:.2f} million female deaths and {sex.loc["Deaths"].male/1e6:.2f} million male deaths in 2050. Male DALYs remain higher ({sex.loc["DALYs"].male/1e6:.2f} versus {sex.loc["DALYs"].female/1e6:.2f} million). With the same male age distribution applied to both sexes, the female-minus-male death-rate contrast is {sex.loc["Deaths"].residual_on_male_weights:.1f} per 100,000; with female age weights it is {sex.loc["Deaths"].residual_on_female_weights:.1f}. The corresponding conditional simulation intervals are {mi.lower:.1f} to {mi.upper:+.1f} and {fi.lower:.1f} to {fi.upper:+.1f}, respectively. These conditional comparisons do not identify intrinsic sex effects.'
ch[61]=sextext
ch[62]=f'Figure 4 shows age-specific counts by sex in 1990, 2023 and 2050. Adults aged 75 years and older account for approximately {100*sex.loc["Deaths"].share75:.0f}% of reference-scenario deaths, {100*sex.loc["DALYs"].share75:.0f}% of DALYs, {100*sex.loc["Prevalence"].share75:.0f}% of prevalent cases and {100*sex.loc["Incidence"].share75:.0f}% of incident cases in 2050. These shares reflect age-specific rates and adult population structure (Table S1; Figures S6 and S10).'
sdtext=f'With exposure and population held fixed, faster, reference and slower SDI paths give {path("Deaths","Faster SDI")["count"]/1e6:.3f}, {path("Deaths","Reference")["count"]/1e6:.3f} and {path("Deaths","Slower SDI")["count"]/1e6:.3f} million deaths in 2050. The slower-path contrast is {path("Deaths","Slower SDI").percent:.2f}% (Table S14).'
ch[64]='Higher 2023 SDI was associated ecologically with lower adult-standardized mortality (Spearman ρ = −0.82), DALY rates (−0.86), prevalence (−0.75) and incidence (−0.80). These associations do not identify individual exposure effects or quality of care. '+sdtext+' Figures S8, S12 and S13 show the paths and location-level associations.'
ch[66]='Mortality and DALY rates fell by 4.68% and 4.33% annually in 2010–2019, compared with 0.43% and 0.54% in 2019–2023. Prevalence and incidence also declined more slowly in the second window. From the 2023 baseline to 2030, revised reference projections imply annual changes of '+', '.join(f'{annual(o):+.2f}% for {human[o]}' for o in order)+'. The historical changes and conditional future projections have different evidentiary status (Figure 5; Table S2).'
ch[68]=accuracy+' '+long_results+' '+coverage
ex[68]=[('Model revision and validation','Heading 2'),('The adjustment improved 14 of the 16 outcome-by-origin five-year comparisons with the unmodified model. Deaths and DALYs worsened slightly in the earliest window; all four outcomes improved in the later three windows. Full 13-year gains were smaller than the 2019–2023 gains. All revised future reference and scenario centers passed the stated finite-value and population-bound checks. The candidate formula was not retuned for this follow-up (Tables S36–S40).',None),(purpose,None),('Sensitivity of future projections','Heading 2'),(endpoint,None),(f'The lower-exposure/faster-SDI scenario gives {future_n("Deaths","lower_exposure")/1e6:.3f} million deaths versus {reg.loc["Deaths"].n50/1e6:.3f} million under reference. Its contrast partitions into {sc.loc["Deaths"].risk:+,.0f} deaths for exposure and {sc.loc["Deaths"].sdi:+,.0f} for SDI. This unconstrained scenario ordering does not estimate intervention benefits (Table S13). '+sdtext,None),(f'Using fixed revised reference rates, the five population paths give {sp("China")[0]:.2f}–{sp("China")[1]:.2f} million deaths for China and {sp("32 hybrid")[0]:.2f}–{sp("32 hybrid")[1]:.2f} million for the regional hybrid. The period-indicator sensitivity uses its own final training innovation. Figures S1–S17 and Tables S1–S22 have been updated for the revised main model.',None),('The original predictor-structure analyses in Tables S23–S26 compare unmodified fits and remain labeled as such. Their smoking × occupation product had extrapolation failures and is not a corrected causal PAF. The external NHANES benchmark in Tables S27–S28 is unchanged: the independent-minus-dependent contrast with the product was −0.176 percentage points (95% bootstrap interval −0.572 to 0.083), or −35.7 airflow-obstruction cases per 100,000 at a fixed burden (−117.2 to 17.7). These imprecise external results do not identify causal attribution bias in the study locations.',None)]
ch[70]='The revised conditional reference model projects increasing absolute COPD burden through 2050, with population composition the largest positive decomposition component. China contributes the largest count, and PNG has among the highest projected adult-standardized rates. Older adults account for most deaths and DALYs. The main directions persist after the model modification, while exact totals, sex contrasts and location rankings have been recalculated. The results should be interpreted alongside the alternative-model projections and incomplete interval coverage.'
ch[71]='Several limitations affect these projections. All historical years come from one retrospective GBD 2023 release, which does not exclude revisions in estimation, ascertainment or source data. The innovation adjustment and extended model comparison followed inspection of validation results and remain exploratory. The revised model improves on the unmodified model overall, but was not the winner under the earlier development selection rule and does not consistently outperform every simple benchmark. Its conditional intervals undercovered withheld estimates, particularly at longer horizons. Historical relationships may change with treatment, policy, exposure or health-system developments. The 2050 results therefore remain conditional scenario outputs with unvalidated long-range accuracy.'
ex[71]=[ex[71][0],(purpose,None),(limit,None)]
ch[72]='Previous forecasts differ in geographic coverage, age range, data vintage, method and horizon. Boers et al. projected global COPD prevalence to 2050 (7); Guo et al. used ARIMA for three countries to 2030 (8); Hu et al. used a Bayesian age-period-cohort model for China (9). Other studies addressed China-specific DALYs and younger adults (10,11). We report revised adult projections alongside the published Foreman 2040 all-age death estimates for all 23 locations eligible for individual reporting (Table S18). Differences in coverage and inputs preclude treating agreement with those future projections as predictive validation.'
ch[74]=env['original'].paragraphs[74].text.replace('approximately 84%',f'approximately {100*china.loc["Deaths"].n50/reg.loc["Deaths"].n50:.0f}%')
ch[79]='Absolute COPD counts increase through 2050 under the revised conditional scenario model and the evaluated alternatives. Population composition is the largest positive decomposition component. The revised ARIMAX forecast improves retrospective errors relative to the unmodified specification, while model choice, input assumptions and interval undercoverage limit precise long-range predictions. Neither the scenario contrasts nor historical period comparisons identify causal effects of exposure reduction, development or COVID-19.'
ch[142]='Figure 1. Historical COPD counts (1990–2023) and revised conditional projections (2024–2050) for adults aged 15 years and older in 32 Western Pacific locations. Panels show deaths, DALYs, prevalence and incidence in millions. The dashed line separates historical estimates and projections. Colors identify the reference, lower-exposure/faster-SDI and higher-exposure/slower-SDI paths. The reference band is a nominal 95% conditional model interval treating the final training innovation and other inputs as fixed. Retrospective coverage is below nominal; the band is not calibrated at 2050. Scenario contrasts do not identify intervention effects.'
ch[145]='Figure 4. Age- and sex-specific COPD counts in 1990, 2023 and 2050. Male counts are on the left and female counts on the right. The 2050 values use the revised ARIMAX reference projection with the final training-year innovation adjustment.'
ex[142]=[]

# All reviewer questions remain verbatim; update answers affected by the main-model change.
r=env['replies'];l=env['locators']
r['C8']=['Thank you for asking us to strengthen the model comparison. We have revised the main forecasting specification and repeated its validation and future scenario analyses.',method,accuracy,'The revised model improved 14 of the 16 outcome-by-origin comparisons across four five-year windows. '+long_results+' These longer-horizon improvements were modest and do not establish consistent superiority over simpler models.','The original development rule selected ETS across all 18 candidates and ridge variants within the covariate set; it did not select this adjustment. Our subsequent modification was assessed after the initial results were known and is exploratory. We retain the full candidate results and descriptive location-cluster bootstrap intervals, including comparisons that do not favor the revised model.',purpose,endpoint,'We have updated the Abstract, Methods, Results, Table 1, main figures, supplementary figures and Tables S1–S22. Tables S36–S40 document the follow-up, with the unmodified model retained for comparison. '+coverage+' '+limit]
r['Q3']=['Thank you for asking what forecast horizon the data support. We have extended the revised model assessment beyond the five-year evaluation.',long_results,'We also report separate results for years 1–5 and 6–13, and every horizon within the 2010-origin validation. The revised model improved on the unmodified model for all four pooled 13-year outcomes, but forecast errors and undercoverage remained substantial. '+coverage,selection,limit,'We therefore retain 2050 as a conditional scenario horizon for examining demographic and covariate assumptions, not as a horizon with demonstrated forecast calibration. The revised text no longer uses short-horizon RMSE improvement to justify precise 2050 values.']
r['C4']=['Thank you for asking us to clarify the transformation and the contribution of the exposure index. We retain editable equations showing that reconstructing log(y/S) adds log(S) once and shifts its regression coefficient by one. The current direct regression uses log(S) as a predictor; the index is not interpreted as a joint causal PAF.','For the index-removal comparison, we applied the same final training-year innovation adjustment to both the full and SDI-only models. In 2019–2023, mortality wRMSE was '+f'{abl[(abl.outcome=="Deaths")&(abl.scope=="pooled")].iloc[0].wRMSE:.2f} without the index and {n("Deaths").wRMSE:.2f} with it. DALY errors were also slightly smaller without the index, while the full revised model had smaller prevalence and incidence errors (Table S16). This does not establish a general accuracy benefit from the index.',f'The adjusted SDI-only model projected {ablf.loc["Deaths"].number/1e6:.3f} million deaths in 2050 versus {reg.loc["Deaths"].n50/1e6:.3f} million under the revised full model. We retain the index for comparing conditional exposure paths, report the ablation results, and avoid a causal or universal superiority claim. Tables S23–S26 separately retain the original unmodified predictor-structure comparisons.']
aux=read(S/'derived/PM_model_scores.csv')
def ax(o,md):return aux[(aux.outcome==o)&(aux.model==md)].iloc[0].wRMSE
r['C2']=['Thank you for asking us to assess the omitted pollution exposures. The common 32-location input set contains four exposure series; the additional ambient particulate and household air-pollution series are matched in 25 locations. We therefore retain the common four-risk input set and report the matched sensitivity separately.',f'In the revised 25-location comparison, each model uses its own final training-year innovation and the same held-out rows. Mortality wRMSE was {ax("Deaths","risk4"):.2f} for four risks, {ax("Deaths","risk4_pm"):.2f} after adding ambient particulate matter and {ax("Deaths","risk4_hap"):.2f} after adding household air pollution. The differences vary by outcome and do not quantify causal bias from omitted exposures (Table S11; Figure S2).','Auxiliary XGBoost/TreeSHAP analyses use all 32 locations with contemporaneous covariates. Their attribution summaries describe that auxiliary model and do not establish a causal exposure ranking or the forecasting accuracy of ARIMAX (Table S12; Figures S3–S4).']
r['Q1']=r['C2'].copy();r['Q1'][0]='Thank you for asking us to quantify the pollution sensitivity. '+r['C2'][0].split('. ',1)[1]
r['C3'][2]=r['C3'][2].replace('the original fitting and projection rules','the unmodified fitting and projection rules').replace('With separate terms,','Relative to the unmodified index model, with separate terms,')
r['C3'].append('These original predictor-structure analyses remain explicitly labeled as unmodified-model comparisons. The revised main model adds a training innovation for prediction; it does not supply the missing joint exposure distributions or causal PAFs.')
r['C6']=['Thank you for pointing out the need to clarify uncertainty. '+interval_note,coverage,'The earlier audit and interval-widening diagnostic in Tables S29–S30 concern the unmodified model. They are retained with that label. The revised model is evaluated separately with its own conditional limits in Tables S4–S7 and S36–S40. We have not borrowed the unmodified model’s interval limits or widening factors for the revised forecast.','The new intervals treat the added training innovation as fixed and omit its estimation uncertainty. Regional limits are calculated after aggregating simulated stratum counts. We also report assumed cross-stratum error-correlation sensitivities. These calculations do not establish calibrated long-range uncertainty.']
r['C10']=['Thank you for suggesting that both sexes be compared using the same age distribution. We have repeated this analysis after revising the main model.',sextext,'Both conditional intervals now exclude zero in this calculation. This does not identify an intrinsic sex effect or remove the uncertainty omitted from the fitted model. We have updated the Abstract, Results and Discussion to distinguish higher female counts from lower rates under common age weights.']
r['Q5']=['Thank you for asking how age-adjusted sex differences should inform policy.',sextext,'The conditional rate contrast favors females under both common age distributions in this revision, although female absolute deaths are slightly higher. These comparisons do not establish intrinsic susceptibility or calibrated causal confidence intervals. We therefore retain symptom- and exposure-based case finding for both sexes, with attention to diagnostic inequity among older women.']
sdreply=['Thank you for asking us to clarify the socioeconomic paths. We repeated both the SDI-only and population-only sensitivities using the revised reference model.',sdtext+f' For China, the corresponding death counts are {path("Deaths","Faster SDI","China")["count"]/1e6:.3f}, {path("Deaths","Reference","China")["count"]/1e6:.3f} and {path("Deaths","Slower SDI","China")["count"]/1e6:.3f} million. These are historical-slope SDI sensitivities, not SSP-specific SDI projections.',f'Holding revised reference disease rates fixed, SSP1–SSP5 population paths give {sp("China")[0]:.2f}–{sp("China")[1]:.2f} million deaths for China and {sp("32 hybrid")[0]:.2f}–{sp("32 hybrid")[1]:.2f} million for the 32-location hybrid. Twenty-three locations have matched paths; the other nine retain UN medium growth. Table S15 reports all four outcomes.',f'The joint lower-exposure/faster-SDI path gives {future_n("Deaths","lower_exposure")/1e6:.3f} million deaths versus {reg.loc["Deaths"].n50/1e6:.3f} million under reference. The contrast partitions into {sc.loc["Deaths"].risk:+,.0f} deaths for exposure and {sc.loc["Deaths"].sdi:+,.0f} for SDI (Table S13). These fitted contrasts do not identify intervention benefits.','A fully harmonized SSP analysis would require compatible population, SDI and all exposure paths within each SSP. We have not obtained that joint input system. The separate sensitivities are not presented as a complete SSP analysis, and no probability or preferential 2050 accuracy is assigned to the historical-trend reference.']
r['C20']=sdreply;r['Q7']=sdreply.copy();r['Q7'][0]='Thank you for asking us to report the China and regional ranges. We recalculated them using the revised reference model.'
r['C21']=['Thank you for asking us to clarify the baseline and reported precision. The Abstract uses 2023 as the baseline and reports the revised reference increases in point counts. We removed the compact interval percentages from the Abstract because they could suggest more certainty than the validation supports. Table 1 gives the conditional ranges with their assumptions and limitations.','The Abstract and Results use the recalculated sex-specific totals, with more female deaths and more male DALYs. The Results report the common-age-weight contrasts. The period comparisons remain descriptive and do not identify causal pandemic effects.']
r['C22']=['Thank you for the wording and display suggestions. We use American “age-standardized” consistently. The main figures, supplementary figures, Table 1 and Tables S1–S22 have been updated to use the revised ARIMAX forecast. Legends identify outcomes, units, population scope and historical versus projected years.','Tables S23–S30 retain the original unmodified-model dependence and interval analyses, with that scope stated. Tables S31–S35 retain the full exploratory candidate selection. Tables S36–S40 provide the revised-model follow-up and comparison with the unmodified model. Sparse-data locations remain excluded before rankings and their individual future counts remain suppressed.']
r['C23']=['Thank you for the reproducibility suggestions. The review package contains the revised formula, training-only input construction, all forecasts and diagnostics, assessment plan, model comparisons, source data and R package versions. Seeds 3221–3223 are used for the updated main simulations. The full-horizon descriptive location bootstrap uses seed 20261110, and the follow-up paired scenario simulations use outcome/scenario-specific seeds based on 20261111. All candidate results and failed replacement alternatives are retained.','The original forecasts were independently reproduced at all three relevant origins before the new adjustment was applied. The adjusted reference totals agree across the manuscript, tables and numerical attachments. Revised scripts are supplied for review; a tagged public release with a DOI remains pending.']
for key in ['C8','Q3']:l[key]=['Methods, revised forecasting specification and validation; Results, model revision and sensitivity; Discussion; Table 1; Tables S4–S8, S16–S22 and S31–S40; updated Figures 1–5 and S1–S17.']
l['C4']=['Methods, exposure-index transformation and revised forecast; Table S16; original unmodified comparisons in Tables S23–S26.']
env['build_manuscript'](False);env['build_manuscript'](True);env['build_letter']()

# Output manifest is also used by the audit and renderer launcher.
(OUT/'revision_narrative.json').write_text(json.dumps({'method':method,'selection':selection,'accuracy':accuracy,'long_results':long_results,'coverage':coverage,'purpose':purpose,'limit':limit,'endpoint':endpoint,'sex':sextext},ensure_ascii=False,indent=2),encoding='utf8')

def set_cell(cell,value):
 cell.text=str(value)
 for p in cell.paragraphs:
  p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
  for rr in p.runs:rr.font.name='Times New Roman';rr.font.size=Pt(8.5)

# Update every main-table row, retaining the original reporting suppression.
doc=Document(OLD/'Revised_documents/Table_1.docx')
for i,table in enumerate(doc.tables):
 o=order[i//2]
 for row in table.rows[1:]:
  name=row.cells[0].text;z=t1[(t1.location==name)&(t1.outcome==o)].iloc[0]
  vals=[name,f'{z.n23:,.1f}','See note' if name in SPARSE else f'{z.n50:,.0f} ({z.nlo:,.0f}–{z.nhi:,.0f})',f'{z.asr23:.1f}',f'{z.asr50:.1f} ({z.alo:.1f}–{z.ahi:.1f})','—' if name in SPARSE else f'{z.pct:+.1f}',f'{100*(z.asr50/z.asr23-1):+.1f}']
  for c,vv in zip(row.cells,vals):set_cell(c,vv)
for p in doc.paragraphs:
 if p.text.startswith('Adults aged 15+'):
  env['replace'](p,'Adults aged 15 years and older; ASR per 100,000. Revised ARIMAX includes the final training-year innovation adjustment. '+interval_note+' Future counts and their changes are suppressed for nine sparse-data locations (“See note” and “—”); all contribute to the aggregate.')
doc.save(D/'Table_1.docx')

def update_metrics(row,headers,z):
 for cell,h in zip(row.cells,headers):
  k={'Rows':'n','Coverage (%)':'coverage','Weighted coverage (%)':'wcoverage'}.get(h,h)
  if k in z.index:
   val=z[k];set_cell(cell,f'{int(val):,}' if k=='n' else f'{val:,.2f}')

doc=Document(OLD/'Revised_documents/Supplementary_Tables_S1-S22.docx')
csvs={i:read(S/f'tables/S{i:02d}.csv') for i in range(1,11)}
for ti,t in enumerate(doc.tables):
 heads=[c.text for c in t.rows[0].cells]
 for row in t.rows[1:]:
  o=row.cells[0].text
  if ti<5:
   z=csvs[1][(csvs[1].outcome==o)&(csvs[1].age==row.cells[1].text)].iloc[0]
   for ci,h in enumerate(heads[2:],2):set_cell(row.cells[ci],f'{z[h.replace(" ","_")]:,.0f}')
  elif ti<14:
   z=csvs[2][(csvs[2].outcome==o)&(csvs[2].location==row.cells[1].text)].iloc[0]
   for ci,h in enumerate(heads[2:],2):set_cell(row.cells[ci],f'{z[h]:.2f}')
  elif ti<22:pass # In-sample fit diagnostics are identical; the forecast offset does not refit errors.
  elif ti==22:update_metrics(row,heads,m(o,int(row.cells[1].text)))
  elif ti==23:
   md={'ARIMAX':'Revised ARIMAX','ARIMA':'arima','ETS':'ets','Drift':'drift'}.get(row.cells[1].text)
   update_metrics(row,heads,b(o,md))
   if row.cells[1].text=='ARIMAX':set_cell(row.cells[1],'Revised ARIMAX')
  elif ti<32:
   z=read(A/'main_location_metrics.csv');z=z[(z.outcome==o)&(z.location==row.cells[1].text)].iloc[0];update_metrics(row,heads,z)
  elif ti<34:
   z=read(A/'main_cumulative_metrics.csv');z=z[(z.outcome==o)&(z.horizon==int(row.cells[-1].text))].iloc[0];update_metrics(row,heads,z)
  elif ti==34:
   z=csvs[8][(csvs[8].outcome==o)&(csvs[8].origin==int(row.cells[1].text))].iloc[0]
   vals=[o,int(z.origin),int(z.strata),f'{z.RMSE_improved_pct:.2f}',f'{z.MAE_improved_pct:.2f}',f'{z.MAPE_improved_pct:.2f}',f'{z.median_delta_MAPE:.2f}']
   for c,vv in zip(row.cells,vals):set_cell(c,vv)
  elif ti<37:
   z=csvs[9][(csvs[9].outcome==o)&(csvs[9]['rank']==int(row.cells[1].text))].iloc[0]
   for c,vv in zip(row.cells,[o,int(z['rank']),z.location,f'{z.n50:,.0f}',f'{z.asr50:.2f}']):set_cell(c,vv)
  elif ti<39:
   z=csvs[10][(csvs[10].outcome==o)&(csvs[10]['rank']==int(row.cells[1].text))].iloc[0]
   for c,vv in zip(row.cells,[o,int(z['rank']),z.location,f'{z.n23:,.0f}',f'{z.n50:,.0f}',f'{z.pct:.2f}']):set_cell(c,vv)
  elif ti==39:
   for c,md in zip(row.cells[1:],['risk4','risk4_pm','risk4_hap']):set_cell(c,f'{ax(o,md):.2f}')
  elif ti==40:pass
  elif ti==41:
   z=sc.loc[o]
   for c,k in zip(row.cells[1:],['risk','sdi','net']):set_cell(c,f'{z[k]:+,.0f}')
  elif ti==42:
   scope,o=row.cells[0].text,row.cells[1].text
   for c,scenario in zip(row.cells[2:],['Reference','Faster SDI','Slower SDI']):
    z=path(o,scenario,scope);set_cell(c,f'{z["count"]/1e6:.3f}'+('' if scenario=='Reference' else f' ({z.percent:+.2f}%)'))
  elif ti==43:
   scope,o=row.cells[0].text,row.cells[1].text
   for j,c in enumerate(row.cells[2:],1):set_cell(c,f'{ssp[(ssp.scope==scope)&(ssp.outcome==o)&(ssp.scenario==j)].iloc[0]["count"]/1e6:.3f}')
  elif ti==44:
   a=abl[(abl.outcome==o)&(abl.scope=='pooled')].iloc[0];z=abl[(abl.outcome==o)&(abl.scope=='year5')].iloc[0]
   q=horiz[(horiz.origin==2018)&(horiz.outcome==o)&(horiz.horizon==5)].iloc[0]
   for c,vv in zip(row.cells[1:],[a.wRMSE,m(o).wRMSE,z.wRMSE,q.wRMSE]):set_cell(c,f'{vv:.2f}')
  elif ti==45 and row.cells[1].text=='Primary':
   z=m('Deaths',2010 if row.cells[0].text=='2011–2023' else 2018);set_cell(row.cells[1],'Revised ARIMAX');set_cell(row.cells[3],f'{z.wRMSE:.2f}');set_cell(row.cells[4],f'{z.wcoverage:.1f}%')
  elif ti==46:
   z=read(S/'derived/foreman_published_2040.csv');z=z[z.location==o].iloc[0];set_cell(row.cells[2],f'{z.study_adult_2040:,.0f}')
  elif 47<=ti<=50 and row.cells[1].text=='Four-risk ARIMAX':
   z=bfirst[(bfirst.origin==int(row.cells[0].text))&(bfirst.outcome==order[ti-47])&(bfirst.model=='Revised ARIMAX')].iloc[0]
   set_cell(row.cells[1],'Revised ARIMAX');set_cell(row.cells[2],f'{z.wRMSE:.2f}');set_cell(row.cells[3],f'{z.wcoverage:.1f}')
  elif 51<=ti<=54 and row.cells[0].text=='Four-risk ARIMAX':
   z=reg.loc[order[ti-51]];vals=['Revised ARIMAX',f'{z.n50/1e6:.3f}',f'{z.nlo/1e6:.3f}–{z.nhi/1e6:.3f}',f'{z.pct:+.1f}',f'{z.asr50:.1f}']
   for c,vv in zip(row.cells,vals):set_cell(c,vv)
  elif 55<=ti<=58 and row.cells[0].text=='Four-risk ARIMAX':
   z=dep.loc[order[ti-55]];vals=['Revised ARIMAX']+[f'{z[k]/1e6:+.3f}' for k in ['size','composition','rates','net']]
   for c,vv in zip(row.cells,vals):set_cell(c,vv)
  elif ti==59:pass
for p in doc.paragraphs:
 t=p.text
 if t.startswith('Table S8.'):env['replace'](p,'Table S8. Revised forecast versus the unmodified ARIMAX forecast by stratum. Negative error differences favor the revised model. No second adjustment is applied to the revised forecast.')
 elif t.startswith('Primary metrics use the canonical'):env['replace'](p,'Primary metrics now use the revised innovation-adjusted forecast. Exact Gaussian critical values are used for its conditional limits. Unmodified-model audit and candidate results are retained separately in Tables S23–S40.')
 elif t.startswith('Table S16.'):env['replace'](p,'Table S16. Index-removal comparison with the same final training innovation adjustment applied to both full and SDI-only specifications.')
 elif t.startswith('Table S20.'):env['replace'](p,t+' The revised ARIMAX row replaces the original main model; comparator specifications are unchanged. Conditional ranges do not establish long-range calibration.')
 elif 'second random walk' in t.lower() or 'post hoc residual' in t.lower():env['replace'](p,'The revised forecast adds the final training innovation once. Table S8 compares this revised forecast with the unmodified forecast; it does not add a second residual forecast to the revised model.')
doc.save(D/'Supplementary_Tables_S1-S22.docx')

# Preserve original predictor and candidate analyses with an explicit unmodified scope.
for name in ['Additional_Supplementary_Tables_S23-S30.docx','Additional_Model_Selection_Tables_S31-S35.docx']:
 doc=Document(OLD/'Revised_documents'/name)
 anchor=doc.paragraphs[0]
 note=('These tables retain the original unmodified-model predictor-structure and interval analyses. Their index-model and primary-model labels refer to the unmodified ARIMAX specification. Current revised-model results are in Tables S1–S22 and S36–S40.' if 'S23' in name else 'These tables retain the full original candidate comparison. The innovation-adjusted candidate is now the revised main scenario model, following the extended assessment in Tables S36–S40. It was not selected by the earlier development-window rule; that result is preserved.')
 env['insert_after'](anchor,note)
 for p in doc.paragraphs:
  if p.text.startswith('Tables S31–S35 report'):env['replace'](p,'Tables S31–S35 report the exploratory candidate comparison and the original development-selected alternatives. The unmodified model is a comparison baseline. Revised main-model forecasts and the follow-up assessment are reported separately in Tables S36–S40.')
 doc.save(D/name)

# A concise methods appendix replaces obsolete primary-model descriptions.
doc=env['newdoc']('Supplementary methods and sensitivity analyses')
env['addp'](doc,'Manuscript JTD-2026-3221. This appendix describes the revised ARIMAX forecast, its validation and scenario analyses. Tables S1–S22 use the revised main model; Tables S23–S35 preserve the original dependence, interval and candidate analyses with their scope identified; Tables S36–S40 document the follow-up.')
sections=[('Study inputs and forecasting specification',[ch[24] if 24 in ch else env['original'].paragraphs[24].text,env['original'].paragraphs[28].text,env['original'].paragraphs[29].text.replace(' is computed separately for each recorded risk, and  is the product of one plus these terms.',' summarizes the age-eligible risk terms.'), 'The empirical exposure index is log(S) = sum_r log[1 + SEV_r × (RR_r − 1)]. SEVs are divided by 100 before use. Risk weights are 13.200 for smoking, 1.815 for secondhand smoke, 1.063 for ambient ozone and 2.409 for occupational particulate matter, gases and fumes. Absent age-ineligible risks do not contribute. The index is a predictor, not a joint causal PAF.',env['original'].paragraphs[34].text,env['original'].paragraphs[36].text.replace('where  denotes the error term modeled by an  process.','where the residual process follows ARIMA errors.'),method,formula]),
('Temporal validation and model revision',[ch[47],selection,accuracy,long_results,coverage,purpose,limit,'The replacement assessment was fixed before the new 13-year and future calculations. It required improvement in the mean revised/unmodified error ratio and at least three of four five-year windows for every outcome, no worse pooled 13-year RMSE for any outcome, no coverage loss over five percentage points, and no invalid future scenario centers. These conditions were met. They assess improvement over the unmodified model and do not prove superiority over all benchmarks.']),
('Conditional intervals and numerical checks',[ch[39], 'Simulations use seeds 3221 for yearly reference bands, 3222 for endpoint tables and 3223 for assumed cross-stratum dependence and common-age-weight sex contrasts. Each distribution is calculated on the fitted link scale and then inverted. Regional quantiles are taken after summing stratum counts. Centers sum inverse-link forecast centers; they are not simulation means.','The independent follow-up reproduced 56,576 original 2010-origin rows, 21,760 2018-origin rows and 117,504 2023-origin reference rows exactly, including their forecast standard errors. The final adjustment is then applied once. Tables S29–S30 retain the earlier unmodified interval audit and widening diagnostic; their scale factors are not applied to the revised long-range projections.']),
('Exposure SDI and population scenarios',[env['original'].paragraphs[28].text,env['original'].paragraphs[33].text,env['original'].paragraphs[45].text,endpoint,sdtext,ch[50],ch[62],sextext,'The lower-exposure/faster-SDI contrast is allocated between the two predictors by averaging both replacement orders on the inverse-link count scale. The regression coefficients are unconstrained, so a smaller exposure index can give a higher predicted count. Scenario contrasts are fitted model behavior and are not intervention effects.']),
('Additional exposures and auxiliary models',[r['C2'][1],r['C2'][2],'The 25-location pollution variants use the retained training fits with their own final training innovations. The common four-risk comparator uses the exactly reproduced main model. XGBoost was trained on 1990–2018 and evaluated on 2019–2023 with contemporaneous covariates. Age, sex, one-hot location, SDI and the four SEVs were used, with a comparator omitting SEVs. The model used xgboost 1.7.9.1, squared-error loss, 250 rounds, learning rate 0.05, depth 4, minimum child weight 5 and seed 3221. TreeSHAP reproduced predictions on the fitted link scale. Its contributions are auxiliary model explanations, not causal effects.']),
('Original predictor structure and attributable fraction analyses',[r['C3'][1],r['C3'][2],r['Q2'][1],r['Q2'][2],r['C3'][-1]]),
('Foreman framework and published forecasts',['The restricted internal mortality comparator follows the three-component framework with a fixed four-risk index offset, location-by-age intercepts, age-specific time trends and piecewise SDI terms with a knot at 0.8. A residual random walk without drift carries the final training residual forward. It uses the same adult strata, training cutoffs, future covariate paths and population weights. It omits the full GBD risk and intervention set, mediation adjustments and hierarchical reconciliation. It is not a scored official IHME forecast.',f'Its pooled mortality wRMSE was 19.23 after training through 2018 and 93.28 after training through 2010, compared with {n("Deaths").wRMSE:.2f} and {n("Deaths",2010).wRMSE:.2f} for the revised model. Both had incomplete coverage (Table S17).','Table S18 compares published 2040 all-age COPD deaths with the revised adult forecasts for all 23 locations eligible for individual reporting. Source units, intervals and PDF pages are recorded in foreman_published_2040.csv. Differences in age coverage, data release, training date and population assumptions preclude interpreting agreement as validation.']),
]
for title,paragraphs in sections:
 env['page'](doc,title)
 for t in paragraphs:env['addp'](doc,t)
# Preserve complete external NHANES methods and uncertainty statements verbatim.
oldapp=Document(OLD/'Revised_documents/Supplementary_Appendix.docx');copy=False
for p in oldapp.paragraphs:
 if p.text=='External individual data benchmark':copy=True;env['page'](doc,p.text);continue
 if p.text=='Prediction interval audit':copy=False
 if copy and p.text:
  if p.text=='External benchmark results and uncertainty':env['page'](doc,p.text)
  else:env['addp'](doc,p.text)
env['page'](doc,'Reproducibility and scope')
for t in r['C23']+[r['C20'][-1],'Corrected national four-risk PAFs, harmonized SSP input paths and a tagged public code DOI remain unavailable. The additional forecast adjustment does not complete those requirements.']:
 env['addp'](doc,t)
env['normalize'](doc);doc.save(D/'Supplementary_Appendix.docx')

# New tables show the actual follow-up rather than substituting candidate errors.
doc=env['newdoc']('Revised model assessment tables S36 to S40')
env['addp'](doc,'Tables S36–S40 document the exploratory follow-up of the final training innovation adjustment. Every comparison retains the same 32 locations and adult strata. Rates and RMSE are per 100,000 adults. The candidate formula was fixed before the new long-horizon and future calculations; previous validation scores were already known.')
env['page'](doc,'Table S36 Revised and unmodified five year errors')
rows=[]
for o in order:
 for origin in [2003,2008,2013,2018]:
  a=allfive[(allfive.outcome==o)&(allfive.origin==origin)].set_index('model')
  rows.append([o,origin,f'{a.loc["original","wRMSE"]:.2f}',f'{a.loc["innovation_correction","wRMSE"]:.2f}',f'{100*(a.loc["innovation_correction","wRMSE"]/a.loc["original","wRMSE"]-1):+.1f}%'])
env['table'](doc,['Outcome','Training cutoff','Unmodified','Revised','Error change'],rows,[1.2,1.1,1.3,1.3,1.1])
env['addp'](doc,'Fourteen of sixteen point-error comparisons favor the revision. The earliest death and DALY windows worsen slightly. These are exploratory retrospective comparisons, not independent replications.')
for window,title in [('all','All thirteen years'),('after5','Years six to thirteen')]:
 env['page'](doc,'Table S37 Long horizon validation '+title)
 rows=[]
 for o in order:
  old=n(o,2010,'original',window);new=n(o,2010,'innovation_correction',window)
  rows.append([o,f'{old.wRMSE:.2f}',f'{new.wRMSE:.2f}',f'{100*old.coverage:.1f}%',f'{100*new.coverage:.1f}%'])
 env['table'](doc,['Outcome','Unmodified RMSE','Revised RMSE','Unmodified coverage','Revised coverage'],rows,[1.2,1.2,1.2,1.25,1.25])
 env['addp'](doc,'Training ends in 2010. Coverage uses native conditional limits, treating the added training innovation as fixed. The horizons and validation periods overlap those used elsewhere. No result calibrates 2050.')
env['page'](doc,'Table S38 Revised model and benchmark errors')
for origin in [2010,2018]:
 env['addh'](doc,'Training through '+str(origin))
 rows=[]
 for o in order:
  a=fullbench[(fullbench.outcome==o)&(fullbench.origin==origin)].set_index('model')
  rows.append([o]+[f'{a.loc[md,"wRMSE"]:.2f}' for md in ['Revised ARIMAX','arima','ets','drift','sdi']])
 env['table'](doc,['Outcome','Revised','ARIMA','ETS','Drift','SDI only'],rows,[1.1,1.1,1.1,1.1,1,1.1])
env['addp'](doc,'The 2010-origin comparison pools thirteen years and the 2018-origin comparison five years. SDI only here is the unmodified benchmark. Table S16 separately applies the same innovation adjustment to both full and SDI-only models.')
env['page'](doc,'Table S39 Revised and unmodified 2050 scenarios')
rows=[]
for o in order:
 for scenario,label in [('reference','Reference'),('lower_exposure','Lower exposure / faster SDI'),('higher_exposure','Higher exposure / slower SDI')]:
  old=future_n(o,scenario,'original');new=future_n(o,scenario)
  rows.append([o,label,f'{old/1e6:.3f}',f'{new/1e6:.3f}',f'{100*(new/old-1):+.2f}%'])
env['table'](doc,['Outcome','Covariate path','Unmodified millions','Revised millions','Change'],rows,[1.05,2.05,1.2,1.2,1])
env['addp'](doc,'All scenarios use the same population projections and the same within-stratum innovation offset. These are conditional forecast centers. They do not estimate causal intervention effects or uncertainty from future input paths.')
env['page'](doc,'Table S40 Conditional uncertainty and biological bounds')
rows=[]
for o in order:
 z=reg.loc[o];rows.append([o,f'{z.n50/1e6:.3f}',f'{z.nlo/1e6:.3f}–{z.nhi/1e6:.3f}',f'{100*n(o).coverage:.1f}%',f'{100*n(o,2010).coverage:.1f}%'])
env['table'](doc,['Outcome','2050 millions','Conditional 95% range','Five year coverage','Thirteen year coverage'],rows,[1.1,1.1,1.7,1.2,1.2])
env['addp'](doc,interval_note)
env['addp'](doc,'All 1,645,056 revised and unmodified future stratum–scenario–year centers were finite and nonnegative. Mortality and prevalence centers were no greater than 100,000 per 100,000. These checks do not establish biological coherence among separately modeled outcomes. Original unmodified reference means and standard errors matched all 195,840 stored reference rows exactly at the three origins. The assessment plan, code, full horizon metrics, scenario-specific bounds and descriptive bootstrap results accompany these tables.')
env['normalize'](doc);doc.save(D/'Revised_Model_Assessment_Tables_S36-S40.docx')

# Use the freshly recalculated main and supplementary figure images.
for i in range(1,6):
 source=S/f'Fig.{i}.pdf' if (S/f'Fig.{i}.pdf').exists() else W/f'Fig.{i}.pdf'
 shutil.copy2(source,F/f'Fig.{i}.pdf')
doc=env['newdoc']('Supplementary figures S1 to S17')
env['addp'](doc,'All main-model trajectories and contrasts use the revised ARIMAX forecast with the final training innovation adjustment. Auxiliary XGBoost and TreeSHAP panels describe their separate fitted models. The population and reporting rules are unchanged.')
captions={1:'Period indicator sensitivity using its own training innovation',2:'Matched additional pollution exposure sensitivity',3:'Auxiliary TreeSHAP mean absolute contributions',4:'Auxiliary TreeSHAP contribution distributions',5:'Held out adult standardized rates and benchmarks',6:'Sex difference decomposition',7:'Decomposition by joint covariate scenario',8:'SDI trajectories',9:'Regional adult standardized rate trajectories',10:'Regional counts by sex',11:'Crude rate comparisons in eligible locations',12:'Historical ecological association with SDI',13:'Projected ecological association with SDI',14:'Location count trajectories with sparse locations pooled',15:'Location count trajectories by sex',16:'Location count trajectories by age band',17:'Sensitivity to forecasting specification'}
for i in range(1,18):
 files=[S/f'fig/S{i:02d}.png'] if i not in [11,14,15,16] else [S/f'fig/S{i:02d}_{o}.png' for o in order]
 for j,p in enumerate(files):
  env['page'](doc,f'Figure S{i} '+captions[i]+(' '+order[j] if len(files)>1 else ''))
  from PIL import Image
  im=Image.open(p);width=min(6.5,8.65*im.width/im.height)
  doc.add_picture(str(p),width=Inches(width))
  env['addp'](doc,'Counts and rates are conditional projections after 2023. Historical values are GBD estimates. Model contrasts and SHAP values do not identify causal effects.' if i not in [3,4] else 'The auxiliary model uses contemporaneous predictors. SHAP values explain its predictions on the fitted link scale and are not causal exposure effects.')
env['normalize'](doc);doc.save(F/'Supplementary_Figures_S1-S17.docx')
print('Built ten revised Word documents and copied five main figures')
