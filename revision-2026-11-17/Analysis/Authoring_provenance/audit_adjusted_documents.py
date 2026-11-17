from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from docx import Document
import hashlib,json,re
import pandas as pd

B=Path.cwd();O=B/'output/JTD_adjusted_model_revision_20261110';D=O/'Revised_documents';W=O/'Analysis/Working';A=B/'output/JTD_innovation_followup_20261110';Q=B/'tmp/adjusted_model_qa'
checks=[]
def check(name,passed,detail=None):
 checks.append(dict(check=name,passed=bool(passed),detail=detail));assert passed,(name,detail)
def text(p):
 with ZipFile(p) as z:
  root=etree.fromstring(z.read('word/document.xml'))
  return '\n'.join(root.xpath('//*[local-name()="t"]/text()'))
clean=D/'Revised_Manuscript.docx';marked=D/'Revised_Manuscript_marked.docx'
check('clean and marked manuscript text identical',text(clean)==text(marked))
doc=Document(clean);pp=[p.text for p in doc.paragraphs if p.text.strip()]
abstract=' '.join(pp[pp.index('Abstract')+1:next(i for i,p in enumerate(pp) if p.startswith('Keywords:'))])
wc=len(abstract.split());check('abstract at most 250 words',wc<=250,wc)
def questions(p):
 pp=[p.text for p in Document(p).paragraphs if p.text.strip()];out=[]
 for i,t in enumerate(pp):
  if re.match(r'^(Comment|Question) \d+:',t):
   end=pp.index('Response',i+1);out.append((t,pp[i+1:end]))
 return out
