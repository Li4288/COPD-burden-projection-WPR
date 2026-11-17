from pathlib import Path
import argparse
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.section import WD_ORIENT
parser=argparse.ArgumentParser(description='Format the seven-column country-by-outcome Table 1.')
parser.add_argument('results_directory', type=Path)
O=parser.parse_args().results_directory
tab=pd.read_csv(O/'Table1_data.csv')
agg=tab[tab.location=='Study aggregate'].set_index('outcome')
order=['Deaths','DALYs','Prevalence','Incidence']
titles=['deaths','DALYs','prevalent cases','incident cases']
td=Document();s=td.sections[0];s.orientation=WD_ORIENT.LANDSCAPE;s.page_width=Inches(11.69);s.page_height=Inches(8.27)
s.left_margin=s.right_margin=Inches(.55);s.top_margin=s.bottom_margin=Inches(.42)
small=set(tab[(tab.outcome=='Deaths')&(tab.n23<20)].location)|{'Marshall Islands','Nauru','Palau','Tuvalu','Niue','Tokelau'}
for i,ms in enumerate(order):
 rows=tab[(tab.outcome==ms)&(tab.location!='Study aggregate')].sort_values('location').to_dict('records')
 for piece,part in enumerate([[agg.loc[ms].to_dict()|{'location':'Study aggregate'}]+rows[:16],rows[16:]]):
  if i or piece:td.add_page_break()
  h=td.add_paragraph();h.add_run('Table 1. COPD burden by location — '+titles[i]+(' (continued)' if piece else '')).bold=True
  tb=td.add_table(rows=0,cols=7);tb.style='Light Shading Accent 1'
  def addrow(vals):
   for c,vv in zip(tb.add_row().cells,vals):
    para=c.paragraphs[0];para.paragraph_format.space_after=Pt(1);para.paragraph_format.space_before=Pt(0);para.paragraph_format.line_spacing=1
    run=para.add_run(vv);run.font.name='Times New Roman';run.font.size=Pt(8)
  addrow(['Location','2023 count','2050 count (95% PI)','2023 ASR','2050 ASR (95% PI)','Count change (%)','ASR change (%)'])
  for r in part:
   flag=r['location'] in small
   addrow([r['location'],f'{r["n23"]:,.1f}','See note' if flag else f'{r["n50"]:,.0f} ({r["nlo"]:,.0f}–{r["nhi"]:,.0f})',f'{r["asr23"]:.1f}',f'{r["asr50"]:.1f} ({r["alo"]:.1f}–{r["ahi"]:.1f})','—' if flag else f'{r["pct"]:+.1f}',f'{100*(r["asr50"]/r["asr23"]-1):+.1f}'])
  note=td.add_paragraph();note.add_run('Adults aged 15+. ASR per 100,000. Historical counts are source point estimates. Future intervals condition on model parameters, covariates and population. Individual future counts are withheld for the small locations identified in review and locations with fewer than 20 estimated adult deaths in 2023. All contribute to the aggregate. The reporting rule does not establish forecast reliability.').font.size=Pt(8)
td.save(O/'Table 1.docx')
