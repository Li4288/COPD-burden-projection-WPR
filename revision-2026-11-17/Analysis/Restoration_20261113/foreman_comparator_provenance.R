Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast)});setDTthreads(1)
source('Code/model_functions.R');O<-'Current';x<-readRDS('Inputs/analysis_inputs_32.rds')
b<-copy(x$d);b[,outcome:=sub('DALYs .*','DALYs',measure)]
p<-readRDS(file.path(O,'future_predictions.rds'))
ax<-readRDS('Archive/Review_followup/additional_exposure_future_predictions.rds')[year==2030]
locs<-unique(ax$location);stopifnot(length(locs)==25)
ref<-readRDS('Archive/Innovation/future_predictions.rds')[year==2030&model=='innovation_correction'&scenario=='reference'&location%chin%locs,.(location,sex,age,outcome,year,model='risk4',mu,rate)]
ax<-rbindlist(list(ax,ref),use.names=TRUE)
pop<-merge(b[year==2023,.(location,sex,age,outcome,pop2023=population)],x$u[year==2030,.(location,sex,age,growth)],by=c('location','sex','age'))
ax<-merge(ax,pop,by=c('location','sex','age','outcome'));ax[,number:=rate*pop2023*growth/1e5]
low<-c('Cambodia','Papua New Guinea','Solomon Islands','Vanuatu')
asum<-rbindlist(lapply(c('25 matched locations','SDI below 0.5'),function(sc){a<-if(sc=='SDI below 0.5')ax[location%chin%low] else ax;a[,.(count=sum(number),nonfinite=sum(!is.finite(rate)),invalid_centers=sum(outcome%chin%c('Deaths','Prevalence')&rate>1e5)),by=.(outcome,model)][,scope:=sc]}))
asum<-merge(asum,asum[model=='risk4',.(scope,outcome,reference=count)],by=c('scope','outcome'))
asum[,difference:=count-reference];asum[,change_pct:=100*(count/reference-1)]
fwrite(asum,file.path(O,'same_specification_pollution_2030.csv'))
hist<-b[,.(count=sum(Number)),by=.(outcome,year)]
fwrite(hist,file.path(O,'historical_counts.csv'))

# A matched seven-year internal mortality comparator, explicitly a restricted architecture.
rr<-fread('Archive/Working/ARIMAX32_code/inputs/risk_weights.csv')
s<-merge(x$s,rr,by='rei');s[,v:=val/100];mort<-x$d[measure=='Deaths'];k<-c('location','sex','age','year')
cut<-2016L;h<-7L
risk<-s[year<=cut][order(year),.(last=tail(v,1),slope=recent_slope(v)),by=.(location,sex,age,risk,RR)]
rf<-risk[,.(year=cut+seq_len(h),v=plogis(bounded_logit(last)+seq_len(h)*slope)),by=.(location,sex,age,risk,RR)]
sev<-rbind(s[year<=cut,.(location,sex,age,risk,RR,year,v)],rf)
idx<-sev[,.(idx=sum(log1p(v*(RR-1)))),by=k]
sd<-x$sdi[year<=cut][order(year),.(last=tail(sdi,1),slope=recent_slope(sdi)),by=location]
sd<-rbind(x$sdi[year<=cut],sd[,.(year=cut+seq_len(h),sdi=plogis(bounded_logit(last)+seq_len(h)*slope)),by=location])
z<-merge(merge(mort,idx,by=k),sd,by=c('location','year'));z[,grp:=interaction(location,age,drop=TRUE)]
z[,y:=log(Rate)-idx];z[,low:=pmin(sdi,.8)];z[,high:=pmax(0,sdi-.8)];z[,tt:=year-cut]
res<-list()
for(gender in unique(z$sex)){
 a<-z[sex==gender][order(location,age,year)];X<-model.matrix(~0+low+high+age:tt,a);tr<-a$year<=cut
 center<-function(u)u-ave(ifelse(tr,u,NA_real_),a$grp,FUN=function(zz)mean(zz,na.rm=TRUE))
 Xc<-apply(X,2,center);yc<-center(a$y);fit<-lm.fit(Xc[tr,],yc[tr]);stopifnot(fit$rank==ncol(X))
 a[,component:=as.numeric(X%*%fit$coefficients)];a[,intercept:=mean((y-component)[year<=cut]),by=grp];a[,base:=component+intercept+idx]
 res[[gender]]<-a[,{tr_local<-year<=cut;delta<-diff((log(Rate)-base)[tr_local]);last<-tail((log(Rate)-base)[tr_local],1);eta<-base[!tr_local]+last;se<-sqrt(mean(delta^2)*seq_len(h));.(year=year[!tr_local],pred=exp(eta),lower=exp(eta-1.96*se),upper=exp(eta+1.96*se))},by=.(location,sex,age)]
}
fv<-merge(rbindlist(res),mort[,c(k,'Rate','population'),with=FALSE],by=k);stopifnot(nrow(fv)==7616)
fwrite(fv,file.path(O,'foreman_style_2016_predictions.csv'))
fwrite(fv[,.(model='Restricted Foreman style',outcome='Deaths',origin=2016,n=.N,wRMSE=sqrt(weighted.mean((pred-Rate)^2,population)),coverage_pct=100*weighted.mean(Rate>=lower&Rate<=upper,population))],file.path(O,'foreman_style_2016_metrics.csv'))

