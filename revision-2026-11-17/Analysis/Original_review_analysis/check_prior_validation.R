suppressPackageStartupMessages(library(data.table))
a<-readRDS('Dependence_analysis/forecast/forecasts_and_holdouts.rds')[origin<2023 & model=='risk4']
b<-readRDS('Prior_validation/validation.rds')[model=='risk4']
z<-merge(a,b,by=c('location','sex','age','outcome','origin','year','model'))
z[,newlo:=ifelse(outcome=='Prevalence',plogis(mu-1.96*se)*1e5,exp(mu-1.96*se))]
z[,newhi:=ifelse(outcome=='Prevalence',plogis(mu+1.96*se)*1e5,exp(mu+1.96*se))]
q<-z[,.(n=.N,max_point_diff=max(abs(rate-pred)),max_lo_diff=max(abs(newlo-lo)),max_hi_diff=max(abs(newhi-hi)),old_coverage=weighted.mean(actual>=lo & actual<=hi,population),new_coverage=weighted.mean(actual>=newlo & actual<=newhi,population)),by=.(origin,outcome)]
fwrite(q,'Interval_audit/prior_supplement_predictions_check.csv');print(q)
