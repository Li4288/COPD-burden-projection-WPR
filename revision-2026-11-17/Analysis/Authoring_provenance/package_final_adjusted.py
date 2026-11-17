from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,shutil
B=Path.cwd();O=B/'output/JTD_adjusted_model_revision_20261110';Q=B/'tmp/adjusted_model_qa'
Z=B/'output/JTD改进模型_完整返修版_20261110.zip'
assert not Z.exists(),'Preserve existing delivery: '+str(Z)
for name in ['audit_adjusted_documents.py','package_final_adjusted.py']:
 shutil.copy2(B/'tmp'/name,O/'Analysis/Authoring_provenance'/name)
validation=json.loads((O/'final_document_validation.json').read_text(encoding='utf8'))
assert all(c['passed'] for c in validation['checks'])
review=[]
for item in validation['rendered_documents']:
 p=O/item['file'];m=json.loads((Q/(p.stem+'_pages.json')).read_text(encoding='utf8'))
 assert m['output_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
 review.append(dict(file=item['file'],sha256=m['output_sha256'],pages=item['pages'],review='All pages inspected across revision passes; changed pages re-rendered and inspected.'))
(O/'visual_review_record.json').write_text(json.dumps(dict(documents=review,main_figures=[f'Figures/Fig.{i}.pdf' for i in range(1,6)],renderer='Alternative QA renderer after canonical renderer failed due to missing bundled LibreOffice; QA watermarks are absent from all delivered DOCX files.'),ensure_ascii=False,indent=2),encoding='utf8')
def include(p):
 return p.is_file() and not p.name.startswith('~$') and p.suffix not in {'.pyc','.log'} and not any(s in {'__pycache__','cache','future_cache','covid_cache'} for s in p.relative_to(O).parts)
files=sorted(p for p in O.rglob('*') if include(p) and p.name!='SHA256SUMS.txt')
lines=[hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(O).as_posix() for p in files]
(O/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')
files.append(O/'SHA256SUMS.txt')
print('Packaging',len(files),'files;',round(sum(p.stat().st_size for p in files)/1e6,1),'MB before compression',flush=True)
with ZipFile(Z,'x',ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,p.relative_to(O).as_posix())
with ZipFile(Z) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(files)
 for p in files:
  if p.suffix=='.docx' and ('Revised_documents' in p.parts or p.parent.name=='Figures'):
   assert z.read(p.relative_to(O).as_posix())==p.read_bytes()
report=dict(file=str(Z),bytes=Z.stat().st_size,files=len(files),sha256=hashlib.sha256(Z.read_bytes()).hexdigest(),crc_check=True,delivered_docx_match=True)
(Z.with_suffix('.verification.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False),flush=True)
