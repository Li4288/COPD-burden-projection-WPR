Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages(library(data.table))
root<-if(dir.exists('inputs/NHANES'))'.'else'output/PAF_32locations_revision_20261110'
out<-file.path(root,'forecast')
source<-if(dir.exists('study_inputs'))'study_inputs'else'output/JTD_original_structure/ARIMAX32_code'
x<-readRDS(file.path(source,'inputs/analysis_inputs_32.rds'))
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
pr<-readRDS(file.path(out,'forecasts_and_holdouts.rds'))
stopifnot(uniqueN(pr$location)==32L)
fwrite(pr[,.(n=.N,invalid=sum(!valid),minimum_rate=min(rate),maximum_rate=max(rate),rates_above_100000=sum(rate>1e5)),by=.(outcome,model,origin)],file.path(out,'prediction_extremes.csv'))
# Post-fit plausibility diagnostic. Preserve numerical predictions without clipping.
# Annual deaths >100,000 per 100,000 flag an implausible extrapolation, even when finite.
flagged<-pr[origin==2023 & outcome=='Deaths' & rate>1e5]
fwrite(flagged,file.path(out,'implausible_mortality_predictions.csv'))
agg<-fread(file.path(out,'absolute_forecast_comparisons.csv'))
regional<-agg[,.(number=if(all(is.finite(number)))sum(number)else NA_real_,invalid=sum(invalid),locations=.N),by=.(outcome,model,year)]
stopifnot(all(regional$locations==32))
ref<-regional[model=='risk4',.(outcome,year,reference_number=number)]
regional<-merge(regional,ref,by=c('outcome','year'))
regional[,difference_from_reference:=number-reference_number];regional[,percent_difference:=100*difference_from_reference/reference_number]
flags<-pr[origin==2023,.(implausible_mortality_strata=sum(outcome=='Deaths' & rate>1e5)),by=.(outcome,model,year)]
regional<-merge(regional,flags,by=c('outcome','model','year'))
fwrite(regional,file.path(out,'regional_absolute_forecast_comparisons.csv'))
fwrite(regional[year==2050],file.path(out,'regional_2050_comparisons.csv'))
loc2050<-agg[year==2050]
locflags<-pr[origin==2023 & year==2050,.(implausible_mortality_strata=sum(outcome=='Deaths' & rate>1e5)),by=.(location,outcome,model)]
fwrite(merge(loc2050,locflags,by=c('location','outcome','model')),file.path(out,'location_2050_comparisons_with_flags.csv'))
location_summary<-loc2050[,.(locations=.N,increase=sum(percent_difference>1e-9,na.rm=TRUE),decrease=sum(percent_difference< -1e-9,na.rm=TRUE),unchanged=sum(abs(percent_difference)<=1e-9,na.rm=TRUE),missing=sum(!is.finite(percent_difference)),median_percent_difference=median(percent_difference),min_percent_difference=min(percent_difference),max_percent_difference=max(percent_difference)),by=.(outcome,model)]
fwrite(location_summary,file.path(out,'location_2050_difference_summary.csv'))
actual<-base[,.(location,sex,age,outcome,year,actual_rate=Rate,population)]
pp<-merge(pr[origin<2023],actual,by=c('location','sex','age','outcome','year'),all.x=TRUE)
stopifnot(!anyNA(pp$actual_rate),!anyNA(pp$population))
inverse<-function(z,outcome)if(outcome=='Prevalence')plogis(z)*1e5 else exp(z)
pp[,lower:=inverse(mu-qnorm(.975)*se,outcome[1]),by=outcome]
pp[,upper:=inverse(mu+qnorm(.975)*se,outcome[1]),by=outcome]
regional_scores<-pp[,.(locations=uniqueN(location),n=.N,invalid=sum(!valid),wRMSE=if(all(valid))sqrt(weighted.mean((rate-actual_rate)^2,population))else NA_real_,wMAE=if(all(valid))weighted.mean(abs(rate-actual_rate),population)else NA_real_,coverage=weighted.mean(actual_rate>=lower&actual_rate<=upper,population)),by=.(outcome,origin,model)]
fwrite(regional_scores,file.path(out,'regional_holdout_scores.csv'))
ls<-fread(file.path(out,'holdout_scores.csv'));ref<-ls[model=='risk4',.(location,outcome,origin,reference_wRMSE=wRMSE,reference_coverage=coverage)]
ls<-merge(ls,ref,by=c('location','outcome','origin'));ls[,percent_wRMSE_difference:=100*(wRMSE-reference_wRMSE)/reference_wRMSE]
fwrite(ls,file.path(out,'location_validation_comparisons.csv'))
wins<-ls[,.(locations=.N,lower_error=sum(wRMSE<reference_wRMSE-1e-9,na.rm=TRUE),higher_error=sum(wRMSE>reference_wRMSE+1e-9,na.rm=TRUE),median_percent_wRMSE_difference=median(percent_wRMSE_difference),min_coverage=min(coverage),median_coverage=median(coverage),max_coverage=max(coverage)),by=.(outcome,origin,model)]
fwrite(wins,file.path(out,'location_validation_summary.csv'))
dg<-fread(file.path(out,'model_diagnostics.csv'))
stopifnot(nrow(dg)==32*2*17*4*3*4)
fwrite(dg[,.(fits=.N,fallbacks=sum(fallback),invalid_backtransforms=sum(invalid_backtransform),median_condition_number=median(condition_number),max_condition_number=max(condition_number)),by=.(location,model,origin)],file.path(out,'diagnostic_summary.csv'))
fwrite(dg[,.(fits=.N,fallbacks=sum(fallback),invalid_backtransforms=sum(invalid_backtransform),median_condition_number=median(condition_number),max_condition_number=max(condition_number)),by=.(model,origin)],file.path(out,'regional_diagnostic_summary.csv'))
cc<-fread(file.path(out,'ecological_correlation_summary.csv'))
fwrite(cc[,.(locations=.N,median_location_r_levels=median(median_r_levels,na.rm=TRUE),min_location_r_levels=min(median_r_levels,na.rm=TRUE),max_location_r_levels=max(median_r_levels,na.rm=TRUE),median_location_r_changes=median(median_r_changes,na.rm=TRUE),min_location_r_changes=min(median_r_changes,na.rm=TRUE),max_location_r_changes=max(median_r_changes,na.rm=TRUE)),by=.(risk1,risk2)],file.path(out,'regional_correlation_summary.csv'))
cat('32-LOCATION SUMMARY COMPLETE\n');print(regional[year==2050]);print(regional_scores)
