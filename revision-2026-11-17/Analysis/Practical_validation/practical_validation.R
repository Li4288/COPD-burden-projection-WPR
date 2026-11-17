# Run from this package Analysis directory. An optional first argument overrides the local input directory.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
arg<-commandArgs(trailingOnly=TRUE)
SRC<-normalizePath(if(length(arg))arg[1] else '.',winslash='/')
O<-normalizePath('Practical_validation',winslash='/');dir.create(file.path(O,'cache'),showWarnings=FALSE)
source(file.path(SRC,'Working/ARIMAX32_code/code/model_functions.R'))
x<-readRDS(file.path(SRC,'Working/ARIMAX32_code/inputs/analysis_inputs_32.rds'))
rr<-fread(file.path(SRC,'Working/ARIMAX32_code/inputs/risk_weights.csv'))
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)];id<-c('location','sex','age','year')
src<-parse(file=file.path(SRC,'Working/ARIMAX32_code/code/fit32.R'))
for(e in src)if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('mk')))eval(e)
origins<-c(2002L,2009L,2016L);covs<-lapply(origins,mk)
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
stopifnot(length(tasks)==4352L)
one<-function(t){
 p<-list();d<-list();key<-t[1,.(location,sex,age,outcome)]
 for(j in seq_along(origins)){
  origin<-origins[j];C<-covs[[j]][[paste(key$location,key$sex,key$age,sep='.')]]
  tr<-C[scenario=='history'][order(year)];fu<-C[scenario=='reference'&year<=origin+7L][order(year)]
  y<-t[year<=origin][order(year)];z<-link_rate(y$Rate,key$outcome)
  stopifnot(nrow(fu)==7L,nrow(tr)==length(z),max(y$year)==origin)
  xt<-as.matrix(tr[,.(sdi,risk_index)]);xf<-as.matrix(fu[,.(sdi,risk_index)])
  for(md in c('risk4','arima','ets','drift')){
   f<-fit_one(z,7L,md,xt,xf)
   last<-if(md=='risk4')tail(as.numeric(residuals(f$fit)),1) else 0
   stopifnot(length(last)==1L,is.finite(last))
   d[[length(d)+1L]]<-cbind(key,data.table(origin,training_n=length(z),last_innovation=last),f$diag)
   for(label in if(md=='risk4')c('original','innovation_correction') else md){
    mu<-f$mu+if(label=='innovation_correction')last else 0
    p[[length(p)+1L]]<-cbind(key,data.table(origin,model=label,year=fu$year,horizon=1:7,mu,se=f$se))
   }
  }
 }
 list(p=rbindlist(p),d=rbindlist(d))
}
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/20))
job<-function(i){f<-file.path(O,'cache',sprintf('%03d.rds',i));if(!file.exists(f)){z<-lapply(tasks[batches[[i]]],one);saveRDS(list(p=rbindlist(lapply(z,'[[','p')),d=rbindlist(lapply(z,'[[','d'))),f)};TRUE}
paths<-file.path(O,'cache',sprintf('%03d.rds',seq_along(batches)));remaining<-which(!file.exists(paths))
cat('Seven-year assessment:',4352*3*4,'fits;',length(remaining),'batches remaining\n',flush=TRUE)
if(length(remaining)){
 cl<-makeCluster(8,outfile='practical_validation_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('O','job','batches','tasks','one','origins','covs','link_rate','inverse_rate','bounded_logit','fit_one','model_columns'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
caches<-lapply(paths,readRDS);p<-rbindlist(lapply(caches,'[[','p'));dg<-rbindlist(lapply(caches,'[[','d'))
p<-merge(p,base[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
p[,rate:=inverse_rate(mu,.BY$outcome),by=outcome]
p[,error_link:=link_rate(actual,.BY$outcome)-mu,by=outcome]
p[,lower:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome]
p[,upper:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
stopifnot(nrow(p)==4352*3*5*7,nrow(dg)==52224L,!anyNA(p),all(is.finite(p$rate)),all(is.finite(p$error_link)))
saveRDS(p,file.path(O,'holdout_predictions.rds'));fwrite(dg,file.path(O,'fit_diagnostics.csv'))
fwrite(dg[,.(fits=.N,fallbacks=sum(fallback),warning_fits=sum(nchar(warnings)>0)),by=.(origin,model)],file.path(O,'fit_summary.csv'))
wquant<-function(v,w,prob){i<-order(v);v[i][which(cumsum(w[i])/sum(w)>=prob)[1L]]}
qs<-list();up<-list();j<-0L
for(origin_now in c(2009L,2016L)){
 cal<-copy(p[origin+7L<=origin_now])
 stopifnot(max(cal$year)<=origin_now)
 cal[,weight:=population/sum(population),by=.(origin,model,outcome,horizon)]
 q<-cal[,.(q025=wquant(error_link,weight,.025),q975=wquant(error_link,weight,.975),calibration_origins=uniqueN(origin),calibration_n=.N,calibration_last_year=max(year)),by=.(model,outcome,horizon)]
 q[,assessment_origin:=origin_now];q[,qlo:=pmin(q025,0)];q[,qhi:=pmax(q975,0)]
 z<-merge(p[origin==origin_now],q,by=c('model','outcome','horizon'))
 z[,lower:=inverse_rate(mu+qlo,.BY$outcome),by=outcome]
 z[,upper:=inverse_rate(mu+qhi,.BY$outcome),by=outcome]
 j<-j+1L;qs[[j]]<-q;up[[j]]<-z
}
factors<-rbindlist(qs);updated<-rbindlist(up)
fwrite(factors,file.path(O,'prior_error_quantiles.csv'))
native<-copy(p);native[,method:='native_conditional'];updated[,method:='prior_empirical_error']
v<-rbindlist(list(native,updated),fill=TRUE)
v[,raw_lower:=lower];v[,raw_upper:=upper]
v[,lower:=pmax(0,lower)]
v[outcome%chin%c('Deaths','Prevalence'),upper:=pmin(1e5,upper)]
v[,interval_support_adjusted:=raw_lower!=lower | raw_upper!=upper]
v[,invalid_interval:=!is.finite(lower)|!is.finite(upper)|lower>upper]
v[,invalid_center:=!is.finite(rate)|rate<0 | (outcome%chin%c('Deaths','Prevalence') & rate>1e5)]
metric<-function(z){
 w<-z$population;obs<-weighted.mean(z$actual,w);e<-z$rate-z$actual
 score<-z$upper-z$lower+40*pmax(z$lower-z$actual,0)+40*pmax(z$actual-z$upper,0)
 list(n=nrow(z),wRMSE=sqrt(weighted.mean(e^2,w)),normalized_wRMSE_pct=100*sqrt(weighted.mean(e^2,w))/obs,
  signed_bias_pct=100*sum(w*e)/sum(w*z$actual),coverage_pct=100*weighted.mean(!z$invalid_interval & z$actual>=z$lower & z$actual<=z$upper,w),
  mean_width=weighted.mean(z$upper-z$lower,w),normalized_width_pct=100*weighted.mean(z$upper-z$lower,w)/obs,
  interval_score=weighted.mean(score,w),normalized_interval_score_pct=100*weighted.mean(score,w)/obs,
  invalid_centers=sum(z$invalid_center),invalid_intervals=sum(z$invalid_interval),support_adjustments=sum(z$interval_support_adjusted))
}
saveRDS(v,file.path(O,'assessment_predictions.rds'))
fwrite(v[,metric(.SD),by=.(origin,model,outcome,method)],file.path(O,'pooled_metrics.csv'))
fwrite(v[,metric(.SD),by=.(origin,model,outcome,method,horizon)],file.path(O,'horizon_metrics.csv'))
fwrite(v[horizon==7,metric(.SD),by=.(origin,model,outcome,method)],file.path(O,'endpoint_metrics.csv'))
fwrite(v[,metric(.SD),by=.(location,origin,model,outcome,method)],file.path(O,'location_metrics.csv'))
fwrite(v[location!='China',metric(.SD),by=.(origin,model,outcome,method)],file.path(O,'excluding_China_metrics.csv'))
fwrite(v[,.(centers_above_population=sum(invalid_center),nonfinite_raw_bounds=sum(!is.finite(raw_lower)|!is.finite(raw_upper)),max_center=max(rate),max_raw_upper=max(raw_upper)),by=.(origin,model,outcome,method)],file.path(O,'plausibility.csv'))
# Assess the chosen earlier all-model rule without silently replacing it.
selected<-fread(file.path(SRC,'Original_selection/selected_models.csv'))[scope=='all_models',.(outcome,selected_model=model,selection_score)]
selected_result<-merge(fread(file.path(O,'pooled_metrics.csv'))[origin==2016],selected,by='outcome')
selected_result[,selected_by_earlier_rule:=model==selected_model]
fwrite(selected_result,file.path(O,'earlier_selection_assessment.csv'))
checks<-data.table(check=c('all_fits','all_prediction_rows','all_unique','calibration_precedes_assessment','all_strata_each_model_horizon','same_centers_after_interval_change'),passed=c(nrow(dg)==52224L,nrow(p)==456960L,!anyDuplicated(p[,.(location,sex,age,outcome,origin,model,year)]),all(factors$calibration_last_year<=factors$assessment_origin),all(p[,.N,by=.(origin,model,outcome,horizon)]$N==1088L),all(updated$rate==inverse_rate(updated$mu,'Deaths'))))
# Prevalence uses logit, so verify unchanged means with the original stored rows.
cmp<-merge(updated[,.(location,sex,age,outcome,origin,model,year,rate)],p[,.(location,sex,age,outcome,origin,model,year,rate)],by=c('location','sex','age','outcome','origin','model','year'),suffixes=c('_new','_old'))
checks[check=='same_centers_after_interval_change',passed:=all(cmp$rate_new==cmp$rate_old)]
fwrite(checks,file.path(O,'analysis_checks.csv'));stopifnot(all(checks$passed))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
cat('COMPLETE\n');print(fread(file.path(O,'pooled_metrics.csv'))[origin==2016&model=='innovation_correction']);print(fread(file.path(O,'endpoint_metrics.csv'))[origin==2016&model=='innovation_correction'])
