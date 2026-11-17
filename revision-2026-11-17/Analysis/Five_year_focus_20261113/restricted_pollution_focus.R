# Run from Analysis. Auxiliary sensitivity; never changes the primary forecasts.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
O<-normalizePath('Five_year_focus_20261113',winslash='/');dir.create(file.path(O,'cache'),showWarnings=FALSE)
source('Working/ARIMAX32_code/code/model_functions.R')
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
rr<-fread('Working/ARIMAX32_code/inputs/risk_weights.csv');s<-merge(x$s,rr,by='rei');s[,v:=val/100]
for(e in parse(file='code/run_innovation_followup.R'))if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('mk')))eval(e)
for(e in parse(file='Primary_nonnegative/run_primary_assessment.R'))if(is.call(e)&&identical(e[[1]],as.name('<-'))&&as.character(e[[2]])%in%c('boundary_refit','coef_value'))eval(e)
pm<-readRDS('Review_followup/additional_exposure_inputs.rds')
origins<-c(2018L,2023L);covs<-lapply(origins,mk)
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
tasks<-split(base[location%chin%pm$location][order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
stopifnot(length(tasks)==3400L,uniqueN(pm$location)==25L)
one<-function(t,models=c('risk4_pm','risk4_hap','risk6')){
 ps<-ds<-list();key<-t[1,.(location,sex,age,outcome)]
 for(j in seq_along(origins)){
  origin<-origins[j];C<-covs[[j]][[paste(key$location,key$sex,key$age,sep='.')]]
  tr<-C[scenario=='history'][order(year)];fu<-C[scenario=='reference'][order(year)]
  xt<-as.matrix(tr[,.(sdi,risk_index)]);xf<-as.matrix(fu[,.(sdi,risk_index)])
  pp<-pm[key,on=c('location','sex','age')][year<=origin][order(year)]
  stopifnot(nrow(pp)==origin-1989L,identical(as.integer(pp$year),1990L:origin))
  for(nm in c('pm','hap')){
   vals<-pp[[nm]];xt<-cbind(xt,bounded_logit(vals));xf<-cbind(xf,bounded_logit(plogis(bounded_logit(tail(vals,1))+seq_len(nrow(fu))*recent_slope(vals))))
   colnames(xt)[ncol(xt)]<-nm;colnames(xf)[ncol(xf)]<-nm
  }
  z<-link_rate(t[year<=origin]$Rate,key$outcome)
  for(md in models){
   a<-fit_one(z,nrow(fu),md,xt,xf);f<-boundary_refit(a,z,xt,xf)
   last<-tail(as.numeric(residuals(f$fit)),1);stopifnot(is.finite(last),coef_value(f,'risk_index')>=0)
   mu<-f$mu+last
   ps[[length(ps)+1L]]<-cbind(key,data.table(origin,model=md,year=fu$year,mu,se=f$se,rate=inverse_rate(mu,key$outcome)))
   ds[[length(ds)+1L]]<-cbind(key,data.table(origin,model=md,beta_exposure=coef_value(f,'risk_index'),beta_pm=coef_value(f,'pm'),beta_hap=coef_value(f,'hap'),last_innovation=last,original_fallback=a$diag$fallback,original_failure=a$diag$failure,boundary_refit=f$boundary_refit,boundary_failure=f$boundary_failure,boundary_warnings=f$boundary_warnings))
  }
 }
 list(p=rbindlist(ps),d=rbindlist(ds))
}
if('--smoke'%in%commandArgs(trailingOnly=TRUE)){
 tt<-Filter(function(t)t$location[1]%chin%c('China','Papua New Guinea')&&t$sex[1]=='Male'&&t$age[1]=='55-59 years',tasks)
 out<-lapply(tt,function(t)one(t,c('risk4','risk4_pm','risk4_hap','risk6')))
 p<-rbindlist(lapply(out,'[[','p'));old<-readRDS('Primary_nonnegative/predictions.rds')[model=='nonnegative_exposure'&scenario=='reference'&origin%in%origins]
 ck<-merge(p[model=='risk4'],old,by=c('location','sex','age','outcome','origin','year'),suffixes=c('_new','_old'))
 stopifnot(nrow(ck)==8*32,max(abs(ck$mu_new-ck$mu_old))<1e-10,max(abs(ck$se_new-ck$se_old))<1e-10)
 fwrite(data.table(check='Same boundary rule reproduces main four-risk sample',passed=TRUE,n=nrow(ck),max_mu_difference=max(abs(ck$mu_new-ck$mu_old))),file.path(O,'pollution_smoke_check.csv'))
 print(rbindlist(lapply(out,'[[','d'))[,.(fits=.N,failed=sum(nchar(boundary_failure)>0)),by=model]);quit(save='no')
}
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/20))
job<-function(i){f<-file.path(O,'cache',sprintf('%03d.rds',i));if(!file.exists(f)){a<-lapply(tasks[batches[[i]]],one);saveRDS(list(p=rbindlist(lapply(a,'[[','p')),d=rbindlist(lapply(a,'[[','d'))),f)};TRUE}
paths<-file.path(O,'cache',sprintf('%03d.rds',seq_along(batches)));remaining<-which(!file.exists(paths))
cat('START',length(tasks)*6,'added-predictor fits;',length(remaining),'batches\n',flush=TRUE)
if(length(remaining)){
 cl<-makeCluster(8,outfile='Five_year_focus_20261113/workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('O','job','batches','tasks','one','origins','covs','pm','link_rate','inverse_rate','bounded_logit','recent_slope','fit_one','model_columns','boundary_refit','coef_value'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
out<-lapply(paths,readRDS);p<-rbindlist(lapply(out,'[[','p'));dg<-rbindlist(lapply(out,'[[','d'))
stopifnot(nrow(dg)==20400L,all(dg$beta_exposure>=0),nrow(p)==3400*3*32)
saveRDS(p,file.path(O,'restricted_pollution_predictions.rds'));fwrite(dg,file.path(O,'restricted_pollution_diagnostics.csv'))
ref<-readRDS('Primary_nonnegative/predictions.rds')[model=='nonnegative_exposure'&scenario=='reference'&origin%in%origins&location%chin%pm$location,.(location,sex,age,outcome,origin,model='risk4',year,mu,se,rate)]
p<-rbindlist(list(ref,p));stopifnot(!anyDuplicated(p[,.(location,sex,age,outcome,origin,model,year)]))
v<-merge(p[origin==2018],base[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
v[,lower:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome];v[,upper:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
vm<-v[,.(n=.N,wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),coverage_pct=100*weighted.mean(actual>=lower&actual<=upper,population)),by=.(outcome,model)]
fwrite(vm,file.path(O,'restricted_pollution_validation.csv'))
f<-merge(p[origin==2023&year==2050],base[year==2023,.(location,sex,age,outcome,pop2023=population)],by=c('location','sex','age','outcome'))
f<-merge(f,x$u[year==2050,.(location,sex,age,year,growth)],by=c('location','sex','age','year'));f[,number:=rate*pop2023*growth/1e5]
low<-x$sdi[year==2023&sdi<.5&location%chin%pm$location,location]
z<-rbindlist(lapply(c('25 matched locations','SDI below 0.5'),function(sc){a<-if(sc=='SDI below 0.5')f[location%chin%low] else f;a[,.(count=sum(number),n=.N,locations=uniqueN(location),nonfinite=sum(!is.finite(rate)),above_population=sum(outcome%chin%c('Deaths','Prevalence')&rate>1e5)),by=.(outcome,model)][,scope:=sc]}))
z<-merge(z,z[model=='risk4',.(scope,outcome,reference=count)],by=c('scope','outcome'));z[,difference:=count-reference];z[,percent_change:=100*(count/reference-1)]
stopifnot(all(is.finite(z$count)),all(z$count>=0),all(z$above_population==0))
fwrite(z,file.path(O,'restricted_pollution_2050.csv'))
fwrite(dg[,.(fits=.N,initial_fallbacks=sum(original_fallback),boundary_refits=sum(boundary_refit),boundary_failures=sum(nchar(boundary_failure)>0),negative_added_pm=sum(beta_pm<0),negative_added_hap=sum(beta_hap<0)),by=.(origin,model,outcome)],file.path(O,'restricted_pollution_fit_summary.csv'))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
print(vm[outcome=='Deaths']);print(z[outcome=='Deaths']);cat('RESTRICTED POLLUTION COMPLETE\n')
