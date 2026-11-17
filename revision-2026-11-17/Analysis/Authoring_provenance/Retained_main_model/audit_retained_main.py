from pathlib import Path
from docx import Document
from lxml import etree
import csv,json,re,zipfile,hashlib
B=Path.cwd();O=B/'output/JTD_retained_main_model_20261112/Review_package'
OLD=B/'output/JTD_submission_workup_20261112/Review_package';R=O/'Revised_documents';A=O/'Analysis/Exposure_constraint';Q=B/'tmp/retained_main_qa'
checks=[]
def ck(n,v):checks.append({'check':n,'passed':bool(v)});assert v,n
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def txt(d):return '\n'.join(d.element.body.xpath('.//w:t/text() | .//m:t/text()'))
def rows(n):return list(csv.DictReader((A/n).open(encoding='utf-8-sig',newline='')))
def pick(a,**kw):return next(x for x in a if all(str(x[k])==str(v) for k,v in kw.items()))
def fmt(x,n=2):return f'{float(x):,.{n}f}'
def mil(x):return f'{float(x)/1e6:,.3f}'
def questions(d):
    pp=d.paragraphs;result=[]
    for i,p in enumerate(pp):
        if not re.match(r'^(Comment|Question) \d+:',p.text):continue
        j=i+1;body=[]
        while j<len(pp) and pp[j].text!='Response':
            if pp[j].text.strip():body.append(pp[j].text)
            j+=1
        result.append((p.text,'\n'.join(body)))
    return result
names=['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx','Exposure_Direction_Tables_S53-S56.docx']
docs={n:Document(R/n) for n in names}
ck('31 questions retained verbatim',len(questions(docs[names[0]]))==31 and questions(docs[names[0]])==questions(Document(OLD/'Revised_documents'/names[0])))
ck('Clean and marked text identical',txt(docs[names[1]])==txt(docs[names[2]]))
for n in names[1:3]:
    old=Document(OLD/'Revised_documents'/n)
    ck('17 equations retained '+n,len(docs[n].element.body.xpath('.//m:oMath'))==17)
    math_tag='{http://schemas.openxmlformats.org/officeDocument/2006/math}t'
    ck('Native equation text preserved '+n,[[t.text for t in e.iter(math_tag)] for e in docs[n].element.body.xpath('.//m:oMath')]==[[t.text for t in e.iter(math_tag)] for e in old.element.body.xpath('.//m:oMath')])
    s=txt(docs[n])
    ck('Retains primary model '+n,'as the primary model for comparing conditional exposure and SDI trajectories' in s)
    ck('Retains all four ETS advantages '+n,'ETS had lower error for all four in this window' in s)
    ck('Uncalibrated horizon disclosed '+n,'do not claim validated 27-year accuracy' in s)
    ck('Primary reverse responses remain disclosed '+n,'primary model’s reverse responses therefore remain a limitation' in s)
for n in names:
    s=txt(docs[n]);p=R/n
    with zipfile.ZipFile(p) as z:ck('DOCX integrity '+n,z.testzip() is None)
    ck('No internal render watermark '+n,not re.search(r'Aspose|Evaluation Only|truncated here',s))
    ck('No placeholders '+n,not re.search(r'\bTODO\b|\bTBD\b|PLACEHOLDER',s))
    ck('New supplement references '+n,'S53' in s and 'S56' in s)
    m=json.loads((Q/Path(n).stem/(Path(n).stem+'_pages.json')).read_text(encoding='utf8'))
    ck('Rendered final document hash '+n,m['output_sha256']==sha(p))
    ck('All rendered pages present '+n,sum(x['rendered_pages'] for x in m['pages'])==len(list((Q/Path(n).stem).glob('*_page_*.png'))))
for p in (OLD/'Figures').rglob('*'):
    if p.is_file():ck('Figure unchanged '+str(p.relative_to(OLD)),sha(p)==sha(O/p.relative_to(OLD)))
for name in ['Innovation/future_predictions.rds','Innovation/all_predictions.rds','Innovation/holdout_predictions.rds','Working/Table1_data.csv','Practical_validation/assessment_predictions.rds','Working/ARIMAX32_code/code/model_functions.R']:
    ck('Primary numerical output and fitting code unchanged '+name,sha(O/'Analysis'/name)==sha(OLD/'Analysis'/name))
for p in (OLD/'Revised_documents').glob('*.docx'):
    if p.name not in names:ck('Earlier supplementary document unchanged '+p.name,sha(p)==sha(R/p.name))
