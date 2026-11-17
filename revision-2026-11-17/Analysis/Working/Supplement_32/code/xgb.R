Sys.setlocale("LC_CTYPE","English_United States.utf8")
library(data.table);library(xgboost);setDTthreads(2)
set.seed(3221);dir.create("derived",showWarnings=FALSE)
kit<-"../ARIMAX32_code"
x<-readRDS(file.path(kit,"inputs/analysis_inputs_32.rds"));rr<-fread(file.path(kit,"inputs/risk_weights.csv"))
s<-merge(x$s,rr,by="rei")
w<-dcast(s,location+sex+age+year~risk,value.var="val")
b<-merge(merge(x$d,w,by=c("location","sex","age","year")),x$sdi,by=c("location","year"))
stopifnot(nrow(b)==4352*34);b[,outcome:=sub("DALYs .*","DALYs",measure)]
risk<-c("smoking","shs","ozone","occupation");b[,age_start:=as.numeric(sub("[^0-9].*","",age))]
b[,female:=as.numeric(sex=="Female")]
metrics<-imp<-dots<-list()
for(o in unique(b$outcome)){
 z<-b[outcome==o];setorder(z,location,sex,age,year)
 ctx<-cbind(as.matrix(z[,.(age_start,female,sdi)]),model.matrix(~0+factor(location),z))
 tr<-z$year<=2018;te<-!tr; y<-if(o=="Prevalence")qlogis(z$Rate/1e5) else log(z$Rate)
 for(spec in c("context","context_and_exposures")){
  m<-if(spec=="context")ctx else cbind(ctx,as.matrix(z[,..risk]))
  model<-xgb.train(params=list(objective="reg:squarederror",eta=.05,max_depth=4,min_child_weight=5,nthread=2,seed=3221,tree_method="hist"),data=xgb.DMatrix(m[tr,],label=y[tr],missing=NA),nrounds=250,verbose=0)
  test<-xgb.DMatrix(m[te,],missing=NA);eta<-predict(model,test);rate<-if(o=="Prevalence")1e5*plogis(eta) else exp(eta)
  metrics[[length(metrics)+1]]<-data.table(outcome=o,model=spec,train=sum(tr),test=sum(te),wrmse=sqrt(weighted.mean((rate-z$Rate[te])^2,z$population[te])),mae=mean(abs(rate-z$Rate[te])))
  if(spec=="context")next
  shap<-predict(model,test,predcontrib=TRUE,approxcontrib=FALSE)
  stopifnot(max(abs(rowSums(shap)-eta))<.0002)
  for(n in risk){
   a<-data.table(outcome=o,risk=n,value=z[[n]][te],shap=shap[,n])
   imp[[length(imp)+1]]<-a[,.(outcome=o,risk=n,mean_abs=mean(abs(shap)),missing=sum(is.na(value)),n=.N)]
   dots[[length(dots)+1]]<-a[sample.int(.N,min(1500,.N))]
  }
  xgb.save(model,paste0("derived/xgb_",o,".ubj"))
 }
}
fwrite(rbindlist(metrics),"derived/xgb_metrics.csv");fwrite(rbindlist(imp),"derived/shap_importance.csv");fwrite(rbindlist(dots),"derived/shap_display.csv")

