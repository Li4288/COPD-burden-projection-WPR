from pathlib import Path
import shutil,json,hashlib
from zipfile import ZipFile,ZIP_DEFLATED

B=Path.cwd();A=B/'output/JTD_model_selection_20261110'
OLD=B/'output/JTD_full_revision_20261110';OUT=B/'output/JTD_model_selection_revision_20261110'
for folder in ['Figures','Supporting_analysis']:
 shutil.copytree(OLD/folder,OUT/folder,dirs_exist_ok=True)
S=OUT/'Supporting_analysis';M=S/'Model_selection';M.mkdir(exist_ok=True)
for p in A.iterdir():
 if p.is_file():shutil.copy2(p,M/p.name)
C=M/'code';C.mkdir(exist_ok=True)
for p in (A/'code').glob('*'):
 if p.is_file():shutil.copy2(p,C/p.name)
for name in ['run_selection.R','project_selected.R','audit_selection.R']:
 p=C/name;s=p.read_text(encoding='utf8')
 s=s.replace("normalizePath('output/JTD_model_selection_20261110',winslash='/')","normalizePath('Model_selection',winslash='/')")
 s=s.replace("normalizePath('output/JTD_original_structure/ARIMAX32_code',winslash='/')","normalizePath('Dependence_analysis/study_inputs',winslash='/')")
 s=s.replace("'output/JTD_model_selection_20261110/code/run_selection.R'","'Model_selection/code/run_selection.R'")
 s=s.replace("ROOT<-'output/JTD_model_selection_20261110'","ROOT<-'Model_selection'")
 s=s.replace("'output/PAF_32locations_revision_20261110/forecast/forecasts_and_holdouts.rds'","'Dependence_analysis/forecast/forecasts_and_holdouts.rds'")
 p.write_text(s,encoding='utf8')
code_notes='''# Reproduce model selection

Run from Supporting_analysis using the R environment recorded in Model_selection/sessionInfo.txt:

    Rscript Model_selection/code/run_selection.R
    Rscript Model_selection/code/audit_selection.R
    Rscript Model_selection/code/project_selected.R

The fixed candidate list and selection rule are in analysis_plan_before_results.md. Earlier 2019–2023 results were known before this extension; it is exploratory. Inputs are supplied under Dependence_analysis/study_inputs. Forecast benchmarks and the original model share all locations, outcomes, weights and time windows. Candidate fitting uses training data only. No errors or strata were removed to improve ranking. The full calculation can take substantial time; the output RDS and all scores are included.

The two Python authoring scripts make_evidence.py and build_revision.py record how the working documents were produced, with original workspace paths. They are not required to reproduce the R analyses. Prior archives and previous audit results are retained as provenance. The new candidate point forecasts do not have calibrated 2050 prediction intervals.
'''
(M/'RUN_ANALYSIS.md').write_text(code_notes,encoding='utf8')
readme='''# 模型选择补充修订版

本版在完整修订稿的基础上新增公平的模型改进与选择分析，集中回应第8条及补充问题3。原文件未覆盖。Revised_documents包含完整返修信、手稿清稿及标红稿、更新附录、补充表S1–S22、S23–S30及新增S31–S35、主表1。Figures沿用原条件情景主图及补充图；新增模型比较图在Supporting_analysis/Model_selection。

新增比较使用32地区、4,352条年龄性别结局序列，比较18个模型在4个起点的5年预测，共1,566,720条记录。三个2018年及以前窗口用于选择，再评价2019–2023。全部候选、失败回退、加权与非加权指标、地区聚类bootstrap、逐地区留一敏感性及2050中心预测均保留。原模型逐条复现核对见original_reproduction_check.csv。旧表S5和当前32地区结果不能混用，见旧表S5核对说明.md。

主文中的原暴露指数模型定位为条件情景参照，不能根据改进模型的较低误差宣称原模型最优。开发窗口选出的预测方案单独命名，报告其准确度与2050中心预测。保留原模型的论证基于研究问题和模型敏感性证据，不以“预测最好”作为理由。请先看模型比较结论.md，再核对完整回复。

所有新比较均为探索性历史分析；2019–2023旧结果先前已被看过，不能写为事先注册或从未查看的独立验证。新模型中心预测没有已校准的2050区间，不应混用原模型区间。

国家四风险联合因果PAF、人口/SDI/全部风险一致的完整SSP路径、27年预测区间校准及公开代码DOI仍未补齐。本次没有把模型选择实验写成这些要求均已解决。

审稿回复使用章节与表号定位；如投稿系统强制要求页码行号，应以作者最终Word分页核对后填写，不应沿用旧版行号。
'''
(OUT/'先读我_模型选择修订说明.md').write_text(readme,encoding='utf8')
if (A/'模型比较结论.md').exists():shutil.copy2(A/'模型比较结论.md',OUT/'模型比较结论.md')
files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='file_manifest.json')
manifest=[{'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
(OUT/'file_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
archive=B/'output/JTD模型选择补强_完整修订版_20261110.zip'
with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
 for p in files+[OUT/'file_manifest.json']:z.write(p,p.relative_to(OUT).as_posix())
with ZipFile(archive) as z:
 assert z.testzip() is None
 assert all(hashlib.sha256(z.read(a['path'])).hexdigest()==a['sha256'] for a in manifest)
print('Verified',archive,len(files),'files',archive.stat().st_size,'bytes')
