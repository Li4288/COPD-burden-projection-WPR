from pathlib import Path
import csv,hashlib,json,zipfile

O=Path(__file__).resolve().parent
def rows(name):
    return list(csv.DictReader((O/name).open(encoding='utf-8-sig',newline='')))
def val(x):return float(x)
def fmt(x,n=2):return f'{val(x):,.{n}f}'
labels={'Deaths':'死亡','DALYs':'DALYs','Prevalence':'患病','Incidence':'发病'}
order=['Deaths','DALYs','Prevalence','Incidence']
change=rows('RMSE_change_vs_current.csv')
bench=rows('all_benchmark_metrics.csv')
coef=rows('coefficient_weighted_summary.csv')
counts=rows('reference_counts_change_2050.csv')
directions=rows('scenario_direction_checks.csv')
contrasts=rows('scenario_contrasts_2050.csv')
checks=rows('checks.csv')
assert all(x['passed']=='TRUE' for x in checks)
plaus=rows('future_plausibility.csv')
summary={'n_series':4352,'training_cutoffs':[2010,2016,2018,2023],
         'constraint':'Exposure-index coefficient nonnegative through boundary refitting; SDI unconstrained',
         'checks_passed':len(checks),'future_invalid_centers':sum(int(x['invalid_centers']) for x in plaus if x['model']=='nonnegative_exposure'),
         'improved_rmse_comparisons':sum(val(x['change_pct'])<0 for x in change),
         'total_rmse_comparisons':len(change),
         'manuscript_replaced':False,
         'causal_identification':False,'validated_2050_calibration':False}
doc=['# 暴露系数非负约束的补充实验结果','',
'本次已经实际完成全量敏感性分析。结论只适用于拟合模型在其他条件固定时对暴露的响应；它不证明暴露的因果效应，不解决联合 PAF，也不建立2050年区间校准。原投稿材料未替换。','',
'## 实施方法','',
'保留原模型的结局变换、训练期协变量构建、ARIMA阶数、截距或漂移设定，以及末次训练创新调整。暴露指数系数非负时保留原拟合；系数为负时，将该项固定为零（等价于移除该项），重新估计同一ARIMA结构下的其余参数。边界拟合失败时使用明确的无暴露漂移回退模型。没有截断或手动改写原系数、预测值或RMSE。','',
'这是一项预先写明规则的边界重拟合敏感性，并非在全部受限ARIMA结构中求全局最优。由于早期验证结果已经看过，本轮仍属于探索性模型修改，不是新的独立确认性验证。','',
'全量包括4,352条序列、4个训练截止点，共17,408次原模型拟合；对负系数拟合进一步重估边界模型。2010、2016、2018截止点分别评估13年、7年、5年留出；2023截止点评估全部七种未来路径。所有原基准模型保留。','',
'## 暴露单独变化的方向','']
for o in order:
    d=next(x for x in directions if x['model']=='nonnegative_exposure' and x['outcome']==o and x['scenario']=='exposure_only_lower')
    c=next(x for x in coef if x['origin']=='2023' and x['model']=='nonnegative_exposure' and x['outcome']==o)
    doc.append(f'- {labels[o]}：降低暴露却升高预测的分层年份为 {d["higher_than_reference"]}/{d["n"]}；当前拟合中 {c["zero_n"]}/1,088 个暴露系数为零，覆盖对应人口权重的 {fmt(c["zero_population_pct"])}%。')
doc+=['','零系数意味着该分层不再对暴露情景产生响应。非负约束能保证不反向，却不保证模型仍有足够的暴露响应信息。对全部四个结局统一施加这一约束也是需要说明的假设，尤其患病率还受到生存、死亡和检出的影响。','',
'## 留出验证的预测误差','',
'下表为人口加权率RMSE；变化率相对当前修订ARIMAX。ETS基准予以保留，未以验证结果为理由删除。','',
'| 留出窗口 | 结局 | 当前ARIMAX | 非负约束候选 | RMSE变化 | ETS |','|---|---|---:|---:|---:|---:|']
for origin,window in [('2018','2019–2023 五年'),('2016','2017–2023 七年'),('2010','2011–2023 十三年')]:
    for o in order:
        r=next(x for x in change if x['origin']==origin and x['outcome']==o)
        e=next(x for x in bench if x['origin']==origin and x['outcome']==o and x['model']=='ets')
        doc.append(f'| {window} | {labels[o]} | {fmt(r["baseline"])} | {fmt(r["nonnegative_exposure"])} | {val(r["change_pct"]):+.1f}% | {fmt(e["wRMSE"])} |')
