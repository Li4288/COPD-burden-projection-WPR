Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages(library(data.table));setDTthreads(1)
SRC<-normalizePath('.',winslash='/')
O<-normalizePath('Exposure_constraint',winslash='/')
source(file.path(SRC,'Working/ARIMAX32_code/code/model_functions.R'))
x<-readRDS(file.path(SRC,'Working/ARIMAX32_code/inputs/analysis_inputs_32.rds'))
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
p<-readRDS(file.path(O,'predictions.rds'));dg<-fread(file.path(O,'fit_diagnostics.csv'))
checks<-list();check<-function(n,yes,detail=''){checks[[length(checks)+1L]]<<-data.table(check=n,passed=isTRUE(yes),detail=as.character(detail));if(!isTRUE(yes))stop(n)}
keys<-c('location','sex','age','outcome','origin','scenario','year')
check('All prediction rows retained',nrow(p)==2*4352*(13+7+5+27*7),nrow(p))
check('Unique prediction keys',!anyDuplicated(p[,c(keys,'model'),with=FALSE]))
check('All coefficient signs admissible',all(dg[model=='nonnegative_exposure']$beta_exposure>=0))
check('All centers finite',all(is.finite(p$rate)))
arch<-readRDS(file.path(SRC,'Innovation/all_predictions.rds'))[model=='innovation_correction']
arch<-arch[,c(keys,'mu','se'),with=FALSE]
seven<-readRDS(file.path(SRC,'Practical_validation/holdout_predictions.rds'))[origin==2016&model=='innovation_correction']
seven[,scenario:='reference'];arch<-rbind(arch,seven[,c(keys,'mu','se'),with=FALSE])
cmp<-merge(p[model=='baseline'],arch,by=keys,suffixes=c('_new','_archived'))
check('All baseline rows match archived keys',nrow(cmp)==nrow(p[model=='baseline']))
check('Baseline means reproduce archives',max(abs(cmp$mu_new-cmp$mu_archived))<1e-10,max(abs(cmp$mu_new-cmp$mu_archived)))
check('Baseline SEs reproduce archives',max(abs(cmp$se_new-cmp$se_archived))<1e-10,max(abs(cmp$se_new-cmp$se_archived)))
rm(arch,seven,cmp);gc()

