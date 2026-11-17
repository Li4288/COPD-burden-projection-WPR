# Matched internal mortality validation of a restricted Foreman-style architecture.
Sys.setlocale("LC_CTYPE","English_United States.utf8")
library(data.table);setDTthreads(2)
kit<-"../ARIMAX32_code";source(file.path(kit,"code/model_functions.R"))
x<-readRDS(file.path(kit,"inputs/analysis_inputs_32.rds"));rr<-fread(file.path(kit,"inputs/risk_weights.csv"))
s<-merge(x$s,rr,by="rei");s[,v:=val/100]
mort<-x$d[measure=="Deaths"];k<-c("location","sex","age","year")
all_scores<-list()
for(cut in c(2010L,2018L)){
 h<-2023L-cut
 risk<-s[year<=cut][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
 rf<-risk[,.(year=cut+seq_len(h),v=plogis(bounded_logit(last)+seq_len(h)*slope)),by=.(location,sex,age,risk,RR)]
 sev<-rbind(s[year<=cut,.(location,sex,age,risk,RR,year,v)],rf)
 idx<-sev[,.(idx=sum(log1p(v*(RR-1)))),by=k]
 sd<-x$sdi[year<=cut][order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location]
 sd<-rbind(x$sdi[year<=cut],sd[,.(year=cut+seq_len(h),sdi=plogis(bounded_logit(last)+seq_len(h)*slope)),by=location])
 z<-merge(merge(mort,idx,by=k),sd,by=c("location","year"));z[,grp:=interaction(location,age,drop=TRUE)]
 z[,y:=log(Rate)-idx];z[,low:=pmin(sdi,.8)];z[,high:=pmax(0,sdi-.8)];z[,tt:=year-cut]
 out<-list()
 for(gender in unique(z$sex)){
  a<-z[sex==gender][order(location,age,year)]
  # Absorb location-by-age intercepts using training stratum means.
  X<-model.matrix(~0+low+high+age:tt,a)
  tr<-a$year<=cut
  center<-function(u)u-ave(ifelse(tr,u,NA_real_),a$grp,FUN=function(z)mean(z,na.rm=TRUE))
  Xc<-apply(X,2,center);yc<-center(a$y)
  fit<-lm.fit(Xc[tr,],yc[tr]);stopifnot(fit$rank==ncol(X))
  a[,component:=as.numeric(X%*%fit$coefficients)];a[,intercept:=mean((y-component)[year<=cut]),by=grp]
  a[,base:=component+intercept+idx]
  # Prespecified residual random walk (ARIMA 0,1,0 without drift).
  q<-a[,{
   delta<-diff((log(Rate)-base)[year<=cut]);last<-tail((log(Rate)-base)[year<=cut],1)
   eta<-base[!tr_local]+last;se<-sqrt(mean(delta^2)*seq_len(h))
   .(year=year[!tr_local],pred=exp(eta),lo=exp(eta-1.96*se),hi=exp(eta+1.96*se))
  },by=.(location,sex,age),env=list(tr_local=quote(year<=cut))]
  out[[gender]]<-q
 }
 q<-merge(rbindlist(out),mort[,c(k,"Rate","population"),with=FALSE],by=k)
 stopifnot(nrow(q)==1088*h,all(is.finite(q$pred)));q[,model:="Foreman-style"]
 v<-readRDS("derived/validation.rds")[outcome=="Deaths" & origin==cut & model=="risk4",.(location,sex,age,year,pred,lo,hi,Rate=actual,population,model="Primary")]
 stopifnot(nrow(merge(v,q,by=k))==1088*h)
 a<-rbindlist(list(q,v),use.names=TRUE);a[,horizon:=year-cut]
 score<-function(a,by)a[,.(rows=.N,wRMSE=sqrt(weighted.mean((pred-Rate)^2,population)),coverage=100*weighted.mean(Rate>=lo & Rate<=hi,population)),by=by]
 all_scores[[as.character(cut)]]<-rbind(score(a,c("model","horizon")),score(a,"model")[,horizon:=0],use.names=TRUE)[,origin:=cut]
}
fwrite(rbindlist(all_scores),"derived/foreman_mortality_validation.csv")

