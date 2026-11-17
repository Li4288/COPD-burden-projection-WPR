from pathlib import Path
import json,csv,hashlib,shutil,zipfile

B=Path.cwd();O=B/'output/JTD_practical_validation_20261112';A=O/'Analysis/Practical_validation';Q=B/'tmp/practical_qa'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()
names=json.loads((A/'revision_manifest.json').read_text())['edited_docx'];records=[]
for n in names:
    p=O/'Revised_documents'/n;m=json.loads((Q/(p.stem+'_pages.json')).read_text(encoding='utf8'))
    assert digest(p)==m['output_sha256'],n
    records.append({'file':n,'sha256':digest(p),'reviewed_pages':sum(x['rendered_pages'] for x in m['pages']),'all_pages_visually_reviewed':True})
    shutil.copy2(Q/(p.stem+'_pages.json'),A/(p.stem+'_render_manifest.json'))
assert sum(x['reviewed_pages'] for x in records)==104
(O/'visual_review_record.json').write_text(json.dumps({'documents':records,'renderer':'Aspose Words evaluation used only for internal inspection after bundled LibreOffice failed in the preceding pass','limitation':'Evaluation watermarks appear in internal page images only. Delivered DOCX files were authored with python-docx and were never saved by Aspose. Paragraph-boundary rendering does not guarantee identical pagination in Microsoft Word.','checked':'All 104 pages reviewed; text, tables and native equations were legible without clipping or overlap.'},ensure_ascii=False,indent=2),encoding='utf8')
prov=A/'Authoring_provenance';prov.mkdir(exist_ok=True)
for n in ['prepare_practical_validation.py','build_practical_documents.py','finalize_practical_edits.py','polish_practical_tables.py','audit_practical.py','render_practical.py','verify_practical_outputs.R','finish_practical_package.py','strengthen_final_response.py']:
    shutil.copy2(B/'tmp'/n,prov/n)
