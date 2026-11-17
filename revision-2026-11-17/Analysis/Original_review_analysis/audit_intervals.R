Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast)})
setDTthreads(1)
src<-'Dependence_analysis/study_inputs'
paf<-'Dependence_analysis'
out<-'Interval_audit';dir.create(out,recursive=TRUE,showWarnings=FALSE)
x<-readRDS(file.path(src,'inputs/analysis_inputs_32.rds'))
source(file.path(src,'code/model_functions.R'))
d<-copy(x$d);d[,outcome:=sub('DALYs .*','DALYs',measure)]
pr<-readRDS(file.path(paf,'forecast/forecasts_and_holdouts.rds'))
pp<-merge(pr[origin<2023],d[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'),all.x=TRUE)
stopifnot(!anyNA(pp$actual),!anyNA(pp$population),all(pp$population>0),all(is.finite(pp$se)),all(pp$se>=0))
pp[,horizon:=year-origin]
pp[,actual_link:=link_rate(actual,.BY$outcome),by=outcome]
pp[,lower:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome]
pp[,upper:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
pp[,covered_rate:=actual>=lower & actual<=upper]
pp[,covered_link:=actual_link>=mu-qnorm(.975)*se & actual_link<=mu+qnorm(.975)*se]
stopifnot(all(pp$covered_rate==pp$covered_link),all(pp$lower<=pp$rate),all(pp$rate<=pp$upper))
byh<-pp[,.(n=.N,wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),coverage=weighted.mean(covered_rate,population),unweighted_coverage=mean(covered_rate),weighted_mean_width=weighted.mean(upper-lower,population)),by=.(origin,model,outcome,horizon)]
fwrite(byh,file.path(out,'interval_audit_by_horizon.csv'))
pool<-pp[,.(n=.N,wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),coverage=weighted.mean(covered_rate,population)),by=.(origin,model,outcome)]
fwrite(pool,file.path(out,'interval_audit_pooled.csv'))
fwrite(pp[horizon<=5,.(n=.N,wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),coverage=weighted.mean(covered_rate,population)),by=.(origin,model,outcome)],file.path(out,'interval_audit_pooled_first5.csv'))
fwrite(pp[model=='risk4',.(rows=.N,RMSE=sqrt(mean((rate-actual)^2)),wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),MAE=mean(abs(rate-actual)),wMAE=weighted.mean(abs(rate-actual),population),MAPE=100*mean(abs(rate-actual)/actual),wMAPE=100*weighted.mean(abs(rate-actual)/actual,population),coverage=100*mean(covered_rate),wcoverage=100*weighted.mean(covered_rate,population)),by=.(origin,outcome)],file.path(out,'canonical_primary_metrics.csv'))
old<-fread(file.path(src,'reference/holdout.csv'))[model=='risk4'];old[,horizon:=year-2018]
metric<-function(a){a[,.(rows=.N,RMSE=sqrt(mean((rate-actual)^2)),wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),MAE=mean(abs(rate-actual)),wMAE=weighted.mean(abs(rate-actual),population),MAPE=100*mean(abs(rate-actual)/actual),wMAPE=100*weighted.mean(abs(rate-actual)/actual,population),coverage=100*mean(covered_rate),wcoverage=100*weighted.mean(covered_rate,population))]}
fwrite(pp[origin==2018 & model=='risk4',metric(.SD),by=.(location,outcome)],file.path(out,'canonical_primary_metrics_by_location.csv'))
fwrite(rbindlist(lapply(1:5,function(h){a<-pp[origin==2018 & model=='risk4' & horizon<=h,metric(.SD),by=outcome];a[,horizon:=h];a})),file.path(out,'canonical_primary_metrics_cumulative.csv'))
cmp<-merge(byh[origin==2018 & model=='risk4'],old,by=c('model','outcome','horizon'))
stopifnot(nrow(cmp)==20, max(abs(cmp$wRMSE-cmp$wrmse))<1e-6)
cmp[,coverage_difference:=coverage-weighted_coverage]
fwrite(cmp,file.path(out,'interval_audit_previous_results_check.csv'))
rr<-fread(file.path(src,'inputs/risk_weights.csv'));s<-merge(x$s,rr,by='rei');s[,v:=val/100]
mk<-function(origin){
 h<-2023-origin
 tr<-merge(s[year<=origin,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)],x$sdi,by=c('location','year'));tr[,period:='history']
 rs<-s[year<=origin][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
 ss<-x$sdi[year<=origin][order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location]
 fs<-rs[,.(year=origin+seq_len(h),v=plogis(bounded_logit(last)+seq_len(h)*slope)),by=.(location,sex,age,risk,RR)]
 ff<-ss[,.(year=origin+seq_len(h),sdi=plogis(bounded_logit(last)+seq_len(h)*slope)),by=location]
 fu<-merge(fs[,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)],ff,by=c('location','year'));fu[,period:='future']
 split(rbind(tr,fu),by=c('location','sex','age'),drop=TRUE)
}
ids<-unique(d[,.(location,sex,age,outcome)])[order(location,sex,age,outcome)]
# One deterministic series from every included location, cycling outcome, sex and age.
chosen<-rbindlist(lapply(seq_along(sort(unique(d$location))),function(i){
 loc<-sort(unique(d$location))[i];o<-c('Deaths','DALYs','Prevalence','Incidence')[(i-1)%%4+1]
 se<-c('Female','Male')[(i-1)%%2+1];ag<-sort(unique(d$age))[(i-1)%%17+1]
 ids[location==loc & outcome==o & sex==se & age==ag]
}))
stopifnot(nrow(chosen)==32,uniqueN(chosen$location)==32)
refs<-list()
for(origin in c(2010,2018)){
 cc<-mk(origin)
 for(i in seq_len(nrow(chosen))){
  a<-chosen[i];z<-d[location==a$location & sex==a$sex & age==a$age & outcome==a$outcome & year<=origin][order(year)]
  cov<-cc[[paste(a$location,a$sex,a$age,sep='.')]];cols<-c('sdi','risk_index')
  xt<-as.matrix(cov[period=='history'][order(year)][,..cols]);xf<-as.matrix(cov[period=='future'][order(year)][,..cols])
  fit<-fit_one(link_rate(z$Rate,a$outcome),nrow(xf),'risk4',xt,xf)
  native_lo<-inverse_rate(as.numeric(fit$fc$lower[,1]),a$outcome);native_hi<-inverse_rate(as.numeric(fit$fc$upper[,1]),a$outcome)
  # Filter the external cutoff scalar outside data.table column scoping.
  stored<-pp[location==a$location & sex==a$sex & age==a$age & outcome==a$outcome & model=='risk4']
  row_keep<-which(stored$origin==origin)
  stored<-stored[row_keep][order(year)]
  refs[[length(refs)+1]]<-cbind(a,data.table(origin=origin,points=nrow(stored),max_mu_diff=max(abs(fit$mu-stored$mu)),max_se_diff=max(abs(fit$se-stored$se)),max_lower_diff=max(abs(native_lo-stored$lower)),max_upper_diff=max(abs(native_hi-stored$upper))))
 }
}
ref<-rbindlist(refs)
fwrite(ref,file.path(out,'interval_native_refit_check.csv'))
stopifnot(nrow(ref)==64,all(ref$max_mu_diff<1e-6),all(ref$max_se_diff<1e-6),all(ref$max_lower_diff<1e-5),all(ref$max_upper_diff<1e-5))
fwrite(data.table(check=c('missing_target_or_population','nonpositive_population','invalid_standard_error','rate_link_coverage_disagreement','lower_exceeds_point_or_point_exceeds_upper'),failures=0L,rows=nrow(pp)),file.path(out,'interval_audit_checks.csv'))
writeLines(capture.output(sessionInfo()),file.path(out,'sessionInfo.txt'))
cat('INTERVAL AUDIT PASSED',nrow(pp),'rows; native refits',nrow(ref),'\n')
print(pool[model=='risk4']);print(byh[model=='risk4' & outcome=='Deaths' & horizon%in%c(1,5,13)])
