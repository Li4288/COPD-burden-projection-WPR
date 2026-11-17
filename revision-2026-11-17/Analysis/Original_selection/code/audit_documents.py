from pathlib import Path
from zipfile import ZipFile
import json,hashlib,re
import pandas as pd
from docx import Document
from docx.oxml.ns import qn

B=Path.cwd();A=B/'output/JTD_model_selection_20261110';O=B/'output/JTD_model_selection_revision_20261110'
D=O/'Revised_documents';Q=B/'tmp/model_selection_qa';checks=[]
def check(name,condition):
 assert condition,name
 checks.append({'check':name,'passed':True})
def text(d):return ''.join(d.element.xpath('.//w:t/text() | .//m:t/text()'))
clean=Document(D/'Revised_Manuscript.docx');marked=Document(D/'Revised_Manuscript_marked.docx')
check('Clean and marked manuscript text match',text(clean)==text(marked))
check('Original editable math retained',len(list(clean.element.iter(qn('m:oMath'))))>=len(list(Document(B/'Manuscript(11.10)修订.docx').element.iter(qn('m:oMath')))))
check('Abstract within 250 whitespace words',sum(len(p.text.split()) for p in clean.paragraphs[1:5])<=250)
def questions(doc):
 result=[];cur=None
 for p in doc.paragraphs:
  s=p.text.strip()
  if re.match(r'^(Comment|Question) \d+:',s):cur=[s,[]]
  elif cur and s=='Response':result.append(cur);cur=None
  elif cur and s:cur[1].append(s)
 return result
check('All 31 original questions preserved',questions(Document(D/'Response_Letter.docx'))==questions(Document(B/'output/JTD_full_revision_20261110/Revised_documents/Response_Letter.docx')) and len(questions(Document(D/'Response_Letter.docx')))==31)
check('New supplementary tables S31 through S35 present',all('Table S'+str(i) in text(Document(D/'Additional_Model_Selection_Tables_S31-S35.docx')) for i in range(31,36)))
models=json.loads((A/'evidence_summary.json').read_text())
mantext=text(clean);replytext=text(Document(D/'Response_Letter.docx'))
for row in models:
 value=f'{row[row["selected_covariate"]]:.2f}'
 check(row['outcome']+' selected error synchronized',value in mantext and value in replytext)
check('Exploratory status in all narrative documents',all('exploratory' in text(Document(D/f)).lower() for f in ['Revised_Manuscript.docx','Response_Letter.docx','Supplementary_Appendix.docx']))
check('No original-model superiority claim substituted','reference is not designated the best forecast' in mantext)
rf=pd.read_csv(A/'original_reproduction_check.csv')
check('Original model full historical evaluation reproduced',rf.n.sum()==4352*5 and rf.max_link_difference.max()<1e-6)
scores=pd.read_csv(A/'all_scores.csv')
check('All four origins and eighteen models retained',len(scores)==4*4*18 and set(scores.origin)=={2003,2008,2013,2018} and scores.invalid.sum()==0)
for f in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Response_Letter.docx','Supplementary_Appendix.docx','Additional_Model_Selection_Tables_S31-S35.docx']:
 p=D/f;m=json.loads((Q/(p.stem+'_pages.json')).read_text(encoding='utf8'))
 check(f+' latest render verified',m['output_sha256']==hashlib.sha256(p.read_bytes()).hexdigest())
 check(f+' complete render',all(a['rendered_pages']==1 and all('truncated here' not in t for t in a['text']) for a in m['pages']))
 with ZipFile(p) as z:
  xml=''.join(z.read(n).decode('utf8') for n in z.namelist() if n.endswith('.xml'))
  check(f+' no evaluation watermark in deliverable','Aspose' not in xml and 'Evaluation Only' not in xml)
(O/'final_validation.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf8')
print('PASSED',len(checks),'document and numerical consistency checks')
