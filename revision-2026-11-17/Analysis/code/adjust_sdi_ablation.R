Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
SRC<-normalizePath('Working/ARIMAX32_code',winslash='/');source(file.path(SRC,'code/model_functions.R'))
A<-normalizePath('Innovation',winslash='/')
x<-readRDS(file.path(SRC,'inputs/analysis_inputs_32.rds'))
base<-merge(x$d,x$sdi,by=c('location','year'));base[,outcome:=sub('DALYs .*','DALYs',measure)]
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
one<-function(t){
 rbindlist(lapply(c(2018L,2023L),function(origin){
  tr<-t[year<=origin];h<-if(origin==2023)27L else 5L
  xt<-matrix(tr$sdi,ncol=1,dimnames=list(NULL,'sdi'))
  xf<-matrix(plogis(bounded_logit(tail(tr$sdi,1))+recent_slope(tr$sdi)*seq_len(h)),ncol=1,dimnames=list(NULL,'sdi'))
  fit<-fit_one(link_rate(tr$Rate,tr$outcome[1]),h,'sdi',xt,xf)
  last<-tail(as.numeric(residuals(fit$fit)),1);mu<-fit$mu+last
  cbind(t[1,.(location,sex,age,outcome)],data.table(origin,year=origin+seq_len(h),model='sdi_adjusted',mu,se=fit$se,rate=inverse_rate(mu,tr$outcome[1]),unmodified_mu=fit$mu,last_innovation=last))
 }))
}
dir.create(file.path(A,'sdi_cache'),showWarnings=FALSE);batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/16))
job<-function(i){p<-file.path(A,'sdi_cache',sprintf('%03d.rds',i));if(!file.exists(p))saveRDS(rbindlist(lapply(tasks[batches[[i]]],one)),p);TRUE}
remaining<-which(!file.exists(file.path(A,'sdi_cache',sprintf('%03d.rds',seq_along(batches)))))
if(length(remaining)){
 cl<-makeCluster(6,outfile='innovation_sdi_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('job','A','batches','tasks','one','fit_one','model_columns','link_rate','inverse_rate','bounded_logit','recent_slope'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
p<-rbindlist(lapply(file.path(A,'sdi_cache',sprintf('%03d.rds',seq_along(batches))),readRDS));saveRDS(p,file.path(A,'sdi_adjusted.rds'))
v<-merge(p[origin==2018],base[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
v[,horizon:=year-origin];v[,lower:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome];v[,upper:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
met<-function(v)v[,.(n=.N,wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),coverage=weighted.mean(actual>=lower&actual<=upper,population))]
m<-rbind(v[,met(.SD),by=outcome][,scope:='pooled'],v[horizon==5,met(.SD),by=outcome][,scope:='year5']);fwrite(m,file.path(A,'sdi_adjusted_validation.csv'))
fu<-merge(p[origin==2023],base[year==2023,.(location,sex,age,outcome,pop2023=population)],by=c('location','sex','age','outcome'))
fu<-merge(fu,x$u[,.(location,sex,age,year,growth)],by=c('location','sex','age','year'));fu[,number:=rate*pop2023*growth/1e5]
fwrite(fu[year==2050,.(number=sum(number)),by=outcome],file.path(A,'sdi_adjusted_2050.csv'))
old<-readRDS('Inputs/alternative_predictions.rds')[model=='sdi']
cc<-merge(p,old,by=c('location','sex','age','outcome','origin','year'),suffixes=c('_new','_old'))
check<-cc[,.(n=.N,max_unmodified_difference=max(abs(unmodified_mu-mu_old))),by=origin]
fwrite(check,file.path(A,'sdi_reproduction.csv'));stopifnot(all(check$max_unmodified_difference<1e-10),nrow(cc)==4352*32)
cat('SDI ABLATION COMPLETE\n');print(m)
