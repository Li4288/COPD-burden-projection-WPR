Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
B<-normalizePath('.',winslash='/');A<-file.path(B,'Innovation')
W<-file.path(B,'Working')
SRC<-file.path(W,'ARIMAX32_code');source(file.path(SRC,'code/model_functions.R'))
x<-readRDS(file.path(SRC,'inputs/analysis_inputs_32.rds'));rr<-fread(file.path(SRC,'inputs/risk_weights.csv'))
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
fp<-readRDS(file.path(A,'all_predictions.rds'))
old<-readRDS(file.path(SRC,'reference/pred.rds'))
# Period-indicator sensitivity uses the same adjustment, estimated from its own fit.
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
sc<-s[,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)]
sc<-merge(sc,x$sdi,by=c('location','year'));sc[,covid:=as.numeric(year>=2020)]
covs<-split(sc[order(year)],by=c('location','sex','age'),drop=TRUE)
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
model_columns$covid<-c('sdi','risk_index','covid')
covid_one<-function(t){
 id<-paste(t$location[1],t$sex[1],t$age[1],sep='.')
 co<-covs[[id]];xt<-as.matrix(co[,.(sdi,risk_index,covid)])
 ref<-old[location==t$location[1]&sex==t$sex[1]&age==t$age[1]&outcome==t$outcome[1]&origin==2023&model=='covid'][order(year)]
 # Reconstruct the reference future covariates from training history.
 v<-s[location==t$location[1]&sex==t$sex[1]&age==t$age[1]][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(risk,RR)]
 r<-v[,.(year=2023+1:27,v=plogis(bounded_logit(last)+(1:27)*slope)),by=.(risk,RR)]
 idx<-r[,.(risk_index=sum(log1p(v*(RR-1)))),by=year][order(year)]
 sd<-x$sdi[location==t$location[1]][order(year)]$sdi
 xf<-cbind(sdi=plogis(bounded_logit(tail(sd,1))+(1:27)*recent_slope(sd)),risk_index=idx$risk_index,covid=0)
 fit<-fit_one(link_rate(t$Rate,t$outcome[1]),27,'covid',xt,xf)
 stopifnot(nrow(ref)==27,max(abs(fit$mu-ref$mu))<1e-10,max(abs(fit$se-ref$se))<1e-10)
 ref[,mu:=fit$mu+tail(as.numeric(residuals(fit$fit)),1)];ref
}
dir.create(file.path(A,'covid_cache'),showWarnings=FALSE)
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/16))
job<-function(i){p<-file.path(A,'covid_cache',sprintf('%03d.rds',i));if(!file.exists(p))saveRDS(rbindlist(lapply(tasks[batches[[i]]],covid_one)),p);TRUE}
remaining<-which(!file.exists(file.path(A,'covid_cache',sprintf('%03d.rds',seq_along(batches)))))
if(length(remaining)){
 cl<-makeCluster(8,outfile='innovation_covid_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('job','A','batches','tasks','covid_one','covs','s','x','old','fit_one','model_columns','link_rate','bounded_logit','recent_slope'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
pc<-rbindlist(lapply(file.path(A,'covid_cache',sprintf('%03d.rds',seq_along(batches))),readRDS))
primary<-fp[model=='innovation_correction'&scenario%chin%c('reference','lower_exposure','higher_exposure')&origin%in%c(2018,2023),.(location,sex,age,outcome,model='risk4',origin,scenario,year,mu,se)]
pred<-rbindlist(list(primary,old[origin==2018&model%chin%c('arima','ets','drift')],pc),use.names=TRUE)
saveRDS(pred,file.path(W,'pred.rds'))
dg<-fread(file.path(A,'diagnostics.csv'))[origin%in%c(2018,2023)];fwrite(dg,file.path(W,'diagnostics.csv'))
v<-readRDS(file.path(A,'holdout_predictions.rds'))[model=='innovation_correction',.(location,sex,age,outcome,year,origin,model='risk4',population,actual,pred=rate,lo=lower,hi=upper,mu,se)]
orig<-readRDS(file.path(A,'holdout_predictions.rds'))[model=='original',.(location,sex,age,outcome,year,origin,unmodified=rate)]
v<-merge(v,orig,by=c('location','sex','age','outcome','year','origin'));v[,adj:=pred]
aux<-readRDS(file.path(B,'Inputs/original_auxiliary_validation.rds'))[model%chin%c('risk4_pm','risk4_hap')]
aux[,shift:=link_rate(adj,.BY$outcome)-link_rate(pred,.BY$outcome),by=outcome]
aux[,lo:=inverse_rate(link_rate(lo,.BY$outcome)+shift,.BY$outcome),by=outcome]
aux[,hi:=inverse_rate(link_rate(hi,.BY$outcome)+shift,.BY$outcome),by=outcome]
aux[,pred:=adj];aux[,shift:=NULL]
v<-rbindlist(list(v,aux),use.names=TRUE,fill=TRUE)
saveRDS(v,file.path(W,'Supplement_32/derived/validation.rds'))
writeLines(capture.output(sessionInfo()),file.path(W,'sessionInfo.txt'))
setwd(W)
source('displays.R',encoding='UTF-8');source('secondary.R',encoding='UTF-8');source('sensitivities.R',encoding='UTF-8')
setwd('Supplement_32')
source('code/tables.R',encoding='UTF-8');source('code/scenarios.R',encoding='UTF-8');source('code/figures.R',encoding='UTF-8');source('code/main_maps_rates.R',encoding='UTF-8')
cat('UPDATED MAIN ANALYSIS COMPLETE\n')