# SSP sensitivity affects population only and is confined to the exploratory 2050 appendix.
ssp<-fread('Archive/Working/ARIMAX32_code/inputs/SSP_growth_details.csv')[,.(location,sex,age,scenario=paste0('SSP',scenario),growth)]
locssp<-unique(ssp$location);f<-p[year==2050]
u<-unique(f[,.(location,sex,age,growth)]);other<-u[!location%chin%locssp]
hybrid<-rbindlist(list(ssp,other[,.(scenario=paste0('SSP',1:5)),by=.(location,sex,age,growth)]),use.names=TRUE)
hybrid<-rbindlist(list(hybrid,u[,scenario:='UN medium']),use.names=TRUE)
f[,growth:=NULL];z<-merge(f,hybrid,by=c('location','sex','age'),allow.cartesian=TRUE);z[,number:=rate*pop2023*growth/1e5]
out<-rbindlist(lapply(c('32 hybrid','23 matched','China'),function(sc){a<-switch(sc,'32 hybrid'=z,'23 matched'=z[location%chin%locssp],China=z[location=='China']);a[,.(count=sum(number)),by=.(outcome,scenario)][,scope:=sc]}))
fwrite(out,file.path(O,'exploratory_2050_population_only.csv'))
fwrite(data.table(location=sort(unique(b$location)),included=TRUE,sparse_report=sort(unique(b$location))%chin%c('American Samoa','Cook Islands','Marshall Islands','Nauru','Niue','Northern Mariana Islands','Palau','Tokelau','Tuvalu')),file.path(O,'geographic_scope.csv'))

# Descriptive annual changes consistently use elapsed years and the current primary forecast.
wt<-fread('Inputs/WHO2001_adult_weights.csv')
hh<-b[,.(number=sum(Number),population=sum(population)),by=.(location,outcome,year,age)];hh<-merge(hh,wt,by='age');hh<-hh[,.(asr=sum(adult_weight*number/population*1e5)),by=.(location,outcome,year)]
lf<-fread(file.path(O,'location_trajectories.csv'));hh<-rbindlist(list(hh,lf[,.(location,outcome,year,asr)]))
ac<-rbindlist(lapply(list(c(2010,2019),c(2019,2023),c(2023,2030)),function(yy){q<-dcast(hh[year%in%yy],location+outcome~year,value.var='asr');q[,.(location,outcome,period=paste(yy,collapse='-'),annual_change_pct=100*((get(as.character(yy[2]))/get(as.character(yy[1])))^(1/diff(yy))-1))]}))
fwrite(ac,file.path(O,'annual_changes.csv'))
dr<-rbindlist(lapply(split(b[order(year)],by=c('location','sex','age','outcome'),drop=TRUE),function(t){k<-t[1,.(location,sex,age,outcome)];a<-fit_one(link_rate(t$Rate,k$outcome),7,'drift');cbind(k,data.table(year=2024:2030,rate=inverse_rate(a$mu,k$outcome)))}))
dr<-merge(dr,p[year<=2030,.(location,sex,age,outcome,year,population)],by=c('location','sex','age','outcome','year'));dr[,number:=rate*population/1e5]
alts<-rbindlist(list(p[year==2030,.(count=sum(number)),by=outcome][,model:='ETS primary'],dr[year==2030,.(count=sum(number)),by=outcome][,model:='Drift'],readRDS('Archive/Primary_nonnegative/future_predictions.rds')[year==2030&scenario=='reference',.(count=sum(number)),by=outcome][,model:='Direction-restricted ARIMAX'],readRDS('Archive/Innovation/future_predictions.rds')[year==2030&scenario=='reference'&model=='innovation_correction',.(count=sum(number)),by=outcome][,model:='Unrestricted revised ARIMAX']),use.names=TRUE)
fwrite(alts,file.path(O,'alternative_2030.csv'))
cat('FINALIZED\n');print(asum[outcome=='Deaths']);print(fread(file.path(O,'foreman_style_2016_metrics.csv')))