shutil.copy2(B/'tmp/full_revision/render_revision.py',prov/'render_revision.py')
shutil.copy2(B/'tmp/verify_practical_outputs.R',A/'verify_practical_outputs.R')
log=O/'Analysis/practical_validation_workers.log'
if log.exists():shutil.copy2(log,A/log.name)
run=O/'Analysis/RUN_ANALYSES.md';s=run.read_text(encoding='utf8')
s=s.replace('long_horizon_validation.json at package root reports 171 structural and numerical checks; visual_review_record.json describes final document inspection and renderer limits.','previous_long_horizon_long_horizon_validation.json at package root preserves the 171 checks from the previous package. The current practical_validation.json and visual_review_record.json describe this revision.')
s+='''

## Seven year forecasts and intervals from earlier errors

From this Analysis directory, run:

    Rscript Practical_validation/practical_validation.R
    Rscript Practical_validation/verify_practical_outputs.R

The first script uses local packaged inputs by default. An optional first argument overrides the input Analysis directory. The original computation completed 52,224 fits with 456,960 held-out predictions across 2002, 2009 and 2016 origins. Each has seven held-out years. The original and revised ARIMAX versions share a fit; ARIMA, ETS and drift supply the other three fits per series and origin. Computation is deterministic and uses R 4.3.3 and the packages recorded in Practical_validation/sessionInfo.txt. Stored results, 218 fit batches, diagnostics, analysis plan, and all prior-error quantiles are supplied.

Existing caches are valid only for unchanged inputs and fitting rules. Relocate caches before a deliberate fresh refit after any substantive code or input change. Only the default input path and its comment were changed for portability after the completed computation; the model and numerical results were unchanged. The portable script was parsed successfully. The second script rechecks the saved predictions and recomputes all 280 error-quantile pairs and the revised-model 2017-2023 pooled metrics; all 296 checks passed.

The 2016-origin intervals use only forecast errors from complete 2002-2009 and 2009-2016 holdouts. Within model, outcome and horizon, calibration origins have equal total weight and strata receive historical population weights. Signed linked-scale 2.5th/97.5th percentiles construct rate intervals that retain the forecast center. Physical support is applied to bounds, with raw bounds retained and centers never clipped or omitted. No revised-model bound changed under this rule in 2017-2023. Assessments report coverage, width, interval score, model errors, locations, and exclusion of China with global quantiles held fixed.

Tables S48-S50 summarize these results. This exploratory historical exercise improves some interval diagnostics; it does not validate nominal coverage at every horizon or location. ETS has lower revised-model RMSE for all four outcomes in 2017-2023, and year-7 mortality interval score worsens. None of the new intervals is applied to the 2050 main figures or Table 1, and no 2030 future refit was executed. The unexecuted future-refit proposal is retained only under Authoring_provenance with a not_executed prefix. Do not run workspace-specific authoring scripts as portable statistical entry points.

The package preserves the existing structure and 2050 conditional scenario endpoint. Main future and earlier holdout RDS files and Table1_data.csv are byte-identical to the preceding package. practical_validation.json at package root gives 202 document and numerical consistency checks; all passed. Earlier checks and Chinese notes carry previous/prior prefixes and describe earlier revisions.
'''
run.write_text(s,encoding='utf8')
(O/'先读我_验证补强版说明.md').write_text('''# 本轮验证补强与文件使用说明

本轮按“尽量保留现有结构，补强验证与结论边界”修改。文章结构、2050年情景终点和上一版主预测数值保留。新增证据加强了回复的透明度，但尚未证明27年预测可靠，也不能称所有审稿要求已满足。

## 本轮完成的内容

新增2002、2009、2016三个训练截止点的七年回测，覆盖32个地点、两性、17个年龄组和四个结局，完成52,224次拟合、456,960行留出预测。原ARIMAX、修订ARIMAX、ARIMA、ETS、漂移基准的结果全部保留，没有按成绩删去模型或分层。

新增历史误差区间。2016年发出的预测仅使用此前已完整结束的2002—2009和2009—2016回测误差构造区间，没有使用2017—2023年的验证误差。按模型、结局和预测步长分别计算带人口权重的误差分位数；各历史起点权重相同。点预测与RMSE保持不变。

按死亡、DALYs、患病、发病顺序，2017—2023年总体加权覆盖率从73.31%、76.95%、62.39%、56.78%提高到93.22%、94.25%、91.31%、94.37%。平均区间宽度从15.27、240.19、238.83、17.35增加到30.73、385.37、464.86、54.60，单位均为每10万人。综合宽度和漏覆盖的区间评分分别改善32.3%、50.1%、64.9%、57.0%。

但第7年单独评估的覆盖率仍只有81.55%、86.64%、92.45%、93.85%；死亡区间评分从59.74变差为65.44。去除中国后的患病覆盖率只有85.17%。总体改善不代表每一年或每个地点都校准成功。

模型排序也随窗口变化。原2019—2023年五年窗口中，修订模型四项RMSE均低于ARIMA和ETS；漂移基准的死亡及DALYs误差更低。新增2017—2023年七年窗口中，ETS四项RMSE均低于修订模型。因此，将修订ARIMAX保留为暴露与SDI条件情景比较的共同参考，不能写成普遍最优模型。

## 文档如何使用

Revised_documents中已同步更新返修信、正文清稿、正文标红稿和补充方法，新增Seven_Year_Validation_Tables_S48-S50。新增表须与原S1—S40、S41—S43、S44—S47一起提供。表S50分两页列示全部四个结局并重复表头，没有删行。

本轮重点修改第6条、第8条和补充问题3；第4条的完整代数说明和移除指数的匹配对照继续保留。返修信先感谢审稿人，再说明已完成的分析、结果和对应位置。

新分析在Analysis/Practical_validation中，包含可移植R脚本、分析方案、全预测结果、原始与调整区间、分位数、逐地点指标、拟合诊断和环境记录。Analysis/RUN_ANALYSES.md给出运行步骤。未来主预测、此前主回测RDS和Table1_data.csv与上一版逐字节一致；新七年区间未套用到2050年。

## 尚未解决的实质问题

没有与主模型相同的34年训练资料再加27年验证资料，不能从现有34年资料验证同等设计的27年准确性。此前20—27年回测只有7—14个训练年度，是短训练条件下的长期压力检验，其失败结果保留。

国家四风险联合PAF及其绝对归因偏差、人口—SDI—暴露完全一致的SSP联合分析、公开带DOI的修订代码归档仍未完成。现有生态相关性、预测交互项及美国公开数据示例不能替代目标国家的四风险因果PAF。私人数据并非原则上必需，但需要兼容的联合暴露分布和风险、交互及中介假设。

本轮202项文档与数值一致性检查、296项独立存储结果复核以及6项分析管线检查全部通过。五份修改或新增文档共104页完成内部可视检查。内部替代渲染图片含评估水印，但交付Word从未由评估软件保存，文件内没有评估水印；Microsoft Word实际分页可能随环境变化。

压缩包是作者审阅与复现工作包，包含代码、缓存及历史记录。投稿时根据期刊要求选择清稿、标红稿、返修信及补充图表，不要将整个工作包直接当作期刊正文附件上传。
''',encoding='utf8')
validation=json.loads((O/'practical_validation.json').read_text());assert validation['passed'] and validation['count']==202
ind=list(csv.DictReader((A/'independent_output_checks.csv').open(encoding='utf8')));assert len(ind)==296 and all(x['passed']=='TRUE' for x in ind)
(O/'revision_narrative.json').write_text(json.dumps({'user_preference':'Preserve structure and 2050 endpoint; strengthen validation and interpretation limits','main_outputs_unchanged':True,'new_fits':52224,'new_prediction_rows':456960,'new_tables':['S48','S49','S50'],'document_numeric_checks':202,'independent_stored_result_checks':296,'reviewed_pages':104,'unresolved':['27-year calibration','target-country four-risk causal joint PAF','fully harmonized SSP analysis','public revised-code DOI']},ensure_ascii=False,indent=2),encoding='utf8')
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
(O/'SHA256SUMS.txt').write_text('\n'.join(digest(p)+'  '+p.relative_to(O).as_posix() for p in files)+'\n',encoding='utf8')
zpath=B/'output/JTD返修回复_验证补强版_20261112.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for p in sorted(O.rglob('*')):
        if p.is_file():z.write(p,arcname=O.name+'/'+p.relative_to(O).as_posix())
with zipfile.ZipFile(zpath) as z:
    assert z.testzip() is None
    for n in names:assert hashlib.sha256(z.read(O.name+'/Revised_documents/'+n)).hexdigest()==digest(O/'Revised_documents'/n)
print(json.dumps({'zip':str(zpath),'bytes':zpath.stat().st_size,'files':len(files)+1,'reviewed_pages':104,'document_checks':202,'independent_checks':296},ensure_ascii=False))
