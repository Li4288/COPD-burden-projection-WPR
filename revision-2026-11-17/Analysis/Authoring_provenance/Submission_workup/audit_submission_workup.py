from pathlib import Path
import csv,json,hashlib,re,zipfile
from docx import Document
B=Path.cwd();O=B/'output/JTD_submission_workup_20261112/Review_package';OLD=B/'output/JTD_practical_validation_20261112';R=O/'Revised_documents';A=O/'Analysis/Crossed_sensitivity';Q=B/'tmp/submission_qa'
checks=[]
def ck(name,yes):checks.append({'check':name,'passed':bool(yes)});assert yes,name
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def text(d):return '\n'.join(d.element.body.xpath('.//w:t/text() | .//m:t/text()'))
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def questions(d):
 pp=d.paragraphs;out=[]
 for i,p in enumerate(pp):
  if re.match(r'^(Comment|Question) \d+:',p.text):
   s=[];j=i+1
   while j<len(pp) and pp[j].text!='Response':
    if pp[j].text.strip():s.append(pp[j].text)
    j+=1
   out.append((p.text,'\n'.join(s)))
 return out
names=['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx','Crossed_Sensitivity_Tables_S51-S52.docx']
docs={n:Document(R/n) for n in names}
ck('All 31 reviewer questions retained verbatim',len(questions(docs[names[0]]))==31 and questions(docs[names[0]])==questions(Document(OLD/'Revised_documents'/names[0])))
ck('Clean and marked wording match',text(docs[names[1]])==text(docs[names[2]]))
for n in names[1:3]:
 ck('17 native equations preserved '+n,len(docs[n].element.body.xpath('.//m:oMath'))==17)
 ck('Main model advantage appropriately limited '+n,'ETS also had lower RMSE for all four outcomes' in text(docs[n]))
 ck('27-year limit disclosed '+n,'do not claim validated 27-year accuracy' in text(docs[n]))
for n in names:
 d=docs[n];s=text(d)
 with zipfile.ZipFile(R/n) as z:ck('DOCX integrity '+n,z.testzip() is None)
 ck('No evaluation text in delivered Word '+n,not re.search('Aspose|Evaluation Only|truncated here',s))
 ck('No unfilled template text '+n,not re.search(r'\bTODO\b|\bTBD\b|PLACEHOLDER',s))
 ck('Crossed analysis referenced '+n,'S51' in s and 'S52' in s)
 ck('Crossed population and covariates distinguished '+n,'not SSP-specific' in s or 'not a complete harmonized SSP' in s or 'not fully harmonized SSP' in s or 'not SSP-specific' in s or 'not harmonized SSP' in s)
 m=json.loads((Q/(Path(n).stem+'_pages.json')).read_text(encoding='utf8'))
 ck('Final rendered hash '+n,m['output_sha256']==digest(R/n))
 ck('Every page image exists '+n,sum(x['rendered_pages'] for x in m['pages'])==len(list(Q.glob(Path(n).stem+'_page_*.png'))))
for n in ['Innovation/future_predictions.rds','Innovation/holdout_predictions.rds','Working/Table1_data.csv','Practical_validation/assessment_predictions.rds']:
 ck('Main and validation outputs unchanged '+n,digest(O/'Analysis'/n)==digest(OLD/'Analysis'/n))
for n in ['Seven_Year_Validation_Tables_S48-S50.docx','Additional_Horizon_Exposure_Tables_S41-S43.docx','Long_Horizon_Assessment_Tables_S44-S47.docx']:
 ck('Earlier supplementary tables unchanged '+n,digest(R/n)==digest(OLD/'Revised_documents'/n))
for x in rows(A/'checks.csv'):ck('Crossed pipeline '+x['check'],x['passed']=='TRUE')
direct=rows(A/'direct_refit_verification.csv');agg=rows(A/'aggregate_verification.csv')
ck('1152 direct refit comparisons',len(direct)==1152 and max(float(x['absolute_link_difference']) for x in direct)<1e-10)
ck('864 independent aggregate comparisons',len(agg)==864 and max(abs(float(x['count'])-float(x['recomputed'])) for x in agg)<1e-5)
env=rows(A/'crossed_envelopes.csv');specific=rows(A/'population_specific_envelopes.csv');allc=rows(A/'all_2050_counts.csv')
ck('All 864 count combinations stored',len(allc)==864)
ck('Every scope and outcome retains 45 crossed combinations',len(env)==16 and all(int(x['scenarios'])==45 for x in env))
ck('No invalid centers omitted',all(x['invalid_centers']=='0' for x in allc))
tabs=docs[names[4]].tables;ck('Five full numerical table parts',len(tabs)==5)
def mil(x):return f'{float(x)/1e6:,.3f}'
want=[]
for scope,label in [('China','China'),('23 matched','23 matched'),('32 hybrid','32 hybrid')]:
 for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
  a=next(x for x in env if x['scope']==scope and x['outcome']==outcome)
  want.append([label,outcome,mil(a['reference_count']),mil(a['min_count']),mil(a['max_count']),f"{float(a['min_percent']):+.1f}",f"{float(a['max_percent']):+.1f}"])
actual=[[c.text for c in r.cells] for r in tabs[0].rows[1:]]
for i,(x,y) in enumerate(zip(actual,want)):ck('S51 exact cells row '+str(i+1),x==y)
ck('S51 all rows present',len(actual)==12)
for k,outcome in enumerate(['Deaths','DALYs','Prevalence','Incidence'],1):
 want=[]
 for scope,label in [('China','China'),('23 matched','23 matched'),('32 hybrid','32 hybrid')]:
  for pop in ['SSP1','SSP2','SSP3','SSP4','SSP5']:
   a=next(x for x in specific if x['scope']==scope and x['outcome']==outcome and x['population_path']==pop)
   want.append([label,pop,mil(a['reference_covariates']),mil(a['min_count']),mil(a['max_count'])])
 actual=[[c.text for c in r.cells] for r in tabs[k].rows[1:]]
 for i,(x,y) in enumerate(zip(actual,want)):ck('S52 '+outcome+' exact cells row '+str(i+1),x==y)
 ck('S52 all '+outcome+' rows present',len(actual)==15)
resp=text(docs[names[0]])
for s in ['corrected four-risk national PAF','not yet been published or assigned a DOI','1.968–3.734','1.580–3.081','unusably wide','128 fresh fits','296 stored seven-year checks']:
 ck('Reply fact retained '+s,s in resp)
code=B/'output/JTD_submission_workup_20261112/Code_release_v2.0.0-rc1'
ck('Code archive has no source data or documents',not any(p.suffix.lower() in {'.rds','.docx','.pdf','.xpt','.rda'} for p in code.rglob('*') if p.is_file()))
ck('Code has portable runner and metadata',all((code/n).exists() for n in ['reproduce.py','CITATION.cff','.zenodo.json','external_inputs_manifest.json','LICENSE','DATA_AVAILABILITY.md']))
ck('Public repository no existing release',json.loads((code.parent/'Source_search/repository_releases.json').read_text())==[])
out={'passed':all(x['passed'] for x in checks),'count':len(checks),'checks':checks,'scope':'Document consistency, stored results, crossed numerical outputs and local code-release readiness; not proof of scientific acceptance or 27-year predictive validity.'}
(O/'submission_workup_validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'checks':len(checks),'passed':out['passed']}))
