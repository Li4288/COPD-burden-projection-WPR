from pathlib import Path
from docx import Document
import csv,json,re,hashlib,zipfile,math
B=Path.cwd();O=B/'output/JTD_review_response_strengthened_20261110';OLD=B/'output/JTD_adjusted_model_revision_20261110';A=O/'Analysis/Review_followup'
checks=[]
def ck(name,value):
    checks.append({'check':name,'passed':bool(value)})
    if not value:raise AssertionError(name)
def read(name):return list(csv.DictReader((A/name).open(encoding='utf-8-sig',newline='')))
def textdoc(p):return '\n'.join(p.text for p in Document(p).paragraphs)
def questions(p):
    out={};key=None;active=False
    for p in Document(p).paragraphs:
        t=p.text.strip();m=re.match(r'^(Comment|Question) (\d+):',t)
        if m:key=m[1]+' '+m[2];out[key]=[];active=True
        elif active and t=='Response':active=False
        elif active and t:out[key].append(t)
    return out
ck('All 31 reviewer questions preserved verbatim',questions(OLD/'Revised_documents/Response_Letter.docx')==questions(O/'Revised_documents/Response_Letter.docx') and len(questions(O/'Revised_documents/Response_Letter.docx'))==31)
ck('Clean and marked manuscript text match',textdoc(O/'Revised_documents/Revised_Manuscript.docx')==textdoc(O/'Revised_documents/Revised_Manuscript_marked.docx'))
old=Document(OLD/'Revised_documents/Revised_Manuscript.docx');new=Document(O/'Revised_documents/Revised_Manuscript.docx')
ck('Editable manuscript equation count retained',len(old.element.xpath('.//m:oMath'))==len(new.element.xpath('.//m:oMath'))==17)
abstract=' '.join(p.text for p in new.paragraphs[:5]);ck('Abstract under 250 words',len(abstract.split())<=250)
ck('Abstract includes conditional label and undercoverage','conditional prediction range' in abstract and 'below 95%' in abstract)
ck('Abstract reports material pollution sensitivity','27.1%' in abstract)
for name in ['Innovation/future_predictions.rds','Innovation/holdout_predictions.rds','Working/Table1_data.csv']:
    ck('Main numerical results unchanged '+name,hashlib.sha256((O/'Analysis'/name).read_bytes()).digest()==hashlib.sha256((OLD/'Analysis'/name).read_bytes()).digest())
prof=read('horizon_scaled_errors.csv');cross=read('descriptive_threshold_crossings.csv')
for x in cross:
    vals=sorted([r for r in prof if r['origin']=='2010' and r['outcome']==x['outcome']],key=lambda r:int(r['horizon']))
    yes=[int(r['horizon']) for r in vals if float(r['normalized_wRMSE_pct'])>float(x['threshold_pct'])]
    first=str(min(yes)) if yes else ''
    sustain=[int(v['horizon']) for i,v in enumerate(vals) if all(float(r['normalized_wRMSE_pct'])>float(x['threshold_pct']) for r in vals[i:])]
    ck('Threshold crossing '+x['outcome']+' '+x['threshold_pct'],x['first_crossing']==first and x['first_remaining_above']==(str(min(sustain)) if sustain else ''))
for r in prof:ck('Normalized metric identity '+r['origin']+' '+r['outcome']+' '+r['horizon'],abs(float(r['normalized_wRMSE_pct'])-100*float(r['wRMSE'])/float(r['observed_mean_rate']))<1e-8)
poll=read('additional_exposure_2050_sensitivity.csv')
ck('Pollution table has all scopes models and outcomes',len(poll)==32 and {x['model'] for x in poll}=={'risk4','risk4_pm','risk4_hap','risk6'})
for r in poll:
    ck('Pollution contrast '+r['scope']+' '+r['outcome']+' '+r['model'],abs(float(r['difference'])-(float(r['count'])-float(r['reference'])))<1e-5 and abs(float(r['percent_change'])-100*(float(r['count'])/float(r['reference'])-1))<1e-8)
td=Document(O/'Revised_documents/Additional_Horizon_Exposure_Tables_S41-S43.docx')
ck('New supplement has seven numerical tables',len(td.tables)==7)
for i,outcome in enumerate(['Deaths','DALYs','Prevalence','Incidence']):
    vals=[r for r in prof if r['origin']=='2010' and r['outcome']==outcome];t=td.tables[i]
    expected=[[r['horizon']]+[f'{float(r[k]):,.1f}' for k in ['observed_mean_rate','wRMSE','normalized_wRMSE_pct','relative_absolute_error_pct','signed_bias_pct','coverage_pct']] for r in vals]
    actual=[[c.text for c in row.cells] for row in t.rows[1:]]
    ck('S41 table matches CSV '+outcome,actual==expected)
for j,scope in enumerate(['25 matched locations','SDI below 0.5'],5):
    vals=[]
    names={'risk4':'Four risks','risk4_pm':'+ ambient PM','risk4_hap':'+ household air pollution','risk6':'+ both'}
    for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
        for md in names:
            r=next(x for x in poll if x['scope']==scope and x['outcome']==outcome and x['model']==md)
            vals.append([outcome,names[md],f"{float(r['count']):,.0f}",f"{float(r['difference']):,.0f}",f"{float(r['percent_change']):+.1f}"])
    ck('S43 table matches CSV '+scope,[[c.text for c in row.cells] for row in td.tables[j].rows[1:]]==vals)
manifest=json.loads((A/'revision_manifest.json').read_text(encoding='utf8'))
for name in manifest['edited_docx']:
    p=O/'Revised_documents'/name
    with zipfile.ZipFile(p) as z:
        ck('DOCX ZIP integrity '+name,z.testzip() is None)
        tx=z.read('word/document.xml').decode('utf8')
        ck('No evaluation watermark '+name,'Evaluation Only' not in tx and 'Aspose' not in tx and 'truncated here' not in tx)
    ck('No placeholder '+name,not any(s in textdoc(p) for s in ['__BENCHMARK_TABLE__','TODO','[insert','TBD']))
    if name not in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
        ck('Every heading black '+name,all(all(not r.font.color.rgb or str(r.font.color.rgb).upper()=='000000' for r in p.runs) for p in Document(p).paragraphs if p.style.name.startswith(('Heading','Title','Subtitle'))))
reply=textdoc(O/'Revised_documents/Response_Letter.docx')
for fact in ['not a reproduction of official GBD forecasting','has not yet been published','cannot give validated corrected fractions','have not completed the requested fully harmonized analysis','not an estimated structural change','not a validated population-size cutoff']:
    ck('Unmet requests remain explicit '+fact,fact in reply)
ck('No unsupported universal superiority claim','consistently outperforms all' not in reply)
record={'passed':all(x['passed'] for x in checks),'checks':checks,'count':len(checks),'abstract_words':len(abstract.split()),'new_tables':7}
(O/'final_document_validation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in record.items() if k!='checks'},ensure_ascii=False))
