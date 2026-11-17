suppressPackageStartupMessages(library(data.table))
ROOT<-'output/JTD_model_selection_20261110'
a<-fread(file.path(ROOT,'all_scores.csv'))[origin==2018]
names<-c(original='Original ARIMAX',innovation_correction='ARIMAX + training innovation',
 damped_covariates='ARIMAX damped covariates',recent15_arimax='ARIMAX 15-year window',
 rw_covariates_drift='ARIMAX 010 with drift',rw_covariates_no_drift='ARIMAX 010 without drift',
 ridge1_full='Ridge 1 full',ridge10_full='Ridge 10 full',ridge100_full='Ridge 100 full',
 ridge1_recent15='Ridge 1 recent 15',ridge10_recent15='Ridge 10 recent 15',ridge100_recent15='Ridge 100 recent 15',
 ensemble_original_drift='Equal ARIMAX / drift ensemble',ensemble_ridge10_drift='Equal ridge / drift ensemble',
 arima='ARIMA',ets='ETS',drift='Drift',sdi='SDI-only ARIMAX')
draw<-function(){
 par(mfrow=c(2,2),mar=c(5,12,3,1),oma=c(1,0,3,0),las=1)
 for(o in c('Deaths','DALYs','Prevalence','Incidence')){
  z<-a[outcome==o][order(-wRMSE)]
  col<-ifelse(z$model=='original','#B45034',ifelse(z$model=='innovation_correction','#187B73','#AABBC6'))
  barplot(z$wRMSE,horiz=TRUE,names.arg=names[z$model],col=col,border=NA,cex.names=.7,
   main=o,xlab='Population-weighted RMSE per 100,000',cex.axis=.8)
 }
 mtext('Exploratory evaluation in 2019-2023: all fixed candidates',outer=TRUE,line=1,cex=1.15)
}
png(file.path(ROOT,'Model_comparison_2019_2023.png'),width=2400,height=1700,res=180);draw();dev.off()
pdf(file.path(ROOT,'Model_comparison_2019_2023.pdf'),width=13,height=9.5,useDingbats=FALSE);draw();dev.off()
