Sys.setlocale('LC_CTYPE','English_United States.utf8')
library(data.table);library(ggplot2);library(maps)
x<-readRDS('ARIMAX32_code/inputs/analysis_inputs_32.rds');d<-copy(x$d);d[,outcome:=sub('DALYs .*','DALYs',measure)]
p<-readRDS('pred.rds');p[,rate:=exp(mu)];p[outcome=='Prevalence',rate:=plogis(mu)*1e5]
p[,upper:=exp(mu+1.96*se)];p[outcome=='Prevalence',upper:=plogis(mu+1.96*se)*1e5]
if(!all(is.finite(p$rate)))stop('Nonfinite central extrapolation')
ck<-merge(p[origin==2018],d[,.(location,age,sex,outcome,year,population,Rate)],by=c('location','age','sex','outcome','year'))
ck[,lower:=ifelse(outcome=='Prevalence',1e5*plogis(mu-1.96*se),exp(mu-1.96*se))]
fwrite(ck[,.(n=.N,wrmse=sqrt(weighted.mean((rate-Rate)^2,population)),weighted_coverage=weighted.mean(between(Rate,lower,upper),population)),by=.(outcome,model,year)],'holdout.csv')
pop<-merge(d[year==2023&outcome=='Deaths',.(location,age,sex,population)],x$u[year>2023],by=c('location','age','sex'));pop[,population:=population*growth]
f<-merge(p[origin==2023],pop[,.(location,age,sex,year,population)],by=c('location','age','sex','year'));f[,n:=rate*population/1e5]
f[model=='covid',scenario:='covid_indicator']
h<-d[,.(location,age,sex,year,outcome,rate=Rate,n=Number,population,scenario='Historical')]
a<-rbindlist(list(h,f[,names(h),with=FALSE]))
wt<-fread('ARIMAX32_code/inputs/WHO2001_adult_weights.csv')
summ<-function(a,keys){
 b<-a[,.(n=sum(n),pop=sum(population)),by=c(keys,'age','year','scenario','outcome')]
 b<-merge(b,wt,by='age');b[,.(count=sum(n),asr=sum(adult_weight*n/pop*1e5)),by=c(keys,'year','scenario','outcome')]
}
reg<-summ(a,character(0));loc<-summ(a,'location');fwrite(reg,'regional.csv');fwrite(loc,'country.csv')
ref<-f[model=='risk4'&scenario=='reference']
flags<-ref[,.(death_upper_exceeds_population=sum(outcome=='Deaths' & upper>1e5),death_point_exceeds_population=sum(outcome=='Deaths' & rate>1e5),max_rate=max(rate)),by=.(outcome,year)]
fwrite(flags,'plausibility.csv')
# Simulate on the fitted link scale. Cross-stratum independence is a working assumption.
set.seed(3221)
pi<-ref[,{zz<-matrix(rnorm(.N*1000),.N,1000)*se+mu
 draws<-if(.BY$outcome=='Prevalence') plogis(zz)*1e5 else exp(zz)
# Censor simulated annual death rates at the population support; centers unchanged.
if(.BY$outcome=='Deaths')draws<-pmin(draws,1e5)
 q<-quantile(colSums(draws*population/1e5),c(.025,.975),names=FALSE);list(lo=q[1],hi=q[2])
},by=.(outcome,year)]
fwrite(pi,'regional_PI.csv')
red<-reg[scenario %in% c('Historical','reference','lower_exposure','higher_exposure')]
red[,outcome:=factor(outcome,c('Deaths','DALYs','Prevalence','Incidence'))]
colors<-c(Historical='#242424',reference='#3773A6',lower_exposure='#348556',higher_exposure='#B54544')
theme_set(theme_bw(base_size=10)+theme(panel.grid.minor=element_blank(),legend.position='bottom',strip.background=element_rect(fill='grey96')))
savep<-function(p,i,w=9,h=6){ggsave(sprintf('Fig.%d.pdf',i),p,width=w,height=h,bg='white');ggsave(sprintf('Fig.%d.png',i),p,width=w,height=h,dpi=160,bg='white')}
pi[,outcome:=factor(outcome,levels(red$outcome))]
plot<-ggplot(red,aes(year,count/1e5,colour=scenario))+geom_ribbon(data=pi,aes(x=year,ymin=lo/1e5,ymax=hi/1e5),inherit.aes=FALSE,fill='#b6cde3',alpha=.5)+geom_line()+geom_vline(xintercept=2023.5,linetype=2)+facet_wrap(~outcome,scales='free_y')+scale_colour_manual(values=colors)+labs(x='Year',y='Count (100,000s)',colour=NULL,title='COPD burden across 32 Western Pacific locations',subtitle='Historical estimates through 2023 and conditional ARIMAX projections from 2024',caption='Reference band: conditional 95% model interval, assuming independent stratum errors.')
savep(plot,1)
ll<-loc[(scenario=='Historical'&year%in%c(1990,2023))|(scenario=='reference'&year%in%c(2030,2050))]
z<-dcast(ll,location+outcome~year,value.var='asr');z[,annual:=100*((`2050`/`2023`)^(1/27)-1)];fwrite(z,'country_changes.csv')
world<-map_data('world');world[,1]<-ifelse(world$long<0,world$long+360,world$long)
world<-as.data.table(world);world<-world[,if(any(long %between% c(74,222) & lat %between% c(-50,57))).SD,by=group]
nmap<-c('Republic of Korea'='South Korea','Viet Nam'='Vietnam','Lao People\'s Democratic Republic'='Laos','Micronesia (Federated States of)'='Micronesia','Brunei Darussalam'='Brunei')
z[,region:=as.character(location)];z[location %in% names(nmap),region:=unname(nmap[location])]
map<-merge(world,z[,.(region,outcome,annual)],by='region',allow.cartesian=TRUE);setorder(map,outcome,group,order)
pt<-data.table(location=c('American Samoa','Cook Islands','Fiji','Guam','Kiribati','Marshall Islands','Micronesia (Federated States of)','Nauru','Niue','Northern Mariana Islands','Palau','Samoa','Tokelau','Tonga','Tuvalu','Vanuatu'),long=c(189.3,200.2,178.1,144.8,172.98,171.4,158.2,166.93,190.14,145.75,134.5,188.25,188.2,184.8,179.2,168.3),lat=c(-14.3,-21.2,-17.8,13.45,1.45,7.1,6.9,-.52,-19.05,15.2,7.5,-13.8,-9.2,-21.1,-8.5,-17.7))
stopifnot(all(z$location %in% c(z[region %chin% world$region,location],pt$location)))
mp<-merge(pt,z,by='location')
map[,outcome:=factor(outcome,levels(red$outcome))];mp[,outcome:=factor(outcome,levels(red$outcome))]
plot<-ggplot()+geom_polygon(data=world,aes(long,lat,group=group),fill='white',color='grey75',linewidth=.17)+geom_polygon(data=map,aes(long,lat,group=group,fill=annual),color='grey55',linewidth=.17)+geom_point(data=mp,aes(long,lat,fill=annual),shape=21,size=1.8,stroke=.25)+coord_quickmap(xlim=c(74,205),ylim=c(-49,54))+facet_wrap(~outcome)+scale_fill_gradient2(low='#39865e',mid='#fff4d2',high='#b94e42',midpoint=0)+theme_void()+theme(legend.position='bottom')+labs(title='Annualized change in adult age-standardized rates, 2023–2050',fill='% per year',caption='Reference projection. Dots identify small islands; boundaries are for display only.')
savep(plot,2,11,7)
ll[,outcome:=factor(outcome,levels(red$outcome))]
plot<-ggplot(ll[year!=2030],aes(asr,factor(location,levels=rev(sort(unique(location)))),colour=factor(year)))+geom_point(size=1.4)+facet_wrap(~outcome,scales='free_x',nrow=2)+scale_colour_manual(values=c('#397eb2','#d09b2d','#bb5145'))+labs(title='Adult age-standardized COPD rates by location and year',subtitle='Alphabetical order; 2050 values are conditional projections.',x='Rate per 100,000 adults',y=NULL,colour='Year')+theme(axis.text.y=element_text(size=8))
savep(plot,3,11,13)
ag<-a[(scenario=='Historical'&year%in%c(1990,2023)) | (scenario=='reference'&year==2050),.(n=sum(n)),by=.(year,outcome,age,sex)]
ag[,age:=factor(age,levels=x$r$ages)];ag[,signed:=ifelse(sex=='Male',-n,n)/1e5];setorder(ag,-year);fwrite(ag,'age_sex.csv')
ag[,outcome:=factor(outcome,levels(red$outcome))]
plot<-ggplot(ag,aes(signed,age,fill=factor(year)))+geom_col(position='identity',alpha=.5,width=.9)+geom_vline(xintercept=0)+facet_wrap(~outcome,scales='free_x')+scale_fill_manual(values=c('#469293','#9b9db6','#d68e7d'))+scale_x_continuous(labels=function(v)abs(v))+labs(title='Age and sex distribution of COPD burden',subtitle='Male on the left; female on the right. 2050: reference projection.',x='Count (100,000s)',y=NULL,fill='Year')
savep(plot,4,11,9)
periods<-function(q,by){
 rbindlist(lapply(list(c(2010,2019),c(2019,2023),c(2023,2030)),function(t){
 b<-q[year==t[1]&scenario=='Historical'];e<-q[year==t[2]&scenario==if(t[2]==2030)'reference' else 'Historical']
 j<-merge(b,e,by=by);j[,.(period=paste(t,collapse='–'),annual=100*((asr.y/asr.x)^(1/diff(t))-1)),by=by]
 }))
}
per<-periods(loc,c('location','outcome'));per[,phase:=ifelse(period=='2023–2030','Projection','Historical')];fwrite(per,'location_periods.csv');fwrite(periods(reg,'outcome'),'regional_periods.csv')
per[,outcome:=factor(outcome,levels(red$outcome))]
plot<-ggplot(per,aes(annual,location,fill=period))+geom_col(position='dodge')+geom_vline(xintercept=0,linewidth=.25)+facet_grid(phase~outcome,scales='free_x')+scale_fill_manual(values=c('#369c82','#e3b341','#bf5444'))+labs(title='Annual changes before, during and after the COVID-19 period',subtitle='Predefined windows. The lower row uses the 2023 baseline and projected rates from 2024.',x='Annualized change (%)',y=NULL,fill=NULL)+theme(axis.text.y=element_text(size=6))
savep(plot,5,15,16)
