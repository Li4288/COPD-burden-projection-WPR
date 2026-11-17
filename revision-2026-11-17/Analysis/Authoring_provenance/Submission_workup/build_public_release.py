from pathlib import Path
import shutil,json,csv,hashlib,re,zipfile,importlib.metadata as M
B=Path('output/JTD_submission_workup_20261112');A=B/'Review_package/Analysis';R=B/'Code_release_v2.0.0-rc1';R.mkdir(exist_ok=True)
skip={'Authoring_provenance','cache','covid_cache','sdi_cache','__pycache__','renderdeps'}
files=[]
for p in A.rglob('*'):
    if not p.is_file() or any(s in skip for s in p.relative_to(A).parts):continue
    rel=p.relative_to(A)
    # Statistical source; document authoring and workspace logs stay in the review archive.
    if p.suffix.lower() in {'.r','.py'} and not any(s in str(rel).lower() for s in ['documents.py','document_','build_doc','authoring','not_executed']):
        dest=R/'Analysis'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);files.append(rel.as_posix())
for p in A.rglob('*'):
    if p.is_file() and (p.name in {'sessionInfo.txt','installed_R_packages.csv','analysis_plan.json','analysis_plan_before_results.md','analysis_plan.md','RUN_ANALYSES.md'}):
        if any(s in skip for s in p.relative_to(A).parts):continue
        dest=R/'Analysis'/p.relative_to(A);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
