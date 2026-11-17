exprs<-parse('output/JTD_model_selection_20261110/code/run_selection.R')
for(e in exprs){
 if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('batches')))break
 eval(e)
}
files<-list.files(file.path(ROOT,'cache'),full.names=TRUE,pattern='rds$')
a<-rbindlist(lapply(files,function(f)readRDS(f)$pred))
old<-readRDS('output/PAF_32locations_revision_20261110/forecast/forecasts_and_holdouts.rds')
c<-merge(a[origin==2018&model=='original'],old[origin==2018&model=='risk4'],by=c('location','sex','age','outcome','year'))
worst<-c[order(-abs(mu.x-mu.y)),.SD[1],by=outcome]
result<-list()
for(i in seq_len(nrow(worst))){
 row<-worst[i];tt<-d[location==row$location&sex==row$sex&age==row$age&outcome==row$outcome&year<=2018][order(year)]
 xx<-make_cov(tt,5);f<-fit_one(link_rate(tt$Rate,row$outcome),5,'risk4',xx$train,xx$future)
 b<-old[location==row$location&sex==row$sex&age==row$age&outcome==row$outcome&origin==2018&model=='risk4'][order(year)]
 result[[i]]<-data.table(outcome=row$outcome,location=row$location,age=row$age,max_difference=max(abs(f$mu-b$mu)))
}
print(rbindlist(result))
