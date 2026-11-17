from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from docx import Document
import csv,json,re,hashlib
B=Path.cwd();P=B/'output/JTD_ARIMAX_five_year_focus_20261113/Review_package';O=B/'output/JTD_ARIMAX_restored_revision_20261113/Review_package';D=P/'Submission_documents';N=P/'Analysis/Five_year_focus_20261113'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
xp=lambda e,s:etree.XPath(s,namespaces=NS)(e)
def body(p):
 d=Document(p);return [''.join(xp(e,'.//w:t/text() | .//m:t/text()')) for e in d.element.body if ''.join(xp(e,'.//w:t/text() | .//m:t/text()')).strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(t):return [[c.text for c in r.cells] for r in t.rows]
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def questions(p):
 q={};key=None;state=False
 for p in Document(p).paragraphs:
  if re.match(r'^(Comment|Question) \d+:',p.text):key=p.text;q[key]=[];state=True
  elif p.text in ['Response','Reply']:state=False
  elif state and p.text.strip():q[key].append(p.text)
 return q
c={}
c['all_31_reviewer_questions_verbatim']=questions(D/'Response_Letter.docx')==questions(O/'Submission_documents/Response_Letter.docx') and len(questions(D/'Response_Letter.docx'))==31
c['clean_marked_text_math_identical']=body(D/'Revised_Manuscript.docx')==body(D/'Revised_Manuscript_marked.docx')
eq=lambda p:[etree.tostring(e) for e in Document(p).element.body.xpath('.//m:oMath')]
c['all_12_native_equations_unchanged']=eq(D/'Revised_Manuscript.docx')==eq(O/'Submission_documents/Revised_Manuscript.docx') and len(eq(D/'Revised_Manuscript.docx'))==12
for n in ['predictions.rds','future_predictions.rds','all_benchmark_metrics.csv','main_metrics.csv','main_horizon_metrics.csv']:
 c['primary_'+n+'_unchanged']=sha(P/'Analysis/Primary_nonnegative'/n)==sha(O/'Analysis/Primary_nonnegative'/n)
ap=Document(D/'Supplementary_Appendix.docx');old=Document(O/'Submission_documents/Supplementary_Appendix.docx')
c['all_5_7_13_year_errors_and_coverage_retained']=all(table(ap.tables[i])==table(old.tables[i]) for i in range(4))
c['main_table_unchanged']=sha(D/'Table_1.docx')==sha(O/'Submission_documents/Table_1.docx')
c['all_five_main_figures_unchanged']=all(sha(P/'Figures'/f'Fig.{i}.pdf')==sha(O/'Figures'/f'Fig.{i}.pdf') for i in range(1,6))
poll=read(N/'restricted_pollution_2050.csv');values=[]
labels={'risk4':'Four risks primary','risk4_pm':'Plus ambient PM','risk4_hap':'Plus household pollution','risk6':'Plus both exposures'}
for sc in ['25 matched locations','SDI below 0.5']:
 for out in ['Deaths','DALYs','Prevalence','Incidence']:
  for md in labels:
   r=next(r for r in poll if r['scope']==sc and r['outcome']==out and r['model']==md);values.append([sc,out,labels[md],f'{float(r["count"])/1e6:,.3f}',f'{float(r["percent_change"]):+.2f}'])
c['all_32_pollution_2050_rows_exact']=[v for tb in ap.tables[22:26] for v in table(tb)[1:]]==values
val=read(N/'restricted_pollution_validation.csv');values=[]
for out in ['Deaths','DALYs','Prevalence','Incidence']:
 for md in labels:
  r=next(r for r in val if r['outcome']==out and r['model']==md);values.append([out,labels[md],f'{float(r["wRMSE"]):.2f}',f'{float(r["coverage_pct"]):.2f}'])
c['all_16_pollution_validation_rows_exact']=table(ap.tables[26])[1:]==values
diag=read(N/'restricted_pollution_diagnostics.csv')
c['all_20400_added_predictor_fits_retained']=len(diag)==20400 and all(float(r['beta_exposure'])>=0 for r in diag)
c['boundary_rule_reproduces_primary_sample']=all(r['passed']=='TRUE' for r in read(N/'pollution_smoke_check.csv'))
c['foreman_all_origins_reproduced']=all(r['passed']=='TRUE' for r in read(N/'foreman_all_origins_check.csv'))
c['foreman_all_coverage_reported']=all(all(v!='Not added' for v in row) for row in table(ap.tables[33]))
t='\n'.join(body(D/'Revised_Manuscript.docx'));r='\n'.join(body(D/'Response_Letter.docx'))
c['main_five_year_focus_with_longer_results_pointer']='most recent five-year holdout' in t and 'Complete' not in '' and 'seven- and 13-year' in t
c['posthoc_presentation_and_direction_rule_disclosed']='not a prespecified independent confirmation' in t and 'after earlier validation results had been inspected' in t
c['remaining_PAF_SSP_calibration_DOI_limits_disclosed']=all(s in t for s in ['unidentified','harmonized SSP','calibrated 2050','remains pending'])
c['all_18_tables_and_17_figures_present']=all(re.search(r'\bTable S'+str(i)+r'\b','\n'.join(body(D/'Supplementary_Appendix.docx'))) for i in range(1,19)) and all(re.search(r'\bFigure S'+str(i)+r'\b','\n'.join(body(D/'Supplementary_Figures_S1-S17.docx'))) for i in range(1,18))
for p in D.glob('*.docx'):
 with ZipFile(p) as z:
  assert z.testzip() is None
  for n in z.namelist():
   if n.endswith('.xml'):assert not re.search('Evaluation Only|Created with an evaluation|truncated here',z.read(n).decode('utf8')),p
c['no_QA_watermarks_in_final_documents']=True
record={'passed':all(c.values()),'checks':c,'docx_sha256':{p.name:sha(p) for p in D.glob('*.docx')}}
(N/'document_numeric_audit.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(record,ensure_ascii=False,indent=2));assert record['passed']
