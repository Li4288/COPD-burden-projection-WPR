# Run from Analysis. Reproduces the matched internal mortality comparator only.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast)})
setDTthreads(1)
source('Working/ARIMAX32_code/code/model_functions.R')
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
O<-'Restoration_20261113'
previous<-fread(file.path(O,'foreman_style_2016_metrics.csv'))

rr<-fread('Working/ARIMAX32_code/inputs/risk_weights.csv')
s<-merge(x$s,rr,by='rei');s[,v:=val/100];mort<-x$d[measure=='Deaths'];k<-c('location','sex','age','year')
cut<-2016L;h<-7L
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
 center<-function(u)u-ave(ifelse(tr,u,NA_real_),a$grp,FUN=function(zz)mean(zz,na.rm=TRUE))
 Xc<-apply(X,2,center);yc<-center(a$y);fit<-lm.fit(Xc[tr,],yc[tr]);stopifnot(fit$rank==ncol(X))
 a[,component:=as.numeric(X%*%fit$coefficients)];a[,intercept:=mean((y-component)[year<=cut]),by=grp];a[,base:=component+intercept+idx]
 res[[gender]]<-a[,{tr_local<-year<=cut;delta<-diff((log(Rate)-base)[tr_local]);last<-tail((log(Rate)-base)[tr_local],1);eta<-base[!tr_local]+last;se<-sqrt(mean(delta^2)*seq_len(h));.(year=year[!tr_local],pred=exp(eta),lower=exp(eta-1.96*se),upper=exp(eta+1.96*se))},by=.(location,sex,age)]
}
fv<-merge(rbindlist(res),mort[,c(k,'Rate','population'),with=FALSE],by=k);stopifnot(nrow(fv)==7616)
fwrite(fv,file.path(O,'foreman_style_2016_predictions.csv'))
fwrite(fv[,.(model='Restricted Foreman style',outcome='Deaths',origin=2016,n=.N,wRMSE=sqrt(weighted.mean((pred-Rate)^2,population)),coverage_pct=100*weighted.mean(Rate>=lower&Rate<=upper,population))],file.path(O,'foreman_style_2016_metrics.csv'))


current<-fread(file.path(O,'foreman_style_2016_metrics.csv'))
stopifnot(abs(current$wRMSE-previous$wRMSE)<1e-8,abs(current$coverage_pct-previous$coverage_pct)<1e-8,current$n==7616)
fwrite(data.table(check='Matched Foreman 2016 comparator reproduced',passed=TRUE,rmse=current$wRMSE,coverage_pct=current$coverage_pct),file.path(O,'foreman_reproduction_check.csv'))
print(current)