shutil.copy2(B/'Source_search/repository_LICENSE',R/'LICENSE')
# This is a code-only archive: the manifest identifies external inputs and stored results.
manifest=[]
for p in A.rglob('*'):
    if not p.is_file() or any(s in skip for s in p.relative_to(A).parts):continue
    if p.suffix.lower() in {'.rds','.csv','.gz','.rda','.rdata','.gpkg','.shp','.shx','.dbf','.prj'}:
        manifest.append({'path':p.relative_to(A).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(R/'external_inputs_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
(R/'source_manifest.json').write_text(json.dumps({'version':'v2.0.0-rc1','status':'local release candidate; not published; no DOI assigned','source_repository_commit':'fa25bc61457d63b4e4c39de126be8785498b39cc','source_scripts':files,'public_data_files_included':False},indent=2),encoding='utf8')
(R/'CITATION.cff').write_text('''cff-version: 1.2.0
message: "Cite the published software DOI after this release candidate has been archived."
type: software
title: "COPD burden projection in the Western Pacific Region revised analysis"
version: "2.0.0-rc1"
authors:
  - name: "Li4288"
repository-code: "https://github.com/Li4288/COPD-burden-projection-WPR"
license: MIT
''',encoding='utf8')
(R/'.zenodo.json').write_text(json.dumps({'title':'COPD burden projection in the Western Pacific Region revised analysis','upload_type':'software','description':'Code for the revised conditional COPD projections, model comparisons, dependence sensitivities, horizon stress tests and crossed population-SDI-exposure sensitivities. This candidate has not been published. GBD input data and author review files are excluded.','creators':[{'name':'Li4288'}],'license':'mit','version':'2.0.0-rc1','keywords':['COPD','conditional projections','GBD','ARIMAX','Western Pacific']},ensure_ascii=False,indent=2),encoding='utf8')
(R/'.gitignore').write_text('work/\n*.log\n__pycache__/\n.Rhistory\n.RData\n',encoding='utf8')
(R/'CHANGELOG.md').write_text('''# Revised analysis release candidate

This local candidate adds the final innovation-adjusted ARIMAX specification, all-model comparisons, index-removal checks, public-data dependence examples, uncertainty audits, long-horizon stress tests, seven-year prior-error intervals and crossed population–SDI–exposure sensitivities. Unfavorable results are retained in the separate review archive.

The prior public repository was read at commit fa25bc61457d63b4e4c39de126be8785498b39cc on 2026-11-12. It had six root files and no GitHub release. This archive has not been pushed, tagged on GitHub or assigned a DOI. Do not cite it as an existing public release.
''',encoding='utf8')
(R/'DATA_AVAILABILITY.md').write_text('''# Data and provenance

This public-code candidate excludes all source data, processed input RDS files, stored forecasts, article documents and source search logs. The existing repository MIT license is retained for code; it does not license third-party data.

The processed data and stored results used for review are listed by path, size and SHA-256 in external_inputs_manifest.json. These are external dependencies, not files contained in the code archive. Supply the matching Analysis directory from the author review package to reproduce the checked steps. Source-data assembly from newly downloaded exports may produce different files; the manuscript uses a specific retrospective GBD 2023 release.

Sources:
- GBD 2023 Results: https://vizhub.healthdata.org/gbd-results/
- Risk exposure estimates: https://ghdx.healthdata.org/record/ihme-data/gbd-2023-risk-exposure-estimates-1990-2023
- SDI: https://ghdx.healthdata.org/ (use the SDI record and selection details in the author archive)
- UN WPP 2022: https://population.un.org/wpp/Download/Standard/Population/
- WIC SSP 2023: https://iiasa.ac.at/models-tools-data/ssp-2023
- Public NHANES: https://wwwn.cdc.gov/nchs/nhanes/
- IHME data agreement checked 2026-11-12: https://www.healthdata.org/data-tools-practices/data-practices/ihme-free-charge-non-commercial-user-agreement

The raw GBD inputs are not redistributed here. Obtain them under the applicable source access and use terms. The manifest includes both primary processed inputs and intermediate/results files, because some follow-ups compare against archived forecasts rather than regenerating the complete original GBD preparation.

Software metadata uses Li4288, the verified public repository account and existing copyright holder. This is software maintainer metadata, not a verified manuscript author list; the owner should review it before publication. No ORCID, institutional affiliation or DOI has been invented.
''',encoding='utf8')
(R/'RELEASE_STEPS_中文.md').write_text('''# 发布这一份修订代码

本目录是本地候选版，不是已公开发布的 DOI 归档。仓库原有 MIT 代码许可已保留；未把 GBD 输入数据和返修信放入公开包。

1. 用你拥有权限的 GitHub 账户将本目录中的内容更新到 Li4288/COPD-burden-projection-WPR。检查 CITATION.cff 和 .zenodo.json 中的软件作者信息，当前采用仓库可核实的 Li4288，未冒填姓名和 ORCID。
2. 登录 Zenodo，连接 GitHub 账户，在 GitHub 设置页启用该仓库。官方操作：https://help.zenodo.org/docs/github/enable-repository/
3. 在 GitHub 创建与最终材料一致的 release。当前建议的候选标签是 v2.0.0-rc1；如需正式 v2.0.0，先同步两个元数据文件的 version，再重新生成哈希。不要只发布早期脚本。
4. 等 Zenodo 归档完成后，打开归档记录，核对文件、版本和可解析的 DOI。把真实 DOI 和标签补入论文 Data Sharing Statement 与返修信第23条，才算完成该项要求。

不要将整个 Review_package 上传到公开代码仓库。reproduce.py 可从你已有的 Analysis 目录取得外部输入，在独立 work 目录中核验和运行。代码包不含源数据，不承诺仅下载代码就能完成全部 GBD 原始数据处理。
''',encoding='utf8')
(R/'README.md').write_text('''# Revised COPD conditional projections

This code-only release candidate supports the revised manuscript for adults aged 15 years and older in 32 selected Western Pacific locations. It contains statistical source, software versions, scenario rules, seeds and an external input manifest. It is prepared locally for owner review and has no published DOI.

Use R 4.3.3 and the archived package versions. Python 3 is used for staging; its standard library is sufficient. The source tree preserves Analysis-relative paths. Run from this directory:

```
python reproduce.py --data-root PATH_TO_AUTHOR_ANALYSIS --work-dir work --stage verify --rscript PATH_TO_RSCRIPT
python reproduce.py --data-root PATH_TO_AUTHOR_ANALYSIS --work-dir work_crossed --stage crossed --rscript PATH_TO_RSCRIPT
```

Both commands create a NEW work directory, verify and copy external files from the author Analysis directory, overlay this release's source and run there. Existing work directories are refused. The first command rechecks stored main-model and seven-year results. The second recomputes all crossed assumptions and directly refits 128 representative series. No private paths are written into this source.

Stages `main`, `seven_year`, `long_horizon` and `exposures` execute the corresponding computational pipelines. Main runs the five documented revised-model entry points. Seven-year and long-horizon stages refit tens of thousands of models because caches are not distributed in this public-code candidate. They can take a long time. Check Analysis/RUN_ANALYSES.md and each script's input dependencies before running. Archived inputs include intermediate forecasts needed by comparison steps; this is reproduction from processed inputs, not an automated download-to-paper pipeline.

`Rscript check_source.R` parses every R file without executing it and fits synthetic examples of the final model kernel. It requires data.table and forecast. The optional plotting workflows additionally need the recorded graphics dependencies and Python packages.

Analysis/Original_selection and Analysis/Original_review_analysis retain earlier statistical sources. They include historical workspace-oriented entry points and are not invoked by the portable wrapper. Do not run an original fitting entry point to replace the final revised model.

Interpretation: model rankings vary across windows. The reference ARIMAX is retained for conditional covariate scenarios, not established as the most accurate general forecast. Crossed SSP population, historical SDI and exposure assumptions are stress tests, not harmonized SSP disease forecasts or causal joint PAFs. Conditional intervals are not calibrated 2050 uncertainty. See DATA_AVAILABILITY.md and RELEASE_STEPS_中文.md.
''',encoding='utf8')
(R/'reproduce.py').write_text('''from pathlib import Path
import argparse, hashlib, json, shutil, subprocess
p=argparse.ArgumentParser()
p.add_argument('--data-root',required=True,type=Path)
p.add_argument('--work-dir',required=True,type=Path)
p.add_argument('--stage',choices=['verify','crossed','main','seven_year','long_horizon','exposures'],default='verify')
p.add_argument('--rscript',default='Rscript')
a=p.parse_args();root=Path(__file__).resolve().parent
data=a.data_root.resolve();work=a.work_dir.resolve()
if not data.is_dir():p.error('data-root must be the author Analysis directory')
if work.exists():p.error('work-dir must be new; existing output is never overwritten')
items=json.loads((root/'external_inputs_manifest.json').read_text(encoding='utf8'))
for item in items:
    rel=Path(item['path'])
    if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe manifest path')
    source=data/rel
    if not source.is_file():raise FileNotFoundError(source)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Input hash mismatch: '+str(rel))
work.mkdir(parents=True)
for item in items:
    dest=work/item['path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(data/item['path'],dest)
shutil.copytree(root/'Analysis',work,dirs_exist_ok=True)
for d in ['Innovation','Practical_validation','Long_horizon','Crossed_sensitivity','Working/Supplement_32/figures','Working/Supplement_32/tables','Working/Supplement_32/derived']:(work/d).mkdir(parents=True,exist_ok=True)
commands={
 'verify':['code/audit_adjusted_analysis.R','Practical_validation/verify_practical_outputs.R'],
 'crossed':['Crossed_sensitivity/cross_factorial_sensitivity.R','Crossed_sensitivity/verify_cross_factorial.R'],
 'main':['code/run_innovation_followup.R','code/prepare_adjusted_analysis.R','code/adjust_sdi_ablation.R','code/summarize_adjusted.R','code/audit_adjusted_analysis.R'],
 'seven_year':['Practical_validation/practical_validation.R','Practical_validation/verify_practical_outputs.R'],
 'long_horizon':['Long_horizon/long_horizon_analysis.R','Long_horizon/long_horizon_additional_diagnostics.R'],
 'exposures':['Review_followup/reviewer_followup_analysis.R']}
for script in commands[a.stage]:subprocess.run([a.rscript,script],cwd=work,check=True)
print('Completed stage',a.stage,'with',len(items),'verified external files in',work)
''',encoding='utf8')
(R/'check_source.R').write_text('''suppressPackageStartupMessages({library(data.table);library(forecast)})
files<-list.files('Analysis',pattern='[.][Rr]$',recursive=TRUE,full.names=TRUE)
for(f in files)tryCatch(parse(f),error=function(e)stop(f,': ',conditionMessage(e)))
source('Analysis/Working/ARIMAX32_code/code/model_functions.R')
tt<-seq_len(34);x<-cbind(sdi=.25+tt/100,risk_index=.7+.02*sin(tt/4));xf<-cbind(sdi=.25+(35:41)/100,risk_index=.7+.02*sin((35:41)/4))
z<-2+.2*x[,1]-.1*x[,2]+.01*tt+.03*sin(tt)
for(model in c('risk4','arima','ets','drift')){f<-fit_one(z,7L,model,x,xf);stopifnot(length(f$mu)==7L,all(is.finite(f$mu)),all(f$se>=0))}
xt<-cbind(sdi=tt,risk_index=2*tt);ff<-fit_one(z,7L,'risk4',xt,cbind(sdi=35:41,risk_index=2*(35:41)));stopifnot(ff$diag$fallback,grepl('Rank-deficient',ff$diag$failure))
stopifnot(max(abs(inverse_rate(link_rate(c(10,10000,90000),'Prevalence'),'Prevalence')-c(10,10000,90000)))<1e-8)
cat('PASS:',length(files),'R sources parsed; four model fits; declared failure fallback; prevalence transformation.\\n')
''',encoding='utf8')
versions={}
for n in ['pandas','geopandas','matplotlib','shapely','numpy']:
    try:versions[n]=M.version(n)
    except M.PackageNotFoundError:pass
(R/'python_graphics_versions.json').write_text(json.dumps(versions,indent=2),encoding='utf8')
print('Code candidate:',R.resolve(),'; scripts',len(files),'; external files',len(manifest),'; external MB',round(sum(x['bytes'] for x in manifest)/1e6,1))
