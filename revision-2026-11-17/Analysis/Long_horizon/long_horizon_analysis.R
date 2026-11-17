# Run from Analysis. Fixed plan: Long_horizon/analysis_plan.json.
# These diagnostics do not select a model or recalibrate the production 2050 intervals.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
B<-normalizePath('.',winslash='/');O<-file.path(B,'Long_horizon')
dir.create(file.path(O,'cache'),showWarnings=FALSE)
source(file.path(B,'Working/ARIMAX32_code/code/model_functions.R'))
x<-readRDS(file.path(B,'Working/ARIMAX32_code/inputs/analysis_inputs_32.rds'))
rr<-fread(file.path(B,'Working/ARIMAX32_code/inputs/risk_weights.csv'))
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
id<-c('location','sex','age','year')
src<-parse(file=file.path(B,'Working/ARIMAX32_code/code/fit32.R'))
for(e in src)if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('mk')))eval(e)
origins<-c(1996L,2000L,2003L);covs<-lapply(origins,mk)
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
stopifnot(length(tasks)==4352L,min(base$year)==1990,max(base$year)==2023)
one<-function(t){
 p<-list();d<-list();key<-t[1,.(location,sex,age,outcome)]
 for(j in seq_along(origins)){
  origin<-origins[j];h<-2023L-origin;C<-covs[[j]][[paste(key$location,key$sex,key$age,sep='.')]]
  tr<-C[scenario=='history'][order(year)];fu<-C[scenario=='reference'][order(year)]
  y<-t[year<=origin][order(year)];z<-link_rate(y$Rate,key$outcome)
  stopifnot(nrow(y)==origin-1989L,nrow(tr)==nrow(y),max(y$year)==origin,nrow(fu)==h,identical(as.integer(fu$year),seq.int(origin+1L,2023L)))
  xt<-as.matrix(tr[,.(sdi,risk_index)]);xf<-as.matrix(fu[,.(sdi,risk_index)])
  for(md in c('risk4','arima','ets','drift')){
   f<-fit_one(z,h,md,xt,xf)
   last<-if(md=='risk4')tail(as.numeric(residuals(f$fit)),1) else 0
   stopifnot(length(last)==1L,is.finite(last))
   d[[length(d)+1L]]<-cbind(key,data.table(origin,training_n=length(z),last_innovation=last),f$diag)
   for(label in if(md=='risk4')c('original','innovation_correction') else md){
    mu<-f$mu+if(label=='innovation_correction')last else 0
    p[[length(p)+1L]]<-cbind(key,data.table(origin,model=label,year=fu$year,horizon=seq_len(h),mu,se=f$se))
   }
  }
 }
 list(p=rbindlist(p),d=rbindlist(d))
}
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/20))
job<-function(i){f<-file.path(O,'cache',sprintf('%03d.rds',i));if(!file.exists(f)){z<-lapply(tasks[batches[[i]]],one);saveRDS(list(p=rbindlist(lapply(z,'[[','p')),d=rbindlist(lapply(z,'[[','d'))),f)};TRUE}
paths<-file.path(O,'cache',sprintf('%03d.rds',seq_along(batches)))
remaining<-which(!file.exists(paths))
cat('Long horizon:',length(tasks)*length(origins)*4,'fits;',length(remaining),'batches remaining\n',flush=TRUE)
if(length(remaining)){
 cl<-makeCluster(8,outfile='long_horizon_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('O','job','batches','tasks','one','origins','covs','link_rate','inverse_rate','bounded_logit','fit_one','model_columns'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
cache<-lapply(paths,readRDS);p<-rbindlist(lapply(cache,'[[','p'));dg<-rbindlist(lapply(cache,'[[','d'))
stopifnot(nrow(dg)==4352*3*4,nrow(p)==4352*5*sum(2023-origins))
p<-merge(p,base[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
p[,rate:=inverse_rate(mu,.BY$outcome),by=outcome]
p[,lower:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome]
p[,upper:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
stopifnot(!anyNA(p),all(p$population>0),all(p$se>=0),!anyDuplicated(p[,.(location,sex,age,outcome,origin,model,year)]))
saveRDS(p,file.path(O,'holdout_predictions.rds'));fwrite(dg,file.path(O,'fit_diagnostics.csv'))
metric<-function(z,measure){
 w<-z$population;e<-z$rate-z$actual;a<-weighted.mean(z$actual,w)
 list(n=nrow(z),observed_mean_rate=a,predicted_mean_rate=weighted.mean(z$rate,w),
  wRMSE=sqrt(weighted.mean(e^2,w)),normalized_wRMSE_pct=100*sqrt(weighted.mean(e^2,w))/a,
  relative_absolute_error_pct=100*sum(w*abs(e))/sum(w*z$actual),signed_bias_pct=100*sum(w*e)/sum(w*z$actual),
  coverage_pct=100*weighted.mean(z$actual>=z$lower&z$actual<=z$upper,w),
  mean_interval_width=weighted.mean(z$upper-z$lower,w),nonfinite_centers=sum(!is.finite(z$rate)),
  centers_above_population=sum(measure%chin%c('Deaths','Prevalence') & z$rate>1e5),
  nonfinite_bounds=sum(!is.finite(z$lower)|!is.finite(z$upper)))
}
h<-p[,metric(.SD,.BY$outcome),by=.(origin,model,outcome,horizon)][order(origin,model,outcome,horizon)]
fwrite(h,file.path(O,'metrics_by_horizon.csv'))
end<-h[origin+horizon==2023];end[,training_n:=origin-1989L]
fwrite(end,file.path(O,'endpoint_metrics.csv'))
fwrite(p[,metric(.SD,.BY$outcome),by=.(origin,model,outcome)],file.path(O,'pooled_metrics.csv'))
fwrite(dg[,.(fits=.N,fallbacks=sum(fallback),warnings=sum(nchar(warnings)>0),median_p=as.numeric(median(p,na.rm=TRUE)),median_q=as.numeric(median(q,na.rm=TRUE))),by=.(origin,model)],file.path(O,'fit_summary.csv'))

# Exploratory interval update: calibrate 2016-2022 only; assess 2023 only.
# No 2023 endpoint score enters any multiplier. This is not a 1996-issued interval.
cal<-copy(p[origin==1996 & model=='innovation_correction' & year%between%c(2016,2022)])
cal[,score:=abs(link_rate(actual,.BY$outcome)-mu)/se,by=outcome]
stopifnot(!anyNA(cal$score),all(is.finite(cal$score)))
wquant<-function(v,w,prob=.95){o<-order(v);v[o][which(cumsum(w[o])/sum(w)>=prob)[1L]]}
factors<-cal[,.(calibration_n=.N,calibration_first_year=min(year),calibration_last_year=max(year),score95=wquant(score,population)),by=outcome]
factors[,multiplier:=pmax(1,score95/qnorm(.975))]
stopifnot(all(is.finite(factors$multiplier)),all(factors$calibration_last_year==2022))
test<-merge(p[origin==1996 & model=='innovation_correction' & year==2023],factors,by='outcome')
test[,native_lower:=lower];test[,native_upper:=upper]
test[,lower:=inverse_rate(mu-qnorm(.975)*se*multiplier,.BY$outcome),by=outcome]
test[,upper:=inverse_rate(mu+qnorm(.975)*se*multiplier,.BY$outcome),by=outcome]
test[,model:='interval_update_diagnostic']
fwrite(factors,file.path(O,'interval_update_factors.csv'))
fwrite(test[,metric(.SD,.BY$outcome),by=.(origin,model,outcome,horizon)],file.path(O,'interval_update_2023_metrics.csv'))
saveRDS(test,file.path(O,'interval_update_2023_predictions.rds'))
fwrite(rbindlist(list(p[origin==1996&year==2023&model=='innovation_correction'][,metric(.SD,.BY$outcome),by=.(origin,model,outcome,horizon)],test[,metric(.SD,.BY$outcome),by=.(origin,model,outcome,horizon)])),file.path(O,'native_vs_interval_update.csv'))

# Within-series years are strongly dependent. Location summaries expose heterogeneity.
fwrite(p[year==2023,metric(.SD,.BY$outcome),by=.(location,origin,model,outcome,horizon)],file.path(O,'location_endpoint_metrics.csv'))
fwrite(test[,metric(.SD,.BY$outcome),by=.(location,origin,model,outcome,horizon)],file.path(O,'location_interval_update_metrics.csv'))
# Repeat all pooled metrics without China, a fixed sensitivity, not selective exclusion.
fwrite(p[year==2023&location!='China',metric(.SD,.BY$outcome),by=.(origin,model,outcome,horizon)],file.path(O,'endpoint_metrics_excluding_China.csv'))
fwrite(test[location!='China',metric(.SD,.BY$outcome),by=.(origin,model,outcome,horizon)],file.path(O,'interval_update_excluding_China.csv'))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
checks<-data.table(check=c('expected_fit_count','expected_prediction_rows','complete_unique_rows','no_assessment_year_in_calibration','one_27year_origin'),passed=c(nrow(dg)==52224,nrow(p)==4352*5*70,!anyNA(p)&&!anyDuplicated(p[,.(location,sex,age,outcome,origin,model,year)]),max(cal$year)<min(test$year),uniqueN(p[horizon==27,origin])==1))
fwrite(checks,file.path(O,'analysis_checks.csv'));stopifnot(all(checks$passed))
cat('COMPLETE\n');print(end[model=='innovation_correction']);print(factors);print(fread(file.path(O,'interval_update_2023_metrics.csv')))
