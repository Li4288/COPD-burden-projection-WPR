from pathlib import Path
import csv,json,re,hashlib,zipfile,shutil
from PIL import Image
B=Path.cwd();P=B/'output/JTD_ARIMAX_restored_revision_20261113/Review_package';N=P/'Analysis/Restoration_20261113';D=P/'Submission_documents'
readme='''# ARIMAX 返修材料整理版 2026年11月13日

本包恢复此前采用的非负暴露系数 ARIMAX 主模型，保留四种风险因素、SDI 和 2050 年条件情景结构。请以本包中的文档及图表配套使用，避免与 ETS 主模型、2030 年为主体的旧版本混用。

## 文档对应

- Submission_documents/Revised_Manuscript.docx：正文清稿。
- Submission_documents/Revised_Manuscript_marked.docx：相对此前非负 ARIMAX 版的红字修订稿；两稿文字与公式一致。
- Submission_documents/Response_Letter.docx：31 条审稿意见及逐条回复，问题原文保留。
- Submission_documents/Table_1.docx：主表，共 132 行，2050 年显示条件中心值。
- Submission_documents/Supplementary_Appendix.docx：补充方法、表 S1–S18。
- Submission_documents/Supplementary_Figures_S1-S17.docx：补充图 S1–S17，部分编号包含多页分面。
- Figures/Fig.1.pdf 至 Fig.5.pdf：五幅主图。

## 本次整理的实质内容

1. ARIMAX 的主预测中心值没有改变。2050 年参考情景死亡约 248.72 万、DALYs 约 3631.81 万年、现患病例约 1.348 亿、新发病例约 1072.24 万。
2. 模型选择的主回复重点说明五年验证与条件情景目的。五年验证中 ARIMAX 的四项 RMSE 均低于 ARIMA、ETS；漂移基准在其中两项更好。七年和十三年验证及其真实模型排名完整保留在表 S1–S2，正文保留必要的结果说明。所有 RMSE 未修改。
3. 不把 ARIMAX 写成所有窗口、所有基准中最优。主模型用于纳入风险暴露和 SDI 路径，情景差异不解释为已识别的因果干预效果。
4. 旧版污染敏感性同时比较了不同系数约束。本版表 S11 和图 S2 改用同一 unrestricted 拟合规则下的四风险对照与新增污染预测变量，独立于非负主模型。25 个匹配地区的四风险死亡对照为 2,418,246；加环境颗粒物、家庭空气污染、两者后的相对变化分别为 -6.0%、-28.3%、-27.1%。这些是重拟合预测差异，不能当作因果归因负担。
5. 原 2050 年模拟区间有欠覆盖和死亡上尾不稳定的问题。因此摘要、主表、主图1显示中心值和情景路径，未校准区间仅作为附录诊断披露。没有宣称建立了 2050 年区间校准。
6. 补充了同目标的 2016 年训练起点 Foreman 风格内部死亡比较，RMSE 为 30.46、覆盖率 83.55%；它是受限框架，不能标作完整官方 GBD 方法的外部验证。
7. 地理范围统一为“32 个选定地区”，避免将其称为完整 WHO 区域覆盖。

## 作者提交前仍需核实

- 本版没有解决国家四风险联合 PAF、绝对归因偏差方向或完整 harmonized SSP 联合路径的识别问题；回复中说明了数据与假设的限制。
- 中国源负担序列对香港及澳门的具体处理仍需核实；人口边界敏感性不能代替源数据边界确认。
- 最新完整代码的公开 tagged release 和 DOI 仍未建立。不要在投稿系统中把本地归档当作已完成的公开发布。
- 请核对作者、资助、伦理和 AI 使用声明以及期刊要求的清单。此包未执行在线投稿、公开发布或发送邮件。

## 分析与核对

完整归档包中 Analysis 保留原始处理后输入、主预测、拟合诊断、全部基准、失败与回退记录和早期辅助分析。CURRENT_RUN_INSTRUCTIONS.md 说明主模型流程与本次展示更新。Restoration_20261113/document_numeric_audit.json 记录数字与文档一致性核对；内部渲染水印和 QA 中间文件不进入交付文档。
'''
(P/'先读我_ARIMAX返修整理版.md').write_text(readme,encoding='utf8')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
qa=[]
for p in sorted((B/'tmp/arimax_restored_qa').glob('*/*_pages.json')):
 r=json.loads(p.read_text(encoding='utf8'));qa.append({'document':Path(r['file']).name,'pages':sum(x['rendered_pages'] for x in r['pages']),'sha256':sha(Path(r['file']))})
assert len(qa)==6,qa
audit=json.loads((N/'document_numeric_audit.json').read_text(encoding='utf8'));assert audit['passed']
visual={'documents':qa,'visual_review':'All rendered pages reviewed; QA evaluation watermarks are confined to internal renders.','main_figures':5,'primary_forecasts_and_benchmark_scores_unchanged':True}
(P/'交付核对记录.json').write_text(json.dumps(visual,ensure_ascii=False,indent=2),encoding='utf8')
files=sorted(p for p in P.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
(P/'SHA256SUMS.txt').write_text('\n'.join(sha(p)+'  '+p.relative_to(P).as_posix() for p in files)+'\n',encoding='utf8')

slim=B/'output/JTD返修文档_ARIMAX整理版_20261113.zip';full=B/'output/JTD返修材料及分析_ARIMAX整理版_20261113.zip'
for target,include_analysis in [(slim,False),(full,True)]:
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(P.rglob('*')):
   if not p.is_file():continue
   rel=p.relative_to(P)
   if not include_analysis and (rel.parts[0]=='Analysis' or p.name=='SHA256SUMS.txt'):continue
   z.write(p,'ARIMAX_Review_package/'+rel.as_posix())
 with zipfile.ZipFile(target) as z:assert z.testzip() is None
print(json.dumps({'packages':[{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for p in [slim,full]],'rendered_documents':qa},ensure_ascii=False,indent=2))
