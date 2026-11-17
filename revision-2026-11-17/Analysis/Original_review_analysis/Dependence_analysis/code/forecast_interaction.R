Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
ROOT<-normalizePath(if(dir.exists('inputs/NHANES'))'.'else'output/PAF_32locations_revision_20261110',winslash='/')
out<-file.path(ROOT,'forecast');dir.create(out,showWarnings=FALSE)
src<-if(dir.exists('study_inputs'))'study_inputs'else'output/JTD_original_structure/ARIMAX32_code'
source(file.path(src,'code/model_functions.R'))
x<-readRDS(file.path(src,'inputs/analysis_inputs_32.rds'))
rr<-fread(file.path(src,'inputs/risk_weights.csv'))
locs<-sort(unique(x$d$location));stopifnot(length(locs)==32L)
base<-x$d[location %chin% locs];base[,outcome:=sub('DALYs .*','DALYs',measure)]
s<-merge(x$s[location %chin% locs],rr,by='rei');s[,v:=val/100]
sdi<-x$sdi[location %chin% locs]
id<-c('location','sex','age','year')
transform_risk<-function(a){
 a[,term:=log1p(v*(RR-1))]
 z<-dcast(a,location+sex+age+year~risk,value.var='term')
 z<-merge(z,sdi,by=c('location','year'))
 ix<-a[,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)]
 z<-merge(z,ix,by=c('location','sex','age','year'))
 z[,smoking_occupation:=smoking*occupation]
 z
}
mk<-function(origin){
 h<-if(origin==2023)27L else 2023L-origin
 tr<-transform_risk(copy(s[year<=origin]));tr[,period:='history']
 rs<-s[year<=origin][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
 ss<-sdi[year<=origin][order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location]
 fs<-rs[,.(year=origin+seq_len(h),v=plogis(bounded_logit(last)+seq_len(h)*slope)),by=.(location,sex,age,risk,RR)]
 sd_f<-ss[,.(year=origin+seq_len(h),sdi_future=plogis(bounded_logit(last)+seq_len(h)*slope)),by=location]
 # transform_risk's historical SDI join is an inner join; construct future terms directly.
 fs[,term:=log1p(v*(RR-1))]
 fu<-dcast(fs,location+sex+age+year~risk,value.var='term')
 fu<-merge(fu,sd_f,by=c('location','year'));setnames(fu,'sdi_future','sdi')
 ix<-fs[,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)]
 fu<-merge(fu,ix,by=c('location','sex','age','year'))
 fu[,smoking_occupation:=smoking*occupation];fu[,period:='future']
 split(rbind(tr,fu,fill=TRUE),by=c('location','sex','age'),drop=TRUE)
}
origins<-c(2010,2018,2023);covs<-lapply(origins,mk)
model_columns$separate<-c('sdi','smoking','shs','ozone','occupation')
model_columns$interaction<-c('sdi','smoking','shs','ozone','occupation','smoking_occupation')
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
seed_path<-'output/PAF_supplement_experiment_20261110/forecast'
seed_preds<-seed_diag<-list()
if(file.exists(file.path(seed_path,'forecasts_and_holdouts.rds'))){
 seed_preds<-split(readRDS(file.path(seed_path,'forecasts_and_holdouts.rds')),by=c('location','sex','age','outcome'),drop=TRUE)
 seed_diag<-split(fread(file.path(seed_path,'model_diagnostics.csv')),by=c('location','sex','age','outcome'),drop=TRUE)
}
run_task<-function(t){
 seed_key<-paste(t$location[1],t$sex[1],t$age[1],t$outcome[1],sep='.')
 if(!is.null(seed_preds[[seed_key]]))return(list(pred=seed_preds[[seed_key]],diag=seed_diag[[seed_key]]))
 preds<-list();diagn<-list();conds<-list()
 key<-paste(t$location[1],t$sex[1],t$age[1],sep='.')
 for(j in seq_along(origins)){
  origin<-origins[j];cc<-covs[[j]][[key]]
  tr<-cc[period=='history'][order(year)];fu<-cc[period=='future'][order(year)]
  stopifnot(nrow(tr)==origin-1989,nrow(fu)==if(origin==2023)27 else 2023-origin)
  cols<-c('sdi','risk_index','smoking','shs','ozone','occupation','smoking_occupation')
  xt<-as.matrix(tr[,..cols]);xf<-as.matrix(fu[,..cols])
  yt<-t[year<=origin][order(year)]$Rate;z<-link_rate(yt,t$outcome[1])
  for(md in c('risk4','sdi','separate','interaction')){
   a<-fit_one(z,nrow(fu),md,xt,xf)
   meta<-t[1,.(location,sex,age,outcome)]
   out_rate<-inverse_rate(a$mu,t$outcome[1]);valid<-is.finite(out_rate)&out_rate>=0
   if(t$outcome[1]=='Prevalence')valid<-valid & out_rate<=1e5
   preds[[length(preds)+1]]<-cbind(meta,data.table(origin,model=md,year=fu$year,mu=a$mu,se=a$se,rate=out_rate,valid=valid))
   dg<-cbind(meta,data.table(origin),a$diag)
   dg[,invalid_backtransform:=sum(!valid)]
   diagnostic_cols<-model_columns[[md]]
   v<-xt[,diagnostic_cols,drop=FALSE];sdv<-apply(v,2,sd);v<-v[,which(is.finite(sdv)&sdv>1e-8),drop=FALSE]
   dg[,condition_number:=if(ncol(v))tryCatch(kappa(cbind(1,scale(v)),exact=TRUE),error=function(e)Inf) else NA_real_]
   diagn[[length(diagn)+1]]<-dg
  }
 }
 list(pred=rbindlist(preds),diag=rbindlist(diagn))
}
jobs<-file.path(out,'jobs_exact_sum');dir.create(jobs,showWarnings=FALSE)
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/8))
job<-function(i){
 path<-file.path(jobs,sprintf('%03d.rds',i))
 if(file.exists(path))return(TRUE)
 z<-lapply(tasks[batches[[i]]],run_task)
 saveRDS(list(pred=rbindlist(lapply(z,'[[','pred'),use.names=TRUE),diag=rbindlist(lapply(z,'[[','diag'),use.names=TRUE)),path)
 TRUE
}
remaining<-which(!file.exists(file.path(jobs,sprintf('%03d.rds',seq_along(batches)))))
if(length(remaining)){
 cl<-makeCluster(6,outfile='forecast_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('job','jobs','batches','tasks','run_task','origins','covs','fit_one','model_columns','link_rate','inverse_rate','bounded_logit','seed_preds','seed_diag'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
outjobs<-lapply(list.files(jobs,full.names=TRUE,pattern='rds$'),readRDS)
pr<-rbindlist(lapply(outjobs,'[[','pred'),use.names=TRUE);dg<-rbindlist(lapply(outjobs,'[[','diag'),use.names=TRUE)
stopifnot(nrow(dg)==length(tasks)*length(origins)*4)
# Recompute conditioning diagnostics from the retained training matrices, including
# cached fits. Entirely absent age-ineligible risks are removed as in fit_one.
condition<-unique(dg[,.(location,sex,age,origin,model)])
condition[,condition_number:={
 cc<-covs[[match(origin[1],origins)]][[paste(location[1],sex[1],age[1],sep='.')]]
 cols<-model_columns[[model[1]]];v<-as.matrix(as.data.frame(cc[period=='history'][order(year)])[,cols,drop=FALSE]);sdv<-apply(v,2,sd)
 v<-v[,which(is.finite(sdv)&sdv>1e-8),drop=FALSE]
 if(ncol(v))tryCatch(kappa(cbind(1,scale(v)),exact=TRUE),error=function(e)Inf) else NA_real_
},by=.(location,sex,age,origin,model)]
dg[,condition_number:=NULL];dg<-merge(dg,condition,by=c('location','sex','age','origin','model'))
saveRDS(pr,file.path(out,'forecasts_and_holdouts.rds'));fwrite(dg,file.path(out,'model_diagnostics.csv'))
actual<-base[,.(location,sex,age,outcome,year,actual_rate=Rate,actual_number=Number,population)]
pp<-merge(pr[origin<2023],actual,by=c('location','sex','age','outcome','year'),all.x=TRUE)
pp[,lower:=inverse_rate(mu-qnorm(.975)*se,outcome[1]),by=outcome]
pp[,upper:=inverse_rate(mu+qnorm(.975)*se,outcome[1]),by=outcome]
scores<-pp[,.(n=.N,invalid=sum(!valid),wRMSE=if(all(valid))sqrt(weighted.mean((rate-actual_rate)^2,population)) else NA_real_,wMAE=if(all(valid))weighted.mean(abs(rate-actual_rate),population) else NA_real_,coverage=weighted.mean(actual_rate>=lower & actual_rate<=upper,population)),by=.(location,outcome,origin,model)]
fwrite(scores,file.path(out,'holdout_scores.csv'))
pop2023<-base[year==2023,.(location,sex,age,outcome,pop2023=population)]
fu<-merge(pr[origin==2023],pop2023,by=c('location','sex','age','outcome'))
fu<-merge(fu,x$u[location %chin% locs,.(location,sex,age,year,growth)],by=c('location','sex','age','year'))
stopifnot(!anyNA(fu$growth))
fu[,number:=rate*pop2023*growth/1e5]
agg<-fu[,.(number=if(all(valid))sum(number) else NA_real_,invalid=sum(!valid)),by=.(location,outcome,model,year)]
ref<-agg[model=='risk4',.(location,outcome,year,reference_number=number)]
agg<-merge(agg,ref,by=c('location','outcome','year'))
agg[,difference_from_reference:=number-reference_number];agg[,percent_difference:=100*difference_from_reference/reference_number]
fwrite(agg,file.path(out,'absolute_forecast_comparisons.csv'));fwrite(agg[year==2050],file.path(out,'absolute_2050_comparisons.csv'))
# Verify unchanged model against the exact retained reference at both existing origins.
old<-readRDS(file.path(src,'reference/pred.rds'))[location %chin% locs & model=='risk4' & scenario=='reference']
cmp<-merge(pr[model=='risk4' & origin %in% c(2018,2023)],old,by=c('location','sex','age','outcome','origin','year','model'),suffixes=c('_new','_old'))
audit<-cmp[,.(n=.N,max_abs_mean_difference=max(abs(mu_new-mu_old)),max_abs_se_difference=max(abs(se_new-se_old))),by=origin]
fwrite(audit,file.path(out,'reference_reproduction_check.csv'))
stopifnot(all(audit$max_abs_mean_difference<1e-6),all(audit$max_abs_se_difference<1e-6))
writeLines(capture.output(sessionInfo()),file.path(out,'sessionInfo.txt'))
cat('FORECAST ANALYSIS COMPLETE',length(tasks),'series across',length(locs),'locations\n');print(audit)
