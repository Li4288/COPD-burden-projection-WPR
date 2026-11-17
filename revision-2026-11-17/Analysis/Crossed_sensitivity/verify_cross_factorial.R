# Independently refit one male 75-79-year series per location and outcome.
# Compare direct new-covariate forecasts with the crossed link-scale reconstruction.
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
source('Working/ARIMAX32_code/code/model_functions.R')
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
rr<-fread('Working/ARIMAX32_code/inputs/risk_weights.csv')
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
expr<-parse('code/run_innovation_followup.R')
for(e in expr)if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('mk')))eval(e)
covs<-mk(2023L)
tasks<-split(base[sex=='Male'&age=='75-79 years'][order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
saved<-readRDS('Crossed_sensitivity/all_2050_strata.rds')[population_path=='UN_medium']
one<-function(t){
 C<-covs[[paste(t$location[1],t$sex[1],t$age[1],sep='.')]]
 cols<-c('sdi','risk_index');tr<-C[scenario=='history'][order(year)];ref<-C[scenario=='reference'][order(year)]
 ft<-fit_one(link_rate(t$Rate,t$outcome[1]),27L,'risk4',as.matrix(tr[,..cols]),as.matrix(ref[,..cols]))
 innovation<-tail(as.numeric(residuals(ft$fit)),1)
 grid<-CJ(exposure=c('lower','reference','higher'),sdi_path=c('faster','reference','slower'))
 ans<-rbindlist(lapply(seq_len(nrow(grid)),function(i){
  er<-switch(grid$exposure[i],lower='exposure_only_lower',reference='reference',higher='exposure_only_higher')
  sr<-switch(grid$sdi_path[i],faster='sdi_only_faster',reference='reference',slower='sdi_only_slower')
  fut<-cbind(sdi=C[scenario==sr][order(year)]$sdi,risk_index=C[scenario==er][order(year)]$risk_index)
  pr<-predict_new_cov(ft,fut)
  data.table(location=t$location[1],outcome=t$outcome[1],exposure=grid$exposure[i],sdi_path=grid$sdi_path[i],direct_mu=tail(pr$mu,1)+innovation)
 }))
 ans
}
cl<-makeCluster(8,outfile='crossed_verification_workers.log')
clusterEvalQ(cl,{suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
clusterExport(cl,c('one','covs','fit_one','model_columns','link_rate','inverse_rate','bounded_logit','predict_new_cov'))
direct<-tryCatch(rbindlist(parLapplyLB(cl,tasks,one)),finally=stopCluster(cl))
cmp<-merge(direct,saved[sex=='Male'&age=='75-79 years',.(location,outcome,exposure,sdi_path,reconstructed_mu=mu)],by=c('location','outcome','exposure','sdi_path'))
cmp[,absolute_link_difference:=abs(direct_mu-reconstructed_mu)]
stopifnot(nrow(cmp)==1152L,max(cmp$absolute_link_difference)<1e-10)
fwrite(cmp,'Crossed_sensitivity/direct_refit_verification.csv')
v<-readRDS('Crossed_sensitivity/all_2050_strata.rds')
out<-fread('Crossed_sensitivity/all_2050_counts.csv')
check<-rbindlist(lapply(c('China','23 matched','9 unmatched','32 hybrid'),function(scope_name){
 a<-switch(scope_name,China=v[location=='China'],'23 matched'=v[matched==TRUE],'9 unmatched'=v[matched==FALSE],'32 hybrid'=v)
 a[,.(scope=scope_name,recomputed=sum(inverse_rate(mu,.BY$outcome)*projected_population/1e5)),by=.(outcome,population_path,exposure,sdi_path)]
}))
c2<-merge(out,check,by=c('scope','outcome','population_path','exposure','sdi_path'))
stopifnot(nrow(c2)==864L,max(abs(c2$count-c2$recomputed))<1e-5)
fwrite(c2,'Crossed_sensitivity/aggregate_verification.csv')
cat('PASS: 128 fresh fits; 1152 direct forecast matches; 864 aggregate matches. Max link difference:',max(cmp$absolute_link_difference),'\n')
