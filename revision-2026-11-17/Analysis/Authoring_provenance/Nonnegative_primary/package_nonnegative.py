from pathlib import Path
import shutil,json,hashlib,csv
B=Path.cwd();P=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package';A=P/'Analysis';N=A/'Primary_nonnegative'
old=P/'Earlier_materials';old.mkdir(exist_ok=True)
keep={'current_document_validation.json','current_visual_review_record.json','CURRENT_SHA256SUMS.txt','先读我_非负系数主模型版.md'}
for p in list(P.iterdir()):
 if p.is_file() and p.name not in keep:shutil.move(str(p),str(old/p.name))
run=A/'RUN_ANALYSES.md'
if not (A/'ARCHIVED_RUN_ANALYSES.md').exists():shutil.copy2(run,A/'ARCHIVED_RUN_ANALYSES.md')
run.write_text('# Current analysis entry point\n\nThe current primary model is the nonnegative exposure boundary refit. Follow CURRENT_RUN_INSTRUCTIONS.md. ARCHIVED_RUN_ANALYSES.md describes earlier unrestricted specifications only. Do not run the earlier entry points as a replacement for the current analysis.\n',encoding='utf8')
src=N/'build_primary_outputs.R';s=src.read_text(encoding='utf8');s=s.replace("all<-readRDS('Exposure_constraint/predictions.rds')","all<-readRDS('Primary_nonnegative/predictions.rds')")
s=s.replace("ax[,percent_change:=100*(count/reference-1)]","ax[,difference:=count-reference];ax[,percent_change:=100*(count/reference-1)]")
src.write_text(s,encoding='utf8')
for name in ['all_benchmark_metrics.csv','horizon_scaled_errors.csv']:
 if not (N/name).exists():shutil.copy2(N/'Crossed_sensitivity'/name,N/name)
