suppressPackageStartupMessages(library(data.table))
A<-'Practical_validation'
invisible(parse(file=file.path(A,'practical_validation.R')))
p<-readRDS(file.path(A,'holdout_predictions.rds'))
v<-readRDS(file.path(A,'assessment_predictions.rds'))
q<-fread(file.path(A,'prior_error_quantiles.csv'))
pool<-fread(file.path(A,'pooled_metrics.csv'))
checks<-list()
ck<-function(n,z){checks[[length(checks)+1L]]<<-data.table(check=n,passed=isTRUE(z));stopifnot(z)}
ck('stored_prediction_dimensions',nrow(p)==456960L)
ck('stored_five_versions',setequal(unique(p$model),c('original','innovation_correction','arima','ets','drift')))
ck('stored_no_duplicate_targets',!anyDuplicated(p[,.(location,sex,age,outcome,origin,model,year)]))
ck('earlier_errors_only',all(q$calibration_last_year<=q$assessment_origin))
for(i in seq_len(nrow(q))){
 z<-q[i];c<-p[origin+7L<=z$assessment_origin & model==z$model & outcome==z$outcome & horizon==z$horizon]
 c[,w:=population/sum(population),by=origin]
 setorder(c,error_link)
 cumul<-cumsum(c$w)/sum(c$w)
 expected<-c$error_link[c(which(cumul>=.025)[1L],which(cumul>=.975)[1L])]
 ck(paste('quantile',i),isTRUE(all.equal(expected,c(z$q025,z$q975),tolerance=1e-12)))
}
for(o in c('Deaths','DALYs','Prevalence','Incidence')){
 for(m in c('native_conditional','prior_empirical_error')){
  z<-v[origin==2016 & model=='innovation_correction' & outcome==o & method==m]
  s<-pool[origin==2016 & model=='innovation_correction' & outcome==o & method==m]
  w<-z$population/sum(z$population)
  rm<-sqrt(sum(w*(z$rate-z$actual)^2))
  cv<-100*sum(w*(z$actual>=z$lower & z$actual<=z$upper))
  sc<-sum(w*((z$upper-z$lower)+40*pmax(z$lower-z$actual,0)+40*pmax(z$actual-z$upper,0)))
  ck(paste('pooled metrics',o,m),max(abs(c(rm,cv,sc)-unlist(s[,.(wRMSE,coverage_pct,interval_score)])))<1e-8)
 }
 z<-v[origin==2016 & model=='innovation_correction' & outcome==o]
 ck(paste('finite physical bounds',o),all(is.finite(z$lower)&is.finite(z$upper)&z$lower>=0 & z$upper>=z$lower) && all(!z$invalid_center) && all(!z$interval_support_adjusted))
}
fwrite(rbindlist(checks),file.path(A,'independent_output_checks.csv'))
cat('Independent stored-output checks:',length(checks),'all passed\n')
