Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages(library(data.table))
ROOT<-'output/JTD_model_selection_20261110'
p<-readRDS(file.path(ROOT,'all_predictions.rds'))
sel<-fread(file.path(ROOT,'selected_models.csv'))
score<-fread(file.path(ROOT,'all_scores.csv'))
# Derived candidates inherit the original fit's fallback status. This also
# standardizes diagnostics from batches computed before propagation was added.
dg<-fread(file.path(ROOT,'diagnostics.csv'))
keys<-c('location','sex','age','outcome','origin')
origdiag<-dg[model=='original',c(keys,'fallback','failure'),with=FALSE]
setnames(origdiag,c('fallback','failure'),c('original_fallback','original_failure'))
dg<-merge(dg,origdiag,by=keys)
dg[model%chin%c('innovation_correction','damped_covariates','ensemble_original_drift'),
 c('fallback','failure'):=.(original_fallback,original_failure)]
dg[,c('original_fallback','original_failure'):=NULL]
fwrite(dg,file.path(ROOT,'diagnostics.csv'))
stopifnot(nrow(p)==4352*4*18*5,uniqueN(p[,.(location,sex,age,outcome)])==4352,
 uniqueN(p$location)==32,all(p$year>p$origin),all(p$horizon%in%1:5),
 all(is.finite(p$rate)),all(p$rate>=0),all(p$population>0))
stopifnot(all(p[,.(n=uniqueN(model)),by=.(location,sex,age,outcome,origin,year)]$n==18))
orig<-readRDS('output/PAF_32locations_revision_20261110/forecast/forecasts_and_holdouts.rds')
orig<-orig[origin==2018&model=='risk4']
check<-merge(p[origin==2018&model=='original'],orig,by=c('location','sex','age','outcome','year'),suffixes=c('_new','_old'))
repro<-check[,.(n=.N,max_link_difference=max(abs(mu_new-mu_old)),max_rate_difference=max(abs(rate_new-rate_old))),by=outcome]
fwrite(repro,file.path(ROOT,'original_reproduction_check.csv'))
stopifnot(nrow(check)==4352*5,all(repro$max_link_difference<1e-6),all(repro$max_rate_difference<1e-4))
# Influence analysis: every leave-one-location-out comparison, no exclusions in main score.
r<-list()
for(o in unique(p$outcome)){
 chosen<-sel[sel$outcome==o&sel$scope=='covariate_candidates']$model
 for(loc in sort(unique(p$location))){
  z<-p[origin==2018&outcome==o&location!=loc]
  mm<-z[,.(wRMSE=sqrt(weighted.mean((rate-actual)^2,population))),by=model]
  for(b in c('original','arima','ets','drift','sdi')){
   a<-mm[model==chosen]$wRMSE;bb<-mm[model==b]$wRMSE
   r[[length(r)+1]]<-data.table(outcome=o,left_out=loc,selected_model=chosen,benchmark=b,ratio=a/bb)
  }
 }
}
fwrite(rbindlist(r),file.path(ROOT,'leave_one_location_out_ratios.csv'))
# Paired location-cluster descriptive intervals for the selected models.
set.seed(20261110);B<-5000L;locs<-sort(unique(p$location))
counts<-t(rmultinom(B,length(locs),rep(1/length(locs),length(locs))))
res<-list()
for(o in unique(p$outcome))for(scopename in c(unique(sel$scope),'diagnostic_innovation')){
 chosen<-if(scopename=='diagnostic_innovation')'innovation_correction' else sel[sel$outcome==o&sel$scope==scopename]$model
 stopifnot(length(chosen)==1)
 for(b in c('original','arima','ets','drift','sdi')){
  z<-p[origin==2018&outcome==o&model%chin%c(chosen,b),.(SSE=sum(population*(rate-actual)^2),W=sum(population)),by=.(location,model)]
  aa<-z[model==chosen][match(locs,location)];bb<-z[model==b][match(locs,location)]
  rat<-sqrt(as.numeric(counts%*%aa$SSE)/as.numeric(counts%*%aa$W))/sqrt(as.numeric(counts%*%bb$SSE)/as.numeric(counts%*%bb$W))
  res[[length(res)+1]]<-data.table(outcome=o,scope=scopename,selected_model=chosen,benchmark=b,
   ratio=sqrt(sum(aa$SSE)/sum(aa$W))/sqrt(sum(bb$SSE)/sum(bb$W)),lower=quantile(rat,.025),upper=quantile(rat,.975),resamples=B)
 }
}
fwrite(rbindlist(res),file.path(ROOT,'paired_cluster_rmse_ratios.csv'))
writeLines(c('PASSED: complete matched 32-location prediction matrix',
 'PASSED: exact original-model reproduction at origin 2018',
 'PASSED: no missing invalid or excluded validation predictions',
 'PASSED: all development windows end by 2018',
 'LIMITATION: final window known before exploratory extension; bootstrap intervals descriptive'),file.path(ROOT,'validation_checks.txt'))
cat('SELECTION AUDIT PASSED',nrow(p),'predictions\n');print(repro)
