# Run after practical_validation.R, from Analysis with the same source argument.
source('Practical_validation/practical_validation.R')
origins<-2023L;covs<-lapply(origins,mk)
O_holdout<-O;O<-file.path(O_holdout,'future_fit');dir.create(O,showWarnings=FALSE);dir.create(file.path(O,'cache'),showWarnings=FALSE)
paths<-file.path(O,'cache',sprintf('%03d.rds',seq_along(batches)));remaining<-which(!file.exists(paths))
cat('2023 future refit:',4352*4,'fits;',length(remaining),'batches remaining\n',flush=TRUE)
if(length(remaining)){
 cl<-makeCluster(8,outfile='practical_future_workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('O','job','batches','tasks','one','origins','covs','link_rate','inverse_rate','bounded_logit','fit_one','model_columns'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
cc<-lapply(paths,readRDS);f<-rbindlist(lapply(cc,'[[','p'));fd<-rbindlist(lapply(cc,'[[','d'))
stopifnot(nrow(f)==4352*5*7,nrow(fd)==4352*4)
f[,rate:=inverse_rate(mu,.BY$outcome),by=outcome]
q<-copy(p);q[,weight:=population/sum(population),by=.(origin,model,outcome,horizon)]
q<-q[,.(q025=wquant(error_link,weight,.025),q975=wquant(error_link,weight,.975),calibration_origins=uniqueN(origin),calibration_n=.N,calibration_last_year=max(year)),by=.(model,outcome,horizon)]
q[,qlo:=pmin(q025,0)];q[,qhi:=pmax(q975,0)];stopifnot(all(q$calibration_last_year==2023))
f<-merge(f,q,by=c('model','outcome','horizon'))
f[,lower:=inverse_rate(mu+qlo,.BY$outcome),by=outcome];f[,upper:=inverse_rate(mu+qhi,.BY$outcome),by=outcome]
f[,raw_lower:=lower];f[,raw_upper:=upper];f[,lower:=pmax(0,lower)]
f[outcome%chin%c('Deaths','Prevalence'),upper:=pmin(1e5,upper)]
f[,support_adjusted:=raw_lower!=lower|raw_upper!=upper]
f[,invalid_center:=!is.finite(rate)|rate<0|(outcome%chin%c('Deaths','Prevalence')&rate>1e5)]
f[,invalid_interval:=!is.finite(lower)|!is.finite(upper)|lower>upper]
f<-merge(f,base[year==2023,.(location,sex,age,outcome,pop2023=population)],by=c('location','sex','age','outcome'))
f<-merge(f,x$u[,.(location,sex,age,year,growth)],by=c('location','sex','age','year'))
stopifnot(!anyNA(f$growth));f[,population:=pop2023*growth];f[,number:=rate*population/1e5]
saveRDS(f,file.path(O_holdout,'future_2024_2030_predictions.rds'));fwrite(fd,file.path(O_holdout,'future_fit_diagnostics.csv'));fwrite(q,file.path(O_holdout,'future_prior_error_quantiles.csv'))
fwrite(f[,.(n=.N,invalid_centers=sum(invalid_center),invalid_intervals=sum(invalid_interval),support_adjustments=sum(support_adjusted)),by=.(model,outcome)],file.path(O_holdout,'future_plausibility.csv'))
reg<-f[,.(number=sum(number),population=sum(population)),by=.(model,outcome,year)]
observed<-base[year==2023,.(number2023=sum(Rate*population/1e5)),by=outcome]
reg<-merge(reg,observed,by='outcome');reg[,percent_change_2023:=100*(number/number2023-1)]
fwrite(reg,file.path(O_holdout,'regional_2024_2030_points.csv'))
fwrite(f[year==2030,.(number=sum(number)),by=.(location,model,outcome)],file.path(O_holdout,'location_2030_points.csv'))
old<-readRDS(file.path(SRC,'Innovation/future_predictions.rds'))[year<=2030&scenario=='reference']
cmp<-merge(f[model%chin%c('original','innovation_correction')],old,by=c('location','sex','age','outcome','model','year'),suffixes=c('_new','_old'))
checks<-cmp[,.(n=.N,max_mu_difference=max(abs(mu_new-mu_old)),max_se_difference=max(abs(se_new-se_old)),max_rate_difference=max(abs(rate_new-rate_old))),by=.(model,outcome)]
oldets<-readRDS(file.path(SRC,'Original_selection/selected_future_predictions.rds'))[year<=2030&model=='ets']
ec<-merge(f[model=='ets'],oldets,by=c('location','sex','age','outcome','model','year'),suffixes=c('_new','_old'))
checks<-rbind(checks,ec[,.(n=.N,max_mu_difference=max(abs(mu_new-mu_old)),max_se_difference=NA_real_,max_rate_difference=max(abs(rate_new-rate_old))),by=.(model,outcome)])
fwrite(checks,file.path(O_holdout,'future_reproduction.csv'))
stopifnot(nrow(cmp)==4352*2*7,nrow(ec)==4352*7,all(checks$max_mu_difference<1e-10),all(checks$max_se_difference<1e-10,na.rm=TRUE))
cat('FUTURE COMPLETE\n');print(reg[year==2030]);print(checks)
