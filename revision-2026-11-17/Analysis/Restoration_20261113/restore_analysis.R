# Run from the restored package Analysis directory. No fitting or ranking changes.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(ggplot2)})
setDTthreads(1)
O<-'Restoration_20261113';dir.create(O,showWarnings=FALSE)
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
b<-copy(x$d);b[,outcome:=sub('DALYs .*','DALYs',measure)]
ax<-readRDS('Review_followup/additional_exposure_future_predictions.rds')[year==2050]
locs<-unique(ax$location);stopifnot(length(locs)==25)
ref<-readRDS('Innovation/future_predictions.rds')[year==2050&model=='innovation_correction'&scenario=='reference'&location%chin%locs,.(location,sex,age,outcome,year,model='risk4',mu,rate)]
ax<-rbindlist(list(ax,ref),use.names=TRUE)
pop<-merge(b[year==2023,.(location,sex,age,outcome,pop2023=population)],x$u[year==2050,.(location,sex,age,growth)],by=c('location','sex','age'))
ax<-merge(ax,pop,by=c('location','sex','age','outcome'));ax[,number:=rate*pop2023*growth/1e5]
low<-c('Cambodia','Papua New Guinea','Solomon Islands','Vanuatu')
ss<-rbindlist(lapply(c('25 matched locations','SDI below 0.5'),function(sc){a<-if(sc=='SDI below 0.5')ax[location%chin%low] else ax;a[,.(count=sum(number),locations=uniqueN(location),nonfinite=sum(!is.finite(rate)),invalid_centers=sum(outcome%chin%c('Deaths','Prevalence')&rate>1e5)),by=.(outcome,model)][,scope:=sc]}))
ss<-merge(ss,ss[model=='risk4',.(scope,outcome,reference=count)],by=c('scope','outcome'))
ss[,difference:=count-reference];ss[,percent_change:=100*(count/reference-1)]
fwrite(ss,file.path(O,'same_specification_pollution_2050.csv'))
prior<-fread('Review_followup/additional_exposure_2050_sensitivity.csv')
ck<-merge(ss,prior[,.(scope,outcome,model,old_count=count)],by=c('scope','outcome','model'))
stopifnot(max(abs(ck$count-ck$old_count))<1e-5)
fwrite(data.table(check='Fresh aggregation matches prior same-specification exports',passed=TRUE,max_abs_difference=max(abs(ck$count-ck$old_count))),file.path(O,'pollution_aggregation_check.csv'))

# Five-year pollution validation uses the same unrestricted rule in all three variants.
pv<-fread('Working/Supplement_32/derived/PM_model_scores.csv')
fwrite(pv,file.path(O,'same_specification_pollution_validation.csv'))
pv[,outcome:=factor(outcome,c('Deaths','DALYs','Prevalence','Incidence'))]
pv[,model:=factor(model,c('risk4','risk4_pm','risk4_hap'),c('Four risks','Four risks plus ambient PM','Four risks plus household pollution'))]
g<-ggplot(pv,aes(wRMSE,model))+geom_col(fill='#377b99',width=.68)+facet_wrap(~outcome,scales='free_x')+theme_bw(base_size=11)+labs(x='Population-weighted RMSE per 100,000',y=NULL,caption='2019-2023, same 25 locations. All variants use the same unrestricted ARIMAX fitting rule.')
ggsave(file.path(O,'S02_same_specification.png'),g,width=10,height=6,dpi=200,bg='white')

# Main Figure 1 retains every primary center and scenario; uncalibrated bands are diagnostic only.
f<-fread('Primary_nonnegative/regional_trajectories.csv')[scenario%chin%c('reference','lower_exposure','higher_exposure')]
h<-b[,.(count=sum(Number)),by=.(outcome,year)];h[,scenario:='Historical']
z<-rbindlist(list(h,f[,.(outcome,year,scenario,count)]),use.names=TRUE);z[,outcome:=factor(outcome,c('Deaths','DALYs','Prevalence','Incidence'))]
z[,scenario:=factor(scenario,c('Historical','reference','lower_exposure','higher_exposure'))]
setorder(z,outcome,scenario,year)
g<-ggplot(z,aes(year,count/1e6,colour=scenario))+geom_line(linewidth=.65)+geom_vline(xintercept=2023.5,linetype=2,colour='grey45')+facet_wrap(~outcome,scales='free_y')+scale_colour_manual(values=c(Historical='#242424',reference='#3773A6',lower_exposure='#348556',higher_exposure='#B54544'),labels=c('Historical','Reference','Lower exposure and faster SDI','Higher exposure and slower SDI'))+theme_bw(base_size=11)+theme(panel.grid.minor=element_blank(),legend.position='bottom',strip.background=element_rect(fill='grey96'))+labs(x='Year',y='Count (millions)',colour=NULL,title='Adult COPD burden in 32 selected Western Pacific locations',subtitle='Historical estimates through 2023 and conditional ARIMAX scenarios from 2024',caption='2050 is a conditional scenario endpoint. No calibrated 2050 prediction interval is claimed.')
ggsave('../Figures/Fig.1.pdf',g,width=10,height=7,bg='white')
ggsave(file.path(O,'Fig.1.png'),g,width=10,height=7,dpi=180,bg='white')

# Statistical invariants: no forecasts or existing benchmark scores were altered.
tot<-f[year==2050&scenario=='reference',.(outcome,count)]
stopifnot(abs(tot[outcome=='Deaths',count]-2487207.28350372)<1e-5)
fwrite(tot,file.path(O,'unchanged_primary_2050_centers.csv'))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
cat('Restored display and matched sensitivity complete\n');print(ss[outcome=='Deaths']);print(tot)
