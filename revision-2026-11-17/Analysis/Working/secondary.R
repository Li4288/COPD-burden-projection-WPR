Sys.setlocale('LC_CTYPE','English_United States.utf8');library(data.table)
x<-readRDS('ARIMAX32_code/inputs/analysis_inputs_32.rds');base<-x$d[year==2023,.(location,sex,age,outcome=sub('DALYs .*','DALYs',measure),p0=population,r0=Rate)]
p<-readRDS('pred.rds')[model=='risk4' & scenario=='reference' & year==2050]
k<-c('location','sex','age','outcome')
z<-merge(merge(base,p,by=k),x$u[year==2050,.(location,age,sex,growth)],by=c('location','age','sex'))
stopifnot(nrow(z)==4352);z[,p1:=p0*growth];z[,r1:=ifelse(outcome=='Prevalence',1e5*plogis(mu),exp(mu))]
wt<-fread('ARIMAX32_code/inputs/WHO2001_adult_weights.csv');z<-merge(z,wt,by='age')
set.seed(3222)
sumtab<-function(z){
 den0<-ave(z$p0,z$age,FUN=sum);den1<-ave(z$p1,z$age,FUN=sum)
 w0<-z$adult_weight*z$p0/den0;w1<-z$adult_weight*z$p1/den1
 sims<-matrix(rnorm(nrow(z)*2000),nrow(z))*z$se+z$mu
 draws<-if(z$outcome[1]=='Prevalence')1e5*plogis(sims) else exp(sims)
if(z$outcome[1]=='Deaths')draws<-pmin(draws,1e5)
 cc<-colSums(draws*z$p1/1e5);aa<-colSums(draws*w1)
 list(n23=sum(z$r0*z$p0/1e5),n50=sum(z$r1*z$p1/1e5),nlo=quantile(cc,.025,names=FALSE),nhi=quantile(cc,.975,names=FALSE),asr23=sum(z$r0*w0),asr50=sum(z$r1*w1),alo=quantile(aa,.025,names=FALSE),ahi=quantile(aa,.975,names=FALSE))
}
t1<-z[,sumtab(cbind(.SD,outcome=.BY$outcome)),by=.(location,outcome)]
t0<-z[,sumtab(cbind(.SD,outcome=.BY$outcome)),by=outcome];t0[,location:='Study aggregate']
tt<-rbindlist(list(t0,t1),use.names=TRUE);tt[,pct:=100*(n50/n23-1)];fwrite(tt,'Table1_data.csv')
decomp<-z[,{N0<-sum(p0);N1<-sum(p1);w0<-p0/N0;w1<-p1/N1
 v<-function(i,j,k) (if(i)N1 else N0)*sum((if(j)w1 else w0)*(if(k)r1 else r0))/1e5
 d<-numeric(3)
 for(ord in list(c(1,2,3),c(1,3,2),c(2,1,3),c(2,3,1),c(3,1,2),c(3,2,1))){
   state<-c(0,0,0);for(n in ord){a<-do.call(v,as.list(state));state[n]<-1;d[n]<-d[n]+(do.call(v,as.list(state))-a)/6}
 }
 list(size=d[1],composition=d[2],rates=d[3],net=v(1,1,1)-v(0,0,0))
},by=outcome];fwrite(decomp,'decomposition.csv')
g<-z[,.(n=sum(p1*r1/1e5),pop=sum(p1)),by=.(outcome,age,sex)]
sx<-g[,{m<-.SD[sex=='Male'][order(age)];f<-.SD[sex=='Female'][order(age)];list(male=sum(m$n),female=sum(f$n),residual_on_male_weights=weighted.mean((f$n/f$pop-m$n/m$pop)*1e5,m$pop),residual_on_female_weights=weighted.mean((f$n/f$pop-m$n/m$pop)*1e5,f$pop),share75=sum(n[as.integer(sub('[^0-9].*','',age))>=75])/sum(n))},by=outcome]
fwrite(sx,'sex_reweight.csv')
sd<-merge(t1,x$sdi[year==2023,.(location,sdi)],by='location');fwrite(sd[,.(rho=cor(sdi,asr23,method='spearman')),by=outcome],'SDI_association.csv')
print(t0);print(decomp);print(sx)
