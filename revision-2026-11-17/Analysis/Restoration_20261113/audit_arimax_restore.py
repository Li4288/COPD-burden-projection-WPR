from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from docx import Document
import csv,json,re,hashlib
B=Path.cwd();P=B/'output/JTD_ARIMAX_restored_revision_20261113/Review_package';D=P/'Submission_documents';A=P/'Analysis';N=A/'Restoration_20261113';OLD=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def content(p):
 d=Document(p)
 return [str(''.join(etree.XPath('.//w:t/text() | .//m:t/text()',namespaces=NS)(e))) for e in d.element.body if ''.join(etree.XPath('.//w:t/text() | .//m:t/text()',namespaces=NS)(e)).strip()]
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def questions(doc):
 result={};key=None;reading=False
 for p in doc.paragraphs:
  if re.match(r'^(Comment|Question) \d+:',p.text):key=p.text;result[key]=[];reading=True
  elif p.text in ['Response','Reply'] or p.text.startswith('Response:'):reading=False
  elif reading and p.text.strip():result[key].append(p.text)
 return result
checks={};files=list(D.glob('*.docx'))
checks['six_current_docx']=len(files)==6
for p in files:
 with ZipFile(p) as z:
  assert z.testzip() is None
  for n in z.namelist():
   if n.endswith('.xml'):
    xml=z.read(n).decode('utf8');assert not re.search('Evaluation Only|Created with an evaluation|truncated here',xml),p
checks['docx_archives_valid_and_no_QA_watermarks']=True
checks['clean_marked_text_and_math_identical']=content(D/'Revised_Manuscript.docx')==content(D/'Revised_Manuscript_marked.docx')
oq=questions(Document(OLD/'Submission_documents/Response_Letter.docx'));nq=questions(Document(D/'Response_Letter.docx'))
checks['all_31_reviewer_questions_verbatim']=len(nq)==31 and oq==nq
main=Document(D/'Revised_Manuscript.docx');oldmain=Document(OLD/'Submission_documents/Revised_Manuscript.docx')
eq=lambda d:[etree.tostring(x) for x in d.element.body.xpath('.//m:oMath')]
checks['native_equations_preserved']=eq(main)==eq(oldmain)
checks['primary_forecasts_unchanged']=sha(A/'Primary_nonnegative/future_predictions.rds')==sha(OLD/'Analysis/Primary_nonnegative/future_predictions.rds')
for name in ['main_metrics.csv','all_benchmark_metrics.csv','main_horizon_metrics.csv']:
 checks[name+'_unchanged']=sha(A/'Primary_nonnegative'/name)==sha(OLD/'Analysis/Primary_nonnegative'/name)
appendix=Document(D/'Supplementary_Appendix.docx');oldap=Document(OLD/'Submission_documents/Supplementary_Appendix.docx')
table=lambda t:[[c.text for c in r.cells] for r in t.rows]
checks['S1_all_original_comparisons_including_7_year_retained']=table(appendix.tables[0])==table(oldap.tables[0])
checks['S2_all_horizon_and_coverage_results_retained']=all(table(appendix.tables[i])==table(oldap.tables[i]) for i in [1,2,3])
checks['all_18_supplement_tables']=all(re.search(r'\bTable S'+str(i)+r'\b','\n'.join(content(D/'Supplementary_Appendix.docx'))) for i in range(1,19))
checks['all_17_supplement_figures']=all(re.search(r'\bFigure S'+str(i)+r'\b','\n'.join(content(D/'Supplementary_Figures_S1-S17.docx'))) for i in range(1,18))
tt=Document(D/'Table_1.docx');ot=Document(OLD/'Submission_documents/Table_1.docx')
actual=[ [c.text for c in r.cells] for t in tt.tables for r in t.rows[1:]]
expected=[]
for t in ot.tables:
 for r in t.rows[1:]:
  vals=[c.text for c in r.cells]
  for i in [2,4]:vals[i]=vals[i].split(' (')[0]
  expected.append(vals)
checks['all_132_main_table_centers_exact_and_no_2050_interval']=len(actual)==132 and actual==expected
checks['fresh_pollution_aggregation_matches_saved_results']=all(r['passed']=='TRUE' for r in read(N/'pollution_aggregation_check.csv'))
poll=read(N/'same_specification_pollution_2050.csv');vals=[]
for sc in ['25 matched locations','SDI below 0.5']:
 for out in ['Deaths','DALYs','Prevalence','Incidence']:
  for model in ['risk4','risk4_pm','risk4_hap','risk6']:
   r=next(r for r in poll if r['scope']==sc and r['outcome']==out and r['model']==model)
   vals.append([sc,out,{'risk4':'Four risks unrestricted','risk4_pm':'Plus ambient PM','risk4_hap':'Plus household pollution','risk6':'Plus both exposures'}[model],f'{float(r["count"])/1e6:,.3f}',f'{float(r["percent_change"]):+.2f}'])
checks['S11_all_32_same_specification_counts_and_changes_exact']=[ [c.text for c in r.cells] for t in appendix.tables[22:26] for r in t.rows[1:]]==vals
checks['matched_2016_Foreman_comparison_present']=any(r.cells[0].text=='2016' and r.cells[3].text=='30.46' and r.cells[5].text=='83.55' for r in appendix.tables[33].rows)
checks['public_release_not_claimed_complete']='remains pending' in '\n'.join(content(D/'Revised_Manuscript.docx'))
for p in files:
 (B/'tmp/restore_sources'/(p.stem+'_final.txt')).write_text('\n'.join(content(p)),encoding='utf8')
record={'checks':checks,'passed':all(checks.values()),'docx_sha256':{p.name:sha(p) for p in files},'equation_count':len(eq(main))}
(N/'document_numeric_audit.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(record,ensure_ascii=False,indent=2));assert record['passed']
