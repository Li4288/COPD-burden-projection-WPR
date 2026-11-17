Sys.setlocale("LC_CTYPE","English_United States.utf8");library(data.table);library(ggplot2)
dir.create("tables",showWarnings=FALSE);dir.create("fig",showWarnings=FALSE)
write<-function(x,id)fwrite(x,sprintf("tables/S%02d.csv",id))
d<-readRDS("../ARIMAX32_code/inputs/analysis_inputs_32.rds")$d;d[,outcome:=sub("DALYs .*","DALYs",measure)]
ages<-fread("../ARIMAX32_code/inputs/WHO2001_adult_weights.csv")$age
a<-fread("../age_sex.csv");a[,age:=factor(age,levels=ages)];write(dcast(a,outcome+age~sex+year,value.var="n"),1)
pr<-rbind(fread("../regional_periods.csv")[,location:="Study aggregate"],fread("../location_periods.csv")[,phase:=NULL],use.names=TRUE)
write(dcast(pr,outcome+location~period,value.var="annual"),2)
diag<-fread("../diagnostics.csv")[model=="risk4" & origin==2023];write(diag[,.(fits=.N,fallback=sum(fallback),LB_evaluated=sum(is.finite(lb_p)),LB_pass=sum(lb_p>.05,na.rm=TRUE),LB_pass_pct=100*mean(lb_p>.05,na.rm=TRUE),min_lag=min(lb_lag),max_lag=max(lb_lag)),by=.(outcome,location)][order(outcome,location)],3)
v<-readRDS("derived/validation.rds");p<-readRDS("../pred.rds")[origin==2018]
p[,pred:=ifelse(outcome=="Prevalence",plogis(mu)*1e5,exp(mu))]
p[,lo:=ifelse(outcome=="Prevalence",plogis(mu-1.96*se)*1e5,exp(mu-1.96*se))]
p[,hi:=ifelse(outcome=="Prevalence",plogis(mu+1.96*se)*1e5,exp(mu+1.96*se))]
k<-c("location","sex","age","outcome","year")
audit<-merge(v[origin==2018 & model=="risk4"],p[model=="risk4"],by=k)
stopifnot(nrow(audit)==4352*5,max(abs(audit$pred.x-audit$pred.y)/pmax(.001,audit$pred.y))<1e-6)
p<-merge(p,d[,.(location,sex,age,outcome,year,actual=Rate,population)],by=k)
scores<-function(z){
 e<-z$pred-z$actual;wt<-z$population;hit<-z$actual>=z$lo & z$actual<=z$hi
 list(n=length(e),wRMSE=sqrt(weighted.mean(e^2,wt)),wMAE=weighted.mean(abs(e),wt),wMAPE=100*weighted.mean(abs(e/z$actual),wt),RMSE=sqrt(mean(e^2)),MAE=mean(abs(e)),MAPE=100*mean(abs(e/z$actual)),coverage=100*mean(hit),wCoverage=100*weighted.mean(hit,wt))
}
cols<-c("actual","pred","population","lo","hi")
write(v[model=="risk4",scores(.SD),by=.(outcome,origin),.SDcols=cols][order(outcome,origin)],4)
write(p[,scores(.SD),by=.(outcome,model),.SDcols=cols][order(outcome,model)],5)
write(p[model=="risk4",scores(.SD),by=.(outcome,location),.SDcols=cols][order(outcome,location)],6)
cum<-rbindlist(lapply(1:5,function(h)p[model=="risk4" & year<=2018+h,scores(.SD),by=outcome,.SDcols=cols][,horizon:=h]))
write(cum[order(outcome,horizon)],7)
delta<-v[model=="risk4",.(dRMSE=sqrt(mean((adj-actual)^2))-sqrt(mean((pred-actual)^2)),dMAE=mean(abs(adj-actual))-mean(abs(pred-actual)),dMAPE=100*mean((abs(adj-actual)-abs(pred-actual))/actual)),by=.(origin,outcome,location,sex,age)]
write(delta[,.(strata=.N,RMSE_improved_pct=100*mean(dRMSE< -1e-10),MAE_improved_pct=100*mean(dMAE< -1e-10),MAPE_improved_pct=100*mean(dMAPE< -1e-10),median_delta_MAPE=median(dMAPE)),by=.(outcome,origin)][order(outcome,origin)],8)
tt<-fread("../Table1_data.csv")[location!="Study aggregate"]
small<-union(tt[outcome=="Deaths" & n23<20,location],c("Marshall Islands","Nauru","Palau","Tuvalu","Niue","Tokelau"))
tt<-tt[!location %in% small]
write(tt[order(outcome,-n50),head(.SD,5),by=outcome][,.(rank=seq_len(.N),location,n50,asr50),by=outcome],9)
write(tt[order(outcome,-pct),head(.SD,5),by=outcome][,.(rank=seq_len(.N),location,n23,n50,pct),by=outcome],10)
loc<-unique(v[model=="risk4_pm",location]);sn<-v[origin==2018 & location %in% loc]
aux<-sn[,scores(.SD),by=.(outcome,model),.SDcols=cols]
stopifnot(length(loc)==25,all(aux$n==25*34*5))
fwrite(aux,"derived/PM_model_scores.csv");fwrite(data.table(location=sort(loc)),"derived/PM_locations.csv")
aux[,model:=factor(model,c("risk4","risk4_pm","risk4_hap"),c("Four risks","Four + ambient PM","Four + household air pollution"))]
g<-ggplot(aux,aes(wRMSE,model))+geom_col(fill="#377b99",width=.68)+facet_wrap(~outcome,scales="free_x")+theme_bw(base_size=12)+labs(x="Population-weighted RMSE (rate per 100,000)",y=NULL)
ggsave("fig/S02.png",g,width=9,height=6,dpi=200,bg="white")

