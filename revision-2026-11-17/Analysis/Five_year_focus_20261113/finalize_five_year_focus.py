from pathlib import Path
import csv,json,hashlib,zipfile,shutil
B=Path.cwd();P=B/'output/JTD_ARIMAX_five_year_focus_20261113/Review_package';N=P/'Analysis/Five_year_focus_20261113';D=P/'Submission_documents';Q=B/'tmp/five_year_focus_qa'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
readme='''# ARIMAX返修材料 五年验证重点版 2026年11月13日

请将本包正文、回复信、主图、主表和附录配套使用。原始文件及上一版独立保留；不要与ETS主模型版本或旧污染敏感性表混用。

## 文件对应

- Submission_documents/Revised_Manuscript.docx：正文清稿。
- Submission_documents/Revised_Manuscript_marked.docx：保留上版红字标记，并标注本轮新增修改；正文和公式与清稿一致。
- Submission_documents/Response_Letter.docx：31条审稿意见及回复，审稿问题原文保留。
- Submission_documents/Table_1.docx：主表，数值与上一版相同。
- Submission_documents/Supplementary_Appendix.docx：补充方法及表S1–S18。
- Submission_documents/Supplementary_Figures_S1-S17.docx：补充图S1–S17，图S2已更新。
- Figures/Fig.1.pdf至Fig.5.pdf：五幅主图，与上一版相同。

## 本轮补强

1. 正文和回复重点展示1990–2018年训练、2019–2023年五年验证。七年、十三年验证和真实模型排名仍完整保留于表S1–S2。选择五年作为展示重点是在返修期间作出的，文中没有称其为预先设定的独立确认。
2. 保留非负暴露系数ARIMAX主模型。2050年参考中心值、所有既有主预测和RMSE均未修改。五年ARIMAX四项RMSE为16.79、196.88、233.98、16.06，均低于ARIMA与ETS；漂移模型死亡和DALY误差更低，因此不写“所有模型中最优”。保留ARIMAX的理由是直接比较暴露、SDI条件情景，同时承认其他协变量模型也可能胜任。
3. 补齐五年受限Foreman风格死亡比较及覆盖率，并重新复现三个起点的原始比较。五年死亡RMSE为19.23，ARIMAX为16.79；覆盖率分别80.58%和71.84%。它是内部、死亡结局、受限框架比较，不是完整官方GBD方法的外部验证。
4. 重新完成20,400次新增污染预测变量拟合，沿用主模型四风险指数的非负约束、ARIMA选择、回退和残差调整。新增污染项系数不受方向约束。表S11和图S2已统一为这一规则；旧无约束结果仍作为早期辅助分析归档。
5. 在相同25个地区，2050年四风险死亡参考为2,486,766；加PM2.5、家庭污染、两者后的变化分别约−5.8%、−30.6%、−22.0%。四个低SDI匹配地区的变化分别约−5.1%、−6.1%、−5.7%。这些是重拟合预测差异，不是边际因果贡献或联合PAF。
6. 方法明确：末次训练创新量是额外的经验水平调整，不属于反变换的必需步骤。报告的是反变换后的链接尺度中心，没有将其称为完整预测分布的均值。
7. 进一步区分五年历史误差、情景假设范围和2050概率区间；不把未校准的模拟范围当成可靠置信区间。性别重加权的条件范围也不用于判定显著性或等效。

## 仍需作者处理或接受的限制

- 国家四风险相关联合PAF与绝对归因偏差方向尚未识别，不能写成已完成。
- 无与主训练设计匹配的27年验证，也没有校准2050概率区间。2050保留为条件情景终点。
- SSP人口、SDI、暴露还不是完整、兼容的联合系统；23个地区为SSP人口，9个仍为UN人口。
- 中国源负担序列对香港、澳门的处理仍需核实。当前总量是32个选定地区的合计，不是完整WHO地区估计。
- 最新完整代码的公开tagged release与DOI尚未完成。本地归档及哈希核对不能替代公开发布。
- 患病率上升中发病、生存、诊断发现的份额尚无法从现有汇总数据分解。
- 请作者核对作者信息、资助、伦理、AI使用声明，以及文内称已完成的GATHER清单是否已准备为实际附件。

## 运行与核对

完整分析归档的Analysis/CURRENT_RUN_INSTRUCTIONS.md给出各层流程。Five_year_focus_20261113包含本轮脚本、全部拟合诊断、预测、Foreman复现、五年基准汇总、图S2源图和文档数字核对。主文档的内部渲染图不进入交付包。

此包用于作者复核；没有执行在线投稿、公开发布或发送邮件。不能保证审稿人不再追问。
'''
for name in ['先读我_ARIMAX返修整理版.md','交付核对记录.json','SHA256SUMS.txt']:
 p=P/name
 if p.exists():p.unlink()
(P/'先读我_五年验证重点版.md').write_text(readme,encoding='utf8')
audit=json.loads((N/'document_numeric_audit.json').read_text(encoding='utf8'));assert audit['passed']
qa=[]
for p in sorted(Q.glob('*/*_pages.json')):
 r=json.loads(p.read_text(encoding='utf8'));f=B/r['file'];assert sha(f)==r['output_sha256'];qa.append({'document':f.name,'pages':sum(x['rendered_pages'] for x in r['pages']),'sha256':sha(f)})
assert len(qa)==5,qa
record={'numeric_audit_passed':True,'documents_rendered':qa,'visual_review':'Latest rendered pages reviewed. Evaluation watermarks occur only in internal QA renders, not final DOCX files.','primary_forecasts_and_existing_scores_unchanged':True,'longer_window_results_retained':True,'new_added_predictor_fits':20400,'publication_and_submission_performed':False}
(P/'交付核对记录.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
for n in ['build_five_year_focus.py','polish_five_year_claims.py','normalize_five_layout.py','audit_five_year_focus.py','render_five_year_focus.py','finalize_five_year_focus.py']:
 shutil.copy2(B/'tmp'/n,N/n)
files=sorted(p for p in P.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
(P/'SHA256SUMS.txt').write_text('\n'.join(sha(p)+'  '+p.relative_to(P).as_posix() for p in files)+'\n',encoding='utf8')
targets=[(B/'output/JTD返修文档_五年验证重点版_20261113.zip',False),(B/'output/JTD返修材料及分析_五年验证重点版_20261113.zip',True)]
for target,full in targets:
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(P.rglob('*')):
   if not p.is_file():continue
   rel=p.relative_to(P)
   if not full and (rel.parts[0]=='Analysis' or p.name=='SHA256SUMS.txt'):continue
   z.write(p,'ARIMAX_Five_year_review_package/'+rel.as_posix())
 with zipfile.ZipFile(target) as z:assert z.testzip() is None
print(json.dumps({'packages':[{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for p,_ in targets],'rendered_documents':qa},ensure_ascii=False,indent=2))
