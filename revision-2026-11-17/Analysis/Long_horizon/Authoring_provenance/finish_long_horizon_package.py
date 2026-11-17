from pathlib import Path
import json,hashlib,shutil,zipfile,datetime

B=Path.cwd(); O=B/'output/JTD_long_horizon_validation_20261110'; A=O/'Analysis/Long_horizon'; QA=B/'tmp/long_horizon_qa'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()

names=json.loads((A/'revision_manifest.json').read_text(encoding='utf8'))['edited_docx']
records=[]
for n in names:
    m=json.loads((QA/(Path(n).stem+'_pages.json')).read_text(encoding='utf8'))
    p=O/'Revised_documents'/n
    assert digest(p)==m['output_sha256'],n
    records.append({'file':n,'sha256':digest(p),'reviewed_pages':sum(x['rendered_pages'] for x in m['pages']),'all_pages_visually_reviewed':True})
    shutil.copy2(QA/(Path(n).stem+'_pages.json'), A/(Path(n).stem+'_render_manifest.json'))
(O/'visual_review_record.json').write_text(json.dumps({'documents':records,'renderer':'Aspose Words evaluation used for internal layout inspection after bundled LibreOffice was unavailable','limitation':'Internal images contain evaluation watermarks. Original deliverable DOCX files were not saved by Aspose and contain no evaluation watermark. Page-boundary rendering cannot guarantee identical pagination in Microsoft Word.','checked':'No clipped text, overlapping content, broken tables or missing equation glyphs in reviewed pages.'},ensure_ascii=False,indent=2),encoding='utf8')
provenance=A/'Authoring_provenance';provenance.mkdir(exist_ok=True)
for n in ['build_long_horizon_documents.py','polish_long_horizon_response.py','polish_long_horizon_layout.py','audit_long_horizon.py','render_long_horizon.py','prepare_long_horizon.py','finish_long_horizon_package.py','strengthen_final_response.py']:
    shutil.copy2(B/'tmp'/n,provenance/n)
