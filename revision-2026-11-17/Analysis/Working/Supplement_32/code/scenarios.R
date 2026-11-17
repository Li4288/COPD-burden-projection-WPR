Sys.setlocale("LC_CTYPE","English_United States.utf8");library(data.table)
kit<-"../ARIMAX32_code";source(file.path(kit,"code/model_functions.R"))
x<-readRDS(file.path(kit,"inputs/analysis_inputs_32.rds"));rr<-fread(file.path(kit,"inputs/risk_weights.csv"))
s<-merge(x$s,rr,by="rei");s[,v:=val/100]
rw<-s[order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
rw[,lo:=quantile(slope,.15),by=.(sex,age,risk)];rw[,hi:=quantile(slope,.85),by=.(sex,age,risk)]
sd<-x$sdi[order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location];sd[,lo:=quantile(slope,.15)];sd[,hi:=quantile(slope,.85)]
paths<-rbindlist(lapply(c("reference","lower_exposure","higher_exposure"),function(sc){
  r<-copy(rw);t<-copy(sd)
  if(sc=="lower_exposure"){r[,slope:=pmin(lo,slope)];t[,slope:=pmax(hi,slope)]}
  if(sc=="higher_exposure"){r[,slope:=pmax(hi,slope)];t[,slope:=pmin(lo,slope)]}
  sv<-t[,.(year=2023+1:27,sdi=plogis(bounded_logit(last)+(1:27)*slope)),by=location]
  rv<-r[,.(year=2023+1:27,v=plogis(bounded_logit(last)+(1:27)*slope)),by=.(location,sex,age,risk,RR)]
  a<-merge(rv[,.(idx=sum(log1p(v*(RR-1)))),by=.(location,sex,age,year)],sv,by=c("location","year"));a[,scenario:=sc];a
}))
dir.create("derived",showWarnings=FALSE)
fwrite(unique(paths[,.(location,year,scenario,sdi)]),"derived/sdi_paths.csv")
p<-readRDS("../pred.rds")[origin==2023 & model=="risk4"]
b<-merge(p,paths,by=c("location","age","sex","year","scenario")); ref<-b[scenario=="reference",.(location,age,sex,year,outcome,eta0=mu,idx0=idx,sd0=sdi)]
b<-merge(b[scenario!="reference"],ref,by=c("location","age","sex","year","outcome"))
b[,c("di","ds","dm"):=.(idx-idx0,sdi-sd0,mu-eta0)]
stopifnot(b[scenario=="lower_exposure",max(di)]<1e-10,b[scenario=="lower_exposure",min(ds)] > -1e-10)
# Recover the separate terms of a linear predictor from both contrasts across 27 horizons.
# Reject nonidentifiable two-column systems and verify reconstruction for every row.
b[,c("riskterm","sditerm"):= {
 X<-as.matrix(.SD[,.(di,ds)]);keep<-which(colSums(abs(X))>1e-10);v<-numeric(2)
 if(length(keep)){fit<-lm.fit(X[,keep,drop=FALSE],dm);stopifnot(fit$rank==length(keep));v[keep]<-fit$coefficients}
 list(X[,1]*v[1],X[,2]*v[2])
},by=.(location,sex,age,outcome),.SDcols=c("di","ds","dm")]
stopifnot(max(abs(b$dm-b$riskterm-b$sditerm))<1e-6)
stopifnot(b[scenario=="higher_exposure",min(di)] > -1e-10,
          b[scenario=="higher_exposure",max(ds)] < 1e-10)
# Hold the reference exposure index, population and fitted ARIMA errors fixed.
u50<-merge(b[year==2050],x$u[year==2050],by=c("location","sex","age","year"))
u50<-merge(u50,x$d[year==2023 & measure=="Deaths",.(location,sex,age,population)],by=c("location","sex","age"))
stopifnot(nrow(u50)==2*4352,all(is.finite(u50$sditerm)))
u50[,c("sdi_count","ref_count"):=list(inverse_rate(eta0+sditerm,.BY$outcome)*population*growth/1e5,
                                       inverse_rate(eta0,.BY$outcome)*population*growth/1e5),by=outcome]
totals<-function(z,name)z[,.(scope=name,count=sum(sdi_count),reference=sum(ref_count)),by=.(outcome,scenario)]
sc<-rbind(totals(u50,"32 locations"),totals(u50[location=="China"],"China"))
sc[,scenario:=ifelse(scenario=="lower_exposure","Faster SDI","Slower SDI")]
refs<-sc[scenario=="Faster SDI"];refs[,c("scenario","count"):=list("Reference",reference)]
sc<-rbind(sc,refs);sc[,delta:=count-reference];sc[,percent:=100*delta/reference]
baseline<-fread("../regional.csv")[scenario=="reference" & year==2050,.(outcome,expected=count)]
stopifnot(all(abs(merge(sc[scope=="32 locations"],baseline,by="outcome")[,reference-expected])<.02))
fwrite(sc[order(scope,outcome,scenario)],"derived/SDI_only_2050.csv")
a<-merge(b[year==2050 & scenario=="lower_exposure"],x$u[year==2050],by=c("location","sex","age","year"))
a<-merge(a,x$d[year==2023 & measure=="Deaths",.(location,sex,age,population)],by=c("location","sex","age"))
a[,pop:=population*growth]
a[,c("n0","nr","ns","nb"):=lapply(list(eta0,eta0+riskterm,eta0+sditerm,mu),function(z) inverse_rate(z,.BY$outcome)*pop/1e5),by=outcome]
a[,risk_contribution:=((nr-n0)+(nb-ns))/2];a[,sdi_contribution:=((ns-n0)+(nb-nr))/2]
q<-a[,.(risk=sum(risk_contribution),sdi=sum(sdi_contribution),net=sum(nb-n0)),by=.(location,outcome)]
fwrite(q,"derived/scenario_location.csv");g<-q[,lapply(.SD,sum),by=outcome,.SDcols=c("risk","sdi","net")];fwrite(g,"derived/scenario_aggregate.csv");print(g);print(q[outcome=="Deaths"][order(-net)][1:5])

