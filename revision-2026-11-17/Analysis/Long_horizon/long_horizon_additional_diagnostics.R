# Run from Analysis after long_horizon_analysis.R. Numerical summaries only.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages(library(data.table));setDTthreads(1)
O<-'Long_horizon'
source('Working/ARIMAX32_code/code/model_functions.R')
p<-readRDS(file.path(O,'holdout_predictions.rds'))
t<-readRDS(file.path(O,'interval_update_2023_predictions.rds'))
wq<-function(v,w,probs=c(.5,.95)){o<-order(v);cw<-cumsum(w[o])/sum(w);vapply(probs,function(q)v[o][which(cw>=q)[1]],numeric(1))}
widths<-function(z,measure){
 q<-wq(z$upper-z$lower,z$population)
 data.table(weighted_median_width=q[1],weighted_95th_width=q[2],
  mean_width=weighted.mean(z$upper-z$lower,z$population),
  bounds_above_population=if(measure%chin%c('Deaths','Prevalence'))sum(z$upper>1e5) else NA_integer_,
  population_weight_pct_above=if(measure%chin%c('Deaths','Prevalence'))100*weighted.mean(z$upper>1e5,z$population) else NA_real_)
}
fwrite(rbindlist(list(p[origin==1996&model=='innovation_correction'&year==2023,widths(.SD,.BY$outcome),by=.(model,outcome)],t[,widths(.SD,.BY$outcome),by=.(model,outcome)])),file.path(O,'interval_width_diagnostics.csv'))
fwrite(p[model=='innovation_correction',.(rows=.N,nonfinite=sum(!is.finite(rate)),above_population=sum(.BY$outcome%chin%c('Deaths','Prevalence')&rate>1e5)),by=.(origin,outcome)],file.path(O,'long_horizon_plausibility.csv'))

# Regional count intervals use the production rule: sum simulated stratum counts,
# then take quantiles. Endpoint observed populations are assessment weights.
# rho=1 is a rank-one shared Gaussian error, not empirical dependence.
end<-p[year==2023&model%chin%c('original','innovation_correction')]
reg<-end[,{
 ans<-lapply(c(0,1),function(rho){
  set.seed(20261112L+origin[1]+match(.BY$outcome,c('Deaths','DALYs','Prevalence','Incidence'))*100L+rho)
  draws<-2000L
  zz<-if(rho==0)matrix(rnorm(.N*draws),.N,draws) else matrix(rep(rnorm(draws),each=.N),.N,draws)
  zz<-zz*se+mu;tot<-colSums(inverse_rate(zz,.BY$outcome)*population/1e5)
  q<-quantile(tot,c(.025,.975),names=FALSE);obs<-sum(actual*population/1e5);center<-sum(rate*population/1e5)
  data.table(assumed_error_rho=rho,observed_count=obs,center_count=center,bias_pct=100*(center/obs-1),lower=q[1],upper=q[2],covers=obs>=q[1]&obs<=q[2])
 });rbindlist(ans)
},by=.(origin,model,outcome)]
fwrite(reg,file.path(O,'regional_endpoint_conditional_intervals.csv'))
# Verify shorter training reproduces the previously stored 2003 five-year scores.
old<-fread('Original_selection/all_scores.csv')[origin==2003&model%chin%c('original','innovation_correction','arima','ets','drift')]
new<-p[origin==2003&horizon<=5,.(wRMSE=sqrt(weighted.mean((rate-actual)^2,population))),by=.(origin,model,outcome)]
cmp<-merge(new,old[,.(origin,model,outcome,old_wRMSE=wRMSE)],by=c('origin','model','outcome'))
cmp[,difference:=wRMSE-old_wRMSE];fwrite(cmp,file.path(O,'five_year_reproduction.csv'))
stopifnot(nrow(cmp)==20,max(abs(cmp$difference))<1e-8)
cat('REGIONAL AND WIDTH DIAGNOSTICS COMPLETE\n');print(reg[origin==1996&model=='innovation_correction']);print(fread(file.path(O,'interval_width_diagnostics.csv')))
