Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages(library(data.table));setDTthreads(1)
src<-'Dependence_analysis/study_inputs'
out<-'Interval_audit'
x<-readRDS(file.path(src,'inputs/analysis_inputs_32.rds'));d<-copy(x$d);d[,outcome:=sub('DALYs .*','DALYs',measure)]
p<-readRDS('Dependence_analysis/forecast/forecasts_and_holdouts.rds')[origin<2023 & model=='risk4']
p<-merge(p,d[,.(location,sex,age,outcome,year,actual=Rate,population)],by=c('location','sex','age','outcome','year'))
p[,horizon:=year-origin]
p[,actual_link:=if(.BY$outcome=='Prevalence')qlogis(pmin(1-1e-6,pmax(1e-6,actual/1e5)))else log(actual),by=outcome]
p[,score:=abs(actual_link-mu)/se];stopifnot(all(is.finite(p$score)))
wquant<-function(z,w,prob){o<-order(z);z<-z[o];w<-w[o];z[which(cumsum(w)/sum(w)>=prob)[1]]}
# Exploratory scale assessment: fit exclusively on 2011-2015; evaluate 2019-2023.
# Both historical cutoffs and their data were examined previously, so this is not
# a prospectively untouched calibration study or a conformal coverage guarantee.
factors<-p[origin==2010 & horizon<=5,.(calibration_rows=.N,critical=max(qnorm(.975),wquant(score,population,.95))),by=outcome]
factors[,inflation:=critical/qnorm(.975)]
fwrite(factors,file.path(out,'exploratory_interval_scale_factors.csv'))
q<-merge(p,factors[,.(outcome,critical)],by='outcome')
q[,native_covered:=score<=qnorm(.975)];q[,scaled_covered:=score<=critical]
inverse<-function(z,o)if(o=='Prevalence')plogis(z)*1e5 else exp(z)
q[,native_width:=inverse(mu+qnorm(.975)*se,.BY$outcome)-inverse(mu-qnorm(.975)*se,.BY$outcome),by=outcome]
q[,scaled_width:=inverse(mu+critical*se,.BY$outcome)-inverse(mu-critical*se,.BY$outcome),by=outcome]
results<-q[(origin==2010 & horizon<=5)|origin==2018,.(n=.N,native_coverage=weighted.mean(native_covered,population),scaled_coverage=weighted.mean(scaled_covered,population),native_mean_width=weighted.mean(native_width,population),scaled_mean_width=weighted.mean(scaled_width,population)),by=.(origin,outcome)]
fwrite(results,file.path(out,'exploratory_interval_scale_results.csv'))
fwrite(q[origin==2018,.(n=.N,native_coverage=weighted.mean(native_covered,population),scaled_coverage=weighted.mean(scaled_covered,population)),by=.(outcome,horizon)],file.path(out,'exploratory_interval_scale_by_horizon.csv'))
print(factors);print(results)
writeLines(c('Exploratory analysis specified after the original holdout performance was reviewed.','Scale factors use only 2010-origin horizons 1-5 (2011-2015). The 2018-origin forecasts are evaluated without refitting or retuning these factors.','Temporal dependence, pooled strata and prior examination of both windows preclude nominal or conformal guarantees.','The horizon-specific law is unvalidated beyond five years. No factors are applied to 2050 totals or sex contrasts.'),file.path(out,'calibration_scope.txt'))
