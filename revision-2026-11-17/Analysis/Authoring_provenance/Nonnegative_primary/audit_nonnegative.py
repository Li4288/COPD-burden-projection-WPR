from pathlib import Path
from docx import Document
from zipfile import ZipFile
import re,json,csv,hashlib
B=Path.cwd();P=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package';R=P/'Submission_documents';N=P/'Analysis/Primary_nonnegative'
report={}
for p in sorted(R.glob('*.docx')):
 d=Document(p);text='\n'.join(x.text for x in d.paragraphs)+'\n'+'\n'.join(c.text for t in d.tables for r in t.rows for c in r.cells)
 (B/'tmp'/('current_'+p.stem+'.txt')).write_text(text,encoding='utf8')
 with ZipFile(p) as z:
  assert z.testzip() is None
  xml=z.read('word/document.xml').decode()
  assert not re.search('Evaluation Only|Created with an evaluation copy|truncated here',xml)
 report[p.name]={'paragraphs':len(d.paragraphs),'tables':len(d.tables),'native_equations':len(d.element.body.xpath('.//m:oMath')),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
old=Document(B/'output/JTD_retained_main_model_20261112/Review_package/Revised_documents/Response_Letter.docx')
new=Document(R/'Response_Letter.docx')
questions=lambda d:[p.text for p in d.paragraphs if re.match(r'^(Comment|Question) \d+:',p.text)]
assert questions(old)==questions(new),(len(questions(old)),len(questions(new)))
assert len(questions(new))==31
main=Document(R/'Revised_Manuscript.docx');mark=Document(R/'Revised_Manuscript_marked.docx')
texts=lambda d:[''.join(p._p.xpath('.//w:t/text() | .//m:t/text()')) for p in d.paragraphs if ''.join(p._p.xpath('.//w:t/text() | .//m:t/text()')).strip()]
assert texts(main)==texts(mark),'clean/marked text differs'
checks={}
for f in ['candidate_reproduction_checks.csv','Crossed_sensitivity/checks.csv']:
 r=list(csv.DictReader((N/f).open(encoding='utf-8-sig')));assert all(x['passed'].upper()=='TRUE' for x in r);checks[f]=r
t1=list(csv.DictReader((P/'Analysis/Working/Table1_data.csv').open(encoding='utf-8-sig')))
assert len(t1)==132
death=next(x for x in t1 if x['location']=='Study aggregate' and x['outcome']=='Deaths')
assert abs(float(death['n50'])-2487207.2835)<.01
rows=list(csv.DictReader((N/'raw_vs_bounded_intervals.csv').open(encoding='utf-8-sig')))
assert all(float(x['point_raw'])==float(x['point_bounded']) for x in rows)
report['questions_preserved']=31;report['clean_marked_identical']=True;report['checks']=checks
(P/'current_document_validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k!='checks'},ensure_ascii=False,indent=2))
