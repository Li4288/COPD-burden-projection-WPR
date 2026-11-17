from pathlib import Path
from docx import Document
import csv,json,re,hashlib,zipfile,math

B=Path.cwd();O=B/'output/JTD_practical_validation_20261112';OLD=B/'output/JTD_long_horizon_validation_20261110';R=O/'Revised_documents';A=O/'Analysis/Practical_validation';Q=B/'tmp/practical_qa'
checks=[]
def ck(name,ok):
    checks.append({'check':name,'passed':bool(ok)})
    assert ok,name
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(n):return list(csv.DictReader((A/n).open(encoding='utf-8-sig',newline='')))
def get(rs,**kw):return next(x for x in rs if all(x[k]==str(v) for k,v in kw.items()))
def text(d):return '\n'.join(d.element.body.xpath('.//w:t/text() | .//m:t/text()'))
def questions(d):
    pp=d.paragraphs;out=[]
    for i,p in enumerate(pp):
        if re.match(r'^(Comment|Question) \d+:',p.text):
            j=i+1;s=[]
            while j<len(pp) and pp[j].text!='Response':
                if pp[j].text.strip():s.append(pp[j].text)
                j+=1
            out.append((p.text,'\n'.join(s)))
    return out
names=json.loads((A/'revision_manifest.json').read_text())['edited_docx'];docs={n:Document(R/n) for n in names}
ck('31 reviewer questions unchanged',len(questions(docs['Response_Letter.docx']))==31 and questions(docs['Response_Letter.docx'])==questions(Document(OLD/'Revised_documents/Response_Letter.docx')))
ck('Clean and marked manuscript text identical',text(docs['Revised_Manuscript.docx'])==text(docs['Revised_Manuscript_marked.docx']))
for n in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
    ck('17 native equations '+n,len(docs[n].element.body.xpath('.//m:oMath'))==17)
    ck('New point result '+n,'30.91, 327.05, 431.25, 23.96' in text(docs[n]))
    ck('Explicit 2050 limitation '+n,'do not claim validated 27-year accuracy' in text(docs[n]))
    ck('Model ranking disclosed '+n,'ETS also had lower RMSE for all four outcomes' in text(docs[n]))
for n in ['Innovation/future_predictions.rds','Innovation/holdout_predictions.rds','Working/Table1_data.csv']:
    ck('Unchanged main numerical output '+n,digest(O/'Analysis'/n)==digest(OLD/'Analysis'/n))
for n in ['Additional_Horizon_Exposure_Tables_S41-S43.docx','Long_Horizon_Assessment_Tables_S44-S47.docx']:
    ck('Prior table supplement unchanged '+n,digest(R/n)==digest(OLD/'Revised_documents'/n))
ck('Six analysis checks passed',len(rows('analysis_checks.csv'))==6 and all(x['passed']=='TRUE' for x in rows('analysis_checks.csv')))
ck('52224 fits',sum(int(x['fits']) for x in rows('fit_summary.csv'))==52224)
ck('218 caches',len(list((A/'cache').glob('*.rds')))==218)
pool=rows('pooled_metrics.csv');end=rows('endpoint_metrics.csv');hor=rows('horizon_metrics.csv');ex=rows('excluding_China_metrics.csv');q=rows('prior_error_quantiles.csv')
ck('456960 native prediction rows',sum(int(x['n']) for x in pool if x['method']=='native_conditional')==456960)
ck('280 earlier-error quantiles',len(q)==280)
ck('All calibration ends before assessment',all(int(x['calibration_last_year'])<=int(x['assessment_origin']) for x in q))
ck('Two calibration origins for 2016',all(x['calibration_origins']=='2' and x['calibration_n']=='2176' for x in q if x['assessment_origin']=='2016'))
for z in pool:
    key={k:z[k] for k in ['origin','model','outcome']}
    ck('Retain strata and years '+str(key)+z['method'],z['n']=='7616')
    if z['method']=='prior_empirical_error':
        n=get(pool,**key,method='native_conditional')
        ck('Interval change leaves RMSE unchanged '+str(key),z['wRMSE']==n['wRMSE'])
