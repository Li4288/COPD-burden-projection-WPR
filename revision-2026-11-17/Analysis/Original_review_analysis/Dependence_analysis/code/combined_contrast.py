from pathlib import Path
import pandas as pd
p=Path(__file__).resolve().parents[1]/'external_PAF'
pt=pd.read_csv(p/'point_estimates.csv');be=pd.read_csv(p/'bootstrap_estimates.csv')
def calc(df,keys):
 a=df[(df.interaction==False)&(df.metric=='paf_independent')][keys+['value']].rename(columns={'value':'ind_no_product'})
 b=df[(df.interaction==True)&(df.metric=='paf_dependent')][keys+['value']].rename(columns={'value':'dep_product'})
 z=a.merge(b,on=keys)
 obs=df[(df.interaction==False)&(df.metric=='observed_prevalence')][keys+['value']].rename(columns={'value':'observed'})
 z=z.merge(obs,on=keys);z['combined_paf_difference_pp']=100*(z.ind_no_product-z.dep_product)
 z['combined_fixed_burden_difference_per100k']=100000*z.observed*(z.ind_no_product-z.dep_product)
 return z
ps=calc(pt,['analysis']);bs=calc(be,['analysis','replicate'])
bs.to_csv(p/'combined_contrast_bootstrap.csv',index=False)
rows=[]
for _,r in ps.iterrows():
 b=bs[bs.analysis==r.analysis]
 for m in ['combined_paf_difference_pp','combined_fixed_burden_difference_per100k']:
  rows.append(dict(analysis=r.analysis,metric=m,value=r[m],lower=b[m].quantile(.025),upper=b[m].quantile(.975),successful_replicates=len(b)))
pd.DataFrame(rows).to_csv(p/'combined_dependence_interaction_contrast.csv',index=False)
print('Paired combined contrasts complete')
