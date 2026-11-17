# Run from the delivered Analysis directory. This revision adds descriptive
# horizon diagnostics and a matched extra-exposure projection sensitivity.
# It does not change the main model, choose models using these results, or
# identify a causal PAF. Thresholds are descriptive choices made in revision.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
B <- normalizePath('.',winslash='/')
O <- file.path(B,'Review_followup');dir.create(O,showWarnings=FALSE)
source(file.path(B,'Working/ARIMAX32_code/code/model_functions.R'))
x <- readRDS(file.path(B,'Working/ARIMAX32_code/inputs/analysis_inputs_32.rds'))
rr <- fread(file.path(B,'Working/ARIMAX32_code/inputs/risk_weights.csv'))

# Horizon diagnostics: the denominator is the weighted observed mean rate,
# NOT the forecast and NOT a clinical utility threshold.
p <- readRDS(file.path(B,'Innovation/holdout_predictions.rds'))[model=='innovation_correction']
stopifnot(all(p$population>0),all(p$actual>0),!anyDuplicated(p[,.(location,sex,age,outcome,year,origin)]))
met <- function(z) {
 e <- z$rate-z$actual; w <- z$population; a <- weighted.mean(z$actual,w)
 list(n=nrow(z),observed_mean_rate=a,wRMSE=sqrt(weighted.mean(e^2,w)),
      normalized_wRMSE_pct=100*sqrt(weighted.mean(e^2,w))/a,
      relative_absolute_error_pct=100*sum(w*abs(e))/sum(w*z$actual),
      signed_bias_pct=100*sum(w*e)/sum(w*z$actual),
      coverage_pct=100*weighted.mean(z$actual>=z$lower&z$actual<=z$upper,w))
}
h <- p[,met(.SD),by=.(origin,outcome,horizon)][order(origin,outcome,horizon)]
fwrite(h,file.path(O,'horizon_scaled_errors.csv'))
cuts <- c(10,20,30)
cross <- h[origin==2010,{
 rbindlist(lapply(cuts,function(cut){
  above <- normalized_wRMSE_pct>cut
  first <- if(any(above))min(horizon[above]) else NA_integer_
  sustained <- vapply(seq_along(horizon),function(i)all(above[i:length(above)]),logical(1))
  list(threshold_pct=cut,first_crossing=first,
       first_remaining_above=if(any(sustained))min(horizon[sustained]) else NA_integer_,
       last_horizon=max(horizon),last_normalized_wRMSE_pct=tail(normalized_wRMSE_pct,1))
 }))
},by=outcome]
fwrite(cross,file.path(O,'descriptive_threshold_crossings.csv'))
old <- fread(file.path(B,'Innovation/main_horizon_metrics.csv'))
cmp <- merge(h,old[,.(origin,outcome,horizon,old_wRMSE=wRMSE,old_coverage=wcoverage)],by=c('origin','outcome','horizon'))
stopifnot(nrow(cmp)==nrow(h),max(abs(cmp$wRMSE-cmp$old_wRMSE))<1e-8,max(abs(cmp$coverage_pct-cmp$old_coverage))<1e-8)

