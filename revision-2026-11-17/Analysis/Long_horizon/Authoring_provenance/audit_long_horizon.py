from pathlib import Path
import hashlib,json,csv,re,zipfile,math
from docx import Document
from lxml import etree

B=Path.cwd();O=B/'output/JTD_long_horizon_validation_20261110';OLD=B/'output/JTD_review_response_strengthened_20261110';R=O/'Revised_documents';A=O/'Analysis/Long_horizon'
checks=[]
def ck(name,passed):
    checks.append({'check':name,'passed':bool(passed)})
    assert passed,name
def rows(n):return list(csv.DictReader((A/n).open(encoding='utf-8-sig',newline='')))
def get(rs,**kw):return next(x for x in rs if all(x[k]==str(v) for k,v in kw.items()))
ns={'m':'http://schemas.openxmlformats.org/officeDocument/2006/math','w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
def alltext(d):return '\n'.join(d.element.body.xpath('.//w:t/text() | .//m:t/text()'))
docs={n:Document(R/n) for n in json.loads((A/'revision_manifest.json').read_text(encoding='utf8'))['edited_docx']}
oldresp=Document(OLD/'Revised_documents/Response_Letter.docx');newresp=docs['Response_Letter.docx']
def questions(d):
    pp=d.paragraphs;out=[]
    for i,p in enumerate(pp):
        if re.match(r'^(Comment|Question) \d+:',p.text):
            j=i+1;parts=[]
            while j<len(pp) and pp[j].text!='Response':
                if pp[j].text.strip():parts.append(pp[j].text)
                j+=1
            out.append((p.text,'\n'.join(parts)))
    return out
ck('All 31 original questions preserved verbatim',len(questions(newresp))==31 and questions(oldresp)==questions(newresp))
ck('Manuscript clean and marked text identical',alltext(docs['Revised_Manuscript.docx'])==alltext(docs['Revised_Manuscript_marked.docx']))
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
    eq=len(docs[name].element.body.xpath('.//m:oMath'));ck('17 native equations '+name,eq==17)
    ck('Additional long horizon results present '+name,'504.67, 3,895.42, 2,517.15, 199.51' in alltext(docs[name]))
    ck('Interval update limitations '+name,'not an interval that could have been issued in 1996' in alltext(docs[name]))
    ck('No unsupported calibration claim '+name,'Those ranges remain conditional and uncalibrated for 27-year accuracy' in alltext(docs[name]))
for n in ['Innovation/future_predictions.rds','Innovation/holdout_predictions.rds','Working/Table1_data.csv']:
    ck('Main numerical outputs unchanged '+n,hashlib.sha256((O/'Analysis'/n).read_bytes()).hexdigest()==hashlib.sha256((OLD/'Analysis'/n).read_bytes()).hexdigest())
ck('Earlier new table supplement unchanged',(R/'Additional_Horizon_Exposure_Tables_S41-S43.docx').read_bytes()==(OLD/'Revised_documents/Additional_Horizon_Exposure_Tables_S41-S43.docx').read_bytes())
end=rows('endpoint_metrics.csv');factors=rows('interval_update_factors.csv');updated=rows('interval_update_2023_metrics.csv');reg=rows('regional_endpoint_conditional_intervals.csv')
ck('All 60 endpoint records',len(end)==60)
for z in end:
    ck('Normalized RMSE '+str((z['origin'],z['model'],z['outcome'])),math.isclose(float(z['normalized_wRMSE_pct']),100*float(z['wRMSE'])/float(z['observed_mean_rate']),rel_tol=1e-12))
    ck('Training and horizon '+str((z['origin'],z['model'],z['outcome'])),int(z['training_n'])==int(z['origin'])-1989 and int(z['horizon'])==2023-int(z['origin']) and int(z['n'])==1088)
for z in factors:
    ck('Calibration excludes test '+z['outcome'],z['calibration_last_year']=='2022' and z['calibration_first_year']=='2016' and z['calibration_n']=='7616')
    n=get(end,origin=1996,model='innovation_correction',outcome=z['outcome']);u=get(updated,outcome=z['outcome'])
    ck('Update keeps centers and RMSE '+z['outcome'],n['wRMSE']==u['wRMSE'] and n['predicted_mean_rate']==u['predicted_mean_rate'])
ck('2003 prior five-year forecasts reproduced',len(rows('five_year_reproduction.csv'))==20 and max(abs(float(x['difference'])) for x in rows('five_year_reproduction.csv'))<1e-8)
ck('All numerical pipeline checks',all(x['passed']=='TRUE' for x in rows('analysis_checks.csv')))
ck('Regional native intervals never falsely reported as covering',all(x['covers']=='FALSE' for x in reg if x['model']=='innovation_correction'))
ck('Full fit diagnostics count',sum(int(x['fits']) for x in rows('fit_summary.csv'))==52224)

tab=docs['Long_Horizon_Assessment_Tables_S44-S47.docx'].tables
ck('6 new tables',len(tab)==6)
order=['Deaths','DALYs','Prevalence','Incidence'];mods=['original','innovation_correction','arima','ets','drift'];labels={'original':'Original ARIMAX','innovation_correction':'Revised ARIMAX','arima':'ARIMA','ets':'ETS','drift':'Drift'}
def f(v,n=2):return f'{float(v):,.{n}f}'
for i,origin in enumerate([1996,2000,2003]):
    expected=[]
    for o in order:
        for md in mods:
            z=get(end,origin=origin,model=md,outcome=o)
            expected.append([o,labels[md],f(z['wRMSE']),f(z['normalized_wRMSE_pct'],1),f(z['relative_absolute_error_pct'],1),f(z['signed_bias_pct'],1),f(z['coverage_pct'])])
    ck('Table S44 exact cells '+str(origin),[[c.text for c in r.cells] for r in tab[i].rows[1:]]==expected)
width=rows('interval_width_diagnostics.csv');expected=[]
for o in order:
    n=get(end,origin=1996,model='innovation_correction',outcome=o);u=get(updated,outcome=o);a=get(factors,outcome=o);w=get(width,model='interval_update_diagnostic',outcome=o)
    expected.append([o,f(n['coverage_pct']),f(a['multiplier'],1),f(u['coverage_pct']),f'{float(w["mean_width"]):.2e}',f(w['weighted_median_width'],1)])
ck('Table S45 exact cells',[[c.text for c in r.cells] for r in tab[3].rows[1:]]==expected)
expected=[]
for origin in [1996,2000,2003]:
    for o in order:
        z=get(reg,origin=origin,model='innovation_correction',outcome=o,assumed_error_rho=0)
        expected.append([str(2023-origin),o,f(z['observed_count'],0),f(z['center_count'],0),f(z['bias_pct'],1),f(z['lower'],0)+' to '+f(z['upper'],0),'Yes' if z['covers']=='TRUE' else 'No'])
ck('Table S46 exact cells',[[c.text for c in r.cells] for r in tab[4].rows[1:]]==expected)
expected=[];ex=rows('endpoint_metrics_excluding_China.csv');ux=rows('interval_update_excluding_China.csv')
for o in order:
    n=get(ex,origin=1996,model='innovation_correction',outcome=o);u=get(ux,outcome=o)
    expected.append([o,f(n['wRMSE']),f(n['signed_bias_pct'],1),f(n['coverage_pct']),f(u['coverage_pct']),f'{float(u["mean_interval_width"]):.2e}'])
ck('Table S47 exact cells',[[c.text for c in r.cells] for r in tab[5].rows[1:]]==expected)
for n,d in docs.items():
    with zipfile.ZipFile(R/n) as z:ck('DOCX CRC '+n,z.testzip() is None)
    text=alltext(d)
    ck('No evaluation watermarks in DOCX '+n,'Aspose' not in text and 'Evaluation Only' not in text and 'truncated here' not in text)
    ck('No pending placeholders '+n,not re.search(r'\bTODO\b|\bTBD\b|PLACEHOLDER',text))
ck('Obsolete no-27year assertion removed','there is no 27-year holdout' not in alltext(newresp))
ck('Direct 27year reply contains numerical failures','0.75%, 0.29%, 0.08%, 0.05%' in alltext(newresp))
out={'passed':all(x['passed'] for x in checks),'count':len(checks),'checks':checks}
(O/'long_horizon_validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'passed':out['passed'],'checks':out['count']},ensure_ascii=False))
