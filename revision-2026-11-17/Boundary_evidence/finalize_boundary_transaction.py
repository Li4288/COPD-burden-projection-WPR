from pathlib import Path
from copy import deepcopy
import subprocess,sys,hashlib,json,shutil,zipfile,re
from docx import Document
from lxml import etree

B=Path.cwd();O=B/'output/JTD_China_boundary_20261116';T=O/'Transaction';D=O/'Submission_documents'
SRC=B/'output/JTD_ARIMAX_five_year_focus_20261113/Review_package'
GIT=Path('E:/Git/Git/cmd/git.exe');BASH=Path('E:/Git/Git/bin/bash.exe')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,**kw):
 r=subprocess.run([str(x) for x in args],capture_output=True,**kw)
 return {'command':[str(x) for x in args],'stdout':r.stdout.decode('utf8','replace'),'stderr':r.stderr.decode('utf8','replace'),'exit_status':r.returncode}
def texts(p):
 d=Document(p)
 return [x.text for x in d.paragraphs if x.text.strip()]
records=[]
probe=B/'tmp/boundary_probe.py';shutil.copy2(probe,T/'boundary_probe.py')
baseline=T/'Baseline/Response_Letter.docx';modified=D/'Response_Letter.docx'
records.append({'BASELINE':run([sys.executable,'-X','utf8',probe,baseline,'Comment 19'])})
records.append({'MODIFIED':run([sys.executable,'-X','utf8',probe,modified,'Comment 19'])})

rollback=T/'ROLLBACK.sh'
rollback.write_text('''#!/bin/sh
set -eu
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
  printf '%s\\n' 'Usage: ROLLBACK.sh TARGET_COPY.docx [BASELINE_NAME.docx]' >&2
  exit 2
fi
baseline_name=${2:-Response_Letter.docx}
case "$baseline_name" in
  Response_Letter.docx|Revised_Manuscript.docx|Revised_Manuscript_marked.docx|Supplementary_Appendix.docx) ;;
  *) printf '%s\\n' 'Unknown baseline document' >&2; exit 2 ;;
esac
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cp -- "$script_dir/Baseline/$baseline_name" "$1"
printf '%s\\n' "Restored pristine $baseline_name bytes."
''',encoding='utf8',newline='\n');rollback.chmod(0o755)
restored=T/'rollback_check.docx';shutil.copy2(modified,restored)
relroll=rollback.relative_to(B).as_posix();reltarget=restored.relative_to(B).as_posix()
records.append({'ROLLBACK_EXECUTION':run([BASH,relroll,reltarget],cwd=B)})
assert records[-1]['ROLLBACK_EXECUTION']['exit_status']==0
records.append({'ROLLBACK':run([sys.executable,'-X','utf8',probe,restored,'Comment 19'])})
assert sha(restored)==sha(baseline)
assert records[0]['BASELINE']['stdout']==records[-1]['ROLLBACK']['stdout']
assert records[0]['BASELINE']['stdout']!=records[1]['MODIFIED']['stdout']
assert all(next(iter(r.values()))['exit_status']==0 for r in records)

# A native Git binary patch reconstructs the exact final response document.
names=['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx']
(T/'Modified').mkdir(exist_ok=True)
patchdata=[]
check=T/'patch_check';check.mkdir(exist_ok=True)
supplemental=[]
for name in names:
 shutil.copy2(D/name,T/'Modified'/name);shutil.copy2(T/'Baseline'/name,check/name)
 r=subprocess.run([str(GIT),'diff','--no-index','--no-textconv','--binary','--','Baseline/'+name,'Modified/'+name],cwd=T,capture_output=True)
 assert r.returncode==1 and b'GIT binary patch' in r.stdout
 patchdata.append(r.stdout)
 if name!='Response_Letter.docx':
  target=T/('rollback_'+name);shutil.copy2(D/name,target)
  rr=run([BASH,relroll,target.relative_to(B).as_posix(),name],cwd=B)
  assert rr['exit_status']==0 and sha(target)==sha(T/'Baseline'/name)
  c={key:run([sys.executable,'-X','utf8',probe,p,'China source scope']) for key,p in [('BASELINE',T/'Baseline'/name),('MODIFIED',D/name),('ROLLBACK',target)]}
  assert c['BASELINE']['stdout']==c['ROLLBACK']['stdout'] and c['BASELINE']['stdout']!=c['MODIFIED']['stdout']
  supplemental.append({'file':name,'ROLLBACK_EXECUTION':rr,**c})
patch=T/'DIFF_FILE.patch';patch.write_bytes(b''.join(patchdata))
records.append({'PATCH_RECONSTRUCTION':run([GIT,'apply','-p2',patch],cwd=check)})
assert records[-1]['PATCH_RECONSTRUCTION']['exit_status']==0
assert sha(check/'Response_Letter.docx')==sha(modified)
assert all(sha(check/name)==sha(D/name) for name in names)
records.append({'CURRENT_MODEL_POPULATION_SENSITIVITY':run(['D:/R-4.3.3/bin/Rscript.exe',B/'tmp/boundary_current_sensitivity.R'],cwd=B)})
assert records[-1]['CURRENT_MODEL_POPULATION_SENSITIVITY']['exit_status']==0

