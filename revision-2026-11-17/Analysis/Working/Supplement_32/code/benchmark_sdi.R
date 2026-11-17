# Matched ablation: only the risk index is removed from the 2018-origin model.
Sys.setlocale("LC_CTYPE","English_United States.utf8")
library(data.table);library(forecast);library(parallel)
kit<-"../ARIMAX32_code";source(file.path(kit,"code/model_functions.R"))
x<-readRDS(file.path(kit,"inputs/analysis_inputs_32.rds"))
d<-merge(x$d,x$sdi,by=c("location","year"));d[,outcome:=sub("DALYs .*","DALYs",measure)]
jobs<-split(d[order(year)],by=c("location","sex","age","outcome"))
fit<-function(t){
 tr<-t[year<=2018];te<-t[year>2018];o<-tr$outcome[1];h<-seq_len(nrow(te))
 xt<-matrix(tr$sdi,ncol=1,dimnames=list(NULL,"sdi"));xf<-matrix(plogis(bounded_logit(tail(tr$sdi,1))+recent_slope(tr$sdi)*h),ncol=1,dimnames=list(NULL,"sdi"))
 f<-fit_one(link_rate(tr$Rate,o),length(h),"sdi",xt,xf)
 te[,.(location,sex,age,year,outcome,mu=f$mu,se=f$se,fallback=f$diag$fallback)]
}
cl<-makeCluster(6);clusterEvalQ(cl,{library(data.table);library(forecast);setDTthreads(1);Sys.setlocale("LC_CTYPE","English_United States.utf8")})
clusterExport(cl,c("fit","fit_one","bounded_logit","recent_slope","link_rate","model_columns"))
v<-tryCatch(rbindlist(parLapplyLB(cl,jobs,fit,chunk.size=16)),finally=stopCluster(cl))
stopifnot(nrow(v)==4352*5);v[,model:="sdi"]
p<-readRDS("../pred.rds")[origin==2018 & model=="risk4"]
key<-c("location","sex","age","outcome","year");stopifnot(nrow(merge(v[,..key],p[,..key],by=key))==nrow(v))
fc<-rbind(v[,c(key,"model","mu","se"),with=FALSE],p[,c(key,"model","mu","se"),with=FALSE])
fc<-merge(fc,d[,c(key,"Rate","population"),with=FALSE],by=key)
fc[,c("pr","lo","hi"):=lapply(list(mu,mu-1.96*se,mu+1.96*se),function(z)inverse_rate(z,.BY$outcome)),by=outcome]
stats<-function(b)b[,.(rows=.N,wRMSE=sqrt(weighted.mean((pr-Rate)^2,population)),coverage=100*weighted.mean(Rate>=lo & Rate<=hi,population)),by=.(outcome,model)]
score<-rbind(stats(fc)[,window:="2019-2023"],stats(fc[year==2023])[,window:="2023"]);fwrite(score,"derived/SDI_ablation.csv")
fwrite(unique(v[,.(location,sex,age,outcome,fallback)])[,.(fits=.N,fallbacks=sum(fallback)),by=outcome],"derived/SDI_ablation_fit_status.csv")

