Sys.setlocale("LC_CTYPE","English_United States.utf8")
library(data.table);library(forecast);setDTthreads(1)
kit<-"../ARIMAX32_code";source(file.path(kit,"code/model_functions.R"))
v<-readRDS("derived/validation.rds");p<-readRDS("../pred.rds")[origin==2018 & model=="risk4"]
idx<-c("location","age","sex","outcome");a<-merge(v[origin==2018 & model=="risk4"],p,by=c(idx,"year"))
a[,saved:=ifelse(outcome=="Prevalence",plogis(mu)*1e5,exp(mu))]
bad<-unique(a[abs(pred-saved)>1e-8*pmax(.001,saved),..idx]);cat("Rechecking",nrow(bad),"strata with numerically different fits.\n")
if(nrow(bad)){
 x<-readRDS(file.path(kit,"inputs/analysis_inputs_32.rds"));rr<-fread(file.path(kit,"inputs/risk_weights.csv"));s<-merge(x$s,rr,by='rei');s[,v:=val/100]
 id<-c('location','sex','age','year')
 # Use the exact primary covariate builder, including summation order.
 src<-parse(file=file.path(kit,"code/fit32.R"));for(e in src)if(is.call(e)&&identical(e[[1]],as.name("<-"))&&identical(e[[2]],as.name("mk")))eval(e)
 cs<-mk(2018);core<-x$d[,outcome:=sub("DALYs .*","DALYs",measure)]
 pm<-readRDS("../../JTD_major_revision/analysis/cache/model_inputs_25.rds")$cov
 for(i in seq_len(nrow(bad))){
  key<-bad[i];tt<-core[key,on=idx][order(year)];y<-tt[year<=2018,Rate];o<-key$outcome
  cov<-cs[[paste(key$location,key$sex,key$age,sep=".")]]
  xt<-as.matrix(cov[scenario=="history"][order(year),.(sdi,risk_index,covid)]);xf<-as.matrix(cov[scenario=="reference"][order(year),.(sdi,risk_index,covid)])
  w<-pm[key,on=c("location","sex","age"),nomatch=0][year<=2018][order(year)]
  methods<-"risk4"
  if(nrow(w)){for(nm in c("pm","hap")){vals<-w[[nm]];xt<-cbind(xt,bounded_logit(vals));xf<-cbind(xf,bounded_logit(plogis(bounded_logit(tail(vals,1))+(1:5)*recent_slope(vals))));colnames(xt)[ncol(xt)]<-nm;colnames(xf)[ncol(xf)]<-nm};methods<-c(methods,"risk4_pm","risk4_hap")}
  for(md in methods){fit<-fit_one(link_rate(y,o),5,md,xt,xf);r<-tail(as.numeric(residuals(fit$fit)),1)
   rows<-v[key,on=idx,which=TRUE];rows<-rows[v$origin[rows]==2018 & v$model[rows]==md];rows<-rows[order(v$year[rows])]
   v[rows,c("pred","adj","lo","hi","fallback"):=list(inverse_rate(fit$mu,o),inverse_rate(fit$mu+r,o),inverse_rate(fit$mu-1.96*fit$se,o),inverse_rate(fit$mu+1.96*fit$se,o),fit$diag$fallback)]
  }
 }
 saveRDS(v,"derived/validation.rds")
}

