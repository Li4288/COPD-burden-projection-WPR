from pathlib import Path
import shutil
P=Path('output/JTD_nonnegative_primary_revision_20261113/Review_package/Analysis');W=P/'Working';O=P/'Primary_nonnegative'
raw=O/'Raw_interval_diagnostics';raw.mkdir(exist_ok=True)
for name in ['Table1_data.csv','regional_PI.csv','dependence_and_sex_contrasts.csv']:
    shutil.copy2(W/name,raw/name)
changes={
'displays.R':("draws<-if(.BY$outcome=='Prevalence') plogis(zz)*1e5 else exp(zz)","draws<-if(.BY$outcome=='Prevalence') plogis(zz)*1e5 else exp(zz)\n# Censor simulated annual death rates at the population support; centers unchanged.\nif(.BY$outcome=='Deaths')draws<-pmin(draws,1e5)"),
'secondary.R':("draws<-if(z$outcome[1]=='Prevalence')1e5*plogis(sims) else exp(sims)","draws<-if(z$outcome[1]=='Prevalence')1e5*plogis(sims) else exp(sims)\nif(z$outcome[1]=='Deaths')draws<-pmin(draws,1e5)"),
'sensitivities.R':("draws<-z*se+mu;rates<-if(.BY$outcome=='Prevalence')plogis(draws)*1e5 else exp(draws)","draws<-z*se+mu;rates<-if(.BY$outcome=='Prevalence')plogis(draws)*1e5 else exp(draws)\n  if(.BY$outcome=='Deaths')rates<-pmin(rates,1e5)")}
for name,(a,b) in changes.items():
 p=W/name;s=p.read_text(encoding='utf8');assert s.count(a)==1; p.write_text(s.replace(a,b),encoding='utf8')
print('Raw interval outputs preserved; explicit population censoring added for death simulation draws only.')
