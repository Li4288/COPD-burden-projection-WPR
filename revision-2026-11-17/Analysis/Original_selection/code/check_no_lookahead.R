exprs<-parse('output/JTD_model_selection_20261110/code/run_selection.R')
for(e in exprs){
 if(is.call(e)&&identical(e[[1]],as.name('<-'))&&identical(e[[2]],as.name('batches')))break
 eval(e)
}
t<-copy(tasks[['China.Female.65-69 years.Deaths']])
if(!nrow(t))t<-copy(tasks[[1]])
before<-run_one(t)$pred
altered<-copy(t)
altered[year>2018,Rate:=Rate*5]
for(nm in c('sdi',rr$risk))altered[year>2018,(nm):=0.99]
after<-run_one(altered)$pred
cmp<-merge(before,after,by=c('location','sex','age','outcome','origin','model','year'),suffixes=c('_before','_after'))
stopifnot(nrow(cmp)==4*18*5,all(cmp$mu_before==cmp$mu_after),any(cmp$actual_before!=cmp$actual_after))
fwrite(cmp[,.(rows=.N,max_prediction_difference=max(abs(mu_before-mu_after))),by=.(origin,model)],file.path(ROOT,'no_lookahead_perturbation_check.csv'))
cat('NO LOOKAHEAD CHECK PASSED: changing all post-2018 outcomes and covariates leaves every candidate forecast unchanged\n')