# Additional pollution inputs are packaged before this script is run.
pm <- readRDS(file.path(O,'additional_exposure_inputs.rds'))
stopifnot(uniqueN(pm$location)==25,all(is.finite(pm$pm)),all(is.finite(pm$hap)))
fwrite(x$sdi[year==2023 & location%in%pm$location][order(sdi)],file.path(O,'matched_location_SDI_2023.csv'))
low <- x$sdi[year==2023&sdi<0.5&location%in%pm$location,location]
writeLines(c('Low SDI is a descriptive fixed cutoff of SDI < 0.5 in 2023.',low),file.path(O,'low_SDI_definition.txt'))
s <- merge(x$s,rr,by='rei');s[,v:=val/100]
id <- c('location','sex','age','year')
# Evaluate only the original canonical covariate-builder definition.
src <- parse(file=file.path(B,'Working/ARIMAX32_code/code/fit32.R'))
for(e in src)if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('mk')))eval(e)
covs <- mk(2023)
base <- copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
tasks <- split(base[location%in%pm$location][order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
one <- function(t) {
 key <- t[1,.(location,sex,age,outcome)]
 co <- covs[[paste(key$location,key$sex,key$age,sep='.')]]
 xt <- as.matrix(co[scenario=='history'][order(year),.(sdi,risk_index)])
 xf <- as.matrix(co[scenario=='reference'][order(year),.(sdi,risk_index)])
 pp <- pm[key,on=c('location','sex','age')][order(year)]
 stopifnot(nrow(pp)==34,identical(as.integer(pp$year),1990:2023))
 for(nm in c('pm','hap')){
  vals<-pp[[nm]];xt<-cbind(xt,bounded_logit(vals));xf<-cbind(xf,bounded_logit(plogis(bounded_logit(tail(vals,1))+(1:27)*recent_slope(vals))))
  colnames(xt)[ncol(xt)]<-nm;colnames(xf)[ncol(xf)]<-nm
 }
 rows<-list();dg<-list()
 for(md in c('risk4_pm','risk4_hap','risk6')){
  f<-fit_one(link_rate(t$Rate,key$outcome),27,md,xt,xf)
  last<-tail(as.numeric(residuals(f$fit)),1);stopifnot(is.finite(last))
  rows[[length(rows)+1]]<-data.table(location=key$location,sex=key$sex,age=key$age,outcome=key$outcome,model=md,year=2023+1:27,
                                    mu=f$mu+last,rate=inverse_rate(f$mu+last,key$outcome))
  dg[[length(dg)+1]]<-cbind(key,f$diag,innovation=last)
 }
 list(p=rbindlist(rows),d=rbindlist(dg))
}
dir.create(file.path(O,'cache'),showWarnings=FALSE)
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/25))
job<-function(i){f<-file.path(O,'cache',sprintf('%03d.rds',i));if(!file.exists(f))saveRDS(lapply(tasks[batches[[i]]],one),f);TRUE}
remaining<-which(!file.exists(file.path(O,'cache',sprintf('%03d.rds',seq_along(batches)))))
cat('Extra-exposure future fits:',length(tasks)*3,'in',length(remaining),'batches\n',flush=TRUE)
if(length(remaining)){
 cl<-makeCluster(6,outfile='Review_followup/workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('job','O','batches','tasks','one','covs','pm','bounded_logit','recent_slope','fit_one','link_rate','inverse_rate','model_columns'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
out<-unlist(lapply(file.path(O,'cache',sprintf('%03d.rds',seq_along(batches))),readRDS),recursive=FALSE)
fp<-rbindlist(lapply(out,'[[','p'));dg<-rbindlist(lapply(out,'[[','d'))
stopifnot(nrow(fp)==25*34*4*3*27,nrow(dg)==25*34*4*3)
saveRDS(fp,file.path(O,'additional_exposure_future_predictions.rds'));fwrite(dg,file.path(O,'additional_exposure_fit_diagnostics.csv'))
ref<-readRDS(file.path(B,'Innovation/future_predictions.rds'))[model=='innovation_correction'&scenario=='reference'&location%in%pm$location,
                                                            .(location,sex,age,outcome,model='risk4',year,mu,rate)]
fp<-rbindlist(list(ref,fp),use.names=TRUE)
pop<-merge(x$d[year==2023&measure=='Deaths',.(location,sex,age,population)],x$u,by=c('location','sex','age'))
pop[,future_population:=population*growth]
fp<-merge(fp,pop[,.(location,sex,age,year,future_population)],by=c('location','sex','age','year'))
fp[,number:=rate*future_population/1e5]
checks<-fp[,.(n=.N,nonfinite=sum(!is.finite(rate)),negative=sum(rate<0),
               above_population=if(.BY$outcome%in%c('Deaths','Prevalence'))sum(rate>1e5) else NA_integer_,max_rate=max(rate)),by=.(model,outcome)]
fwrite(checks,file.path(O,'additional_exposure_plausibility.csv'))
loc<-fp[year==2050,.(count=sum(number)),by=.(location,outcome,model)]
fwrite(loc,file.path(O,'additional_exposure_location_2050.csv'))
agg<-function(z,scope)z[,.(count=sum(number)),by=.(outcome,model)][,scope:=scope]
tot<-rbindlist(list(agg(fp[year==2050],'25 matched locations'),agg(fp[year==2050&location%in%low],'SDI below 0.5')))
tot<-merge(tot,tot[model=='risk4',.(scope,outcome,reference=count)],by=c('scope','outcome'))
tot[,c('difference','percent_change'):=.(count-reference,100*(count/reference-1))]
tot[,locations:=ifelse(scope=='25 matched locations',25L,length(low))]
fwrite(tot[order(scope,outcome,model)],file.path(O,'additional_exposure_2050_sensitivity.csv'))
stopifnot(all(is.finite(tot$count)),all(tot$count>=0))

# Conditional percentage intervals requested for the abstract. The 2023
# denominator remains fixed; these are not full uncertainty intervals.
tab<-fread(file.path(B,'Working/Table1_data.csv'))[location=='Study aggregate']
tab[,c('change_lower_pct','change_upper_pct'):=.(100*(nlo/n23-1),100*(nhi/n23-1))]
fwrite(tab[,.(outcome,n23,n50,pct,change_lower_pct,change_upper_pct)],file.path(O,'abstract_conditional_changes.csv'))
fwrite(data.table(check=c('horizon_metrics_match_previous','pollution_projection_rows','pollution_diagnostic_rows','unique_holdout_rows'),passed=TRUE),file.path(O,'analysis_checks.csv'))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
print(cross);print(tot[model!='risk4']);print(checks);cat('REVIEW FOLLOWUP COMPLETE\n')