doc+=['',f'候选模型在12项结局与窗口比较中，有 {summary["improved_rmse_comparisons"]} 项RMSE低于当前ARIMAX。完整ARIMA、ETS、漂移及原版ARIMAX结果见 all_benchmark_metrics.csv。区间覆盖率见 holdout_metrics.csv；这些仍是条件模型区间。','',
'## 2050年主参考数量的变化','',
'数值以百万为单位，使用相同人口路径。','',
'| 范围 | 结局 | 当前ARIMAX | 非负约束候选 | 变化 |','|---|---|---:|---:|---:|']
for scope,label in [('32 locations','32地点'),('China','中国')]:
    for o in order:
        r=next(x for x in counts if x['scope']==scope and x['outcome']==o)
        doc.append(f'| {label} | {labels[o]} | {val(r["baseline"])/1e6:.3f} | {val(r["nonnegative_exposure"])/1e6:.3f} | {val(r["change_pct"]):+.1f}% |')
doc+=['','## 单独降低暴露与同时改变SDI','',
'SDI系数没有强加正负限制。必须将暴露单独降低与暴露降低且SDI加快的原组合情景分开解释。以下为32地点2050年相对各模型自身参考情景的数量差异。','',
'| 结局 | 当前模型仅降暴露 | 约束模型仅降暴露 | 约束模型降暴露并加快SDI |','|---|---:|---:|---:|']
for o in order:
    def ct(md,sc):return next(x for x in contrasts if x['scope']=='32 locations' and x['model']==md and x['outcome']==o and x['scenario']==sc)
    a,b,c=ct('baseline','exposure_only_lower'),ct('nonnegative_exposure','exposure_only_lower'),ct('nonnegative_exposure','lower_exposure')
    doc.append(f'| {labels[o]} | {val(a["change_pct"]):+.2f}% | {val(b["change_pct"]):+.2f}% | {val(c["change_pct"]):+.2f}% |')
failures=sum(int(x['boundary_failures']) for x in coef if x['model']=='nonnegative_exposure')
doc+=['','## 采用边界与结果检查','',
f'{len(checks)} 项数值检查通过，包括当前ARIMAX均值和标准误与归档结果逐行复现、暴露单独情景固定SDI、方向约束，以及情景差异与系数贡献的一致性。边界重拟合失败 {failures} 次，已保留并按计划回退；完整记录见 fit_diagnostics.csv。',
f'候选未来路径共有 {summary["future_invalid_centers"]} 个预测中心违反声明的物理边界，未裁剪或删除。分结局和路径结果见 future_plausibility.csv。','',
'这次实验解决的是指定模型的方向约束问题。它不能把生态回归变成因果模型，也不能保证RMSE最低。若采用该模型作为正文主模型，需要同步重做全部图表、分解、情景、区间及返修信；本轮没有自动覆盖原投稿文件。','',
'建议将其作为透明报告的模型结构敏感性。是否升级为主模型，应同时考虑验证误差、零系数造成的响应丢失及科学假设，不能只因情景方向更符合预期就选用。2050年的校准和国家联合PAF问题仍须分别处理。','']
(O/'实验结果与采用建议.md').write_text('\n'.join(doc),encoding='utf8')
(O/'evidence_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
files=sorted(p for p in O.iterdir() if p.is_file() and p.name not in {'SHA256SUMS.txt','workers.log','smoke_results.rds'})
(O/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in files),encoding='utf8')
target=O.parent/'JTD暴露方向约束_补充实验_20261112.zip'
assert not target.exists()
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files+[O/'SHA256SUMS.txt']:z.write(p,arcname=O.name+'/'+p.name)
with zipfile.ZipFile(target) as z:assert z.testzip() is None
print(json.dumps(summary,ensure_ascii=False,indent=2))
print(target)
