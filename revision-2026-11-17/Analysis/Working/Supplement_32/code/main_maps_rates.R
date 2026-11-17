Sys.setlocale("LC_CTYPE","English_United States.utf8")
library(data.table);library(ggplot2);library(maps);library(patchwork)
country<-fread("../country_changes.csv")
small<-fread("derived/pooled_locations.csv",sep=",")$location
outcomes<-c("Deaths","DALYs","Prevalence","Incidence")
country[,outcome:=factor(outcome,outcomes)]
stopifnot(nrow(country)==128,uniqueN(country$location)==32,all(is.finite(country$annual)))
dir.create("fig",showWarnings=FALSE)
export<-function(g,k,w,h){
 ggsave(sprintf("Fig.%d.pdf",k),g,width=w,height=h,bg="white")
 ggsave(sprintf("fig/Fig.%d.png",k),g,width=w,height=h,dpi=190,bg="white")
}
# Figure 2 uses the dedicated Natural Earth inset workflow in figure2_insets.py.
series<-country[!location %in% small]
stopifnot(uniqueN(series$location)==23)
setorder(series,outcome,`2050`,location)
series[,position:=seq_len(.N),by=outcome]
fwrite(series[,.(outcome,position,location,rate_1990=`1990`,rate_2023=`2023`,rate_2050=`2050`)],"derived/Fig3_order.csv")
dots<-melt(series,id.vars=c("outcome","position","location"),measure.vars=c("1990","2023","2050"),variable.name="year",value.name="rate")
cols<-c("1990"="#246583","2023"="#b27916","2050"="#b4413e")
sizes<-c("1990"=1.8,"2023"=2.6,"2050"=3.6)
offset<-c("1990"=-.15,"2023"=0,"2050"=.15)
dots[,y:=position+offset[as.character(year)]]
pieces<-lapply(outcomes,function(n){
 z<-series[outcome==n][order(position)]
 ggplot(dots[outcome==n],aes(rate,y,colour=year,size=year))+geom_hline(yintercept=seq(1,23,2),colour="#f2f4f4",linewidth=.30)+geom_point(alpha=.96)+
 scale_y_reverse(breaks=z$position,labels=z$location,expand=expansion(add=.65))+scale_colour_manual(values=cols,name="Year")+scale_size_manual(values=sizes,name="Year")+
 theme_minimal(base_size=10.5)+theme(panel.grid.major.y=element_blank(),panel.grid.minor=element_blank(),axis.text.y=element_text(size=8.7,colour="#25353e"),plot.title=element_text(face="bold",size=13))+labs(x="Rate per 100,000 adults",y=NULL,title=n)
})
three<-wrap_plots(pieces,ncol=2,guides="collect")+plot_annotation(title="Adult age-standardized COPD rates by location",subtitle="Each panel is ordered from the lowest to the highest 2050 reference rate, top to bottom.",caption="Historical estimates: 1990 and 2023. Conditional projections: 2050. Symbol size identifies the year.\nThe 23 locations shown meet the reporting rule. All 32 locations contribute to the study totals.",theme=theme(plot.title=element_text(size=17,face="bold"),plot.caption=element_text(hjust=0)))
three<-three & theme(legend.position="bottom")
export(three,3,13.5,13.4)

