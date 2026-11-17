Sys.setlocale('LC_CTYPE','English_United States.utf8');library(data.table)
x<-readRDS('ARIMAX32_code/inputs/analysis_inputs_32.rds');d<-x$d[year==2023,.(location,sex,age,outcome=sub('DALYs .*','DALYs',measure),population)]
p<-readRDS('pred.rds')[origin==2023 & year==2050 & model=='risk4'&scenario=='reference']
p<-merge(p,d,by=c('location','age','sex','outcome'))
p[,rate:=ifelse(outcome=='Prevalence',plogis(mu)*1e5,exp(mu))]
s<-fread('ARIMAX32_code/inputs/SSP_growth_details.csv')[,.(location,age,sex,growth,scenario)]
w<-x$u[year==2050,.(location,age,sex,growth)]
rem<-w[!location %chin% unique(s$location)]
hy<-rbindlist(list(s[,matched:=TRUE],rem[,.(scenario=1:5,matched=FALSE),by=.(location,age,sex,growth)]),use.names=TRUE)
z<-merge(p[,.(location,age,sex,outcome,rate,population)],hy,by=c('location','age','sex'),allow.cartesian=TRUE)
stopifnot(nrow(z)==4352*5)
out<-rbindlist(lapply(c('China','23 matched','32 hybrid'),function(g){
 zz<-if(g=='China')z[location=='China'] else if(g=='23 matched')z[matched==TRUE] else z
 zz[,.(scope=g,count=sum(rate*population*growth/1e5)),by=.(scenario,outcome)]}))
fwrite(out,'SSP_population_sensitivity.csv');print(out[outcome=='Deaths',.(low=min(count),high=max(count)),by=scope])
un<-as.data.table(read.csv(gzfile('ARIMAX32_code/inputs/WPP_China_HK_Macao_Taiwan_separate.csv.gz')))
un<-un[Time %in% c(2023,2050)&AgeGrpStart>=15];un[,low:=pmin(95,AgeGrpStart)]
cc<-rbindlist(lapply(list(China=156,China_plus_SAR=c(156,344,446)),function(ids){
 u<-un[LocID %in% ids,.(Male=sum(PopMale),Female=sum(PopFemale)),by=.(Time,low)]
 u<-dcast(melt(u,id.vars=c('Time','low'),variable.name='sex',value.name='pop'),low+sex~Time,value.var='pop')
 u[,age:=ifelse(low==95,'95+ years',paste0(low,'-',low+4,' years'))]
 q<-merge(p[location=='China'],u,by=c('age','sex'));q[,.(count=sum(rate*population*`2050`/`2023`/1e5)),by=outcome]
}),idcol='population_series');fwrite(cc,'China_boundary_sensitivity.csv')
q<-merge(p,w,by=c('location','age','sex'));q[,P:=population*growth]
set.seed(3223)
intervals<-rbindlist(lapply(c(0,.5,1),function(rho) q[,{
  n<-1500;z<-sqrt(1-rho)*matrix(rnorm(.N*n),.N)+sqrt(rho)*matrix(rep(rnorm(n),each=.N),.N)
  draws<-z*se+mu;rates<-if(.BY$outcome=='Prevalence')plogis(draws)*1e5 else exp(draws)
  if(.BY$outcome=='Deaths')rates<-pmin(rates,1e5)
  count<-colSums(rates*P/1e5);m<-sex=='Male';f<-!m
  ps<-function(ix)rowsum(P[ix],age[ix])[,1]
  mr<-rowsum(rates[m,,drop=FALSE]*P[m],age[m])/ps(m);fr<-rowsum(rates[f,,drop=FALSE]*P[f],age[f])/ps(f)
  vs<-list(count=count,difference_under_male_weights=colSums((fr-mr)*ps(m)/sum(ps(m))),difference_under_female_weights=colSums((fr-mr)*ps(f)/sum(ps(f))))
  rbindlist(lapply(names(vs),function(k){v<-quantile(vs[[k]],c(.025,.5,.975),names=FALSE);data.table(rho=rho,metric=k,lower=v[1],median=v[2],upper=v[3])}))
 },by=outcome]))
fwrite(intervals,'dependence_and_sex_contrasts.csv');print(intervals[outcome=='Deaths'&rho==0])
