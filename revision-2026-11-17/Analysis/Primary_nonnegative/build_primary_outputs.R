# Run from Analysis. Promotes the previously reported candidate without tuning.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(ggplot2)})
setDTthreads(1)
O<-'Primary_nonnegative'
source('Working/ARIMAX32_code/code/model_functions.R')
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
b<-copy(x$d);b[,outcome:=sub('DALYs .*','DALYs',measure)]
all<-readRDS('Primary_nonnegative/predictions.rds')
p<-all[model=='nonnegative_exposure'];p[,model:='risk4']
old<-readRDS('Working/pred.rds')
out<-rbindlist(list(p[origin%in%c(2010,2018,2023)&scenario%chin%c('reference','lower_exposure','higher_exposure'),.(location,sex,age,outcome,model,origin,scenario,year,mu,se)],old[model!='risk4']),use.names=TRUE)
saveRDS(out,'Working/pred.rds')
v<-merge(p[origin<2023],b[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
v[,pred:=inverse_rate(mu,.BY$outcome),by=outcome];v[,adj:=pred]
v[,lo:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome]
v[,hi:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
prev<-all[model=='baseline',.(location,sex,age,outcome,origin,year,scenario,unmodified=rate)]
v<-merge(v,prev,by=c('location','sex','age','outcome','origin','year','scenario'))
aux<-readRDS('Working/Supplement_32/derived/validation.rds')[model!='risk4']
saveRDS(rbindlist(list(v[origin%in%c(2010,2018)],aux),fill=TRUE),'Working/Supplement_32/derived/validation.rds')
saveRDS(v,file.path(O,'holdout_predictions.rds'))
metric<-function(z){e<-z$pred-z$actual;w<-z$population;list(n=nrow(z),wRMSE=sqrt(weighted.mean(e^2,w)),RMSE=sqrt(mean(e^2)),wMAE=weighted.mean(abs(e),w),wMAPE=100*weighted.mean(abs(e/z$actual),w),coverage_pct=100*weighted.mean(z$actual>=z$lo&z$actual<=z$hi,w),width=weighted.mean(z$hi-z$lo,w))}
fwrite(v[,metric(.SD),by=.(origin,outcome)],file.path(O,'main_metrics.csv'))
fwrite(v[,metric(.SD),by=.(origin,outcome,location)],file.path(O,'main_location_metrics.csv'))
v[,horizon:=year-origin]
fwrite(v[,metric(.SD),by=.(origin,outcome,horizon)],file.path(O,'main_horizon_metrics.csv'))
f<-merge(p[origin==2023],b[year==2023,.(location,sex,age,outcome,pop2023=population)],by=c('location','sex','age','outcome'))
f<-merge(f,x$u[,.(location,sex,age,year,growth)],by=c('location','sex','age','year'))
stopifnot(!anyNA(f$growth));f[,population:=pop2023*growth];f[,number:=rate*population/1e5]
saveRDS(f,file.path(O,'future_predictions.rds'))
aggregate<-function(z,k){a<-z[,.(number=sum(number),population=sum(population)),by=c(k,'age','outcome','scenario','year')];a<-merge(a,fread('Working/ARIMAX32_code/inputs/WHO2001_adult_weights.csv'),by='age');a[,.(count=sum(number),asr=sum(adult_weight*number/population*1e5)),by=c(k,'outcome','scenario','year')]}
fwrite(aggregate(f,character()),file.path(O,'regional_trajectories.csv'))
fwrite(aggregate(f,'location'),file.path(O,'location_trajectories.csv'))
# Existing downstream display functions are reused with the updated primary predictions.
setwd('Working');source('displays.R',encoding='UTF-8');source('secondary.R',encoding='UTF-8');source('sensitivities.R',encoding='UTF-8')
setwd('Supplement_32');source('code/scenarios.R',encoding='UTF-8');source('code/figures.R',encoding='UTF-8');source('code/main_maps_rates.R',encoding='UTF-8')
setwd('../..')
cross<-readLines('Crossed_sensitivity/cross_factorial_sensitivity.R',encoding='UTF-8')
cs<-paste(cross,collapse='\n')
cs<-sub("O <- 'Crossed_sensitivity'","O <- 'Primary_nonnegative/Crossed_sensitivity'",cs,fixed=TRUE)
cs<-sub("readRDS('Innovation/future_predictions.rds')[year==2050 & model=='innovation_correction']","readRDS('Primary_nonnegative/future_predictions.rds')[year==2050 & model=='risk4']",cs,fixed=TRUE)
dir.create(file.path(O,'Crossed_sensitivity'),showWarnings=FALSE)
writeLines(cs,file.path(O,'cross_factorial_primary.R'));eval(parse(text=cs));O<-'Primary_nonnegative'
# Conditional reference intervals and percentages use the newly simulated Table 1.
t1<-fread('Working/Table1_data.csv')[location=='Study aggregate']
t1[,percent_lower:=100*(nlo/n23-1)];t1[,percent_upper:=100*(nhi/n23-1)]
fwrite(t1,file.path(O,'abstract_ranges.csv'))
# Compare added-exposure archived specifications on the new primary baseline.
ax<-fread('Review_followup/additional_exposure_2050_sensitivity.csv')
scopes<-list('25 matched locations'=unique(fread('Working/Supplement_32/derived/PM_locations.csv',sep=',')$location),'SDI below 0.5'=c('Cambodia','Papua New Guinea','Solomon Islands','Vanuatu'))
for(sc in names(scopes))for(o in unique(ax$outcome)){
 n<-f[scenario=='reference'&year==2050&outcome==o&location%chin%scopes[[sc]],sum(number)]
 ax[scope==sc&outcome==o&model=='risk4',count:=n]
 ax[scope==sc&outcome==o,reference:=n]
}
ax[,difference:=count-reference];ax[,percent_change:=100*(count/reference-1)];fwrite(ax,file.path(O,'added_exposure_comparison.csv'))
# Matched validation scores for the restricted four-risk model and archived extra predictors.
vv<-v[origin==2018&location%chin%scopes[['25 matched locations']]]
ms<-vv[,metric(.SD),by=outcome];ms[,model:='restricted four-risk ARIMAX']
arch<-fread('Working/Supplement_32/derived/PM_model_scores.csv')[model!='risk4'];arch[,coverage_pct:=wCoverage]
fwrite(rbindlist(list(ms,arch),fill=TRUE),file.path(O,'matched_added_exposure_validation.csv'))
bench<-fread('Exposure_constraint/all_benchmark_metrics.csv')
bench[model=='nonnegative_exposure',model:='Primary direction-restricted ARIMAX']
bench[model=='baseline',model:='Previous unrestricted revised ARIMAX']
fwrite(bench,file.path(O,'all_benchmark_metrics.csv'))
fwrite(v[,.(normalized_wRMSE_pct=100*sqrt(weighted.mean((pred-actual)^2,population))/weighted.mean(actual,population)),by=.(origin,outcome,horizon)],file.path(O,'horizon_scaled_errors.csv'))
writeLines(capture.output(sessionInfo()),file.path(O,'production_sessionInfo.txt'))
cat('PRIMARY TABLES AND FIGURES REBUILT\n')
