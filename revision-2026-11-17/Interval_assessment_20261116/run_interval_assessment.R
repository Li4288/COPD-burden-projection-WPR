Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages(library(data.table))
setDTthreads(1)
args<-commandArgs(trailingOnly=TRUE)
A<-normalizePath(args[1],winslash='/');O<-normalizePath(args[2],winslash='/')
plan<-c(
 'Exploratory interval assessment for the confirmed direction-restricted ARIMAX model.',
 'Freeze this rule before calculating the current test summaries. Existing model-development choices used earlier validation results; this is not independent confirmation.',
 'Keep every deterministic forecast, original SE, RMSE and original interval unchanged.',
 'Calibration rows: reference forecasts from origins 2010 and 2016, target year <=2018. Test: origin 2018, target years 2019-2023, all 1088 strata per outcome/year.',
 'Mortality interval link: logit(rate/100000); other links: existing logit prevalence and log DALYs/incidence. Mortality center is unchanged; interval link is a new distributional assumption, not an ARIMAX refit.',
 'Mortality native scale approximation: original log-rate SE/(1-p), delta method at unchanged forecast p. No death-draw truncation.',
 'For each outcome/horizon 1-8, use population-weighted empirical 95th percentile of absolute interval-link prediction error in calibration rows. Use cumulative maximum over horizons as an explicit nondecreasing error envelope.',
 'Adjusted radius = max(1.959964*interval-link native SE, calibration envelope). Do not choose a different rule based on test results.',
 'Evaluate original, support-respecting native, and adjusted intervals by population-weighted coverage, mean width and 95% interval score; report each horizon, pooled results, unweighted and China-excluded sensitivity.',
 '95% interval score = width +40*(lower-actual) if below +40*(actual-upper) if above. Lower is better. Calibration targets are dependent; no conformal or finite-sample coverage guarantee is claimed.',
 '2050: extrapolate horizon-8 envelope by sqrt(27/8) and separately 27/8; use max with native radius. Both are stress assumptions, not validated horizon-27 calibration.',
 'Aggregate 2000 Gaussian copula simulations for each extrapolation and rho 0,0.5,1 across all 1088 strata; interval-link normal marginals. Seed 20261116. Rho is a sensitivity assumption, not estimated dependence.',
 'Report fixed-path model ranges for reference inputs only; omit full parameter/model-selection/GBD/future-input uncertainty. Empirical error envelope is not explicit propagation of those sources.',
 'Do not promote a new 2050 interval to the main figure/table solely because coverage rises. Report interval-score and width trade-offs. No new model superiority or causal claim.'
)
writeLines(plan,file.path(O,'ANALYSIS_PLAN.txt'))
v<-as.data.table(readRDS(file.path(A,'Primary_nonnegative/holdout_predictions.rds')))[scenario=='reference']
f<-as.data.table(readRDS(file.path(A,'Primary_nonnegative/future_predictions.rds')))[scenario=='reference' & year==2050]
stopifnot(all(v$se>0),all(is.finite(v$mu)),all(f$rate>0),all(f[outcome%chin%c('Deaths','Prevalence')]$rate<1e5))
orig<-copy(v);v[,horizon:=year-origin]
link<-function(y,o){if(o%chin%c('Deaths','Prevalence'))qlogis(pmin(pmax(y/1e5,1e-12),1-1e-12)) else log(pmax(y,1e-12))}
inv<-function(z,o){if(o%chin%c('Deaths','Prevalence'))plogis(z)*1e5 else exp(z)}
v[,interval_center:=link(pred,.BY$outcome),by=outcome]
v[,actual_link:=link(actual,.BY$outcome),by=outcome]
v[,interval_se:=if(.BY$outcome=='Deaths')se/(1-pred/1e5) else se,by=outcome]
v[,abs_error:=abs(actual_link-interval_center)]
cal<-v[origin%in%c(2010L,2016L)&year<=2018L]
stopifnot(max(cal$year)==2018L,min(cal$year)==2011L)
wq<-function(z,w,p=.95){i<-order(z);z<-z[i];w<-w[i];z[which(cumsum(w)/sum(w)>=p)[1]]}
q<-cal[,.(n=.N,origins=paste(sort(unique(origin)),collapse=';'),first_year=min(year),last_year=max(year),q95_abs_error=wq(abs_error,population)),by=.(outcome,horizon)]
setorder(q,outcome,horizon);q[,error_envelope:=cummax(q95_abs_error),by=outcome]
stopifnot(nrow(q)==32L,all(q$horizon%in%1:8))
fwrite(q,file.path(O,'calibration_envelopes.csv'))
fwrite(cal[,.(location,sex,age,outcome,origin,year,horizon,actual,pred,population,interval_center,actual_link,interval_se,abs_error)],file.path(O,'calibration_rows.csv.gz'))
test<-merge(v[origin==2018L],q[,.(outcome,horizon,error_envelope)],by=c('outcome','horizon'))
stopifnot(nrow(test)==21760L,min(test$year)==2019L,uniqueN(test[,.(location,sex,age,outcome,year)])==21760L)
z95<-qnorm(.975)
test[,new_radius:=pmax(z95*interval_se,error_envelope)]
rows<-rbindlist(lapply(c('Original','Bounded native','Historical error envelope'),function(md){
 a<-copy(test);a[,method:=md];a[,radius_used:=NA_real_]
 if(md=='Original'){a[,lower:=lo];a[,upper:=hi]} else {
  a[,radius_used:=if(md=='Bounded native')z95*interval_se else new_radius]
  a[,lower:=inv(interval_center-radius_used,.BY$outcome),by=outcome]
  a[,upper:=inv(interval_center+radius_used,.BY$outcome),by=outcome]
 }
 a[,width:=upper-lower]
 a[,covered:=actual>=lower & actual<=upper]
 a[,interval_score:=width+40*pmax(lower-actual,0)+40*pmax(actual-upper,0)]
 a
}))
metrics<-function(x){list(n=nrow(x),weighted_coverage_pct=100*weighted.mean(x$covered,x$population),unweighted_coverage_pct=100*mean(x$covered),mean_width=weighted.mean(x$width,x$population),mean_interval_score=weighted.mean(x$interval_score,x$population),RMSE=sqrt(weighted.mean((x$pred-x$actual)^2,x$population)))}
summary<-rows[,metrics(.SD),by=.(outcome,method)]
perh<-rows[,metrics(.SD),by=.(outcome,horizon,method)]
noChina<-rows[location!='China',metrics(.SD),by=.(outcome,method)]
perloc<-rows[,metrics(.SD),by=.(location,outcome,method)]
stopifnot(all(summary[,.(same=diff(range(RMSE))<1e-12),by=outcome]$same))
fwrite(summary,file.path(O,'test_summary.csv'));fwrite(perh,file.path(O,'test_by_horizon.csv'))
fwrite(noChina,file.path(O,'test_excluding_China.csv'));fwrite(perloc,file.path(O,'test_by_location.csv'))
fwrite(rows[,.(location,sex,age,outcome,origin,year,horizon,actual,pred,population,method,lower,upper,covered,width,interval_score)],file.path(O,'test_intervals.csv.gz'))
# Exact preservation checks compare archived original intervals, not new distribution assumptions.
stopifnot(all(rows[method=='Original']$lower==rows[method=='Original']$lo),all(rows[method=='Original']$upper==rows[method=='Original']$hi))
f[,interval_center:=link(rate,.BY$outcome),by=outcome]
f[,interval_se:=if(.BY$outcome=='Deaths')se/(1-rate/1e5) else se,by=outcome]
f<-merge(f,q[horizon==8L,.(outcome,error_envelope)],by='outcome')
f[,horizon:=27L]
future<-list();nsim<-2000L
set.seed(20261116)
for(o in sort(unique(f$outcome))){
 a<-f[outcome==o];setorder(a,location,sex,age)
 n<-nrow(a);stopifnot(n==1088L)
 independent<-matrix(rnorm(n*nsim),nrow=n);common<-rnorm(nsim)
 for(growth in c('sqrt horizon','linear horizon')){
  fac<-if(growth=='sqrt horizon')sqrt(27/8) else 27/8
  radius<-pmax(z95*a$interval_se,a$error_envelope*fac);sigma<-radius/z95
  for(rho in c(0,.5,1)){
   errors<-sqrt(1-rho)*independent+matrix(rep(sqrt(rho)*common,each=n),nrow=n)
   eta<-a$interval_center+sigma*errors
   draws<-inv(eta,o)
   counts<-colSums(draws*a$population/1e5)
   china<-colSums(draws[a$location=='China',,drop=FALSE]*a[location=='China']$population/1e5)
   stopifnot(all(is.finite(counts)),all(is.finite(china)))
   if(o%chin%c('Deaths','Prevalence'))stopifnot(all(draws>=0),all(draws<=1e5))
   for(sc in c('Study aggregate','China')){
    z<-if(sc=='China')china else counts;aa<-if(sc=='China')a[location=='China'] else a
    future[[length(future)+1L]]<-data.table(outcome=o,scope=sc,growth,rho,n_sim=nsim,horizon=27,
     center=sum(aa$number),simulation_median=median(z),lower=unname(quantile(z,.025)),upper=unname(quantile(z,.975)),
     envelope_h8=unique(aa$error_envelope),envelope_h27=unique(aa$error_envelope)*fac,
     description='Assumption-dependent fixed-path simulation range; not calibrated 2050 interval')
   }
  }
 }
}
future<-rbindlist(future);fwrite(future,file.path(O,'2050_simulation_sensitivities.csv'))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
checks<-data.table(check=c('Calibration target years end by 2018','Test targets start in 2019','All test strata retained','Original point forecasts unchanged','Original intervals retained','Support-respecting death and prevalence simulations','No main model refit','No calibrated 2050 claim'),passed=TRUE)
fwrite(checks,file.path(O,'checks.csv'))
cat('CALIBRATION_TARGETS=',nrow(cal),'; TEST_TARGETS=',nrow(test),'; TEST_ORIGIN=2018; CALIBRATION_LATEST=2018\n',sep='')
print(summary,digits=7)
print(future[scope=='Study aggregate'&outcome=='Deaths'],digits=7)
cat('ALL CHECKS PASSED; POINT FORECASTS AND RMSE UNCHANGED; 2050 CALIBRATION NOT ESTABLISHED\n')