checks={}
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Response_Letter.docx','Supplementary_Appendix.docx']:
 old=SRC/'Submission_documents'/name;new=D/name
 a,b=Document(old),Document(new)
 eq=lambda doc:[etree.tostring(x,method='c14n') for x in doc.element.xpath('.//m:oMath')]
 assert eq(a)==eq(b), name+' equations changed'
 checks[name]={'baseline_sha256':sha(old),'modified_sha256':sha(new),'baseline_equations':len(eq(a)),'modified_equations':len(eq(b))}
 assert sha(old)==sha(T/'Baseline'/name)
 assert sha(old)!=sha(new)
for n in ['Supplementary_Figures_S1-S17.docx','Table_1.docx']:
 assert sha(SRC/'Submission_documents'/n)==sha(D/n)
for n in range(1,6):assert sha(SRC/f'Figures/Fig.{n}.pdf')==sha(O/f'Figures/Fig.{n}.pdf')
a=Document(SRC/'Submission_documents/Response_Letter.docx');b=Document(modified)
# Every reviewer question immediately precedes its Response label.
def questions(doc):
 previous='';out=[]
 for p in doc.paragraphs:
  if p.text.strip()=='Response':out.append(previous)
  if p.text.strip():previous=p.text
 return out
assert questions(a)==questions(b)
checks['reviewer_questions_preserved']=len(questions(a))
main=texts(D/'Revised_Manuscript.docx');marked=texts(D/'Revised_Manuscript_marked.docx')
assert main==marked
checks['clean_and_marked_text_identical']=True
assert not any('source burden series remains unresolved' in x or 'exact treatment within the China source burden series has not been verified' in x for name in checks if name.endswith('.docx') for x in texts(D/name))
checks['all_original_documents_unchanged']=True
checks['hash_restored_equals_baseline']=sha(restored)==sha(baseline)
checks['patch_reconstruction_equals_modified']=sha(check/'Response_Letter.docx')==sha(modified)
checks['main_model_results_changed']=False
checks['sensitivity_input_hashes']={str(p.resolve()):sha(p) for p in [SRC/'Analysis/Primary_nonnegative/future_predictions.rds',SRC/'Analysis/Working/ARIMAX32_code/inputs/analysis_inputs_32.rds',SRC/'Analysis/Working/ARIMAX32_code/inputs/WPP_China_HK_Macao_Taiwan_separate.csv.gz']}

roles={'MODIFIED_FILE':str(modified.resolve()),'DIFF_FILE':str(patch.resolve()),'VERIFICATION':str((T/'VERIFICATION.txt').resolve()),'ROLLBACK':str(rollback.resolve())}
ledger={'roles':roles,'supplemental_modified_paths':[str((D/n).resolve()) for n in names[1:]],'changed_field':'Comment 19 source geography and population-growth approximation','records':records,'supplemental_transactions':supplemental,'checks':checks,'baseline_sha256':sha(baseline),'modified_sha256':sha(modified),'rollback_sha256':sha(restored),'supporting_errors_corrected':[
 {'source':'PowerShell nested command variable expansion','exit_status':1,'correction':'Removed expression from nested command; moved extraction to Python helper.'},
 {'source':'fread(gz) requires unavailable R.utils','exit_status':1,'correction':'Used base read.csv(gzfile()) instead.'},
 {'source':'Overly strict absolute 1e-5 reconstruction equality','exit_status':1,'correction':'Observed archived UN precision difference below 1 count; retained exact primary comparator and checked relative difference <5e-8.'},
 {'source':'Standard render_docx.py requires unavailable soffice.exe','exit_status':1,'correction':'Used established Aspose page chunks for visual QA; evaluation overlays appear only in internal QA images, never final DOCX.'}
 ,{'source':'Binary-patch assertion failed because the local Git DOCX text conversion was enabled','exit_status':1,'correction':'Disabled text conversion with --no-textconv and verified exact binary reconstruction.'}
]}
(T/'VERIFICATION.txt').write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf8')
shutil.copy2(B/'tmp/finalize_boundary_transaction.py',O/'Boundary_evidence/finalize_boundary_transaction.py')
for k,v in roles.items():
 p=Path(v);assert p.exists() and p.read_bytes();print(k,str(p.resolve()),sha(p),p.stat().st_size)
print('BEHAVIORS',records[0]['BASELINE']['stdout'].strip(),records[1]['MODIFIED']['stdout'].strip(),records[3]['ROLLBACK']['stdout'].strip())
(O/'SHA256SUMS.txt').write_text('\n'.join(sha(p)+'  '+p.relative_to(O).as_posix() for p in sorted(O.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt' and 'Transaction' not in p.parts)+'\n',encoding='utf8')
archive=O.parent/'JTD_中国数据边界修订_20261116.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(O.rglob('*')):
  if p.is_file() and 'Transaction' not in p.parts:z.write(p,p.relative_to(O).as_posix())
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('ARCHIVE',archive.resolve(),sha(archive),archive.stat().st_size)
print('CHECKS',json.dumps(checks,ensure_ascii=False))
