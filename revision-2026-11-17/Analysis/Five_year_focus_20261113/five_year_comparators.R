# Run from Analysis. Reproduce restricted Foreman comparator and assemble existing scores.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast)})
setDTthreads(1);O<-'Five_year_focus_20261113'
source('Working/ARIMAX32_code/code/model_functions.R')
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
rr<-fread('Working/ARIMAX32_code/inputs/risk_weights.csv');s<-merge(x$s,rr,by='rei');s[,v:=val/100]
mort<-x$d[measure=='Deaths'];k<-c('location','sex','age','year');scores<-list()
for(cut in c(2018L,2016L,2010L)){
 h<-2023L-cut
 risk<-s[year<=cut][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
 rf<-risk[,.(year=cut+seq_len(h),v=plogis(bounded_logit(last)+seq_len(h)*slope)),by=.(location,sex,age,risk,RR)]
 sev<-rbind(s[year<=cut,.(location,sex,age,risk,RR,year,v)],rf)
 idx<-sev[,.(idx=sum(log1p(v*(RR-1)))),by=k]
 sd<-x$sdi[year<=cut][order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location]
 sd<-rbind(x$sdi[year<=cut],sd[,.(year=cut+seq_len(h),sdi=plogis(bounded_logit(last)+seq_len(h)*slope)),by=location])
 z<-merge(merge(mort,idx,by=k),sd,by=c('location','year'));z[,grp:=interaction(location,age,drop=TRUE)]
 z[,y:=log(Rate)-idx];z[,low:=pmin(sdi,.8)];z[,high:=pmax(0,sdi-.8)];z[,tt:=year-cut]
 res<-list()
 for(gender in unique(z$sex)){
  a<-z[sex==gender][order(location,age,year)];X<-model.matrix(~0+low+high+age:tt,a);tr<-a$year<=cut
  center<-function(u)u-ave(ifelse(tr,u,NA_real_),a$grp,FUN=function(v)mean(v,na.rm=TRUE))
  Xc<-apply(X,2,center);yc<-center(a$y);fit<-lm.fit(Xc[tr,],yc[tr]);stopifnot(fit$rank==ncol(X))
  a[,component:=as.numeric(X%*%fit$coefficients)];a[,intercept:=mean((y-component)[year<=cut]),by=grp];a[,base:=component+intercept+idx]
  res[[gender]]<-a[,{tr_local<-year<=cut;delta<-diff((log(Rate)-base)[tr_local]);last<-tail((log(Rate)-base)[tr_local],1);eta<-base[!tr_local]+last;se<-sqrt(mean(delta^2)*seq_len(h));.(year=year[!tr_local],pred=exp(eta),lower=exp(eta-1.96*se),upper=exp(eta+1.96*se))},by=.(location,sex,age)]
 }
 fv<-merge(rbindlist(res),mort[,c(k,'Rate','population'),with=FALSE],by=k)
 stopifnot(nrow(fv)==1088*h,all(is.finite(fv$pred)))
 fwrite(fv,file.path(O,paste0('foreman_',cut,'_predictions.csv')))
 scores[[as.character(cut)]]<-fv[,.(origin=cut,outcome='Deaths',model='Restricted Foreman style',n=.N,wRMSE=sqrt(weighted.mean((pred-Rate)^2,population)),coverage_pct=100*weighted.mean(Rate>=lower&Rate<=upper,population))]
}
fm<-rbindlist(scores);old<-fread('Working/Supplement_32/derived/foreman_mortality_validation.csv')[model=='Foreman-style'&horizon==0,.(origin,old_wRMSE=wRMSE,old_coverage=coverage)]
ck<-merge(fm,old,by='origin');stopifnot(max(abs(ck$wRMSE-ck$old_wRMSE))<1e-8,max(abs(ck$coverage_pct-ck$old_coverage))<1e-8)
seven<-fread('Restoration_20261113/foreman_style_2016_metrics.csv');stopifnot(abs(fm[origin==2016,wRMSE]-seven$wRMSE)<1e-8)
fwrite(fm,file.path(O,'foreman_all_origins_metrics.csv'))
bm<-fread('Primary_nonnegative/all_benchmark_metrics.csv')
five<-bm[origin==2018&model%chin%c('Primary direction-restricted ARIMAX','arima','ets','drift'),.(origin,outcome,model,n,wRMSE,coverage_pct)]
five<-rbindlist(list(five,fm[origin==2018]))
fwrite(five,file.path(O,'five_year_benchmark_summary.csv'))
fwrite(data.table(check='Existing Foreman 2010, 2016 and 2018 scores reproduced',passed=TRUE,max_rmse_difference=max(abs(ck$wRMSE-ck$old_wRMSE))),file.path(O,'foreman_all_origins_check.csv'))
print(fm);print(five)
