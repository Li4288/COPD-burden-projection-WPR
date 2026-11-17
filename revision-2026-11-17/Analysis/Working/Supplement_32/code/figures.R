Sys.setlocale("LC_CTYPE","English_United States.utf8");library(data.table);library(ggplot2);library(scales)
kit<-"../ARIMAX32_code";x<-readRDS(file.path(kit,"inputs/analysis_inputs_32.rds"));p<-readRDS("../pred.rds");w<-fread(file.path(kit,"inputs/WHO2001_adult_weights.csv"))
d<-copy(x$d);d[,outcome:=sub("DALYs .*","DALYs",measure)]
p[,rate:=exp(mu)];p[outcome=="Prevalence",rate:=plogis(mu)*1e5]
u<-merge(x$u[year>2023],d[year==2023 & outcome=="Deaths",.(location,sex,age,population)],by=c("location","sex","age"));u[,population:=population*growth]
f<-merge(p[origin==2023],u,by=c("location","age","sex","year"));f[,n:=rate*population/1e5]
hist<-d[,.(location,sex,age,year,outcome,n=Number,population,scenario="Historical")]
a<-rbind(hist,f[model=="risk4" & scenario=="reference",names(hist),with=FALSE])
dir.create("fig",showWarnings=FALSE);dir.create("tables",showWarnings=FALSE)
read<-function(f)fread(paste0("../",f,".csv"))
reg<-read("regional");loc<-read("country")
ord<-c("Deaths","DALYs","Prevalence","Incidence")
pal<-c(Historical="#333333",reference="#2774a5",lower_exposure="#328460",higher_exposure="#bc5249",covid_indicator="#926297")
labels<-c(Historical="GBD estimates",reference="Reference",lower_exposure="Lower exposure / faster SDI",higher_exposure="Higher exposure / slower SDI",covid_indicator="Period-indicator fit")
theme_set(theme_bw(base_size=12)+theme(panel.grid.minor=element_blank(),legend.position="bottom",strip.background=element_rect(fill="#eef2f3"),strip.text=element_text(size=10),plot.title=element_text(face="bold")))
save<-function(g,k,width=9,height=6){ggsave(paste0("fig/",k,".png"),g,width=width,height=height,dpi=200,bg="white",limitsize=FALSE)}
fac<-facet_wrap(~outcome,scales="free_y",ncol=2)
vline<-geom_vline(xintercept=2023.5,linetype=3,colour="grey50")
lineplot<-function(z,metric,ylab){ggplot(z,aes(year,.data[[metric]],colour=scenario))+geom_line(linewidth=.7)+vline+fac+scale_colour_manual(values=pal,labels=labels)+labs(x="Year",y=ylab,colour=NULL)}
reg[,millions:=count/1e6];reg[,outcome:=factor(outcome,ord)]
fig1<-lineplot(reg[scenario!="covid_indicator"],"millions","Count (millions)")
pi<-read("regional_PI");pi[,outcome:=factor(outcome,ord)]
fig1$layers<-append(list(geom_ribbon(data=pi,aes(x=year,ymin=lo/1e6,ymax=hi/1e6),inherit.aes=FALSE,fill="#bad1df",alpha=.65)),fig1$layers)
fig1<-fig1+labs(title="COPD burden across 32 Western Pacific locations",subtitle="Historical estimates through 2023 and conditional projections to 2050",caption="Shading: conditional 95% model interval for the reference path. Scenario labels describe joint inputs.")
ggsave("Fig.1.pdf",fig1,width=10,height=7);save(fig1,"Fig.1",10,7)
save(lineplot(reg[scenario %in% c("Historical","reference","covid_indicator")],"millions","Count (millions)"),"S01")
risklabels<-c(smoking="Smoking",shs="Secondhand smoke",ozone="Ambient ozone",occupation="Occupational exposure")
imp<-fread("derived/shap_importance.csv");imp[,risk:=factor(risk,rev(names(risklabels)),rev(risklabels))]
save(ggplot(imp,aes(mean_abs,risk))+geom_col(fill="#37779b")+facet_wrap(~outcome,scales="free_x")+labs(x="Mean absolute SHAP value (link scale)",y=NULL),"S03")
dots<-fread("derived/shap_display.csv");dots[,risk:=factor(risk,rev(names(risklabels)),rev(risklabels))]
set.seed(3221);save(ggplot(dots,aes(shap,risk,colour=value))+geom_vline(xintercept=0,colour="grey60")+geom_point(size=.48,alpha=.65,position=position_jitter(width=0,height=.23,seed=3221))+scale_colour_gradient(low="#2469aa",high="#bb4e4f",na.value="grey68",limits=c(0,100))+facet_wrap(~outcome,scales="free_x")+labs(x="SHAP value (link scale)",y=NULL,colour="SEV (0–100)"),"S04")
ck<-merge(p[origin==2018],d,by=c("location","age","sex","outcome","year"))
ck[,n:=rate*population/1e5]
ss<-function(z,by){b<-z[,.(n=sum(n),pop=sum(population)),by=c(by,"age")];merge(b,w,by="age")[,.(asr=sum(adult_weight*n/pop*1e5)),by=by]}
cv<-ss(ck,c("year","outcome","model"))
obs<-reg[year>=2010 & scenario=="Historical",.(year,outcome,model="GBD estimate",asr)]
cv<-rbind(cv,obs);save(ggplot(cv,aes(year,asr,colour=model))+geom_line()+geom_vline(xintercept=2018.5,linetype=3)+fac+labs(x="Year",y="Adult age-standardized rate per 100,000",colour=NULL),"S05")
# Symmetric decomposition over all six factor orders. Weights index joint cells.
decomp<-function(pop0,pop1,rate0,rate1){
 N<-c(sum(pop0),sum(pop1));pp<-list(pop0/N[1],pop1/N[2]);rr<-list(rate0,rate1)
 calc<-function(i)N[i[1]]*sum(pp[[i[2]]]*rr[[i[3]]])/1e5
 ans<-numeric(3)
 for(ord in list(1:3,c(1,3,2),c(2,1,3),c(2,3,1),c(3,1,2),3:1)){
  i<-rep(1,3);for(j in ord){old<-calc(i);i[j]<-2;ans[j]<-ans[j]+(calc(i)-old)/6}
 }
 stopifnot(abs(sum(ans)-(calc(rep(2,3))-calc(rep(1,3))))<.1)
 list(size=ans[1],composition=ans[2],rates=ans[3],net=sum(ans))
}
z<-f[year==2050 & model=="risk4"];base<-d[year==2023,.(location,sex,age,outcome,pop0=population,rate0=Rate)]
j<-merge(z,base,by=c("location","sex","age","outcome"))
temp<-j[,decomp(pop0,population,rate0,rate),by=.(outcome,scenario)]
sx<-dcast(z[scenario=="reference"],location+age+outcome~sex,value.var=c("population","rate"))
sx<-sx[,decomp(population_Male,population_Female,rate_Male,rate_Female),by=outcome];sx[,scenario:="Female minus male"]
dp<-function(t){t<-melt(t,id.vars=c("outcome","scenario"));ggplot(t,aes(value/1e6,variable,fill=scenario))+geom_col(position="dodge")+geom_vline(xintercept=0,linewidth=.3)+facet_wrap(~outcome,scales="free_x")+labs(x="Difference (millions)",y=NULL,fill=NULL)}
fwrite(temp,"derived/scenario_decomposition.csv");fwrite(sx,"derived/sex_decomposition.csv")
save(dp(sx)+theme(legend.position="none"),"S06");save(dp(temp)+scale_fill_manual(values=pal,labels=labels),"S07")
sd<-fread("derived/sdi_paths.csv");sd<-rbind(sd,x$sdi[,.(location,year,scenario="Historical",sdi)])
# Short display names only. Data files retain full GBD location names.
short<-function(l){l<-as.character(l);l[l=="Micronesia (Federated States of)"]<-"Micronesia (Fed. States)";l[l=="Lao People's Democratic Republic"]<-"Lao PDR";l}
sd[,loc:=short(location)]
save(ggplot(sd,aes(year,sdi,colour=scenario))+geom_line()+vline+facet_wrap(~loc,ncol=4)+scale_colour_manual(values=pal,labels=labels)+scale_x_continuous(breaks=c(1990,2023,2050))+labs(x="Year",y="SDI",colour=NULL),"S08",11,12)
save(lineplot(reg[scenario!="covid_indicator"],"asr","Adult age-standardized rate per 100,000"),"S09")
sc<-a[,.(millions=sum(n)/1e6),by=.(year,sex,outcome)]
save(ggplot(sc,aes(year,millions,colour=sex))+geom_line()+vline+fac+labs(x="Year",y="Count (millions)",colour=NULL),"S10")
cr<-a[year %in% c(1990,2023,2050),.(crude=sum(n)/sum(population)*1e5),by=.(location,outcome,year)]
small<-union(read("Table1_data")[outcome=="Deaths" & n23<20,location],c("Marshall Islands","Nauru","Palau","Tuvalu","Niue","Tokelau"))
fwrite(data.table(location=sort(small)),"derived/pooled_locations.csv")
cr<-cr[!location %in% small]
for(o in ord){zz<-cr[outcome==o];zz[,loc:=factor(short(location),levels=rev(zz[year==2050][order(crude),short(location)]))]
 save(ggplot(zz,aes(crude,loc,colour=factor(year)))+geom_point(size=2)+labs(title=o,x="Crude rate per 100,000 adults",y=NULL,colour="Year"),paste0("S11_",o),8,8)}
