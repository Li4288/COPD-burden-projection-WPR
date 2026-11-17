from pathlib import Path
import shutil,json
B=Path.cwd();O=B/'output/JTD_adjusted_model_revision_20261110';AN=O/'Analysis';W=AN/'Working';A=B/'output/JTD_innovation_followup_20261110'
I=AN/'Innovation';I.mkdir(exist_ok=True);IN=AN/'Inputs';IN.mkdir(exist_ok=True);CODE=AN/'code';CODE.mkdir(exist_ok=True)
def cp(src,dst):dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
for p in A.iterdir():
 if p.is_file():cp(p,I/p.name)
cp(B/'tmp/run_innovation_followup.R',I/'run_innovation_followup_workspace_provenance.R')
cp(B/'output/PAF_32locations_revision_20261110/forecast/forecasts_and_holdouts.rds',IN/'canonical_forecasts_and_holdouts.rds')
cp(B/'output/JTD_robustness_20261109/alternative_predictions.rds',IN/'alternative_predictions.rds')
cp(B/'output/JTD_original_structure/Supplement_32/derived/validation.rds',IN/'original_auxiliary_validation.rds')
for n in ['projections_2050.csv','decomposition_across_models.csv','regional_trajectories.csv']:
 cp(B/'output/JTD_robustness_20261109'/n,IN/'Benchmarks'/n)
S=AN/'Original_selection';shutil.copytree(B/'output/JTD_model_selection_20261110',S,dirs_exist_ok=True,ignore=shutil.ignore_patterns('cache','future_cache','*.log','~$*'))
P=AN/'Original_review_analysis';shutil.copytree(B/'output/JTD_model_selection_revision_20261110/Supporting_analysis',P,dirs_exist_ok=True,ignore=shutil.ignore_patterns('Model_selection','*.log','~$*'))
mapping={
 "ROOT<-normalizePath('output',winslash='/');ROOT<-file.path(ROOT,'JTD_innovation_followup_20261110')":"ROOT<-normalizePath('Innovation',winslash='/')",
 "SRC<-normalizePath('output/JTD_original_structure/ARIMAX32_code',winslash='/')":"SRC<-normalizePath('Working/ARIMAX32_code',winslash='/')",
 "A<-normalizePath('output/JTD_innovation_followup_20261110',winslash='/')":"A<-normalizePath('Innovation',winslash='/')",
 "A<-'output/JTD_innovation_followup_20261110';W<-'output/JTD_adjusted_model_revision_20261110/Analysis/Working'":"A<-'Innovation';W<-'Working'",
 "file.path(B,'output/JTD_innovation_followup_20261110')":"file.path(B,'Innovation')",
 "file.path(B,'output/JTD_adjusted_model_revision_20261110/Analysis/Working')":"file.path(B,'Working')",
 "output/PAF_32locations_revision_20261110/forecast/forecasts_and_holdouts.rds":"Inputs/canonical_forecasts_and_holdouts.rds",
 "output/JTD_model_selection_20261110/all_scores.csv":"Original_selection/all_scores.csv",
 "output/JTD_robustness_20261109/alternative_predictions.rds":"Inputs/alternative_predictions.rds",
 "output/JTD_original_structure/Supplement_32/derived/validation.rds":"Inputs/original_auxiliary_validation.rds",
 "output/JTD_robustness_20261109/projections_2050.csv":"Inputs/Benchmarks/projections_2050.csv",
 "output/JTD_robustness_20261109/decomposition_across_models.csv":"Inputs/Benchmarks/decomposition_across_models.csv",
 "output/JTD_robustness_20261109/regional_trajectories.csv":"Inputs/Benchmarks/regional_trajectories.csv",
}
names=['run_innovation_followup.R','prepare_adjusted_analysis.R','adjust_sdi_ablation.R','summarize_adjusted.R','audit_adjusted_analysis.R']
for name in names:
 t=(B/'tmp'/name).read_text(encoding='utf8')
 for old,new in mapping.items():t=t.replace(old,new)
 assert 'output/' not in t,name
 (CODE/name).write_text(t,encoding='utf8')
prov=AN/'Authoring_provenance';prov.mkdir(exist_ok=True)
for n in ['build_adjusted_revision.py','final_adjusted_polish.py','audit_adjusted_documents.py','setup_adjusted_model.py','render_adjusted.py']:
 cp(B/'tmp'/n,prov/n)