(A/'CURRENT_RUN_INSTRUCTIONS.md').write_text('''# Current nonnegative primary model

Run from this Analysis directory using R 4.3.3 and the recorded package versions. Eight PSOCK workers are used for refitting. Bundled processed inputs and numerical results permit review without rerunning. This is a deterministic boundary-refit algorithm, not a global constrained maximum likelihood optimization.

1. Rscript Primary_nonnegative/run_primary_assessment.R
2. Rscript Primary_nonnegative/build_primary_outputs.R
3. Rscript Primary_nonnegative/finalize_primary_outputs.R
4. Rscript Primary_nonnegative/extra_figures.R
5. Run Python Working/Supplement_32/code/figure2_insets.py

The first step reuses 218 per-batch caches only when input and source are unchanged. For a fresh fit, relocate the cache directory first. Do not mix caches from different specifications. The completed assessment retained 17,408 initial fits, all boundary refits and failures, and 1,862,656 rows across original/restricted versions. All 931,328 restricted forecast means and SEs matched the earlier candidate exactly. No test outcomes were used for per-series parameter fitting. The direction rule itself was adopted after earlier results were inspected.

Step 2 promotes current restricted predictions, recalculates reference/scenario summaries and regenerates plots with the same input paths. Population-support censoring is part of the current simulation code in Working/displays.R, Working/secondary.R and Working/sensitivities.R; it does not clip centers. Step 3 recomputes final-fit diagnostics, exact reproduction checks, matched comparisons and current Table 1 ranges. Raw_interval_diagnostics contains the uncensored exports saved before the support rule. The independent reproduce_raw_intervals.R recreates raw Table 1 simulations from the current model using the recorded seed; run before finalize_primary_outputs.R if replacing those raw exports.

Primary_nonnegative and Working/Table1_data.csv contain authoritative current numerical outputs. Submission_documents contains the six current Word documents; Figures contains the five current main PDFs. Current Tables S1–S18 are in the current supplementary appendix. Older numbered Working/S0*.csv/Supplement_32 table exports, Innovation, Review_followup, Long_horizon, Practical_validation, Exposure_constraint and the original selection directories retain earlier scopes or standalone candidate comparisons. They are not additional current primary tables. Exposure_constraint is also the independent archived candidate against which the refit is reproduced. Extra-exposure fits and public NHANES analyses retain their stated auxiliary specification; they have not all been refitted with the new direction rule.

The current primary model has five-, seven- and 13-year historical evaluations. Archived 20–27-year stress tests and interval updates do not validate this primary model. Ranges do not propagate all parameter, model-selection, GBD or future-input uncertainty and are not calibrated for 2050. No compatible national causal four-risk PAF, fully harmonized SSP path system or public DOI release has been established.

Authoring_provenance/Nonnegative_primary records workspace-specific document builders, polish, audit and render helpers. It is provenance, not a portable statistical entry point. The final Word documents contain no QA watermarks; internal evaluation renders are excluded from delivery.
''',encoding='utf8')
(P/'先读我_非负系数主模型版.md').write_text('''# 本轮非负系数主模型返修材料

当前版本采用您选定的真实重拟合方案：保留 ARIMAX 架构和协变量；暴露系数为负时固定为零，并按原选定 ARIMA 阶数重新拟合其他参数。未手动修改 RMSE，也未删除 ETS 或失败分层。请使用 Submission_documents 的六份文件和 Figures 的五个主图。Earlier_model_documents 和 Earlier_materials 是旧版存档。

## 已完成

- 重建全部4,352条序列，在2010、2016、2018、2023四个起点核对。931,328条受约束预测的均值和标准误与原候选结果完全复现。
- 同年、相同 SDI、人口和误差设定下，降低暴露不再使预测升高；系数为零时允许不变。暴露和 SDI 同时变化的情景不保证排序。这是方向假设，不是因果识别。
- 2050年参考死亡数2,487,207，比上一版2,418,682高约2.83%；DALYs36,318,142；患病数134,787,060；新发数10,722,415。
- 男性死亡数约124.70万、女性约124.03万。已删除“女性死亡数超过男性”的旧结论；共同年龄权重下的性别死亡差范围均跨零。
- 完整保留5、7、13年验证、ETS/ARIMA/漂移基准、逐层最终模型诊断及失败信息。未来模型48次漂移回退，其中28次源于边界重拟合失败。未来死亡模型355/1,088层暴露系数为零，不能解释为这些层已估计出暴露改善收益。
- 手稿、标红稿、返修信、Table 1、补充表S1–S18和补充图S1–S17均已同步。

## 仍需如实保留的问题

该调整没有使模型RMSE全面最低。与上一版相比，仅12组比较中的4组改善，五年四项均变差；七年ETS四项更好。保留主模型的依据是协变量条件情景用途和明确的方向假设，不能宣称预测准确性最优。

边界重拟合在韩国男性95岁以上层产生很大的未来标准误。未设支持界限时区域死亡数模拟上限达约4.378亿。当前对单层年度死亡率模拟抽样在100,000/100,000处作删限，再加总；中心值不变。此规则产生边界点质量，只保证不超人口，不修复分布或证明区间校准。原始诊断和处理后结果均保留。

国家四风险因果联合PAF及其绝对偏倚方向仍未识别。外部美国公共数据仅是两暴露、不同结局的方法例证。45个联合输入情景仍未构成完全一致的SSP体系。当前主模型的27年准确性和2050年区间校准没有被证明。完整公开版本和DOI仍待发布。请勿把本轮修改称为“所有要求已完美完成”或“必然接收”。

复现说明见 Analysis/CURRENT_RUN_INSTRUCTIONS.md。旧版结果和来源保留以便审阅，不应与当前主模型混用。未上传期刊系统或发布外部仓库。
''',encoding='utf8')
prov=A/'Authoring_provenance/Nonnegative_primary';prov.mkdir(parents=True,exist_ok=True)
for name in ['build_nonnegative_documents.py','polish_nonnegative.py','audit_nonnegative.py','render_nonnegative.py','package_nonnegative.py','bound_nonnegative_intervals.py']:
 if (B/'tmp'/name).exists():shutil.copy2(B/'tmp'/name,prov/name)
print('Current run instructions, author note and archived-scope labels written.')
