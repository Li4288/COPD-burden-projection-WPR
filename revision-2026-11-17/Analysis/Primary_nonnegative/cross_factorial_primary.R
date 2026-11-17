# Run from Analysis. Crossed assumptions are not a harmonized SSP system.
suppressPackageStartupMessages(library(data.table))
setDTthreads(1)
O <- 'Primary_nonnegative/Crossed_sensitivity';dir.create(O,showWarnings=FALSE)
source('Working/ARIMAX32_code/code/model_functions.R')
x <- readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
f <- readRDS('Primary_nonnegative/future_predictions.rds')[year==2050 & model=='risk4']
key <- c('location','sex','age','outcome','year')
z <- dcast(f,location+sex+age+outcome+year~scenario,value.var='mu')
stopifnot(nrow(z)==4352L,!anyNA(z))
add_lower <- max(abs(z$lower_exposure-z$exposure_only_lower-z$sdi_only_faster+z$reference))
add_higher <- max(abs(z$higher_exposure-z$exposure_only_higher-z$sdi_only_slower+z$reference))
stopifnot(add_lower<1e-9,add_higher<1e-9)
g <- CJ(exposure=c('lower','reference','higher'),sdi=c('faster','reference','slower'))
rates <- rbindlist(lapply(seq_len(nrow(g)),function(j){
 a<-copy(z);es<-g$exposure[j];ss<-g$sdi[j]
 ed<-switch(es,lower=a$exposure_only_lower,reference=a$reference,higher=a$exposure_only_higher)
 sd<-switch(ss,faster=a$sdi_only_faster,reference=a$reference,slower=a$sdi_only_slower)
 a[,mu:=ed+sd-reference]
 a[,rate:=inverse_rate(mu,.BY$outcome),by=outcome]
 a[,exposure:=es];a[,sdi_path:=ss];a[,c(key,'exposure','sdi_path','mu','rate'),with=FALSE]
}))
pop <- unique(f[,.(location,sex,age,outcome,pop2023)])
stopifnot(nrow(pop)==4352L)
ssp <- fread('Working/ARIMAX32_code/inputs/SSP_growth_details.csv')[,.(location,sex,age,growth,population_path=paste0('SSP',scenario),matched=TRUE)]
un <- x$u[year==2050,.(location,sex,age,growth)]
matched_locations <- unique(ssp$location)
rem <- un[!location%chin%matched_locations]
hybrid <- rbindlist(list(ssp,rem[,.(population_path=paste0('SSP',1:5),matched=FALSE),by=.(location,sex,age,growth)]),use.names=TRUE)
un[,population_path:='UN_medium'];un[,matched:=location%chin%matched_locations]
pops <- rbindlist(list(hybrid,un),use.names=TRUE)
full <- merge(rates,merge(pop,pops,by=c('location','sex','age'),allow.cartesian=TRUE),by=c('location','sex','age','outcome'),allow.cartesian=TRUE)
full[,projected_population:=pop2023*growth]
full[,count:=rate*projected_population/1e5]
full[,invalid:=!is.finite(rate)|rate<0|((outcome%chin%c('Deaths','Prevalence'))&rate>1e5)]
stopifnot(nrow(full)==4352L*9L*6L,!anyNA(full),all(is.finite(full$count)))
agg <- rbindlist(lapply(c('China','23 matched','9 unmatched','32 hybrid'),function(scope_name){
 a<-switch(scope_name,China=full[location=='China'],'23 matched'=full[matched==TRUE],'9 unmatched'=full[matched==FALSE],'32 hybrid'=full)
 a[,.(scope=scope_name,count=sum(count),invalid_centers=sum(invalid),strata=.N),by=.(outcome,population_path,exposure,sdi_path)]
}))
ref <- agg[population_path=='UN_medium'&exposure=='reference'&sdi_path=='reference',.(scope,outcome,reference_count=count)]
agg <- merge(agg,ref,by=c('scope','outcome'))
agg[,percent_from_main:=100*(count/reference_count-1)]
fwrite(agg[order(scope,outcome,population_path,exposure,sdi_path)],file.path(O,'all_2050_counts.csv'))
fwrite(agg[population_path!='UN_medium',{
 i<-which.min(count);j<-which.max(count)
 .(min_count=count[i],max_count=count[j],min_population=population_path[i],min_exposure=exposure[i],min_sdi=sdi_path[i],max_population=population_path[j],max_exposure=exposure[j],max_sdi=sdi_path[j],reference_count=reference_count[1],min_percent=percent_from_main[i],max_percent=percent_from_main[j],invalid_centers=sum(invalid_centers),scenarios=.N)
},by=.(scope,outcome)],file.path(O,'crossed_envelopes.csv'))
by_pop <- agg[population_path!='UN_medium',.(min_count=min(count),max_count=max(count),reference_covariates=count[exposure=='reference'&sdi_path=='reference'],invalid_centers=sum(invalid_centers)),by=.(scope,outcome,population_path)]
fwrite(by_pop,file.path(O,'population_specific_envelopes.csv'))
saveRDS(full,file.path(O,'all_2050_strata.rds'))
old_ssp <- fread('Working/SSP_population_sensitivity.csv');old_ssp[,population_path:=paste0('SSP',scenario)]
cmp<-merge(agg[population_path!='UN_medium'&exposure=='reference'&sdi_path=='reference'],old_ssp,by=c('scope','outcome','population_path'),suffixes=c('_new','_old'))
ssp_diff<-max(abs(cmp$count_new-cmp$count_old)/pmax(1,abs(cmp$count_old)))
old_sdi<-fread('Working/Supplement_32/derived/SDI_only_2050.csv');old_sdi[,scope:=fifelse(scope=='32 locations','32 hybrid',scope)];old_sdi[,sdi_path:=c('Faster SDI'='faster','Slower SDI'='slower','Reference'='reference')[scenario]]
cmps<-merge(agg[population_path=='UN_medium'&exposure=='reference'],old_sdi,by=c('scope','outcome','sdi_path'),suffixes=c('_new','_old'))
sdi_diff<-max(abs(cmps$count_new-cmps$count_old)/pmax(1,abs(cmps$count_old)))
main<-fread('Working/regional.csv')[year==2050&scenario=='reference',.(outcome,main_count=count)]
cmpm<-merge(agg[scope=='32 hybrid'&population_path=='UN_medium'&exposure=='reference'&sdi_path=='reference'],main,by='outcome')
checks<-data.table(check=c('lower_path_link_superposition','higher_path_link_superposition','all_scenario_strata','all_SSP_reference_rows','SSP_reference_reproduction','SDI_reference_rows','SDI_sensitivity_reproduction','main_reference_reproduction','no_invalid_centers'),value=c(add_lower,add_higher,nrow(full),nrow(cmp),ssp_diff,nrow(cmps),sdi_diff,max(abs(cmpm$count-cmpm$main_count)),sum(full$invalid)),passed=c(add_lower<1e-9,add_higher<1e-9,nrow(full)==235008L,nrow(cmp)==60L,ssp_diff<1e-10,nrow(cmps)==24L,sdi_diff<1e-6,max(abs(cmpm$count-cmpm$main_count))<.02,sum(full$invalid)==0L))
fwrite(checks,file.path(O,'checks.csv'));stopifnot(all(checks$passed))
writeLines(capture.output(sessionInfo()),file.path(O,'sessionInfo.txt'))
cat('Crossed scenarios completed; no fitting or selection performed.\n');print(checks);print(fread(file.path(O,'crossed_envelopes.csv'))[outcome=='Deaths'])
