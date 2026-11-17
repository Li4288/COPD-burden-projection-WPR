Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
ROOT<-normalizePath('output/JTD_model_selection_20261110',winslash='/')
SRC<-normalizePath('output/JTD_original_structure/ARIMAX32_code',winslash='/')
source(file.path(SRC,'code/model_functions.R'))
x<-readRDS(file.path(SRC,'inputs/analysis_inputs_32.rds'))
rr<-fread(file.path(SRC,'inputs/risk_weights.csv'))
dir.create(file.path(ROOT,'cache'),showWarnings=FALSE)
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
stopifnot(all(s$v>=0&s$v<=1))
w<-dcast(s,location+sex+age+year~risk,value.var='v',fill=NA_real_)
d<-merge(merge(x$d,w,by=c('location','sex','age','year')),x$sdi,by=c('location','year'))
d[,outcome:=sub('DALYs .*','DALYs',measure)]
stopifnot(nrow(d)==4352*34)
tasks<-split(d[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
origins<-c(2003L,2008L,2013L,2018L)
candidates<-c('original','innovation_correction','damped_covariates','recent15_arimax',
 'rw_covariates_drift','rw_covariates_no_drift','ridge1_full','ridge10_full','ridge100_full',
 'ridge1_recent15','ridge10_recent15','ridge100_recent15','ensemble_original_drift',
 'ensemble_ridge10_drift','arima','ets','drift','sdi')
make_cov<-function(tr,h,phi=1){
 names<-c('sdi',rr$risk)
 hist<-as.data.frame(tr[,..names]);fu<-hist[rep(nrow(hist),h),,drop=FALSE]
 steps<-cumsum(phi^(seq_len(h)-1))
 for(nm in names){
  if(all(is.na(hist[[nm]])))next
  stopifnot(!anyNA(hist[[nm]]))
  fu[[nm]]<-plogis(bounded_logit(tail(hist[[nm]],1))+recent_slope(hist[[nm]])*steps)
 }
 trans<-function(a){
  m<-matrix(0,nrow(a),2,dimnames=list(NULL,c('sdi','risk_index')));m[,'sdi']<-a$sdi
  terms<-sapply(seq_len(nrow(rr)),function(i){
   v<-a[[rr$risk[i]]]
   if(all(is.na(v)))rep(0,nrow(a)) else log1p(v*(rr$RR[i]-1))
  })
  m[,'risk_index']<-apply(terms,1,sum)
  m
 }
 list(train=trans(hist),future=trans(fu))
}
fixed_rw<-function(z,xx,drift){
 keep<-which(apply(xx$train,2,sd)>1e-8)
 xt<-xx$train[,keep,drop=FALSE];xf<-xx$future[,keep,drop=FALSE]
 if(length(keep)){
  means<-colMeans(xt);sc<-apply(xt,2,sd)
  xt<-sweep(sweep(xt,2,means),2,sc,'/');xf<-sweep(sweep(xf,2,means),2,sc,'/')
 }else xt<-xf<-NULL
 fail<-FALSE;why<-''
 mu<-tryCatch(suppressWarnings({
  f<-forecast::Arima(z,order=c(0,1,0),xreg=xt,include.drift=drift,method='ML')
  if(!is.null(f$code)&&f$code!=0)stop('Nonconvergence')
  as.numeric(forecast::forecast(f,h=nrow(xx$future),xreg=xf)$mean)
 }),error=function(e){fail<<-TRUE;why<<-conditionMessage(e);as.numeric(forecast::rwf(z,h=nrow(xx$future),drift=TRUE)$mean)})
 list(mu=mu,fallback=fail,failure=why)
}
ridge_diff<-function(z,xx,lambda){
 dz<-diff(z);dx<-apply(xx$train,2,diff)
 means<-colMeans(dx);sc<-apply(dx,2,sd);keep<-which(sc>1e-8)
 dx<-dx[,keep,drop=FALSE];means<-means[keep];sc<-sc[keep]
 xxall<-rbind(tail(xx$train,1),xx$future)
 df<-apply(xxall,2,diff)[,keep,drop=FALSE]
 if(length(keep)){
  a<-sweep(sweep(dx,2,means),2,sc,'/');b<-sweep(sweep(df,2,means),2,sc,'/')
  coef<-solve(crossprod(a)+diag(lambda,ncol(a)),crossprod(a,dz-mean(dz)))
  dzf<-as.numeric(mean(dz)+b%*%coef)
 }else dzf<-rep(mean(dz),nrow(xx$future))
 tail(z,1)+cumsum(dzf)
}
run_one<-function(t){
 pred<-list();diag<-list();k<-0L
 for(origin in origins){
  tr<-t[year<=origin];te<-t[year>origin&year<=origin+5L]
  stopifnot(nrow(te)==5L,max(tr$year)<min(te$year))
  z<-link_rate(tr$Rate,tr$outcome[1]);xx<-make_cov(tr,5);xd<-make_cov(tr,5,.9)
  result<-list();dg<-list()
  for(md in c('risk4','arima','ets','drift','sdi')){
   f<-fit_one(z,5,md,xx$train,xx$future)
   name<-if(md=='risk4')'original' else md
   result[[name]]<-f$mu;dg[[name]]<-list(fallback=f$diag$fallback,failure=f$diag$failure)
   if(md=='risk4'){
    last<-tail(as.numeric(residuals(f$fit)),1)
    result$innovation_correction<-f$mu+last
    result$damped_covariates<-predict_new_cov(f,xd$future)$mu
    dg$innovation_correction<-dg$original;dg$damped_covariates<-dg$original
   }
  }
  recent<-tail(tr,15);zr<-link_rate(recent$Rate,tr$outcome[1]);xr<-make_cov(recent,5)
  fr<-fit_one(zr,5,'risk4',xr$train,xr$future)
  result$recent15_arimax<-fr$mu;dg$recent15_arimax<-list(fallback=fr$diag$fallback,failure=fr$diag$failure)
  for(drift in c(TRUE,FALSE)){
   f<-fixed_rw(z,xx,drift);name<-if(drift)'rw_covariates_drift' else 'rw_covariates_no_drift'
   result[[name]]<-f$mu;dg[[name]]<-list(fallback=f$fallback,failure=f$failure)
  }
  for(win in c('full','recent15')){
   tt<-if(win=='full')tr else recent;zz<-link_rate(tt$Rate,tr$outcome[1]);xxx<-make_cov(tt,5,.9)
   for(lambda in c(1,10,100))result[[paste0('ridge',lambda,'_',win)]]<-ridge_diff(zz,xxx,lambda)
  }
  result$ensemble_original_drift<-(result$original+result$drift)/2
  dg$ensemble_original_drift<-dg$original
  result$ensemble_ridge10_drift<-(result$ridge10_full+result$drift)/2
  stopifnot(setequal(names(result),candidates))
  for(name in candidates){
   k<-k+1L;mu<-result[[name]];rate<-inverse_rate(mu,tr$outcome[1])
   pred[[k]]<-te[,.(location,sex,age,outcome,origin,year,horizon=year-origin,model=name,
    actual=Rate,population,mu=mu,rate=rate)]
   g<-dg[[name]];if(is.null(g))g<-list(fallback=FALSE,failure='')
   diag[[k]]<-cbind(t[1,.(location,sex,age,outcome)],data.table(origin,model=name,fallback=g$fallback,failure=g$failure,invalid=sum(!is.finite(rate)|rate<0)))
  }
 }
 list(pred=rbindlist(pred),diag=rbindlist(diag))
}
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/8))
job<-function(i){
 path<-file.path(ROOT,'cache',sprintf('%03d.rds',i));if(file.exists(path))return(TRUE)
 a<-lapply(tasks[batches[[i]]],run_one)
 saveRDS(list(pred=rbindlist(lapply(a,'[[','pred')),diag=rbindlist(lapply(a,'[[','diag'))),paste0(path,'.tmp'))
 stopifnot(file.rename(paste0(path,'.tmp'),path));TRUE
}
if(Sys.getenv('SELECTION_PILOT')=='1'){
 a<-run_one(tasks[[1]]);print(a$pred[,.(rows=.N),by=model]);quit(save='no')
}
remain<-which(!file.exists(file.path(ROOT,'cache',sprintf('%03d.rds',seq_along(batches)))))
if(length(remain)){
 cl<-makeCluster(10,outfile='selection_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('job','ROOT','batches','tasks','run_one','origins','candidates','make_cov','fixed_rw','ridge_diff','rr',
  'link_rate','inverse_rate','bounded_logit','recent_slope','fit_one','predict_new_cov','model_columns'))
 tryCatch(invisible(parLapplyLB(cl,remain,job,chunk.size=1)),finally=stopCluster(cl))
}
a<-lapply(file.path(ROOT,'cache',sprintf('%03d.rds',seq_along(batches))),readRDS)
p<-rbindlist(lapply(a,'[[','pred'));dg<-rbindlist(lapply(a,'[[','diag'))
stopifnot(nrow(p)==4352*length(origins)*length(candidates)*5,nrow(dg)==4352*length(origins)*length(candidates))
saveRDS(p,file.path(ROOT,'all_predictions.rds'));fwrite(dg,file.path(ROOT,'diagnostics.csv'))
metric<-function(d)d[,.(n=.N,invalid=sum(!is.finite(rate)),wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),RMSE=sqrt(mean((rate-actual)^2)),wMAE=weighted.mean(abs(rate-actual),population)),by=.(origin,outcome,model)]
scores<-metric(p);fwrite(scores,file.path(ROOT,'all_scores.csv'))
hs<-p[,.(n=.N,wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),RMSE=sqrt(mean((rate-actual)^2))),by=.(origin,outcome,model,horizon)]
fwrite(hs,file.path(ROOT,'horizon_scores.csv'))
dr<-scores[model=='drift',.(origin,outcome,drift_wRMSE=wRMSE)]
ss<-merge(scores[origin<2018],dr,by=c('origin','outcome'))
ranking<-ss[,.(folds=.N,selection_score=mean(wRMSE/drift_wRMSE),worst_ratio=max(wRMSE/drift_wRMSE)),by=.(outcome,model)]
ranking[,candidate_order:=match(model,candidates)];setorder(ranking,outcome,selection_score,candidate_order)
fwrite(ranking,file.path(ROOT,'selection_ranking.csv'))
bench<-c('arima','ets','drift','sdi')
sel<-rbind(ranking[!model%chin%bench,.SD[1],by=outcome][,scope:='covariate_candidates'],ranking[,.SD[1],by=outcome][,scope:='all_models'])
fwrite(sel,file.path(ROOT,'selected_models.csv'))
final<-merge(scores[origin==2018],sel[,.(outcome,selected_model=model,scope,selection_score)],by='outcome',allow.cartesian=TRUE)
final[,selected:=model==selected_model];fwrite(final,file.path(ROOT,'final_2018_evaluation.csv'))
# Paired location-cluster bootstrap preserves every age, sex and held-out year together.
set.seed(20261110);B<-5000L;locs<-sort(unique(p$location));counts<-t(rmultinom(B,length(locs),rep(1/length(locs),length(locs))))
res<-list()
for(o in unique(p$outcome))for(scopename in unique(sel$scope)){
 # Avoid ambiguous data.table lookup of the loop variable.
 chosen<-sel[sel$outcome==o&sel$scope==scopename]$model
 stopifnot(length(chosen)==1L)
 for(base in c('arima','ets','drift','sdi')){
  z<-p[origin==2018&outcome==o&model%chin%c(chosen,base),.(SSE=sum(population*(rate-actual)^2),W=sum(population)),by=.(location,model)]
  aa<-z[model==chosen][match(locs,location)];bb<-z[model==base][match(locs,location)]
  rat<-sqrt(as.numeric(counts%*%aa$SSE)/as.numeric(counts%*%aa$W))/sqrt(as.numeric(counts%*%bb$SSE)/as.numeric(counts%*%bb$W))
  res[[length(res)+1]]<-data.table(outcome=o,scope=scopename,selected_model=chosen,benchmark=base,ratio=sqrt(sum(aa$SSE)/sum(aa$W))/sqrt(sum(bb$SSE)/sum(bb$W)),lower=quantile(rat,.025),upper=quantile(rat,.975),resamples=B)
 }
}
fwrite(rbindlist(res),file.path(ROOT,'paired_cluster_rmse_ratios.csv'))
writeLines(capture.output(sessionInfo()),file.path(ROOT,'sessionInfo.txt'))
cat('COMPLETED',nrow(p),'predictions;',nrow(dg),'series-origin-model records\n')
print(sel);print(scores[origin==2018][order(outcome,wRMSE)])
