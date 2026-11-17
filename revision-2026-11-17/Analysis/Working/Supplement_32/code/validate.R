# Run from Supplement_32. Uses prepared inputs from the main analysis.
Sys.setlocale("LC_CTYPE","English_United States.utf8")
library(data.table);library(forecast);library(parallel);setDTthreads(1)
kit<-"../ARIMAX32_code"
source(file.path(kit,"code/model_functions.R"))
x<-readRDS(file.path(kit,"inputs/analysis_inputs_32.rds")); rr<-fread(file.path(kit,"inputs/risk_weights.csv"))
s<-merge(x$s,rr,by="rei");s[,v:=val/100]
# Country-, sex- and age-specific SEV series may be absent for individual risks.
# Mirror the primary model's aggregation over available risks.
core<-s[,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)]
wide<-dcast(s,location+sex+age+year~risk,value.var="v")
pm<-readRDS("../../JTD_major_revision/analysis/cache/model_inputs_25.rds")$cov[,.(location,sex,age,year,pm,hap)]
keys<-c("location","sex","age","year")
w<-merge(merge(wide,x$sdi,by=c("location","year")),pm,by=keys,all.x=TRUE)
b<-merge(x$d,w,by=keys);b[,outcome:=sub("DALYs .*","DALYs",measure)]
stopifnot(nrow(b)==4352*34,uniqueN(b[!is.na(pm),location])==25)
tasks<-split(b[order(year)],by=c("location","sex","age","outcome"),drop=TRUE)
one<-function(t){
 result<-list()
 for(cut in c(2010,2018)){
  tr<-t[year<=cut];te<-t[year>cut];h<-nrow(te);z<-link_rate(tr$Rate,tr$outcome[1])
  cov<-future_cov(tr,h,rr)
  methods<-if(cut==2018 && all(is.finite(tr$pm))) c("risk4","risk4_pm","risk4_hap") else "risk4"
  for(md in methods){
   f<-fit_one(z,h,md,cov$train,cov$future)
   last<-tail(as.numeric(residuals(f$fit)),1);stopifnot(is.finite(last))
   result[[length(result)+1]]<-te[,.(location,sex,age,outcome,year,origin=cut,model=md,population,actual=Rate,
     pred=inverse_rate(f$mu,outcome[1]),adj=inverse_rate(f$mu+last,outcome[1]),
     lo=inverse_rate(f$mu-1.96*f$se,outcome[1]),hi=inverse_rate(f$mu+1.96*f$se,outcome[1]),fallback=f$diag$fallback)]
  }
 }
 rbindlist(result)
}
dir.create("derived",showWarnings=FALSE);dir.create("cache",showWarnings=FALSE)
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/55))
job<-function(i){path<-sprintf("cache/b%03d.rds",i);if(!file.exists(path)){v<-rbindlist(lapply(tasks[batches[[i]]],one));tmp<-paste0(path,".tmp");saveRDS(v,tmp);stopifnot(file.rename(tmp,path))};TRUE}
cl<-makeCluster(6,outfile="cache/workers.log")
clusterEvalQ(cl,{library(data.table);library(forecast);setDTthreads(1);Sys.setlocale("LC_CTYPE","English_United States.utf8")})
clusterExport(cl,c("job","batches","tasks","one","rr","future_cov","recent_slope","bounded_logit","link_rate","inverse_rate","fit_one","model_columns"))
tryCatch(parLapplyLB(cl,seq_along(batches),job),finally=stopCluster(cl))
v<-rbindlist(lapply(sprintf("cache/b%03d.rds",seq_along(batches)),readRDS))
stopifnot(nrow(v[origin==2018 & model=="risk4"])==4352*5,nrow(v[origin==2010])==4352*13)
saveRDS(v,"derived/validation.rds")