(AN/'RUN_ANALYSES.md').write_text('''# Reproducing the revised model analysis

Use R 4.3.3 and the package versions in Working/sessionInfo.txt and Original_review_analysis/installed_R_packages.csv. Set the working directory to this Analysis folder. Install the listed dependencies separately. The supplied data and stored numerical outputs allow review without rerunning thousands of fits.

Run the following in order from Analysis (Rscript must be on PATH):

```
Rscript code/run_innovation_followup.R
Rscript code/prepare_adjusted_analysis.R
Rscript code/adjust_sdi_ablation.R
Rscript code/summarize_adjusted.R
Rscript code/audit_adjusted_analysis.R
```

The first three scripts refit many thousands of series and can take substantial time. They create their own compute caches; cached batches must be regenerated if inputs or code change. Original_selection/all_scores.csv supplies the already completed four-window candidate comparison, with its original selection plan, complete results and code retained. The full three-origin follow-up reproduces the stored unmodified reference means and SE before applying the final training innovation. Forecasts, diagnostics, conditional simulations, bootstrap metrics and adoption conditions are in Innovation. Working contains production summaries and plots; its original model-fitting code is preserved for provenance, so do not rerun its original fitting entry point as a substitute for the revised pipeline.

The plotting entry points run by prepare_adjusted_analysis.R generate the main numerical summaries and supplementary panels. To regenerate the custom final layouts for Figures 1–3, run code/main_maps_rates.R (Figures 1 and 3) and code/figure2_insets.py (Figure 2) from Working/Supplement_32; see the filenames and source paths in that folder. Figures 4–5 come from Working/displays.R. The packaged figure PDFs are the final reviewed exports. Python mapping needs pandas, geopandas, matplotlib and shapely; the Natural Earth boundary cache is supplied.

Original_review_analysis preserves the original unmodified dependence models, public NHANES two-exposure analysis and interval audit (Tables S23–S30). These are explicitly not the revised main model. Original_selection preserves all 18 candidate results (Tables S31–S35); the earlier development rule chose ETS overall and ridge within covariate candidates, not the subsequently adopted innovation adjustment. Authoring_provenance is a record of document creation in the original workspace, not a portable analysis entry point. Older supporting scripts may retain their original relative paths; their retained source inputs and results identify their provenance.

The portable follow-up R scripts were syntax-checked after relocating paths, and the packaged numerical audit was run. The full refitting pipeline had already completed successfully in the source workspace; it was not rerun solely for packaging. No public DOI release has been created.
''',encoding='utf8')
(O/'先读我_改进模型及返修说明.md').write_text('''# 改进模型与返修文件说明

本版已将加入“最后训练年一步预测创新项”的ARIMAX作为条件情景分析的主模型，并同步重算正文、Table 1、Figures 1–5、Supplementary Figures S1–S17及受影响的补充表。原文件和上一版压缩包均保留。

## 为什么更换

相同地点、年龄、性别、权重和预测目标下，改进方案在四个五年验证窗口的16项比较中改善14项；2011–2023的四项总体RMSE也均下降。所有未来情景中心值通过有限值、非负值及死亡/患病率人口上限检查。最后训练年的创新项只用训练数据计算，同一分层的全部未来年份和情景加同一个值。它是额外的经验性模型修改，不是修复ARIMA本身没有利用历史残差的错误。

2019–2023人口加权RMSE（每10万人）：死亡31.49→16.59；DALYs408.19→196.18；患病428.15→218.91；发病19.46→15.59。新模型四项均低于ARIMA和ETS，但漂移模型的死亡及DALYs误差仍略低。18个候选模型的原始开发窗口选择结果仍完整保留；新方案并非那个规则选出的优胜模型。此次更新属于探索性改进，不能称为从未接触过验证集的独立证实。

2050年区域参考情景：死亡2,418,682（较原模型−2.19%）；DALYs36,436,158（−1.91%）；患病135,321,868（+0.01%）；发病10,898,474（+0.44%）。总体负担增加、老年人承担多数负担的判断保留，但国家结果、性别差异、分解及区间已重算，应使用本版整套文件。

## 重点审稿问题如何加强

第4条：保留可编辑公式说明原变换的代数关系；对完整模型和SDI-only模型同时加各自的训练创新项，公平重做去除风险指数的比较，并报告不利结果。

第8条：补充原模型、改进模型、ARIMA、ETS、漂移及受限Foreman-style的误差与覆盖率；完整保留18候选比较、早期选择结果及描述性bootstrap。说明保留协变量模型用于条件暴露/SDI路径的目的，不宣称所有模型、所有时期最优。

补充问题3：增加13年验证，逐预测年及前5年/后8年结果，报告长期误差与覆盖不足；2050被界定为条件情景期限，短期RMSE降低不等于27年预测准确性获得验证。

## 文件使用

Revised_documents包含清洁稿、标红稿、逐条回复、方法附录、主表和补充表。Figures包含5张主图PDF与17项补充图的Word文件。Analysis包含数据、修订分析脚本、全部比较结果和原分析溯源，运行说明见Analysis/RUN_ANALYSES.md。

S1–S22为更新后的主分析；S23–S30保留并明确标记原未调整模型的依赖/区间分析及外部NHANES比较；S31–S35保留完整候选模型比较；S36–S40为此次改进方案后续验证。不要将S23–S35中的原模型数值误当成本版主结果。

## 仍需明确的限制

国家四风险因果联合PAF、完整一致的SSP人口–SDI–暴露联合路径、27年预测区间校准及带DOI的公开代码版本仍未完成。公开NHANES的两暴露实验仅为外部方法示例，不能替代中国或PNG的因果PAF。各项模型区间覆盖仍低于95%，不能将条件区间写成完整不确定性区间。

提交前请在最终使用的Word软件中确认页码/行号、作者信息、期刊格式和参考文献；本回复用章节及表图定位，没有虚构新行号。原审稿问题中的旧行号按原文保留。当前版本提高了模型选择回复的证据完整性，不能保证所有审稿要求被完全满足或保证接收。
''',encoding='utf8')
print('Packaged',sum(p.is_file() for p in AN.rglob('*')),'analysis files')
