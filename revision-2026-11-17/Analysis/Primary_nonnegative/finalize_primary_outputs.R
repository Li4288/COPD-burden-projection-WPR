suppressPackageStartupMessages(library(data.table));setDTthreads(1)
O<-'Primary_nonnegative';source('Working/ARIMAX32_code/code/model_functions.R')
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds');b<-copy(x$d);b[,outcome:=sub('DALYs .*','DALYs',measure)]
f<-readRDS(file.path(O,'future_predictions.rds'));v<-readRDS(file.path(O,'holdout_predictions.rds'))
dg<-fread(file.path(O,'fit_diagnostics.csv'))[model=='nonnegative_exposure']
old<-readRDS('Exposure_constraint/predictions.rds')[model=='nonnegative_exposure']
new<-readRDS(file.path(O,'predictions.rds'))[model=='nonnegative_exposure']
key<-c('location','sex','age','outcome','origin','year','scenario')
q<-merge(new,old,by=key,suffixes=c('_new','_old'));stopifnot(nrow(q)==nrow(old),max(abs(q$mu_new-q$mu_old))<1e-10,max(abs(q$se_new-q$se_old))<1e-10)
fwrite(data.table(check=c('All candidate forecasts reproduced','Means reproduced','SEs reproduced'),passed=c(nrow(q)==nrow(old),max(abs(q$mu_new-q$mu_old))<1e-10,max(abs(q$se_new-q$se_old))<1e-10),value=c(nrow(q),max(abs(q$mu_new-q$mu_old)),max(abs(q$se_new-q$se_old)))),file.path(O,'candidate_reproduction_checks.csv'))
ds<-copy(dg);ds[,model:='risk4'];ds[,fallback:=original_fallback|nchar(boundary_failure)>0];ds[,failure:=paste(original_failure,boundary_failure,sep=' | ')];ds[,warnings:=paste(original_warnings,boundary_warnings,sep=' | ')]
fwrite(ds,'Working/diagnostics.csv')
fwrite(ds[,.(fits=.N,fallback=sum(fallback),boundary_refits=sum(boundary_refit),boundary_failures=sum(nchar(boundary_failure)>0),zero_exposure=sum(beta_exposure==0),LB_evaluated=sum(is.finite(lb_p)),LB_pass=sum(lb_p>.05,na.rm=TRUE)),by=.(origin,outcome)],file.path(O,'diagnostic_summary.csv'))
fwrite(ds[,.(fits=.N,fallback=sum(fallback),LB_evaluated=sum(is.finite(lb_p)),LB_pass=sum(lb_p>.05,na.rm=TRUE),min_lag=min(lb_lag),max_lag=max(lb_lag)),by=.(location,outcome,origin)],file.path(O,'location_diagnostics.csv'))
locs<-fread('Working/Supplement_32/derived/PM_locations.csv',sep=',')$location;stopifnot(length(locs)==25L)
scopes<-list('25 matched locations'=locs,'SDI below 0.5'=c('Cambodia','Papua New Guinea','Solomon Islands','Vanuatu'))
ax<-fread('Review_followup/additional_exposure_2050_sensitivity.csv')
for(sc in names(scopes))for(o in unique(ax$outcome)){
 n<-f[scenario=='reference'&year==2050&outcome==o&location%chin%scopes[[sc]],sum(number)]
 ax[scope==sc&outcome==o&model=='risk4',count:=n];ax[scope==sc&outcome==o,reference:=n]
}
ax[,difference:=count-reference];ax[,percent_change:=100*(count/reference-1)];fwrite(ax,file.path(O,'added_exposure_comparison.csv'))
scores<-function(z){e<-z$pred-z$actual;w<-z$population;list(n=nrow(z),wRMSE=sqrt(weighted.mean(e^2,w)),wMAE=weighted.mean(abs(e),w),coverage_pct=100*weighted.mean(z$actual>=z$lo&z$actual<=z$hi,w))}
ms<-v[origin==2018&location%chin%locs,scores(.SD),by=outcome];ms[,model:='Restricted four-risk ARIMAX']
ar<-fread('Working/Supplement_32/derived/PM_model_scores.csv')[model!='risk4'];ar[,coverage_pct:=wCoverage]
fwrite(rbindlist(list(ms,ar),fill=TRUE),file.path(O,'matched_added_exposure_validation.csv'))
sd<-fread('Innovation/sdi_adjusted_validation.csv');print(sd)
# Full-model and index-removal models each retain their own training innovation.
full<-v[origin==2018,scores(.SD),by=outcome];full[,model:='Direction-restricted ARIMAX']
fwrite(full,file.path(O,'full_model_ablation_metrics.csv'))
death<-f[scenario=='reference'&year==2050&outcome=='Deaths']
death[,upper_population_mass_pct:=100*pnorm((log(1e5)-mu)/se,lower.tail=FALSE)]
death[se==0,upper_population_mass_pct:=ifelse(mu>=log(1e5),100,0)]
fwrite(death[order(-upper_population_mass_pct),.(location,sex,age,rate,mu,se,population,upper_population_mass_pct)],file.path(O,'death_predictive_support_diagnostics.csv'))
raw<-fread(file.path(O,'Raw_interval_diagnostics/Table1_data.csv'));bounded<-fread('Working/Table1_data.csv')
ab<-merge(raw,bounded,by=c('location','outcome'),suffixes=c('_raw','_bounded'))
fwrite(ab[,.(location,outcome,point_raw=n50_raw,point_bounded=n50_bounded,lower_raw=nlo_raw,upper_raw=nhi_raw,lower_bounded=nlo_bounded,upper_bounded=nhi_bounded)],file.path(O,'raw_vs_bounded_intervals.csv'))
stopifnot(max(abs(ab$n50_raw-ab$n50_bounded))==0)
fwrite(f[,.(n=.N,nonfinite=sum(!is.finite(rate)),negative=sum(rate<0),above_population=sum(outcome%chin%c('Deaths','Prevalence')&rate>1e5)),by=.(outcome,scenario)],file.path(O,'future_support_checks.csv'))
t1<-bounded[location=='Study aggregate'];t1[,percent_lower:=100*(nlo/n23-1)];t1[,percent_upper:=100*(nhi/n23-1)];fwrite(t1,file.path(O,'abstract_ranges.csv'))
# Benchmark future totals retain their own model scope. Main row is replaced.
alts<-fread('Innovation/main_and_alternative_2050.csv')[model!='Revised ARIMAX']
main<-bounded[location=='Study aggregate',.(model='Primary direction-restricted ARIMAX',outcome,year=2050,count=n50,asr=asr50,baseline=n23,change_pct=pct,lower=nlo,upper=nhi)]
fwrite(rbindlist(list(main,alts),fill=TRUE),file.path(O,'alternative_2050_totals.csv'))
# Adult 2040 study reference counts replace the prior model's column.
published<-fread('Working/Supplement_32/derived/foreman_published_2040.csv');published[,study_adult_2040:=NULL]
published<-merge(published,f[year==2040&scenario=='reference'&outcome=='Deaths',.(study_adult_2040=sum(number)),by=location],by='location')
fwrite(published,file.path(O,'published_2040_comparison.csv'))
cat('FINAL PRIMARY OUTPUTS VERIFIED\n');print(fread(file.path(O,'diagnostic_summary.csv')));print(ax[outcome=='Deaths'])
