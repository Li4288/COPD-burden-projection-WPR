from pathlib import Path
import json,hashlib
import pandas as pd

ROOT=Path('output/JTD_model_selection_20261110')
scores=pd.read_csv(ROOT/'all_scores.csv')
selected=pd.read_csv(ROOT/'selected_models.csv')
ranking=pd.read_csv(ROOT/'selection_ranking.csv')
future=pd.read_csv(ROOT/'regional_2050_comparison.csv')
labels={
 'original':'Original ARIMAX','innovation_correction':'ARIMAX plus last innovation',
 'damped_covariates':'ARIMAX with damped covariates','recent15_arimax':'ARIMAX with 15-year window',
 'rw_covariates_drift':'ARIMAX 010 with drift','rw_covariates_no_drift':'ARIMAX 010 without drift',
 'ridge1_full':'Ridge differences lambda 1','ridge10_full':'Ridge differences lambda 10',
 'ridge100_full':'Ridge differences lambda 100','ridge1_recent15':'15-year ridge lambda 1',
 'ridge10_recent15':'15-year ridge lambda 10','ridge100_recent15':'15-year ridge lambda 100',
 'ensemble_original_drift':'Equal ARIMAX and drift ensemble','ensemble_ridge10_drift':'Equal ridge10 and drift ensemble',
 'arima':'ARIMA','ets':'ETS','drift':'Drift','sdi':'SDI-only ARIMAX'}
(ROOT/'model_labels.json').write_text(json.dumps(labels,indent=2),encoding='utf8')
final=scores[scores.origin==2018].copy()
summary=[]
for o in ['Deaths','DALYs','Prevalence','Incidence']:
 sub=final[final.outcome==o].set_index('model')
 chosen=selected[(selected.outcome==o)&(selected.scope=='covariate_candidates')].iloc[0].model
 allchosen=selected[(selected.outcome==o)&(selected.scope=='all_models')].iloc[0].model
 a={'outcome':o,'selected_covariate':chosen,'selected_all':allchosen}
 for m in ['original',chosen,'arima','ets','drift','sdi']:
  a[m]=float(sub.loc[m,'wRMSE'])
 a['improvement_from_original_pct']=100*(1-a[chosen]/a['original'])
 summary.append(a)
(ROOT/'evidence_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
pd.DataFrame(summary).to_csv(ROOT/'key_results.csv',index=False)
print(pd.DataFrame(summary).to_string(index=False))

paragraphs=['# 模型比较结论','本次已实际完成模型改进、训练期内选择和统一验证；不能把改进模型的结果冒充原模型的结果。']
paragraphs.extend(['## 训练末端创新校正的实际效果',
 '这是在新增计算前固定的诊断候选，仅使用训练末端创新。它在2019–2023四类结局上的人口加权RMSE都低于ARIMA和ETS，但未被更早开发窗口选中；漂移模型在死亡和DALYs上仍更好。地区聚类bootstrap中，校正方案相对ARIMA和ETS的误差比区间均包含1，不能宣称稳定或统计上明确的优势。',
 '| 结局 | 原模型 | 加训练创新校正 | ARIMA | ETS | 漂移 |',
 '|---|---:|---:|---:|---:|---:|'])
for o in ['Deaths','DALYs','Prevalence','Incidence']:
 a=final[final.outcome==o].set_index('model')
 paragraphs.append('| '+o+' | '+' | '.join(f'{a.loc[m,"wRMSE"]:.2f}' for m in ['original','innovation_correction','arima','ets','drift'])+' |')
for a in summary:
 o=a['outcome'];m=a['selected_covariate'];chosen=a[m]
 better=[labels[b] for b in ['arima','ets','drift','sdi'] if chosen<a[b]]
 worse=[labels[b] for b in ['arima','ets','drift','sdi'] if chosen>=a[b]]
 paragraphs.append(f'## {o}')
 paragraphs.append(f'开发窗口选出的协变量模型：{labels[m]}。2019–2023人口加权RMSE为{chosen:.2f}，原模型为{a["original"]:.2f}，变化为{a["improvement_from_original_pct"]:+.2f}%改善（负值表示变差）。ARIMA、ETS、漂移、SDI-only分别为{a["arima"]:.2f}、{a["ets"]:.2f}、{a["drift"]:.2f}、{a["sdi"]:.2f}。')
 paragraphs.append('最终窗口误差低于：'+('、'.join(better) or '无')+'；未低于：'+('、'.join(worse) or '无')+'。全体18模型在开发窗口选出的方案为'+labels[a['selected_all']]+'。')
paragraphs.extend(['## 如何用于回复审稿人',
 '已经补上：固定候选清单、三个早期开发窗口选择、同一32地区与权重的后续五年评价、全部候选结果、逐年误差、地区聚类bootstrap、逐地区留一分析及2050中心预测敏感性。原模型的完整2018起点预测已与存档逐条核对。',
 '原模型仅保留为暴露与SDI条件情景的参照；它不是因为“预测最好”而保留，也不是必须用于一般预测。开发选出的替代模型提供准确度导向的另一组预测，已在正文、附录及回复中命名并量化。若文章改为只追求预测精度，则应采用适合该目标且经过进一步验证的替代方案，并全套重做其情景、图表及不确定性；本版没有用替代模型的较低RMSE为原模型背书。',
 '后续五年评价窗口先前已被看过；本次属于探索性分析。Bootstrap区间是描述性的，不能排除GBD估计共同误差或时间依赖。未校准27年区间，不能因短期RMSE较低就说2050已验证。',
 '旧表S5显示的27地区优势不能直接应用到当前32地区版本，详见旧表S5核对说明。'])
(ROOT/'模型比较结论.md').write_text('\n\n'.join(paragraphs)+'\n',encoding='utf8')

# The earlier table and current table have different populations and model implementations.
audit='''# 旧表S5与当前验证的关系

旧 Supplementary Table S1-S10.docx 的S5主模型名称为 ARIMAX + residual ARIMA (0,1,0)。死亡、DALYs、患病、发病的人口加权RMSE分别为14.87、183.31、160.06、14.85，均低于该表的ARIMA和ETS。旧表S6列出27个地区。这些表格提供数值记录，不能单凭表格确认旧程序的每一个拟合步骤。

当前32地区的交付代码采用回归和一个ARIMA误差过程；早先重建说明明确写明程序不是原脚本逐行复制，且统一了数据、暴露外推和患病率变换。故不能把当前结果与旧表差异全部归因于地区增加，也不能把一个训练末端创新校正就称为旧作者程序的完整复现。

本次把“加上最后一个训练创新”作为明确命名的诊断候选。它仅使用训练信息；无论表现如何都保留结果。原主模型的2018起点预测另外与既有存档逐条比较，计算差异见original_reproduction_check.csv。

新增比较固定了18个候选、三个开发起点和一个2018评价起点，未根据最终结果反复增加候选。所有模型都使用32地区、同样的结局和人口权重，未挑选有利地区或更换指标。新模型即使优于原模型，也不能被写成“原模型已证明最优”。
'''
(ROOT/'旧表S5核对说明.md').write_text(audit,encoding='utf8')