order=['Deaths','DALYs','Prevalence','Incidence'];labels={'original':'Original ARIMAX','innovation_correction':'Revised ARIMAX','arima':'ARIMA','ets':'ETS','drift':'Drift'}
def f(v,n=2):return f'{float(v):,.{n}f}'
tabs=docs['Seven_Year_Validation_Tables_S48-S50.docx'].tables
ck('Eight numerical table parts with S50 continued',len(tabs)==8)
for i,origin in enumerate([2002,2009,2016]):
    want=[]
    for o in order:
        for md in labels:
            z=get(pool,origin=origin,model=md,outcome=o,method='native_conditional')
            want.append([o,labels[md],f(z['wRMSE']),f(z['normalized_wRMSE_pct'],1),f(z['signed_bias_pct'],1),f(z['coverage_pct']),f(z['interval_score'])])
    ck('S48 exact CSV cells '+str(origin),[[c.text for c in r.cells] for r in tabs[i].rows[1:]]==want)
for ti,rs in [(3,pool),(4,end)]:
    want=[]
    for o in order:
        n=get(rs,origin=2016,model='innovation_correction',outcome=o,method='native_conditional');e=get(rs,origin=2016,model='innovation_correction',outcome=o,method='prior_empirical_error')
        want.append([o,f(n['coverage_pct']),f(e['coverage_pct']),f(n['mean_width']),f(e['mean_width']),f(n['interval_score']),f(e['interval_score'])])
    ck('S49 exact CSV cells '+str(ti),[[c.text for c in r.cells] for r in tabs[ti].rows[1:]]==want)
want=[]
for o in order:
    for h in range(1,8):
        n=get(hor,origin=2016,model='innovation_correction',outcome=o,method='native_conditional',horizon=h);e=get(hor,origin=2016,model='innovation_correction',outcome=o,method='prior_empirical_error',horizon=h)
        want.append([o,str(h),f(n['normalized_wRMSE_pct'],1),f(n['coverage_pct']),f(e['coverage_pct']),f(e['mean_width']),f(e['interval_score'])])
ck('S50 horizon exact CSV cells',[[c.text for c in r.cells] for ti in [5,6] for r in tabs[ti].rows[1:]]==want)
want=[]
for o in order:
    n=get(ex,origin=2016,model='innovation_correction',outcome=o,method='native_conditional');e=get(ex,origin=2016,model='innovation_correction',outcome=o,method='prior_empirical_error')
    want.append([o,f(n['wRMSE']),f(n['coverage_pct']),f(e['coverage_pct']),f(e['mean_width']),f(e['interval_score'])])
    a=get(pool,origin=2016,model='innovation_correction',outcome=o,method='prior_empirical_error')
    ck('No support adjustment or invalid revised results '+o,all(a[k]=='0' for k in ['invalid_centers','invalid_intervals','support_adjustments']))
    r=get(pool,origin=2016,model='innovation_correction',outcome=o,method='native_conditional');t=get(pool,origin=2016,model='ets',outcome=o,method='native_conditional')
    ck('ETS lower seven-year RMSE '+o,float(t['wRMSE'])<float(r['wRMSE']))
ck('S50 excluding China exact CSV cells',[[c.text for c in r.cells] for r in tabs[7].rows[1:]]==want)
resp=text(docs['Response_Letter.docx'])
ck('Year seven failure disclosed','81.55%' in resp and 'worsened from 59.74 to 65.44' in resp)
ck('Earlier selection of ETS disclosed','earlier development rule selected ETS' in resp)
ck('Public DOI gap retained','does not fulfill the requested public DOI requirement' in resp)
ck('Physical support statement retained','No support intersection altered' in resp)
for n,d in docs.items():
    with zipfile.ZipFile(R/n) as z:ck('DOCX CRC '+n,z.testzip() is None)
    s=text(d)
    ck('No evaluation watermark '+n,not re.search('Aspose|Evaluation Only|truncated here',s))
    ck('No pending placeholders '+n,not re.search(r'\bTODO\b|\bTBD\b|PLACEHOLDER',s))
    m=json.loads((Q/(Path(n).stem+'_pages.json')).read_text(encoding='utf8'))
    ck('Final rendered hash '+n,digest(R/n)==m['output_sha256'])
out={'passed':all(c['passed'] for c in checks),'count':len(checks),'checks':checks}
(O/'practical_validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'passed':out['passed'],'checks':out['count']}))
