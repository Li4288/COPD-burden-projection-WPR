Sys.setlocale('LC_CTYPE','English_United States.utf8')
library(data.table)
root<-if(dir.exists('inputs/NHANES'))'.'else'output/PAF_32locations_revision_20261110'
o<-file.path(root,'external_PAF');ds<-readRDS(file.path(o,'analysis_matrices.rds'))
association<-function(obj,mult=NULL){
 a<-obj$a;w<-a$w;if(!is.null(mult))w<-w*mult
 z<-data.table(C=a$C,S=a$S,O=a$O,w=w)
 c<-z[,.(wc=sum(w),s=sum(w*S),o=sum(w*O),so=sum(w*S*O)),by=C][wc>0]
 pS<-sum(w*a$S)/sum(w);pO<-sum(w*a$O)/sum(w);p11<-sum(w*a$S*a$O)/sum(w)
 q11<-sum(c$s*c$o/c$wc)/sum(w)
 out<-c(p_smoking=pS,p_occupation=pO,p11_observed=p11,p11_independent_marginal=pS*pO,p11_independent_conditional=q11,phi=(p11-pS*pO)/sqrt(pS*(1-pS)*pO*(1-pO)),exposure_OR=p11*(1-pS-pO+p11)/((pS-p11)*(pO-p11)))
 data.table(metric=names(out),value=out)
}
design<-fread(file.path(o,'design_strata_psus.csv'));set.seed(20261110);B<-500
boot<-lapply(seq_len(B),function(b){
 z<-copy(design);z[,mult:={nh<-.N;tabulate(sample.int(nh,nh-1L,replace=TRUE),nbins=nh)*nh/(nh-1L)},by=stratum]
 mm<-setNames(z$mult,paste(z$stratum,z$psu,sep=':'))
 rbindlist(lapply(names(ds),function(n){a<-ds[[n]]$a;r<-association(ds[[n]],unname(mm[paste(a$stratum,a$psu,sep=':')]));r[,`:=`(analysis=n,replicate=b)];r}))
})
be<-rbindlist(boot);pt<-rbindlist(lapply(names(ds),function(n){a<-association(ds[[n]]);a[,analysis:=n];a}))
ci<-be[,.(lower=quantile(value,.025),upper=quantile(value,.975)),by=.(analysis,metric)]
fwrite(merge(pt,ci,by=c('analysis','metric')),file.path(o,'exposure_dependence_with_intervals.csv'))
support<-fread(file.path(o,'confounder_stratum_support.csv'))
su<-support[,{
 nn<-as.matrix(.SD[,paste0('n_',1:4),with=FALSE]);ww<-rowSums(as.matrix(.SD[,paste0('w_',1:4),with=FALSE]))
 .(strata=.N,all_four_cells_present=sum(rowSums(nn>0)==4),weight_fraction_in_incomplete_strata=sum(ww[rowSums(nn==0)>0])/sum(ww),weight_fraction_without_p00=sum(ww[nn[,1]==0])/sum(ww))
},by=analysis]
fwrite(su,file.path(o,'support_summary.csv'))
dg<-fread(file.path(root,'forecast/model_diagnostics.csv'))
fwrite(dg[,.(fits=.N,fallbacks=sum(fallback),invalid_backtransforms=sum(invalid_backtransform),median_condition_number=median(condition_number),max_condition_number=max(condition_number)),by=.(location,model,origin)],file.path(root,'forecast/diagnostic_summary.csv'))
# Recalculate observed correlations using the exact retained study inputs.
src<-if(dir.exists('study_inputs'))'study_inputs'else'output/JTD_original_structure/ARIMAX32_code'
x<-readRDS(file.path(src,'inputs/analysis_inputs_32.rds'))
rr<-fread(file.path(src,'inputs/risk_weights.csv'))
s<-merge(x$s,rr,by='rei');s[,v:=val/100]
z<-dcast(s,location+sex+age+year~risk,value.var='v');z<-merge(z,x$sdi,by=c('location','year'))
pairs<-combn(c('smoking','occupation','shs','ozone','sdi'),2,simplify=FALSE)
cc<-rbindlist(lapply(pairs,function(pp)z[order(year),{
 a<-get(pp[1]);b<-get(pp[2]);ok<-complete.cases(a,b);ad<-diff(a);bd<-diff(b);dd<-complete.cases(ad,bd)
 cr<-function(a,b)if(length(a)>2&&sd(a)>0&&sd(b)>0)cor(a,b)else NA_real_
 .(risk1=pp[1],risk2=pp[2],n_levels=sum(ok),r_levels=cr(a[ok],b[ok]),n_changes=sum(dd),r_changes=cr(ad[dd],bd[dd]))
},by=.(location,sex,age)]))
fwrite(cc,file.path(root,'forecast/ecological_correlations_by_stratum.csv'))
fwrite(cc[,.(n_strata_with_levels=sum(is.finite(r_levels)),median_r_levels=median(r_levels,na.rm=TRUE),median_r_changes=median(r_changes,na.rm=TRUE)),by=.(location,risk1,risk2)],file.path(root,'forecast/ecological_correlation_summary.csv'))
cat('AUDIT COMPLETE\n');print(su)
