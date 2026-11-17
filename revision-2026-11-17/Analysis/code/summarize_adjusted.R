Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(ggplot2)})
setDTthreads(1)
B<-normalizePath('.',winslash='/');A<-file.path(B,'Innovation');W<-file.path(B,'Working')
source(file.path(W,'ARIMAX32_code/code/model_functions.R'))
x<-readRDS(file.path(W,'ARIMAX32_code/inputs/analysis_inputs_32.rds'));base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
met<-function(z){e<-z$pred-z$actual;wt<-z$population;hit<-z$actual>=z$lo&z$actual<=z$hi
 list(n=length(e),wRMSE=sqrt(weighted.mean(e^2,wt)),wMAE=weighted.mean(abs(e),wt),wMAPE=100*weighted.mean(abs(e/z$actual),wt),RMSE=sqrt(mean(e^2)),MAE=mean(abs(e)),MAPE=100*mean(abs(e/z$actual)),coverage=100*mean(hit),wcoverage=100*weighted.mean(hit,wt))}
v<-readRDS(file.path(W,'Supplement_32/derived/validation.rds'))[model=='risk4']
v[,horizon:=year-origin]
fwrite(v[,met(.SD),by=.(origin,outcome)],file.path(A,'main_metrics.csv'))
fwrite(v[origin==2018,met(.SD),by=.(location,outcome)],file.path(A,'main_location_metrics.csv'))
fwrite(rbindlist(lapply(1:5,function(h)v[origin==2018&horizon<=h,met(.SD),by=outcome][,horizon:=h])),file.path(A,'main_cumulative_metrics.csv'))
fwrite(v[,met(.SD),by=.(origin,outcome,horizon)],file.path(A,'main_horizon_metrics.csv'))
cmp<-v[,.(delta_RMSE=sqrt(mean((pred-actual)^2))-sqrt(mean((unmodified-actual)^2)),delta_MAE=mean(abs(pred-actual))-mean(abs(unmodified-actual)),delta_MAPE=100*mean((abs(pred-actual)-abs(unmodified-actual))/actual)),by=.(origin,outcome,location,sex,age)]
delta<-cmp[,.(strata=.N,RMSE_improved_pct=100*mean(delta_RMSE< -1e-10),MAE_improved_pct=100*mean(delta_MAE< -1e-10),MAPE_improved_pct=100*mean(delta_MAPE< -1e-10),median_delta_MAPE=median(delta_MAPE)),by=.(outcome,origin)]
fwrite(delta,file.path(W,'Supplement_32/tables/S08.csv'))
published<-fread(file.path(W,'Supplement_32/derived/foreman_published_2040.csv'))
loc<-fread(file.path(A,'location_2050.csv'))
future<-readRDS(file.path(A,'future_predictions.rds'))
new2040<-future[model=='innovation_correction'&scenario=='reference'&year==2040&outcome=='Deaths',.(study_adult_2040=sum(number)),by=location]
published[,study_adult_2040:=NULL];published<-merge(published,new2040,by='location');fwrite(published,file.path(W,'Supplement_32/derived/foreman_published_2040.csv'))
# Common benchmark forecasts used in the earlier audit; calculate their full horizons.
alts<-readRDS(file.path(B,'Inputs/alternative_predictions.rds'))[origin<2023]
old2018<-readRDS(file.path(W,'ARIMAX32_code/reference/pred.rds'))[origin==2018&model%chin%c('arima','ets','drift')]
alts<-rbindlist(list(alts,old2018),use.names=TRUE,fill=TRUE)
alts<-merge(alts,base[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
alts[,pred:=inverse_rate(mu,.BY$outcome),by=outcome];alts[,lo:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome];alts[,hi:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
alts[,horizon:=year-origin]
allval<-rbindlist(list(v[,.(location,sex,age,outcome,year,origin,model='Revised ARIMAX',population,actual,pred,lo,hi,horizon)],alts[,.(location,sex,age,outcome,year,origin,model,population,actual,pred,lo,hi,horizon)]))
fwrite(allval[,met(.SD),by=.(origin,outcome,model)],file.path(A,'benchmarks_full_horizon.csv'))
fwrite(allval[horizon<=5,met(.SD),by=.(origin,outcome,model)],file.path(A,'benchmarks_first_five.csv'))
fwrite(allval[origin==2018,met(.SD),by=.(outcome,model)],file.path(A,'benchmarks_2018.csv'))
fwrite(alts[,met(.SD),by=.(origin,outcome,model,horizon)],file.path(A,'benchmark_horizon_metrics.csv'))
# Descriptive paired location bootstrap, retaining all ages, sexes and years.
set.seed(20261110);locs<-sort(unique(allval$location));counts<-t(rmultinom(5000L,length(locs),rep(1/length(locs),length(locs))))
rows<-list()
for(cut in c(2010L,2018L))for(o in c('Deaths','DALYs','Prevalence','Incidence'))for(benchmark in c('arima','ets','drift','sdi')){
 z<-allval[origin==cut&outcome==o&model%chin%c('Revised ARIMAX',benchmark),.(SSE=sum(population*(pred-actual)^2),W=sum(population)),by=.(location,model)]
 aa<-z[model=='Revised ARIMAX'][match(locs,location)];bb<-z[model==benchmark][match(locs,location)]
 ratios<-sqrt((counts%*%aa$SSE)/(counts%*%aa$W))/sqrt((counts%*%bb$SSE)/(counts%*%bb$W))
 rows[[length(rows)+1]]<-data.table(origin=cut,outcome=o,benchmark,ratio=sqrt(sum(aa$SSE)/sum(aa$W))/sqrt(sum(bb$SSE)/sum(bb$W)),lower=quantile(ratios,.025),upper=quantile(ratios,.975))
}
fwrite(rbindlist(rows),file.path(A,'bootstrap_full_horizon.csv'))
oldproj<-fread(file.path(B,'Inputs/Benchmarks/projections_2050.csv'))[model!='risk4']
main<-fread(file.path(W,'Table1_data.csv'))[location=='Study aggregate',.(model='Revised ARIMAX',outcome,year=2050,count=n50,asr=asr50,baseline=n23,change_pct=pct,lower=nlo,upper=nhi)]
fwrite(rbindlist(list(main,oldproj),use.names=TRUE),file.path(A,'main_and_alternative_2050.csv'))
olddecomp<-fread(file.path(B,'Inputs/Benchmarks/decomposition_across_models.csv'))[model!='risk4']
nd<-fread(file.path(W,'decomposition.csv'));nd[,model:='Revised ARIMAX']
fwrite(rbindlist(list(nd,olddecomp),use.names=TRUE,fill=TRUE),file.path(A,'main_and_alternative_decomposition.csv'))
newreg<-fread(file.path(W,'regional.csv'))[scenario=='reference',.(model='Revised ARIMAX',outcome,year,count,asr)]
oldreg<-fread(file.path(B,'Inputs/Benchmarks/regional_trajectories.csv'))[model!='risk4']
rg<-rbindlist(list(newreg,oldreg));rg[,outcome:=factor(outcome,c('Deaths','DALYs','Prevalence','Incidence'))]
g<-ggplot(rg,aes(year,count/1e6,colour=model))+geom_line(linewidth=.7)+facet_wrap(~outcome,scales='free_y')+theme_bw(base_size=11)+theme(legend.position='bottom',panel.grid.minor=element_blank())+labs(x='Year',y='Count (millions)',colour=NULL,title='Sensitivity of conditional projections to model choice',caption='All models use the same population projections. Intervals are not shown; long-horizon accuracy is unvalidated.')
ggsave(file.path(W,'Supplement_32/fig/S17.png'),g,width=10,height=7,dpi=180,bg='white')
cat('UPDATED SUMMARIES COMPLETE\n')
