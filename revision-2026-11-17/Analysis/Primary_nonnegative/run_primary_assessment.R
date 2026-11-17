Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast);library(parallel)})
setDTthreads(1)
SRC<-normalizePath('.',winslash='/')
O<-normalizePath('Primary_nonnegative',winslash='/')
source(file.path(SRC,'Working/ARIMAX32_code/code/model_functions.R'))
x<-readRDS(file.path(SRC,'Working/ARIMAX32_code/inputs/analysis_inputs_32.rds'))
rr<-fread(file.path(SRC,'Working/ARIMAX32_code/inputs/risk_weights.csv'))
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
expr<-parse(file=file.path(SRC,'code/run_innovation_followup.R'))
for(e in expr)if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('mk')))eval(e)
origins<-c(2010L,2016L,2018L,2023L);covs<-lapply(origins,mk)
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
stopifnot(length(tasks)==4352L)

boundary_refit<-function(a,z,xt,xf){
 beta<-if('risk_index'%in%names(a$fit$coef))unname(a$fit$coef['risk_index']) else 0
 if(!is.finite(beta))stop('Nonfinite exposure coefficient')
 a$boundary_refit<-FALSE;a$boundary_failure<-'';a$boundary_warnings<-''
 if(beta>=0)return(a)
 warnings<-character()
 b<-tryCatch(withCallingHandlers({
  sp<-a$xspec
  stopifnot('risk_index'%in%sp$cols)
  keep<-sp$cols!='risk_index'
  sp<-list(cols=sp$cols[keep],means=sp$means[keep],scales=sp$scales[keep])
  xx<-sweep(sweep(xt[,sp$cols,drop=FALSE],2,sp$means),2,sp$scales,'/')
  fx<-sweep(sweep(xf[,sp$cols,drop=FALSE],2,sp$means),2,sp$scales,'/')
  if(!length(sp$cols))xx<-fx<-NULL
  ord<-forecast::arimaorder(a$fit)
  fit<-forecast::Arima(z,order=unname(ord[c('p','d','q')]),xreg=xx,
      include.mean='intercept'%in%names(a$fit$coef),include.drift='drift'%in%names(a$fit$coef),
      method='ML',transform.pars=TRUE)
  if(!is.null(fit$code)&&fit$code!=0)stop(paste('Boundary nonconvergence',fit$code))
  stopifnot(!'risk_index'%in%names(fit$coef))
  if(is.null(xx))fit$call$xreg<-NULL
  fc<-forecast::forecast(fit,h=nrow(xf),xreg=fx,level=95)
  a$fit<-fit;a$fc<-fc;a$mu<-as.numeric(fc$mean)
  a$xspec<-if(length(sp$cols))sp else NULL
  a$se<-as.numeric((fc$upper[,1]-fc$lower[,1])/(2*qnorm(.975)))
  a$boundary_refit<-TRUE
  stopifnot(all(is.finite(a$mu)),all(is.finite(a$se)))
  a
 },warning=function(w){warnings<<-c(warnings,conditionMessage(w));invokeRestart('muffleWarning')}),error=function(e)e)
 if(inherits(b,'error')){
  fc<-forecast::rwf(z,h=nrow(xf),drift=TRUE,level=95)
  a$fit<-fc$model;a$fc<-fc;a$xspec<-NULL;a$mu<-as.numeric(fc$mean)
  a$se<-as.numeric((fc$upper[,1]-fc$lower[,1])/(2*qnorm(.975)))
  a$boundary_refit<-TRUE;a$boundary_failure<-conditionMessage(b);b<-a
 }
 b$boundary_warnings<-paste(unique(warnings),collapse=' | ');b
}
coef_value<-function(a,name){
 if(is.null(a$xspec)||!name%in%a$xspec$cols)return(0)
 if(!name%in%names(a$fit$coef))return(0)
 unname(a$fit$coef[name])/a$xspec$scales[name]
}
one<-function(t){
 ps<-list();ds<-list();key<-t[1,.(location,sex,age,outcome)]
 for(j in seq_along(origins)){
  origin<-origins[j];C<-covs[[j]][[paste(key$location,key$sex,key$age,sep='.')]]
  tr<-C[scenario=='history'][order(year)];fu<-C[scenario=='reference'][order(year)]
  y<-t[year<=origin][order(year)];z<-link_rate(y$Rate,key$outcome)
  xt<-as.matrix(tr[,.(sdi,risk_index)]);xf<-as.matrix(fu[,.(sdi,risk_index)])
  a<-fit_one(z,nrow(fu),'risk4',xt,xf);b<-boundary_refit(a,z,xt,xf)
  stopifnot(coef_value(b,'risk_index')>=0)
  for(md in c('baseline','nonnegative_exposure')){
   f<-if(md=='baseline')a else b
   last<-tail(as.numeric(residuals(f$fit)),1);stopifnot(is.finite(last))
   ores<-as.numeric(residuals(f$fit));ores<-ores[is.finite(ores)]
   oo<-tryCatch(forecast::arimaorder(f$fit),error=function(e)c(p=0,d=1,q=0))
   if(isTRUE(a$diag$fallback)||nchar(if(md=='baseline')'' else b$boundary_failure)>0)oo<-c(p=0,d=1,q=0)
   pq<-sum(oo[c('p','q')]);lg<-max(min(10L,floor(length(ores)/5)),pq+1L)
   lb<-tryCatch(Box.test(ores,lag=lg,type='Ljung-Box',fitdf=pq)$p.value,error=function(e)NA_real_)
   ds[[length(ds)+1L]]<-cbind(key,data.table(origin,model=md,p=unname(oo['p']),d=unname(oo['d']),q=unname(oo['q']),lb_lag=lg,lb_fitdf=pq,lb_p=lb,
      beta_exposure=coef_value(f,'risk_index'),beta_sdi=coef_value(f,'sdi'),last_innovation=last,
      original_fallback=a$diag$fallback,original_failure=a$diag$failure,
      original_warnings=a$diag$warnings,
      boundary_refit=if(md=='baseline')FALSE else b$boundary_refit,
      boundary_failure=if(md=='baseline')'' else b$boundary_failure,
      boundary_warnings=if(md=='baseline')'' else b$boundary_warnings))
   for(sc in unique(C[scenario!='history']$scenario)){
    cc<-C[scenario==sc][order(year)]
    pr<-if(sc=='reference')f else predict_new_cov(f,as.matrix(cc[,.(sdi,risk_index)]))
    ps[[length(ps)+1L]]<-cbind(key,data.table(origin,model=md,scenario=sc,year=fu$year,
        mu=pr$mu+last,se=pr$se,risk_index=cc$risk_index,sdi=cc$sdi))
   }
  }
 }
 list(p=rbindlist(ps),d=rbindlist(ds))
}
if('--smoke'%in%commandArgs(trailingOnly=TRUE)){
 test<-Filter(function(t)t$location[1]%chin%c('China','Papua New Guinea')&&t$sex[1]=='Male'&&t$age[1]=='55-59 years',tasks)
 stopifnot(length(test)==8)
 started<-proc.time()[3];out<-lapply(test,one)
 saveRDS(out,file.path(O,'smoke_results.rds'))
 cat('SMOKE PASSED',length(test)*length(origins),'original fits; seconds',proc.time()[3]-started,'\n')
 print(rbindlist(lapply(out,'[[','d'))[,.(n=.N,negative=sum(beta_exposure<0),boundary=sum(boundary_refit),failures=sum(nchar(boundary_failure)>0)),by=model])
 quit(save='no')
}
dir.create(file.path(O,'cache'),showWarnings=FALSE)
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/20))
job<-function(i){
 path<-file.path(O,'cache',sprintf('%03d.rds',i))
 if(!file.exists(path)){
  z<-lapply(tasks[batches[[i]]],one)
  saveRDS(list(p=rbindlist(lapply(z,'[[','p')),d=rbindlist(lapply(z,'[[','d'))),path)
 }
 TRUE
}
paths<-file.path(O,'cache',sprintf('%03d.rds',seq_along(batches)))
remaining<-which(!file.exists(paths))
cat('START',length(tasks)*length(origins),'original fits;',length(remaining),'batches\n',flush=TRUE)
if(length(remaining)){
 cl<-makeCluster(8,outfile='Primary_nonnegative/workers.log')
 clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)})
 clusterExport(cl,c('O','job','batches','tasks','one','origins','covs','link_rate','inverse_rate','bounded_logit',
                   'fit_one','predict_new_cov','model_columns','boundary_refit','coef_value'))
 tryCatch(invisible(parLapplyLB(cl,remaining,job,chunk.size=1)),finally=stopCluster(cl))
}
out<-lapply(paths,readRDS);p<-rbindlist(lapply(out,'[[','p'));dg<-rbindlist(lapply(out,'[[','d'))
p[,rate:=inverse_rate(mu,.BY$outcome),by=outcome]
stopifnot(nrow(dg)==4352*4*2,all(dg[model=='nonnegative_exposure']$beta_exposure>=0))
saveRDS(p,file.path(O,'predictions.rds'));fwrite(dg,file.path(O,'fit_diagnostics.csv'))
fwrite(dg[,.(fits=.N,negative=sum(beta_exposure<0),zero=sum(beta_exposure==0),positive=sum(beta_exposure>0),
 boundary_refits=sum(boundary_refit),boundary_failures=sum(nchar(boundary_failure)>0),original_fallbacks=sum(original_fallback)),
 by=.(origin,outcome,model)],file.path(O,'coefficient_summary.csv'))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
cat('FITS COMPLETE',nrow(p),'predictions\n')
