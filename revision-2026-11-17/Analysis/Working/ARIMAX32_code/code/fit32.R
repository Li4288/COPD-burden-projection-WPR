Sys.setlocale("LC_CTYPE","English_United States.utf8")
library(data.table);library(forecast);library(parallel)
x<-readRDS('../inputs/analysis_inputs_32.rds')
rr<-fread('../inputs/risk_weights.csv')
source('../code/model_functions.R')
model_columns$covid<-c('sdi','risk_index','covid')
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
base<-copy(x$d);base[,outcome:=sub('DALYs .*','DALYs',measure)]
id<-c('location','sex','age','year')
mk<-function(origin){
 risk<-s[year<=origin][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
 risk[,c('lo','hi'):=as.list(quantile(slope,c(.15,.85))),by=.(sex,age,risk)]
 sd<-x$sdi[year<=origin][order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location]
 sd[,c('lo','hi'):=as.list(quantile(slope,c(.15,.85)))]
 train<-merge(s[year<=origin,.(risk_index=sum(log1p(v*(RR-1)))),by=id],x$sdi,by=c('location','year'));train[,scenario:='history']
 h<-if(origin==2023)27L else 2023L-origin
 future<-rbindlist(lapply(if(origin==2023)c('reference','lower_exposure','higher_exposure') else 'reference',function(sc){
  rw<-copy(risk);ss<-copy(sd)
  if(sc=='lower_exposure'){rw[,slope:=pmin(slope,lo)];ss[,slope:=pmax(slope,hi)]}
  if(sc=='higher_exposure'){rw[,slope:=pmax(slope,hi)];ss[,slope:=pmin(slope,lo)]}
  q<-rw[,.(year=origin+seq_len(h),v=plogis(bounded_logit(last)+seq_len(h)*slope)),by=.(location,sex,age,risk,RR)]
  u<-ss[,.(year=origin+seq_len(h),sdi=plogis(bounded_logit(last)+seq_len(h)*slope)),by=location]
  z<-merge(q[,.(risk_index=sum(log1p(v*(RR-1)))),by=id],u,by=c('location','year'));z[,scenario:=sc];z
 }))
 C<-rbind(train,future);C[,covid:=as.numeric(year %between% c(2020,2023) & year<=origin)]
 split(C,by=c('location','sex','age'),drop=TRUE)
}
covs<-lapply(c(2018,2023),mk);group<-function(t)paste(t$location[1],t$sex[1],t$age[1],sep='.')
tasks<-split(base[order(year)],by=c('location','sex','age','outcome'),drop=TRUE)
run<-function(t){
 pr<-list();diag<-list()
 for(j in 1:2){
  origin<-c(2018,2023)[j];C<-covs[[j]][[group(t)]];stopifnot(nrow(C)>0)
  tr<-C[scenario=='history'][order(year)];fu<-C[scenario=='reference'][order(year)]
  cols<-c('sdi','risk_index','covid');xt<-as.matrix(tr[,..cols]);xf<-as.matrix(fu[,..cols]);y<-t[year<=origin][order(year)]$Rate
  z<-link_rate(y,t$outcome[1]); ms<-if(j==1)c('risk4','arima','ets','drift') else c('risk4','covid')
  for(md in ms){
   a<-fit_one(z,nrow(fu),md,xt,xf);diag[[length(diag)+1]]<-cbind(t[1,.(location,sex,age,outcome)],origin,a$diag)
   for(sc in if(origin==2023 && md=='risk4') c('reference','lower_exposure','higher_exposure') else 'reference'){
    res<-if(sc=='reference') a else predict_new_cov(a,as.matrix(C[scenario==sc][order(year)][,..cols]))
    pr[[length(pr)+1]]<-data.table(location=t$location[1],sex=t$sex[1],age=t$age[1],outcome=t$outcome[1],model=md,origin,scenario=sc,year=fu$year,mu=res$mu,se=res$se)
   }
  }
 }
 list(p=rbindlist(pr),d=rbindlist(diag))
}
dir.create('jobs',showWarnings=FALSE)
batches<-split(seq_along(tasks),ceiling(seq_along(tasks)/40))
job<-function(i){f<-sprintf('jobs/%03d.rds',i);if(file.exists(f))return(TRUE);z<-lapply(tasks[batches[[i]]],run);saveRDS(list(p=rbindlist(lapply(z,'[[','p')),d=rbindlist(lapply(z,'[[','d'))),f);TRUE}
cl<-makeCluster(6,outfile='workers.log')
clusterEvalQ(cl,{Sys.setlocale("LC_CTYPE","English_United States.utf8");library(data.table);library(forecast);setDTthreads(1)})
clusterExport(cl,c('job','batches','tasks','run','covs','group','link_rate','bounded_logit','fit_one','predict_new_cov','model_columns'))
tryCatch(invisible(parLapplyLB(cl,seq_along(batches),job,chunk.size=1)),finally=stopCluster(cl))
out<-lapply(list.files('jobs',full.names=TRUE),readRDS);p<-rbindlist(lapply(out,'[[','p'));di<-rbindlist(lapply(out,'[[','d'))
stopifnot(nrow(di)==4352*6,nrow(p[origin==2023&scenario=='reference'&model=='risk4'])==4352*27)
saveRDS(p,'pred.rds');fwrite(di,'diagnostics.csv');writeLines(capture.output(sessionInfo()),'sessionInfo.txt')
