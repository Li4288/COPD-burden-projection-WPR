# Standalone forecasting functions. All covariate extrapolation uses training years only.
bounded_logit<-function(v) qlogis(pmin(1-1e-6,pmax(1e-6,v)))
recent_slope<-function(v) {
  d<-diff(bounded_logit(v));n<-length(d)
  weighted.mean(d,2^(-rev(seq_len(n)-1)/10))
}
future_cov<-function(d,h,rr,sdi_multiplier=1,risk_multiplier=1) {
  cols<-c('sdi','smoking','shs','ozone','occupation','hap','pm')
  hist<-as.data.frame(d[,..cols]);future<-hist[rep(nrow(hist),h),,drop=FALSE]
  slopes<-setNames(rep(NA_real_,length(cols)),cols)
  for(nm in cols) {
    v<-hist[[nm]]
    if(anyNA(v)) {stopifnot(all(is.na(v)));next}
    sl<-recent_slope(v);slopes[nm]<-sl
    multi<-if(nm=='sdi') sdi_multiplier else risk_multiplier
    future[[nm]]<-plogis(bounded_logit(tail(v,1))+(1:h)*sl*multi)
  }
  transform_x<-function(a) {
    z<-matrix(0,nrow(a),4,dimnames=list(NULL,c('sdi','risk_index','hap','pm')))
    z[,'sdi']<-a$sdi
    for(j in seq_len(nrow(rr))) {
      v<-a[[rr$risk[j]]]
      if(!all(is.na(v))) z[,'risk_index']<-z[,'risk_index']+log1p(v*(rr$RR[j]-1))
    }
    z[,'hap']<-bounded_logit(a$hap);z[,'pm']<-bounded_logit(a$pm);z
  }
  list(train=transform_x(hist),future=transform_x(future),slopes=slopes)
}
link_rate<-function(y,measure) if(measure=='Prevalence') bounded_logit(y/1e5) else log(y)
inverse_rate<-function(z,measure) if(measure=='Prevalence') plogis(z)*1e5 else exp(z)
model_columns<-list(arima=character(),sdi='sdi',risk4=c('sdi','risk_index'),
 risk4_hap=c('sdi','risk_index','hap'),risk4_pm=c('sdi','risk_index','pm'),risk6=c('sdi','risk_index','hap','pm'))
