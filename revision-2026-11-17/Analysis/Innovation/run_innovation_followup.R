Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
ROOT<-normalizePath('output',winslash='/');ROOT<-file.path(ROOT,'JTD_innovation_followup_20261110')
dir.create(ROOT,showWarnings=FALSE);dir.create(file.path(ROOT,'cache'),showWarnings=FALSE)
SRC<-normalizePath('output/JTD_original_structure/ARIMAX32_code',winslash='/')
source(file.path(SRC,'code/model_functions.R'))
x<-readRDS(file.path(SRC,'inputs/analysis_inputs_32.rds'));rr<-fread(file.path(SRC,'inputs/risk_weights.csv'))
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
mk<-function(origin){
 h<-if(origin==2023)27L else 2023L-origin
 rs<-s[year<=origin][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
 rs[,c('lo','hi'):=as.list(quantile(slope,c(.15,.85))),by=.(sex,age,risk)]
 ss<-x$sdi[year<=origin][order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location]
 ss[,c('lo','hi'):=as.list(quantile(slope,c(.15,.85)))]
 tr<-merge(s[year<=origin,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)],x$sdi,by=c('location','year'));tr[,scenario:='history']
 scenarios<-if(origin==2023)c('reference','lower_exposure','higher_exposure','exposure_only_lower','sdi_only_faster','exposure_only_higher','sdi_only_slower') else 'reference'
 fu<-rbindlist(lapply(scenarios,function(sc){
  rw<-copy(rs);sd<-copy(ss)
  if(sc%chin%c('lower_exposure','exposure_only_lower'))rw[,slope:=pmin(slope,lo)]
  if(sc%chin%c('higher_exposure','exposure_only_higher'))rw[,slope:=pmax(slope,hi)]
  if(sc%chin%c('lower_exposure','sdi_only_faster'))sd[,slope:=pmax(slope,hi)]
  if(sc%chin%c('higher_exposure','sdi_only_slower'))sd[,slope:=pmin(slope,lo)]
  q<-rw[,.(year=origin+seq_len(h),v=plogis(bounded_logit(last)+seq_len(h)*slope)),by=.(location,sex,age,risk,RR)]
  u<-sd[,.(year=origin+seq_len(h),sdi=plogis(bounded_logit(last)+seq_len(h)*slope)),by=location]
  z<-merge(q[,.(risk_index=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)],u,by=c('location','year'));z[,scenario:=sc];z
 }))
 split(rbind(tr,fu),by=c('location','sex','age'),drop=TRUE)
}
origins<-c(2010L,2018L,2023L);covs<-lapply(origins,mk)
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
run_one<-function(t){
 ans<-list();diags<-list();k<-0L
 for(j in seq_along(origins)){
  origin<-origins[j];C<-covs[[j]][[paste(t$location[1],t$sex[1],t$age[1],sep='.')]]
  tr<-C[scenario=='history'][order(year)];fu<-C[scenario=='reference'][order(year)]
  cols<-c('sdi','risk_index');xt<-as.matrix(tr[,..cols]);xf<-as.matrix(fu[,..cols])
  z<-link_rate(t[year<=origin][order(year)]$Rate,t$outcome[1]);f<-fit_one(z,nrow(fu),'risk4',xt,xf)
  last<-tail(as.numeric(residuals(f$fit)),1);stopifnot(length(last)==1L,is.finite(last))
  diags[[j]]<-cbind(t[1,.(location,sex,age,outcome)],data.table(origin,last_innovation=last),f$diag)
  for(sc in unique(C[scenario!='history']$scenario)){
   pr<-if(sc=='reference')f else predict_new_cov(f,as.matrix(C[scenario==sc][order(year)][,..cols]))
   for(md in c('original','innovation_correction')){
    k<-k+1L;mu<-pr$mu+if(md=='original')0 else last
    ans[[k]]<-cbind(t[1,.(location,sex,age,outcome)],data.table(origin,model=md,scenario=sc,year=fu$year,mu,se=pr$se,rate=inverse_rate(mu,t$outcome[1])))
   }
  }
 }
 list(p=rbindlist(ans),d=rbindlist(diags))
}
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/12))
job<-function(i){
 path<-file.path(ROOT,'cache',sprintf('%03d.rds',i));if(file.exists(path))return(TRUE)
 z<-lapply(tasks[batches[[i]]],run_one)
 saveRDS(list(p=rbindlist(lapply(z,'[[','p')),d=rbindlist(lapply(z,'[[','d'))),path);TRUE
}
remaining<-which(!file.exists(file.path(ROOT,'cache',sprintf('%03d.rds',seq_along(batches)))))
if(length(remaining)){
 cl<-makeCluster(8,outfile='innovation_followup_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('job','ROOT','batches','tasks','run_one','origins','covs','link_rate','inverse_rate','bounded_logit','fit_one','predict_new_cov','model_columns'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
z<-lapply(file.path(ROOT,'cache',sprintf('%03d.rds',seq_along(batches))),readRDS)
p<-rbindlist(lapply(z,'[[','p'));dg<-rbindlist(lapply(z,'[[','d'));saveRDS(p,file.path(ROOT,'all_predictions.rds'));fwrite(dg,file.path(ROOT,'diagnostics.csv'))
canonical<-readRDS('output/PAF_32locations_revision_20261110/forecast/forecasts_and_holdouts.rds')[model=='risk4']
cmp<-merge(p[model=='original'&scenario=='reference'],canonical,by=c('location','sex','age','outcome','origin','year'),suffixes=c('_new','_canonical'))
check<-cmp[,.(n=.N,max_mu_difference=max(abs(mu_new-mu_canonical)),max_se_difference=max(abs(se_new-se_canonical))),by=origin]
fwrite(check,file.path(ROOT,'canonical_reproduction.csv'));stopifnot(nrow(cmp)==4352*(13+5+27),all(check$max_mu_difference<1e-10),all(check$max_se_difference<1e-10))
val<-merge(p[origin<2023],base[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
val[,horizon:=year-origin];val[,lower:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome];val[,upper:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
metric<-function(a)a[,.(n=.N,wRMSE=sqrt(weighted.mean((rate-actual)^2,population)),RMSE=sqrt(mean((rate-actual)^2)),wMAE=weighted.mean(abs(rate-actual),population),coverage=weighted.mean(actual>=lower&actual<=upper,population),width=weighted.mean(upper-lower,population))]
metrics<-rbindlist(lapply(c('all','first5','after5'),function(window){v<-switch(window,all=val,first5=val[horizon<=5],after5=val[horizon>5]);a<-v[,metric(.SD),by=.(origin,outcome,model)];a[,window:=window];a}))
fwrite(metrics,file.path(ROOT,'holdout_metrics.csv'));fwrite(val[,metric(.SD),by=.(origin,outcome,model,horizon)],file.path(ROOT,'holdout_metrics_by_horizon.csv'))
saveRDS(val,file.path(ROOT,'holdout_predictions.rds'))
f<-merge(p[origin==2023],base[year==2023,.(location,sex,age,outcome,pop2023=population)],by=c('location','sex','age','outcome'))
f<-merge(f,x$u[,.(location,sex,age,year,growth)],by=c('location','sex','age','year'))
stopifnot(!anyNA(f$growth));f[,population:=pop2023*growth];f[,number:=rate*population/1e5]
f[,plausible:=is.finite(rate)&rate>=0&(!(outcome%chin%c('Deaths','Prevalence'))|rate<=1e5)]
saveRDS(f,file.path(ROOT,'future_predictions.rds'))
plausibility<-f[,.(n=.N,invalid=sum(!plausible),max_rate=max(rate)),by=.(model,outcome,scenario)];fwrite(plausibility,file.path(ROOT,'future_plausibility.csv'))
wt<-fread(file.path(SRC,'inputs/WHO2001_adult_weights.csv'))
aggregate<-function(f,keys){
 a<-f[,.(number=sum(number),population=sum(population)),by=c(keys,'age','model','scenario','outcome','year')]
 a<-merge(a,wt,by='age');a[,.(number=sum(number),asr=sum(adult_weight*number/population*1e5)),by=c(keys,'model','scenario','outcome','year')]
}
reg<-aggregate(f,character());loc<-aggregate(f,'location');fwrite(reg,file.path(ROOT,'regional_trajectories.csv'));fwrite(reg[year==2050],file.path(ROOT,'regional_2050.csv'));fwrite(loc[year==2050],file.path(ROOT,'location_2050.csv'))
# Paired fixed-input conditional simulations. No claim of calibrated 27-year coverage.
set.seed(20261111);intervals<-f[year==2050,{
 set.seed(20261111L+match(.BY$outcome,c('Deaths','DALYs','Prevalence','Incidence'))*100L+match(.BY$scenario,c('reference','lower_exposure','higher_exposure','exposure_only_lower','sdi_only_faster','exposure_only_higher','sdi_only_slower')))
 zz<-matrix(rnorm(.N*2000L),.N,2000L)*se+mu
 dr<-inverse_rate(zz,.BY$outcome)*population/1e5
 q<-quantile(colSums(dr),c(.025,.975),names=FALSE)
 .(center=sum(number),lower=q[1],upper=q[2])
},by=.(model,outcome,scenario)]
fwrite(intervals,file.path(ROOT,'regional_2050_conditional_intervals.csv'))
five<-fread('output/JTD_model_selection_20261110/all_scores.csv')[model%chin%c('original','innovation_correction')]
fw<-dcast(five,origin+outcome~model,value.var='wRMSE');fw[,ratio:=fw[['innovation_correction']]/fw[['original']]]
g1<-fw[,.(mean_ratio=mean(ratio),improved_windows=sum(ratio<1),passes=mean(ratio)<1&sum(ratio<1)>=3),by=outcome]
long<-dcast(metrics[origin==2010&window=='all'],outcome~model,value.var='wRMSE');long[,passes:=long[['innovation_correction']]<=long[['original']]]
cov<-dcast(metrics[window=='all'],origin+outcome~model,value.var='coverage');cov[,difference_pp:=100*(cov[['innovation_correction']]-cov[['original']])];cov[,passes:=difference_pp>=-5]
g3<-plausibility[model=='innovation_correction',.(passes=all(invalid==0)),by=outcome]
fwrite(g1,file.path(ROOT,'gate_five_year.csv'));fwrite(long,file.path(ROOT,'gate_long_horizon.csv'));fwrite(cov,file.path(ROOT,'gate_coverage.csv'));fwrite(g3,file.path(ROOT,'gate_plausibility.csv'))
decision<-data.table(check=c('four_five_year_windows','thirteen_year_errors','coverage_not_over_5pp_lower','future_centers_plausible'),passed=c(all(g1$passes),all(long$passes),all(cov$passes),all(g3$passes)))
fwrite(decision,file.path(ROOT,'replacement_decision.csv'));writeLines(capture.output(sessionInfo()),file.path(ROOT,'sessionInfo.txt'))
cat('COMPLETE',nrow(p),'rows; replacement supported:',all(decision$passed),'\n');print(decision);print(long);print(cov);print(reg[year==2050&scenario=='reference'])