v<-merge(p[origin<2023],base[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
v[,horizon:=year-origin]
v[,lower:=inverse_rate(mu-qnorm(.975)*se,.BY$outcome),by=outcome]
v[,upper:=inverse_rate(mu+qnorm(.975)*se,.BY$outcome),by=outcome]
metric<-function(a){
 e<-a$rate-a$actual;w<-a$population
 list(n=nrow(a),wRMSE=sqrt(weighted.mean(e^2,w)),wMAE=weighted.mean(abs(e),w),
      coverage_pct=100*weighted.mean(a$actual>=a$lower&a$actual<=a$upper,w),
      signed_count_bias_pct=100*sum(e*w)/sum(a$actual*w),
      invalid_centers=sum(!is.finite(a$rate)|a$rate<0|(a$outcome%chin%c('Deaths','Prevalence')&a$rate>1e5)))
}
m<-v[,metric(.SD),by=.(origin,outcome,model)]
fwrite(m,file.path(O,'holdout_metrics.csv'))
fwrite(v[,metric(.SD),by=.(origin,outcome,model,horizon)],file.path(O,'holdout_metrics_by_horizon.csv'))
wide<-dcast(m,origin+outcome~model,value.var='wRMSE')
wide[,change_pct:=100*(nonnegative_exposure/baseline-1)]
fwrite(wide,file.path(O,'RMSE_change_vs_current.csv'))
bench<-fread(file.path(SRC,'Innovation/benchmarks_full_horizon.csv'))[model!='Revised ARIMAX',.(origin,outcome,model,n,wRMSE,coverage_pct=wcoverage)]
bench7<-fread(file.path(SRC,'Practical_validation/pooled_metrics.csv'))[origin==2016&method=='native_conditional'&!model%chin%c('original','innovation_correction'),.(origin,outcome,model,n,wRMSE,coverage_pct)]
original<-fread(file.path(SRC,'Practical_validation/pooled_metrics.csv'))[origin==2016&method=='native_conditional'&model=='original',.(origin,outcome,model,n,wRMSE,coverage_pct)]
old<-readRDS(file.path(SRC,'Innovation/holdout_predictions.rds'))[model=='original']
old_metrics<-old[,metric(.SD),by=.(origin,outcome,model)]
bench<-rbindlist(list(bench,bench7,original,old_metrics),fill=TRUE)
allmetrics<-rbindlist(list(m,bench),fill=TRUE)
fwrite(allmetrics,file.path(O,'all_benchmark_metrics.csv'))

weight<-base[,.(location,sex,age,outcome,origin=year,population)]
wd<-merge(dg,weight,by=c('location','sex','age','outcome','origin'))
fwrite(wd[,.(fits=.N,negative_n=sum(beta_exposure<0),zero_n=sum(beta_exposure==0),
    positive_n=sum(beta_exposure>0),negative_population_pct=100*weighted.mean(beta_exposure<0,population),
    zero_population_pct=100*weighted.mean(beta_exposure==0,population),
    boundary_refits=sum(boundary_refit),boundary_failures=sum(nchar(boundary_failure)>0),
    original_fallbacks=sum(original_fallback)),by=.(origin,outcome,model)],file.path(O,'coefficient_weighted_summary.csv'))

f<-merge(p[origin==2023],base[year==2023,.(location,sex,age,outcome,pop2023=population)],by=c('location','sex','age','outcome'))
f<-merge(f,x$u[,.(location,sex,age,year,growth)],by=c('location','sex','age','year'))
check('Future population growth complete',!anyNA(f$growth))
f[,population:=pop2023*growth];f[,number:=rate*population/1e5]
counts<-rbindlist(list(f[,.(count=sum(number)),by=.(model,outcome,scenario,year)][,scope:='32 locations'],
                      f[location=='China',.(count=sum(number)),by=.(model,outcome,scenario,year)][,scope:='China']))
fwrite(counts[year==2050],file.path(O,'counts_2050.csv'))
fwrite(counts,file.path(O,'count_trajectories.csv'))
fwrite(f[year==2050,.(count=sum(number)),by=.(location,model,outcome,scenario)],file.path(O,'location_counts_2050.csv'))
fwrite(f[,.(n=.N,invalid_centers=sum(!is.finite(rate)|rate<0|(outcome%chin%c('Deaths','Prevalence')&rate>1e5)),max_rate=max(rate)),by=.(model,outcome,scenario)],file.path(O,'future_plausibility.csv'))

k<-c('location','sex','age','outcome','model','year')
ref<-p[origin==2023&scenario=='reference',c(k,'mu','rate','risk_index','sdi'),with=FALSE]
contrast<-merge(p[origin==2023&scenario!='reference'],ref,by=k,suffixes=c('_scenario','_reference'))
contrast<-merge(contrast,dg[origin==2023,.(location,sex,age,outcome,model,beta_exposure,beta_sdi)],by=c('location','sex','age','outcome','model'))
contrast[,link_difference:=mu_scenario-mu_reference]
contrast[,expected_difference:=beta_exposure*(risk_index_scenario-risk_index_reference)+beta_sdi*(sdi_scenario-sdi_reference)]
err<-max(abs(contrast$link_difference-contrast$expected_difference))
check('Scenario changes equal fitted covariate contributions',err<1e-9,err)
check('Exposure-only scenarios hold SDI fixed',all(contrast[scenario%chin%c('exposure_only_lower','exposure_only_higher')]$sdi_scenario==contrast[scenario%chin%c('exposure_only_lower','exposure_only_higher')]$sdi_reference))
check('Lower exposure cannot raise constrained link forecast',all(contrast[model=='nonnegative_exposure'&scenario=='exposure_only_lower']$link_difference<=1e-10))
check('Higher exposure cannot lower constrained link forecast',all(contrast[model=='nonnegative_exposure'&scenario=='exposure_only_higher']$link_difference>=-1e-10))
check('Lower exposure inputs actually non-increasing',all(contrast[scenario=='exposure_only_lower']$risk_index_scenario<=contrast[scenario=='exposure_only_lower']$risk_index_reference+1e-12))
fwrite(contrast[,.(n=.N,higher_than_reference=sum(link_difference>1e-10),
      lower_than_reference=sum(link_difference < -1e-10),effectively_equal=sum(abs(link_difference)<=1e-10),
      max_link_deviation=max(abs(link_difference-expected_difference))),by=.(model,outcome,scenario)],file.path(O,'scenario_direction_checks.csv'))
refc<-counts[scenario=='reference',.(scope,model,outcome,year,reference_count=count)]
cs<-merge(counts,refc,by=c('scope','model','outcome','year'))
cs[,difference:=count-reference_count];cs[,change_pct:=100*difference/reference_count]
fwrite(cs[year==2050],file.path(O,'scenario_contrasts_2050.csv'))
cr<-dcast(counts[year==2050&scenario=='reference'],scope+outcome~model,value.var='count')
cr[,change_pct:=100*(nonnegative_exposure/baseline-1)]
fwrite(cr,file.path(O,'reference_counts_change_2050.csv'))
fwrite(rbindlist(checks),file.path(O,'checks.csv'));check('All checks pass',all(rbindlist(checks)$passed))
cat('ASSESSMENT COMPLETE\n');print(wide);print(cr);print(wd[origin==2023&model=='nonnegative_exposure',.(zero_n=sum(beta_exposure==0),zero_population_pct=100*weighted.mean(beta_exposure==0,population)),by=outcome])
