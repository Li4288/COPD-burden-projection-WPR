Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(ggplot2)})
setDTthreads(1);O<-'Five_year_focus_20261113'
p<-fread(file.path(O,'restricted_pollution_validation.csv'))
p[,outcome:=factor(outcome,c('Deaths','DALYs','Prevalence','Incidence'))]
p[,model:=factor(model,c('risk6','risk4_hap','risk4_pm','risk4'),c('Plus both pollutants','Plus household pollution','Plus ambient PM2.5','Four-risk reference'))]
g<-ggplot(p,aes(wRMSE,model))+geom_col(fill='#377b99',width=.65)+facet_wrap(~outcome,scales='free_x')+theme_bw(base_size=11)+theme(panel.grid.minor=element_blank())+labs(x='Population-weighted RMSE per 100,000',y=NULL,caption='2019–2023, same 25 locations. Primary four-risk boundary rule used in all specifications.\nAdded pollutant coefficients are unrestricted. Coverage is reported separately in Table S11.')
ggsave(file.path(O,'S02_restricted.png'),g,width=10,height=6,dpi=200,bg='white')
