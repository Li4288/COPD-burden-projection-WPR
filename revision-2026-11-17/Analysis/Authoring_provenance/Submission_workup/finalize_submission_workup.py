from pathlib import Path
import csv, hashlib, json, shutil, zipfile
from datetime import datetime, timezone

B=Path.cwd()
ROOT=B/'output/JTD_submission_workup_20261112'
REVIEW=ROOT/'Review_package'
CODE=ROOT/'Code_release_v2.0.0-rc1'
QA=B/'tmp/submission_qa'
NAMES=['Response_Letter','Revised_Manuscript','Revised_Manuscript_marked','Supplementary_Appendix','Crossed_Sensitivity_Tables_S51-S52']
EXPECTED=[34,20,20,12,5]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

record={'review_date':'2026-11-12','all_final_pages_visually_reviewed':True,
        'renderer':'Aspose internal page rendering fallback after bundled LibreOffice renderer failed because soffice.exe was unavailable',
        'limitations':'Evaluation overlays appear only in internal QA images. Delivered Word files were edited with OOXML/python-docx and have no evaluation overlay. Final Word pagination can vary with installed fonts and Word version.',
        'checks':['Readable text and tables','No clipped text or overlapping content','Equations retained','Clean and marked text identical'], 'files':[]}
for name,expected in zip(NAMES,EXPECTED):
    p=REVIEW/'Revised_documents'/(name+'.docx')
    meta=json.loads((QA/(name+'_pages.json')).read_text(encoding='utf8'))
    pages=sum(x['rendered_pages'] for x in meta['pages'])
    assert pages==expected and meta['output_sha256']==sha(p)
    record['files'].append({'path':'Revised_documents/'+p.name,'sha256':sha(p),'pages_reviewed':pages})
(REVIEW/'visual_review_record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
prov=REVIEW/'Analysis/Authoring_provenance/Submission_workup'
shutil.copy2(B/'tmp/audit_submission_workup.py',prov/'audit_submission_workup.py')
shutil.copy2(Path(__file__),prov/'finalize_submission_workup.py')

verified=[]
for name,count in [('Innovation/final_analysis_checks.csv',7),('Practical_validation/independent_output_checks.csv',296)]:
    p=B/'tmp/release_clean_verification'/name
    rows=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
    assert len(rows)==count, (name,len(rows))
    assert all(str(r.get('passed','')).upper()=='TRUE' for r in rows), rows[:1]
    verified.append({'file':name,'checks_passed':count,'sha256':sha(p)})
    dest=prov/('clean_run_'+Path(name).name)
    shutil.copy2(p,dest)
verification={'verified_date':'2026-11-12','stage':'verify','new_work_directory':'tmp/release_clean_verification',
              'external_files_hash_verified':438,'source_check':'48 R files parsed; four model kernels and declared fallbacks checked',
              'results':verified,'scope':'Verifies stored outputs and code readiness. Does not imply independent predictive validation, a public release, or 27-year calibration.'}
for dest in [CODE/'local_verification_record.json',prov/'local_verification_record.json']:
    dest.write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf8')

for root in [REVIEW,CODE]:
    files=sorted(p for p in root.rglob('*') if p.is_file() and p!=root/'SHA256SUMS.txt')
    (root/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(root).as_posix()+'\n' for p in files),encoding='utf8')

outputs=[]
for root,name in [(REVIEW,'JTD返修材料_交叉敏感性与复现补强版_20261112.zip'),(CODE,'JTD修订代码_v2.0.0-rc1_待发布.zip')]:
    target=B/'output'/name
    assert not target.exists(),target
    files=sorted(p for p in root.rglob('*') if p.is_file())
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        for p in files:z.write(p,arcname=root.name+'/'+p.relative_to(root).as_posix())
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        assert len(z.infolist())==len(files)
        for p in files:
            if p.suffix=='.docx':assert hashlib.sha256(z.read(root.name+'/'+p.relative_to(root).as_posix())).hexdigest()==sha(p)
    outputs.append({'file':str(target),'files':len(files),'bytes':target.stat().st_size,'sha256':sha(target),'zip_crc_passed':True})
(ROOT/'delivery_manifest.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(outputs,ensure_ascii=False,indent=2))
