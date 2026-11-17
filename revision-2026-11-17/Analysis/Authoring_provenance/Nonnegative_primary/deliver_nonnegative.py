from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json, hashlib, shutil, csv, re
from datetime import datetime
from docx import Document

B=Path.cwd();P=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package'
Q=B/'tmp/nonnegative_primary_qa';D=P/'Submission_documents'
pages={}
for f in sorted(D.glob('*.docx')):
    m=json.loads((Q/f.stem/(f.stem+'_pages.json')).read_text(encoding='utf8'))
    assert hashlib.sha256(f.read_bytes()).hexdigest()==m['output_sha256'],f
    pages[f.name]=sum(x['rendered_pages'] for x in m['pages'])
assert sum(pages.values())==106,pages

# Independently check every published Table 1 numeric cell against its current CSV.
rows=list(csv.DictReader((P/'Analysis/Working/Table1_data.csv').open(encoding='utf-8-sig')))
sparse={'American Samoa','Cook Islands','Marshall Islands','Nauru','Niue','Northern Mariana Islands','Palau','Tokelau','Tuvalu'}
lookup={(r['outcome'],r['location']):r for r in rows}
order=['Deaths','DALYs','Prevalence','Incidence'];checked=0
for i,t in enumerate(Document(D/'Table_1.docx').tables):
    outcome=order[i//2]
    for row in t.rows[1:]:
        cells=[c.text for c in row.cells];location=cells[0]
        r=lookup[outcome,location]
        nums=lambda s:[float(x.replace(',','')) for x in re.findall(r'[+-]?\d[\d,]*(?:\.\d+)?',s)]
        assert nums(cells[1])==[round(float(r['n23']),1)],(outcome,cells)
        assert nums(cells[3])==[round(float(r['asr23']),1)],(outcome,cells)
        assert nums(cells[4])==[round(float(r[k]),1) for k in ['asr50','alo','ahi']],(outcome,cells)
        assert nums(cells[6])==[round(100*(float(r['asr50'])/float(r['asr23'])-1),1)],(outcome,cells)
        if location in sparse:
            assert cells[2]=='See note'
        else:
            assert nums(cells[2])==[round(float(r[k])) for k in ['n50','nlo','nhi']],(outcome,cells)
            assert nums(cells[5])==[round(float(r['pct']),1)],(outcome,cells)
        checked+=1
assert checked==132,checked

prov=P/'Analysis/Authoring_provenance/Nonnegative_primary';prov.mkdir(parents=True,exist_ok=True)
for name in ['build_nonnegative_documents.py','polish_nonnegative.py','fix_final_locators.py','reflow_nonnegative_main.py','reflow_nonnegative_appendix.py','audit_nonnegative.py','render_nonnegative.py','package_nonnegative.py','bound_nonnegative_intervals.py','final_check_nonnegative.py','deliver_nonnegative.py']:
    src=B/'tmp'/name
    if src.exists():shutil.copy2(src,prov/name)
shutil.copy2(B/'tmp/full_revision/render_revision.py',prov/'render_revision.py')
figs=json.loads((Q/'Main_figures/figure_checks.json').read_text(encoding='utf8'))
record={'date':datetime.now().isoformat(),'document_pages':pages,'total_document_pages':106,'all_current_pages_visually_reviewed':True,'main_figures':figs,'table1_csv_rows_checked':checked,'render_method':'Canonical renderer unavailable because no bundled soffice. Internal Aspose evaluation chunk renders only; evaluation watermarks are absent from delivered DOCX. QA PNG/PDF files excluded. The pagination inserted by the fallback has been reviewed.','scope':'Numerical reproduction and visual review do not establish causal validity, model superiority or long-horizon calibration.'}
(P/'current_visual_review_record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')

files=sorted(f for f in P.rglob('*') if f.is_file() and f.name!='CURRENT_SHA256SUMS.txt')
assert not any('nonnegative_primary_qa' in str(f) for f in files)
with (P/'CURRENT_SHA256SUMS.txt').open('w',encoding='utf8') as out:
    for f in files:out.write(hashlib.file_digest(f.open('rb'),'sha256').hexdigest()+'  '+f.relative_to(P).as_posix()+'\n')

out=B/'output'
lean=out/'JTD返修文档_非负系数主模型版_20261113.zip'
full=out/'JTD返修材料及分析_非负系数主模型版_20261113.zip'
leanfiles=sorted(D.glob('*.docx'))+sorted((P/'Figures').glob('*.pdf'))+[P/'先读我_非负系数主模型版.md']
for zpath,source in [(lean,leanfiles),(full,sorted(f for f in P.rglob('*') if f.is_file()))]:
    print('Writing',zpath.name,len(source),'files',flush=True)
    with ZipFile(zpath,'w',compression=ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
        for i,f in enumerate(source):
            z.write(f,f.relative_to(P).as_posix())
            if i and i%300==0:print('  archived',i,flush=True)
    with ZipFile(zpath) as z:assert z.testzip() is None
    print('Verified',zpath.name,round(zpath.stat().st_size/1e6,1),'MB',flush=True)
print('All final checks passed.',pages,flush=True)