fit_one<-function(z,h,model,x=NULL,xf=NULL) {
  warnings<-character();dropped<-character();fallback<-FALSE;failure<-''
  calc<-function() {
    if(model=='drift') {fit<-forecast::rwf(z,h=h,drift=TRUE,level=95);return(list(fit=fit$model,fc=fit))}
    if(model=='ets') {
      fit<-forecast::ets(ts(z,frequency=1),model='ZZZ')
      return(list(fit=fit,fc=forecast::forecast(fit,h=h,level=95)))
    }
    if(model=='linear') {
      fit<-lm(z~t,data=data.frame(z=z,t=seq_along(z)))
      pr<-predict(fit,newdata=data.frame(t=length(z)+(1:h)),interval='prediction',level=.95)
      se<-(pr[,'upr']-pr[,'lwr'])/(2*qt(.975,df.residual(fit)))
      return(list(fit=fit,mu=pr[,'fit'],se=se,df=df.residual(fit)))
    }
    cols<-model_columns[[model]]
    if(length(cols)) {
      xt<-x[,cols,drop=FALSE];fxt<-xf[,cols,drop=FALSE]
      scales<-apply(xt,2,sd);means<-colMeans(xt)
      keep<-which(scales>1e-8);dropped<<-setdiff(cols,cols[keep])
      xt<-sweep(sweep(xt[,keep,drop=FALSE],2,means[keep]),2,scales[keep],'/')
      fxt<-sweep(sweep(fxt[,keep,drop=FALSE],2,means[keep]),2,scales[keep],'/')
      if(ncol(xt) && qr(cbind(1,xt),tol=1e-7)$rank<ncol(xt)+1) stop('Rank-deficient covariates')
      if(!ncol(xt)) xt<-fxt<-NULL
    } else xt<-fxt<-NULL
    fit<-forecast::auto.arima(z,xreg=xt,seasonal=FALSE,max.p=2,max.q=2,max.d=1,
       max.order=3,ic='aicc',stepwise=TRUE,approximation=FALSE,allowdrift=TRUE)
    if(is.null(xt)) fit$call$xreg<-NULL
    if(!is.null(fit$code) && fit$code!=0) stop(paste('Non-convergence:',fit$code))
    fc<-forecast::forecast(fit,h=h,xreg=fxt,level=95)
    list(fit=fit,fc=fc,xspec=if(length(cols) && !is.null(xt)) list(cols=cols[keep],means=means[keep],scales=scales[keep]) else NULL)
  }
  a<-tryCatch(withCallingHandlers(calc(),warning=function(w){warnings<<-c(warnings,conditionMessage(w));invokeRestart('muffleWarning')}),error=function(e)e)
  if(inherits(a,'error')) {
    failure<-conditionMessage(a);fallback<-TRUE
    fc<-forecast::rwf(z,h=h,drift=TRUE,level=95);a<-list(fit=fc$model,fc=fc)
  }
  if(is.null(a$mu)) {
    a$mu<-as.numeric(a$fc$mean)
    a$se<-as.numeric((a$fc$upper[,1]-a$fc$lower[,1])/(2*qnorm(.975)))
    a$df<-Inf
  }
  stopifnot(all(is.finite(a$mu)),all(is.finite(a$se)))
  resid<-as.numeric(residuals(a$fit));resid<-resid[is.finite(resid)]
  ord<-tryCatch(forecast::arimaorder(a$fit),error=function(e)c(p=NA,d=NA,q=NA))
  if(model=='drift' || fallback) ord<-c(p=0L,d=1L,q=0L)
  pq<-if(all(is.finite(ord[c('p','q')]))) sum(ord[c('p','q')]) else 0
  lag<-min(10L,floor(length(resid)/5));lag<-max(lag,pq+1)
  lb<-tryCatch(Box.test(resid,lag=lag,type='Ljung-Box',fitdf=pq)$p.value,error=function(e)NA_real_)
  a$diag<-data.table(model=model,p=unname(ord['p']),d=unname(ord['d']),q=unname(ord['q']),
    lb_lag=lag,lb_fitdf=pq,lb_p=lb,fallback=fallback,failure=failure,
    warnings=paste(unique(warnings),collapse=' | '),dropped=paste(dropped,collapse=';'))
  a
}
predict_new_cov<-function(a,xf) {
  if(is.null(a$xspec) || isTRUE(a$diag$fallback)) return(a)
  sp<-a$xspec
  fxt<-sweep(sweep(xf[,sp$cols,drop=FALSE],2,sp$means),2,sp$scales,'/')
  fc<-forecast::forecast(a$fit,h=nrow(fxt),xreg=fxt,level=95)
  a$mu<-as.numeric(fc$mean);a$se<-as.numeric((fc$upper[,1]-fc$lower[,1])/(2*qnorm(.975)))
  a
}
predict_series<-function(d,cutoffs=c(2010,2018),models=c('drift','linear','arima','sdi','risk4','risk4_hap','risk4_pm','risk6'),rr) {
  pred<-list();diags<-list();i<-0L
  for(cut in cutoffs) {
    tr<-d[year<=cut];te<-d[year>cut & year<=2023];h<-nrow(te)
    xx<-future_cov(tr,h,rr);z<-link_rate(tr$val,d$measure[1])
    for(model in models) {
      i<-i+1L;a<-fit_one(z,h,model,xx$train,xx$future)
      crit<-if(is.finite(a$df)) qt(.975,a$df) else qnorm(.975)
      pred[[i]]<-data.table(series_id=d$series_id[1],cutoff=cut,model=model,year=te$year,horizon=1:h,
        actual=te$val,pred=inverse_rate(a$mu,d$measure[1]),
        lower=inverse_rate(a$mu-crit*a$se,d$measure[1]),upper=inverse_rate(a$mu+crit*a$se,d$measure[1]),population=te$population)
      diags[[i]]<-cbind(data.table(series_id=d$series_id[1],cutoff=cut),a$diag)
    }
  }
  list(pred=rbindlist(pred),diag=rbindlist(diags))
}