assoc<-merge(loc[scenario %in% c("Historical","reference") & year %in% c(2023,2050)],sd,by=c("location","scenario","year"))
assoc[,rho:=cor(asr,sdi,method="spearman"),by=.(outcome,year)]
fwrite(assoc[,.(location,outcome,year,asr,sdi,rho)],"derived/SDI_points.csv")
for(yr in c(2023,2050)){
 zz<-assoc[year==yr];zz[,panel:=paste0(outcome,"  (rho = ",sprintf("%.2f",rho),")")]
 save(ggplot(zz,aes(sdi,asr))+geom_point(colour="#377b99",size=2)+facet_wrap(~panel,scales="free_y")+labs(x="SDI",y="Adult age-standardized rate per 100,000"),if(yr==2023)"S12" else "S13")}
a[,age0:=as.integer(sub("[^0-9].*","",age))];a[,band:=cut(age0,c(15,45,65,75,Inf),right=FALSE,labels=c("15–44","45–64","65–74","75+"))]
a[location %in% small,location:="Pooled small locations"]
age17<-a[,.(count=sum(n)),by=.(location,outcome,year,age)]
fwrite(age17,"derived/location_age17_counts.csv.gz")
for(k in 14:16){
 key<-switch(as.character(k),"14"=character(),"15"="sex","16"="band");fields<-c("location","outcome","year",key)
 zz<-a[,.(count=sum(n)),by=fields];if(!length(key))zz[,group:="Total"] else setnames(zz,key,"group")
 fwrite(zz,paste0("derived/S",k,"_counts.csv.gz"))
 for(o in ord){z<-zz[outcome==o];z[,loc:=short(location)]
   g<-ggplot(z,aes(year,count,colour=group))+geom_line(linewidth=.55)+vline+facet_wrap(~loc,ncol=4,scales="free_y")+scale_x_continuous(breaks=c(1990,2023,2050))+scale_y_continuous(labels=label_number(scale_cut=cut_short_scale()))+labs(title=o,x="Year",y="Count",colour=NULL)
   if(k==14)g<-g+theme(legend.position="none")
   save(g,paste0("S",k,"_",o),11,13)
 }}