old=B/'output/JTD_model_selection_revision_20261110/Revised_documents/Response_Letter.docx'
check('all 31 reviewer questions retained verbatim',questions(old)==questions(D/'Response_Letter.docx') and len(questions(old))==31)
ns={'m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
with ZipFile(clean) as z: root=etree.fromstring(z.read('word/document.xml'))
check('editable Word equations retained',len(root.xpath('//m:oMath',namespaces=ns))>=5,len(root.xpath('//m:oMath',namespaces=ns)))
t1=pd.read_csv(W/'Table1_data.csv');order=['Deaths','DALYs','Prevalence','Incidence'];sparse={'American Samoa','Cook Islands','Marshall Islands','Nauru','Niue','Northern Mariana Islands','Palau','Tokelau','Tuvalu'}
nrows=0;hidden=0
for i,tab in enumerate(Document(D/'Table_1.docx').tables):
 o=order[i//2]
 for row in tab.rows[1:]:
  c=[c.text for c in row.cells];z=t1[(t1.location==c[0])&(t1.outcome==o)].iloc[0]
  assert c[1]==f'{z.n23:,.1f}'
  assert c[3]==f'{z.asr23:.1f}'
  assert c[4]==f'{z.asr50:.1f} ({z.alo:.1f}–{z.ahi:.1f})'
  assert c[6]==f'{100*(z.asr50/z.asr23-1):+.1f}'
  if c[0] in sparse: assert c[2]=='See note';hidden+=1
  else:
   assert c[2]==f'{z.n50:,.0f} ({z.nlo:,.0f}–{z.nhi:,.0f})'
   assert c[5]==f'{z.pct:+.1f}'
  nrows+=1
check('every Table 1 numeric cell matches recomputation',nrows==132,nrows)
check('nine sparse locations suppressed for all outcomes',hidden==36,hidden)
new=pd.read_csv(A/'main_metrics.csv');s=Document(D/'Supplementary_Tables_S1-S22.docx');st=text(D/'Supplementary_Tables_S1-S22.docx');lt=text(D/'Response_Letter.docx');mt=text(clean)
for o in order:
 z=new[(new.origin==2018)&(new.outcome==o)].iloc[0]
 val=f'{z.wRMSE:.2f}'
 check(o+' revised RMSE agrees in manuscript reply and supplement',all(val in t for t in [st,lt,mt]),val)
abl=pd.read_csv(A/'sdi_adjusted_validation.csv')
for z in abl[abl.scope=='pooled'].itertuples():check(z.outcome+' adjusted ablation present',f'{z.wRMSE:.2f}' in st)

# Verify every reported accuracy and coverage cell against numerical results.
metric_cols=['wRMSE','wMAE','wMAPE','RMSE','MAE','MAPE','coverage','wcoverage']
for row in s.tables[22].rows[1:]:
 c=[c.text for c in row.cells];z=new[(new.outcome==c[0])&(new.origin==int(c[1]))].iloc[0]
 assert c[2]==f'{int(z.n):,}'
 assert c[3:]==[f'{z[k]:,.2f}' for k in metric_cols],c
check('S4 all pooled errors and coverages match numerical results',True)
bench=pd.read_csv(A/'benchmarks_2018.csv');labels={'Revised ARIMAX':'Revised ARIMAX','ARIMA':'arima','ETS':'ets','Drift':'drift'}
for row in s.tables[23].rows[1:]:
 c=[c.text for c in row.cells];z=bench[(bench.outcome==c[0])&(bench.model==labels[c[1]])].iloc[0]
 assert c[2]==f'{int(z.n):,}'
 assert c[3:]==[f'{z[k]:,.2f}' for k in metric_cols],c
check('S5 all four model errors and coverages match numerical results',True)
h=pd.read_csv(A/'main_horizon_metrics.csv')
for row in s.tables[45].rows[1:]:
 c=[c.text for c in row.cells]
 if c[1]!='Revised ARIMAX':continue
 if c[0]=='2023 only':z=h[(h.outcome=='Deaths')&(h.origin==2018)&(h.horizon==5)].iloc[0]
 else:z=new[(new.outcome=='Deaths')&(new.origin==(2010 if c[0]=='2011–2023' else 2018))].iloc[0]
 assert c[2]==str(int(z.n)) and c[3]==f'{z.wRMSE:.2f}' and c[4]==f'{z.wcoverage:.1f}%'
check('S17 distinguishes single year from pooled accuracy and coverage',True)
pub=pd.read_csv(W/'Supplement_32/derived/foreman_published_2040.csv');count=0
for tab in s.tables[46:48]:
 for row in tab.rows[1:]:
  c=[c.text for c in row.cells];z=pub[pub.location==c[0]].iloc[0]
  assert c[2]==f'{z.study_adult_2040:,.0f}';count+=1
check('S18 retains all 23 revised adult forecasts after pagination',count==23,count)
check('old S8 description removed','Sensitivity to a second residual random walk' not in st and 'The primary fit uses no second correction' not in st)
docs=[p for p in D.glob('*.docx') if not p.name.startswith('~$')]+[O/'Figures/Supplementary_Figures_S1-S17.docx'];render=[]
for p in docs:
 with ZipFile(p) as z:
  check(p.name+' ZIP integrity',z.testzip() is None)
  xml=''.join(z.read(n).decode('utf8') for n in z.namelist() if n.endswith('.xml'))
  check(p.name+' no evaluation watermark in deliverable','Aspose' not in xml and 'Evaluation Only' not in xml)
 m=json.loads((Q/(p.stem+'_pages.json')).read_text(encoding='utf8'))
 check(p.name+' latest file rendered',m['output_sha256']==hashlib.sha256(p.read_bytes()).hexdigest())
 check(p.name+' no render truncation',all('truncated here' not in x for pg in m['pages'] for x in pg['text']))
 render.append(dict(file=str(p.relative_to(O)),pages=sum(pg['rendered_pages'] for pg in m['pages'])))
for i in range(1,6):check(f'Figure {i} nonempty PDF',(O/f'Figures/Fig.{i}.pdf').read_bytes().startswith(b'%PDF'))
res=dict(checks=checks,rendered_documents=render,limitations=['Canonical LibreOffice renderer unavailable; all pages inspected using alternative renderer. Final DOCX files are original OOXML outputs without evaluation watermarks.','Model modification is exploratory; complete national causal PAF, fully harmonized SSP inputs, long horizon interval calibration and public DOI release remain unresolved.'])
(O/'final_document_validation.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(checks),'checks; abstract',wc,'words;',sum(x['pages'] for x in render),'rendered pages')
