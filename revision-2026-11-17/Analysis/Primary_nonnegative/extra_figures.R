Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(ggplot2)})
O<-'Primary_nonnegative';W<-'Working';S<-file.path(W,'Supplement_32')
a<-fread(file.path(O,'matched_added_exposure_validation.csv'))
a[,outcome:=factor(outcome,c('Deaths','DALYs','Prevalence','Incidence'))]
g<-ggplot(a,aes(wRMSE,model))+geom_col(fill='#377b99',width=.68)+facet_wrap(~outcome,scales='free_x')+theme_bw(base_size=11)+labs(x='Population-weighted RMSE per 100,000',y=NULL,caption='2019–2023, same 25 locations. Extra-exposure fits retain their earlier unrestricted specification.')
setwd(S);ggsave('fig/S02.png',g,width=10,height=6,dpi=200,bg='white')
setwd('../..');old<-fread('Inputs/Benchmarks/regional_trajectories.csv')[model!='risk4']
main<-fread(file.path(W,'regional.csv'))[scenario=='reference',.(model='Direction-restricted ARIMAX',outcome,year,count,asr)]
z<-rbindlist(list(main,old),fill=TRUE);z[,outcome:=factor(outcome,c('Deaths','DALYs','Prevalence','Incidence'))]
g<-ggplot(z,aes(year,count/1e6,colour=model))+geom_line(linewidth=.7)+facet_wrap(~outcome,scales='free_y')+theme_bw(base_size=11)+theme(legend.position='bottom',panel.grid.minor=element_blank())+labs(x='Year',y='Count (millions)',colour=NULL,caption='Common population projections. Conditional trajectories; 27-year accuracy is unvalidated.')
setwd(S);ggsave('fig/S17.png',g,width=10,height=7,dpi=200,bg='white')