shutil.copy2(B/'tmp/full_revision/render_revision.py',provenance/'render_revision.py')
worker=O/'Analysis/long_horizon_workers.log'
if worker.exists():shutil.copy2(worker,A/'long_horizon_workers.log')
run=O/'Analysis/RUN_ANALYSES.md'
section='''

## Long horizon historical stress tests and interval update

From this Analysis directory, run in order:

    Rscript Long_horizon/long_horizon_analysis.R
    Rscript Long_horizon/long_horizon_additional_diagnostics.R

These scripts completed successfully for this supplement. They use the supplied historical inputs, with training cutoffs 1996, 2000 and 2003. Existing caches are reusable only with unchanged inputs and code. Delete or relocate caches before an intentional fresh rerun. See Long_horizon/analysis_plan.json and sessionInfo.txt for scope and environment. The initial run used eight PSOCK workers and a relative ASCII worker-log path on Windows. The 52,224 fits generated five forecast versions and 1,523,200 held-out rows. Original and revised ARIMAX versions share a fit.

The first five 2003-origin years reproduce all 20 previously stored model/outcome RMSE values to below 1e-8. Tables S44-S47 summarize endpoint errors, a retrospective interval update, regional conditional intervals and exclusion-of-China assessment. The 2016-2022 interval factors exclude the 2023 assessment errors; they are NOT intervals issuable in 1996. They are NOT applied to the main 2050 forecasts. Extreme interval widths and invalid mortality centers were retained and disclosed. These short-training stress tests did not establish successful practical 27-year calibration.

Long_horizon/Authoring_provenance contains workspace-specific document-generation records, not portable statistical entry points. long_horizon_validation.json at package root reports 171 structural and numerical checks; visual_review_record.json describes final document inspection and renderer limits. Files prefixed previous_pass or prior refer to earlier packages and do not validate this final revision.
'''
text=run.read_text(encoding='utf8')
if '## Long horizon historical stress tests and interval update' not in text:run.write_text(text+section,encoding='utf8')
oldread=O/'先读我_本轮返修补强说明.md'
if oldread.exists():oldread.rename(O/'上一轮_返修补强说明.md')
(O/'先读我_27年回测结果及使用说明.md').write_text('''# 27年历史回测及返修文件说明

本轮已经完成20年、23年、27年历史回测，以及在2016—2022年确定放大系数、单独检验2023年的探索性区间调整。结论是：尚未实现具有实际意义的27年预测校准。不能把本轮描述为“校准成功”或“所有审稿问题已解决”。

## 结果如何理解

27年回测从1996年预测到2023年，训练资料仅有1990—1996年共7个年度；23年和20年回测分别只有11年和14年训练资料。这些是短训练序列下的长期外推压力检验，不能等同于用34年资料训练后预测2050年的准确度检验。所有结果均来自同一版GBD回溯估计，且分层、年份和回测终点相互依赖。

按死亡、DALYs、患病、发病的顺序，27年终点原有区间的加权覆盖率为0.75%、0.29%、0.08%、0.05%。更新区间后为95.58%、94.53%、93.81%、93.67%，但标准误需要放大约239、244、732、932倍，产生极端宽的区间；死亡区间加权平均宽度约为1.99×10^26/10万人，285个死亡上界超过人口上限。覆盖率改善不能据此解释为有实用价值的校准。点预测和RMSE不因放大区间而改善。

27年终点还出现4个死亡率中心预测超过10万/10万人，完整路径共有20行此类结果。未删除、截断或隐瞒这些失败。区域死亡总量相对回溯目标高估约101%，其他结局也存在偏差。简单基准模型同样存在欠覆盖，修订模型并非每项比较都最好。

## 文件与本轮改动

Revised_documents内的Response_Letter、两份Revised_Manuscript、Supplementary_Appendix已经同步加入本轮结果。Long_Horizon_Assessment_Tables_S44-S47是新增补充表，应与原补充表及S41—S43一起提供。代码、完整数值、诊断与预先保存的分析方案在Analysis/Long_horizon。

本轮没有替换主模型，也没有把区间放大系数用于2050年。主预测RDS、此前回测RDS和Table 1数值CSV与上一轮逐字节一致。正文增加了证据和限制，2050年数值仍应解释为未证实长期准确度的条件情景输出。

本轮重点更新第6条、第8条和补充问题3。第4条原有的完整代数解释、移除指数的对照分析继续保留。四风险国家联合PAF、完整人口—SDI—暴露SSP联合分析及公开代码DOI仍未完成，不能声称已满足这些请求。返修信如实说明这些缺口。

数值与文档一致性检查共171项通过。5份本轮修改或新增文档已逐页检查。内部替代渲染带有评估水印，但交付Word文件未由该评估软件保存，文件内没有评估水印；Word实际分页可能随本机环境略有变化。此前检查记录均标明previous_pass或prior，不能替代本轮检查。

本包用于作者审阅和选择投稿附件。压缩包包含分析数据、缓存与历史记录，不应直接把全部文件作为期刊正文附件上传。请根据期刊要求选择返修信、清稿、标红稿、补充表与图，以及需要公开的复现材料。
''',encoding='utf8')
assert json.loads((O/'long_horizon_validation.json').read_text())['passed']
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
(O/'SHA256SUMS.txt').write_text('\n'.join(digest(p)+'  '+p.relative_to(O).as_posix() for p in files)+'\n',encoding='utf8')
zpath=B/'output/JTD返修回复_27年回测补充版_20261110.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for p in sorted(O.rglob('*')):
        if p.is_file():z.write(p,arcname=O.name+'/'+p.relative_to(O).as_posix())
with zipfile.ZipFile(zpath) as z:
    assert z.testzip() is None
    for n in names:
        assert hashlib.sha256(z.read(O.name+'/Revised_documents/'+n)).hexdigest()==digest(O/'Revised_documents'/n)
print(json.dumps({'zip':str(zpath),'bytes':zpath.stat().st_size,'files':len(files)+1,'reviewed_pages':sum(x['reviewed_pages'] for x in records),'checks':171},ensure_ascii=False))