for x in rows('checks.csv'):ck('Relocated numerical pipeline '+x['check'],x['passed']=='TRUE')
external=B/'output/JTD_monotone_exposure_assessment_20261112'
for n in ['predictions.rds','fit_diagnostics.csv','RMSE_change_vs_current.csv','reference_counts_change_2050.csv','scenario_contrasts_2050.csv','all_benchmark_metrics.csv']:
    ck('Standalone experiment results preserved '+n,sha(A/n)==sha(external/n))

tables=docs[names[4]].tables;ck('Five numerical tables present',len(tables)==5)
metrics=rows('RMSE_change_vs_current.csv');bench=rows('all_benchmark_metrics.csv');coef=rows('coefficient_weighted_summary.csv')
counts=rows('reference_counts_change_2050.csv');contrasts=rows('scenario_contrasts_2050.csv')
want=[]
for origin,label in [('2018','5-year\n2019–2023'),('2016','7-year\n2017–2023'),('2010','13-year\n2011–2023')]:
    for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
        m=pick(metrics,origin=origin,outcome=outcome);e=pick(bench,origin=origin,outcome=outcome,model='ets');dr=pick(bench,origin=origin,outcome=outcome,model='drift')
        want.append([label,outcome,fmt(m['baseline']),fmt(m['nonnegative_exposure']),fmt(e['wRMSE']),fmt(dr['wRMSE']),f"{float(m['change_pct']):+.1f}"])
for i,(got,w) in enumerate(zip(tables[0].rows[1:],want)):ck('S53 row '+str(i+1),[c.text for c in got.cells]==w)
ck('S53 row count',len(tables[0].rows)-1==len(want))
want=[]
for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
    a=pick(coef,origin='2023',outcome=outcome,model='baseline');b=pick(coef,origin='2023',outcome=outcome,model='nonnegative_exposure')
    want.append([outcome,a['negative_n'],fmt(a['negative_population_pct']),b['zero_n'],fmt(b['zero_population_pct']),b['boundary_failures']])
for i,(got,w) in enumerate(zip(tables[1].rows[1:],want)):ck('S54 future row '+str(i+1),[c.text for c in got.cells]==w)
want=[]
for origin,label in [('2010','13-year validation'),('2016','7-year validation'),('2018','5-year validation'),('2023','Future scenarios')]:
    a=[x for x in coef if x['origin']==origin and x['model']=='nonnegative_exposure']
    want.append([origin,label,str(sum(int(x['fits']) for x in a)),str(sum(int(x['boundary_refits']) for x in a)),str(sum(int(x['boundary_failures']) for x in a)),str(sum(int(x['original_fallbacks']) for x in a))])
for i,(got,w) in enumerate(zip(tables[2].rows[1:],want)):ck('S54 cutoff row '+str(i+1),[c.text for c in got.cells]==w)
want=[]
for scope in ['32 locations','China']:
    for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
        a=pick(counts,scope=scope,outcome=outcome);want.append([scope,outcome,mil(a['baseline']),mil(a['nonnegative_exposure']),f"{float(a['change_pct']):+.2f}"])
for i,(got,w) in enumerate(zip(tables[3].rows[1:],want)):ck('S55 row '+str(i+1),[c.text for c in got.cells]==w)
want=[]
for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
    a=pick(contrasts,scope='32 locations',outcome=outcome,model='baseline',scenario='exposure_only_lower')
    b=pick(contrasts,scope='32 locations',outcome=outcome,model='nonnegative_exposure',scenario='exposure_only_lower')
    c=pick(contrasts,scope='32 locations',outcome=outcome,model='nonnegative_exposure',scenario='lower_exposure')
    want.append([outcome,f"{float(a['change_pct']):+.2f}",f"{float(b['change_pct']):+.2f}",f"{float(c['change_pct']):+.2f}"])
for i,(got,w) in enumerate(zip(tables[4].rows[1:],want)):ck('S56 row '+str(i+1),[c.text for c in got.cells]==w)
resp=txt(docs[names[0]])
for phrase in ['corrected four-risk national PAF','public release containing the complete revision and a DOI remains pending','does not resolve the primary model’s counterintuitive exposure responses','187 boundary-fit failures','1,862,656 candidate forecast rows','unusably wide bounds']:
    ck('Reply preserves material limit '+phrase,phrase in resp)
result={'passed':all(x['passed'] for x in checks),'checks_count':len(checks),'checks':checks,'scope':'Document consistency, preservation of the primary model and archived results, supplement values, numerical checks and rendering hashes; not proof of reviewer acceptance, causal identification or calibrated long-range prediction.'}
(O/'retained_main_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'passed':result['passed'],'checks':len(checks)}))
