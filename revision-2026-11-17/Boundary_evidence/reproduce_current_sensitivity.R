library(data.table)
root <- 'output/JTD_ARIMAX_five_year_focus_20261113/Review_package/Analysis'
x <- readRDS(file.path(root,'Working/ARIMAX32_code/inputs/analysis_inputs_32.rds'))
p <- as.data.table(readRDS(file.path(root,'Primary_nonnegative/future_predictions.rds')))
outdir <- 'tmp/china_boundary_research'
q <- p[location=='China' & origin==2023 & scenario=='reference' & year==2050]
stopifnot(nrow(q)==136,uniqueN(q[,.(outcome,age,sex)])==136)
un <- as.data.table(read.csv(gzfile(file.path(root,'Working/ARIMAX32_code/inputs/WPP_China_HK_Macao_Taiwan_separate.csv.gz'))))
un <- un[Time %in% c(2023,2050)&AgeGrpStart>=15]
un[,low:=pmin(95,AgeGrpStart)]
cc <- rbindlist(lapply(list(China=156,China_plus_SAR=c(156,344,446)),function(ids){
 u <- un[LocID %in% ids,.(Male=sum(PopMale),Female=sum(PopFemale)),by=.(Time,low)]
 u <- dcast(melt(u,id.vars=c('Time','low'),variable.name='sex',value.name='pop'),low+sex~Time,value.var='pop')
 u[,age:=ifelse(low==95,'95+ years',paste0(low,'-',low+4,' years'))]
 z <- merge(q,u,by=c('age','sex'))
 stopifnot(nrow(z)==136)
 z[,.(count=sum(rate*pop2023*`2050`/`2023`/1e5)),by=outcome]
}),idcol='population_series')
z <- dcast(cc,outcome~population_series,value.var='count')
primary <- q[,.(primary_count=sum(number)),by=outcome]
z <- merge(z,primary,by='outcome')
z[,absolute_difference:=China_plus_SAR-China]
z[,percent_difference:=100*(China_plus_SAR/China-1)]
z[,China_reconstruction_difference:=China-primary_count]
stopifnot(max(abs(z$China/z$primary_count-1))<5e-8)
z[,absolute_difference:=China_plus_SAR-primary_count]
z[,percent_difference:=100*(China_plus_SAR/primary_count-1)]
fwrite(cc,file.path(outdir,'China_boundary_current_counts.csv'))
fwrite(z,file.path(outdir,'China_boundary_current_comparison.csv'))
print(z,digits=12)
cat('MATCH_CURRENT_PRIMARY_RELATIVE_TOLERANCE_5e-8=PASS; STRATA=136; INPUT=2050 reference; RATE_FORECASTS_FIXED=TRUE\n')
