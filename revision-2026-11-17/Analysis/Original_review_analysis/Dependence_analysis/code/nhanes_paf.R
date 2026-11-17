Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(parallel)})
setDTthreads(1)
root<-if(dir.exists('inputs/NHANES'))'.'else'output/PAF_32locations_revision_20261110'
out<-file.path(root,'external_PAF');dir.create(out,showWarnings=FALSE)
load_cycle<-function(s){
 cols<-list(DEMO=c('SEQN','RIDAGEYR','RIAGENDR','RIDRETH1','DMDEDUC2','INDFMPIR','WTMEC2YR','SDMVSTRA','SDMVPSU'),
 OCQ=c('SEQN','OCQ510','OCQ520','OCQ530','OCQ540','OCQ550','OCQ560','OCQ570','OCQ580'),
 SMQ=c('SEQN','SMQ020'),SPX=c('SEQN','SPXNFVC','SPXNFEV1','SPXNQFVC','SPXNQFV1'),MCQ=c('SEQN','MCQ160G','MCQ160K'))
 z<-lapply(names(cols),function(n){a<-as.data.table(foreign::read.xport(file.path(root,'inputs/NHANES',paste0(n,'_',s,'.xpt'))));a[,cols[[n]],with=FALSE]})
 d<-Reduce(function(a,b)merge(a,b,by='SEQN',all.x=TRUE),z);d[,cycle:=s];d
}
d<-rbindlist(lapply(c('E','F','G'),load_cycle))
d[,stratum:=paste(cycle,SDMVSTRA,sep='_')];d[,psu:=SDMVPSU];d[,w:=WTMEC2YR/3]
design<-unique(d[WTMEC2YR>0,.(stratum,psu)]);stopifnot(all(design[,.N,by=stratum]$N>=2))
fwrite(design,file.path(out,'design_strata_psus.csv'))
d<-d[RIDAGEYR>=40 & RIDAGEYR<=79 & w>0]
d[,S:=fifelse(SMQ020==1,1,fifelse(SMQ020==2,0,NA_real_))]
oc<-as.matrix(d[,.(OCQ510,OCQ530,OCQ550,OCQ570)])
du<-as.matrix(d[,.(OCQ520,OCQ540,OCQ560,OCQ580)])
d[,O:=fifelse(rowSums(oc==1,na.rm=TRUE)>0,1,fifelse(rowSums(oc==2,na.rm=TRUE)==4,0,NA_real_))]
# Years coded 7777/9999 are not exposure duration. Valid values 0 to 79.
valid_du<-!is.na(du)&du>=0&du<=79
pos<-rowSums(oc==1 & valid_du & du>1,na.rm=TRUE)>0
knownneg<-rowSums(oc==2 | (oc==1 & valid_du & du<=1),na.rm=TRUE)==4
d[,O_duration:=fifelse(pos,1,fifelse(knownneg,0,NA_real_))]
d[,age_group:=factor(floor(RIDAGEYR/10),levels=4:7)]
d[,sex:=factor(RIAGENDR,levels=1:2)]
d[,education:=factor(fifelse(DMDEDUC2 %in% 1:2,1,fifelse(DMDEDUC2==3,2,fifelse(DMDEDUC2 %in% 4:5,3,NA_real_))),levels=1:3)]
d[,race:=factor(fifelse(RIDRETH1==3,1,fifelse(RIDRETH1==4,2,fifelse(RIDRETH1 %in% c(1,2,5),3,NA_real_))),levels=1:3)]
d[,income:=factor(fifelse(INDFMPIR<1,1,fifelse(INDFMPIR<3,2,fifelse(INDFMPIR>=3,3,NA_real_))),levels=1:3)]
d[,y_spx:=fifelse(SPXNQFVC %chin% c('A','B','C') & SPXNQFV1 %chin% c('A','B','C') & SPXNFVC>0 & SPXNFEV1>0,as.numeric(SPXNFEV1/SPXNFVC<.70),NA_real_)]
d[,y_strict:=fifelse(SPXNQFVC %chin% c('A','B') & SPXNQFV1 %chin% c('A','B') & SPXNFVC>0 & SPXNFEV1>0,as.numeric(SPXNFEV1/SPXNFVC<.70),NA_real_)]
d[,y_report:=fifelse(MCQ160G==1 | MCQ160K==1,1,fifelse(MCQ160G==2 & MCQ160K==2,0,NA_real_))]
# An available yes overrides a missing other diagnosis; NA | TRUE is TRUE in R.
conf<-c('age_group','sex','education','race','income')
definitions<-data.table(analysis=c('primary','strict_spx_quality','occupation_gt1_year','self_report'),outcome=c('y_spx','y_strict','y_spx','y_report'),occupation=c('O','O','O_duration','O'))
flows<-list();datasets<-list();supports<-list();associations<-list()
for(i in seq_len(nrow(definitions))){
 def<-definitions[i];a<-copy(d);a[,y:=get(def$outcome)];a[,O_use:=get(def$occupation)];a[,O:=O_use]
 flow<-data.table(analysis=def$analysis,step=c('age_40_79_examined','complete_exposures','plus_complete_confounders','plus_available_outcome'),n=0L)
 flow$n[1]<-nrow(a);a<-a[!is.na(S)&!is.na(O)];flow$n[2]<-nrow(a)
 a<-a[complete.cases(a[,..conf])];flow$n[3]<-nrow(a);a<-a[!is.na(y)];flow$n[4]<-nrow(a);flows[[i]]<-flow
 a[,C:=.GRP,by=conf];a[,cell:=1L+as.integer(S)+2L*as.integer(O)]
 cdata<-unique(a[,c('C',conf),with=FALSE]);setorder(cdata,C)
 new<-cdata[rep(seq_len(.N),each=4)];new[,S:=rep(c(0,1,0,1),nrow(cdata))];new[,O:=rep(c(0,0,1,1),nrow(cdata))]
 ff<-~S*O+age_group+sex+education+race+income
 X<-model.matrix(ff,a);Z<-model.matrix(ff,new)
 datasets[[def$analysis]]<-list(a=a,X=X,Z=Z,nc=nrow(cdata))
 cells<-dcast(a[,.(n=.N,w=sum(w)),by=.(C,cell)],C~cell,value.var=c('n','w'),fill=0)
 for(j in 1:4)if(!paste0('n_',j)%in%names(cells)){cells[,(paste0('n_',j)):=0];cells[,(paste0('w_',j)):=0]}
 cells[,analysis:=def$analysis];supports[[i]]<-cells
 tab<-a[,.(n=.N,weighted_count=sum(w)),by=.(S,O)];tab[,analysis:=def$analysis];associations[[i]]<-tab
}
fwrite(rbindlist(flows),file.path(out,'sample_flow.csv'));fwrite(rbindlist(supports),file.path(out,'confounder_stratum_support.csv'));fwrite(rbindlist(associations),file.path(out,'joint_exposure_counts.csv'))
saveRDS(datasets,file.path(out,'analysis_matrices.rds'))
calc<-function(obj,mult=NULL){
 a<-obj$a;w<-a$w;if(!is.null(mult))w<-w*mult
 if(sum(w)<=0)stop('zero weights')
 # rowsum produces joint exposure counts, retaining empty cells and strata.
 totals<-numeric(obj$nc*4);rs<-rowsum(w,4L*(a$C-1L)+a$cell,reorder=FALSE);totals[as.integer(rownames(rs))]<-rs[,1]
 joint<-matrix(totals,ncol=4,byrow=TRUE);cw<-rowSums(joint);keep<-cw>0
 joint[keep,]<-joint[keep,,drop=FALSE]/cw[keep];ps<-joint[,2]+joint[,4];po<-joint[,3]+joint[,4]
 independent<-cbind((1-ps)*(1-po),ps*(1-po),(1-ps)*po,ps*po)
 ans<-list();diags<-list()
 for(inter in c(FALSE,TRUE)){
  k<-if(inter)seq_len(ncol(obj$X)) else which(colnames(obj$X)!='S:O')
  warn<-character()
  fit<-withCallingHandlers(glm.fit(obj$X[,k,drop=FALSE],a$y,weights=w/mean(w),family=poisson('log'),control=glm.control(maxit=100)),warning=function(e){warn<<-c(warn,conditionMessage(e));invokeRestart('muffleWarning')})
  err<-'';risk<-NULL
  if(!fit$converged)err<-'nonconvergent'
  if(anyNA(fit$coefficients))err<-'rank_deficient'
  if(!nzchar(err)){
   risk<-matrix(exp(obj$Z[,k,drop=FALSE]%*%fit$coefficients),ncol=4,byrow=TRUE)
   if(any(!is.finite(risk[keep,])) || any(risk[keep,]>1) || any(risk[keep,]<0))err<-'invalid_predicted_probability'
  }
  diags[[length(diags)+1]]<-data.table(interaction=inter,converged=fit$converged,error=err,max_probability=if(is.null(risk))NA_real_ else max(risk[keep,]),warnings=paste(unique(warn),collapse=' | '))
  if(nzchar(err))next
  wC<-cw/sum(cw);r0<-sum(wC*risk[,1]);rdep<-sum(wC*rowSums(joint*risk));rind<-sum(wC*rowSums(independent*risk))
  obs<-weighted.mean(a$y,w)
  identity<-sum(wC*(joint[,4]-ps*po)*(risk[,4]-risk[,2]-risk[,3]+risk[,1]))
  stopifnot(abs((rdep-rind)-identity)<1e-10,abs(rdep-obs)<1e-7)
  getp<-function(r)1-r0/r
  pdep<-getp(rdep);pind<-getp(rind)
  ans[[length(ans)+1]]<-data.table(interaction=inter,metric=c('paf_dependent','paf_independent','paf_ind_minus_dep_pp','prevalence_dependent','prevalence_independent','joint_unexposed_prevalence','cases_ind_minus_dep_per100k','attributable_cases_dependent_per100k','attributable_cases_independent_per100k','observed_prevalence','observed_burden_paf_contrast_per100k','interaction_RR'),value=c(pdep,pind,100*(pind-pdep),rdep,rind,r0,1e5*(rind-rdep),1e5*(rdep-r0),1e5*(rind-r0),obs,1e5*obs*(pind-pdep),if(inter)exp(fit$coefficients['S:O']) else 1))
 }
 list(est=rbindlist(ans),diag=rbindlist(diags))
}
pts<-list();pd<-list()
for(n in names(datasets)){r<-calc(datasets[[n]]);r$est[,analysis:=n];r$diag[,analysis:=n];pts[[n]]<-r$est;pd[[n]]<-r$diag;print(r$est);print(r$diag)}
fwrite(rbindlist(pts),file.path(out,'point_estimates.csv'));fwrite(rbindlist(pd),file.path(out,'point_fit_diagnostics.csv'))
if('--pilot'%in%commandArgs())quit(save='no')
# Rao-Wu rescaled bootstrap: draw n_h-1 PSUs with replacement, multiplier
# n_h/(n_h-1) times selection count. This also handles NHANES 3-PSU strata.
set.seed(20261110);strata<-unique(design$stratum);B<-500L
draws<-replicate(B,{
 z<-copy(design);z[,mult:={nh<-.N;tabulate(sample.int(nh,nh-1L,replace=TRUE),nbins=nh)*nh/(nh-1L)},by=stratum]
 setNames(z$mult,paste(z$stratum,z$psu,sep=':'))
},simplify=FALSE)
boot_job<-function(i){
 path<-file.path(out,'bootstrap_jobs',sprintf('%03d.rds',i));if(file.exists(path))return(TRUE)
 chosen<-draws[[i]];res<-list();dg<-list()
 for(n in names(datasets)){
  obj<-datasets[[n]];mult<-unname(chosen[paste(obj$a$stratum,obj$a$psu,sep=':')])
  r<-tryCatch(calc(obj,mult),error=function(e)list(est=data.table(),diag=data.table(error=conditionMessage(e))))
  if(nrow(r$est)){r$est[,`:=`(analysis=n,replicate=i)];res[[n]]<-r$est}
  r$diag[,`:=`(analysis=n,replicate=i)];dg[[n]]<-r$diag
 }
 saveRDS(list(est=rbindlist(res,fill=TRUE),diag=rbindlist(dg,fill=TRUE)),path);TRUE
}
dir.create(file.path(out,'bootstrap_jobs'),showWarnings=FALSE)
cl<-makeCluster(4,outfile='nhanes_workers.log')
clusterEvalQ(cl,{Sys.setlocale('LC_CTYPE','English_United States.utf8');library(data.table);setDTthreads(1)})
clusterExport(cl,c('out','draws','strata','datasets','calc','boot_job'))
tryCatch(parLapplyLB(cl,seq_len(B),boot_job,chunk.size=5),finally=stopCluster(cl))
res<-lapply(list.files(file.path(out,'bootstrap_jobs'),pattern='rds$',full.names=TRUE),readRDS)
be<-rbindlist(lapply(res,'[[','est'),fill=TRUE);bd<-rbindlist(lapply(res,'[[','diag'),fill=TRUE)
fwrite(be,file.path(out,'bootstrap_estimates.csv'));fwrite(bd,file.path(out,'bootstrap_fit_diagnostics.csv'))
ci<-be[,.(lower=quantile(value,.025),upper=quantile(value,.975),successful_replicates=.N),by=.(analysis,interaction,metric)]
summary<-merge(rbindlist(pts),ci,by=c('analysis','interaction','metric'),all.x=TRUE)
fwrite(summary,file.path(out,'estimates_with_intervals.csv'));writeLines(capture.output(sessionInfo()),file.path(out,'sessionInfo.txt'))
print(summary[metric %chin% c('paf_ind_minus_dep_pp','cases_ind_minus_dep_per100k','interaction_RR')]);cat('EXTERNAL ANALYSIS COMPLETE\n')
