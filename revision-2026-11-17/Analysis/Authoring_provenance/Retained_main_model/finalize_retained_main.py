from pathlib import Path
import hashlib, json, shutil, zipfile
from datetime import datetime, timezone

B=Path.cwd()
P=B/'output/JTD_retained_main_model_20261112/Review_package'
A=P/'Analysis/Exposure_constraint'
for name in ['先读我_本轮修改与剩余问题.md','重点审稿要求落实情况.md','revision_narrative.json']:
    p=P/name
    if p.exists():
        p.rename(P/('上一版_'+name))
(A/'README.md').write_text('''# Exposure direction constraint assessment

This exploratory sensitivity accompanies the retained primary ARIMAX model. It does not replace the primary model or establish causal exposure effects or calibrated 2050 intervals.

Read `实验结果与采用建议.md` for the numerical results. `analysis_plan.md` records the candidate definition before its full computation; the validation periods had already been inspected in earlier model assessments.

Run from the parent `Review_package/Analysis` directory using R 4.3.3, data.table and forecast 8.24.0:

```text
Rscript Exposure_constraint/run_assessment.R
Rscript Exposure_constraint/summarize_assessment.R
```

All required input and archived benchmark files are included in the parent Analysis directory. The relocated summarization script was rerun and all 13 numerical checks passed. Statistical operations are unchanged from the standalone experiment. Use a fresh `Exposure_constraint/cache` directory if changing statistical code; fitting uses eight local worker processes.

The outputs include 1,862,656 candidate forecast rows in `predictions.rds`, every fit and fallback in `fit_diagnostics.csv`, unchanged benchmark metrics, conditional interval coverage, 2050 counts and scenario contrasts, coefficient population weights, and numerical checks. A zero exposure coefficient removes that stratum's exposure response; it does not estimate an exposure benefit. Failed boundary fits use the declared exposure-free drift fallback and remain in the results.

The original fit is retained when its exposure-index coefficient is nonnegative. A negative coefficient is set to zero by removing the exposure term and refitting the remaining parameters with the same selected ARIMA order and intercept or drift specification. This is a boundary-refit sensitivity, not a global search over constrained models. SDI coefficients remain unrestricted.

Native intervals omit parameter and model-selection uncertainty. The constraint does not establish a causal effect. Prevalence depends on survival and ascertainment as well as incidence, so a monotonic exposure assumption requires additional scientific justification. `write_report.py` is retained as standalone authoring provenance and is not needed to reproduce the statistical outputs; it retains its original workspace packaging paths.
''',encoding='utf8')
prov=P/'Analysis/Authoring_provenance/Retained_main_model'
prov.mkdir(parents=True,exist_ok=True)
for name in ['audit_retained_main.py','render_retained_main.py','finalize_retained_main.py']:
    shutil.copy2(B/'tmp'/name,prov/name)

names=['Response_Letter','Revised_Manuscript','Revised_Manuscript_marked','Supplementary_Appendix','Exposure_Direction_Tables_S53-S56']
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
documents=[]
for name in names:
    p=P/'Revised_documents'/(name+'.docx')
    m=json.loads((B/'tmp/retained_main_qa'/name/(name+'_pages.json')).read_text(encoding='utf8'))
    assert m['output_sha256']==sha(p)
    count=sum(x['rendered_pages'] for x in m['pages'])
    documents.append({'file':p.relative_to(P).as_posix(),'sha256':sha(p),'pages':count,'all_pages_visually_reviewed':True})
assert sum(d['pages'] for d in documents)==94
record={'date_utc':datetime.now(timezone.utc).isoformat(),'documents':documents,'total_pages_reviewed':94,
        'result':'No clipping, overlap, missing glyphs or broken tables observed across the final rendered pages.',
        'renderer':'Standard render_docx.py attempted but LibreOffice soffice.exe unavailable. Aspose evaluation rendering used for internal QA only.',
        'limitation':'QA render watermarks are absent from the delivered DOCX source. No QA PDF or page image is included in this package.'}
(P/'visual_review_record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
audit=json.loads((P/'retained_main_validation.json').read_text(encoding='utf8'))
assert audit['passed'] and audit['checks_count']==124
(P/'revision_narrative.json').write_text(json.dumps({
    'user_preference':'Retain current revised ARIMAX main model and strengthen reviewer responses',
    'primary_model_and_numeric_outputs_unchanged':True,
    'new_analysis':'Exploratory nonnegative exposure coefficient boundary-refit sensitivity',
    'new_tables':['S53','S54','S55','S56'],
    'candidate_fit_records':17408,'candidate_forecast_rows':1862656,'boundary_failures_retained':187,
    'RMSE_comparisons_improved':4,'RMSE_comparisons_total':12,
    'document_consistency_checks_passed':124,'numerical_checks_passed':13,'visually_reviewed_pages':94,
    'unresolved':['Primary reverse exposure responses','Target-country causal four-risk joint PAF and absolute causal bias direction','Calibrated 2050 intervals and validated 27-year accuracy','Fully harmonized SSP paths','Precise geographic source boundary','Public release of complete revised code with DOI']
},ensure_ascii=False,indent=2),encoding='utf8')
files=sorted(p for p in P.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
(P/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(P).as_posix()+'\n' for p in files),encoding='utf8')
archive=B/'output/JTD返修材料_保留现有主模型版_20261112.zip'
assert not archive.exists(),str(archive)
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
    for p in sorted(P.rglob('*')):
        if p.is_file():z.write(p,Path('Review_package')/p.relative_to(P))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len([p for p in P.rglob('*') if p.is_file()])
    for d in documents:
        assert hashlib.sha256(z.read('Review_package/'+d['file'])).hexdigest()==d['sha256']
    assert not any('retained_main_qa' in n for n in z.namelist())
    count=len(z.namelist())
print(json.dumps({'zip':str(archive),'bytes':archive.stat().st_size,'files':count,'CRC_and_five_final_DOCX_hashes_verified':True,'visual_pages':94,'document_checks':124},ensure_ascii=False))
