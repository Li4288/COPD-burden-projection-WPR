"""Extract location-matched 2040 predictions from published Supplementary Results Table 1.
Run from Supplement_32 with PyMuPDF installed. Supply the published mmc2.pdf as argv[1].
Source: https://ars.els-cdn.com/content/image/1-s2.0-S0140673618316945-mmc2.pdf
"""
import sys,re,csv
from pathlib import Path
import pymupdf
b=Path(__file__).resolve().parent.parent
with (b.parent/'country.csv').open(encoding='utf-8-sig') as f:
 our={r['location']:float(r['count']) for r in csv.DictReader(f) if r['outcome']=='Deaths' and r['year']=='2040' and r['scenario']=='reference'}
with (b/'derived/pooled_locations.csv').open() as f:small={r['location'] for r in csv.DictReader(f)}
aliases={'South Korea':'Republic of Korea','Laos':"Lao People's Democratic Republic",'Vietnam':'Viet Nam','Federated States of Micronesia':'Micronesia (Federated States of)','Brunei':'Brunei Darussalam'}
pdf=pymupdf.open(sys.argv[1]);loc=None;groups={};pages={}
for pn in range(70,3650):
 t=pdf[pn].get_text()
 m=re.search(r'^([^\n]+)\nCause\nYLLs',t)
 if m:
  loc=aliases.get(m[1].strip(),m[1].strip());unit=re.search(r'Deaths \(([^)]+)\)',t[:500])
  if unit:scale=1000 if '1000' in unit[1] else 1
  else:scale=1
  t=t.split('2040 Worse',2)[-1].split('Scenario',1)[-1]
 if loc in our:
  groups.setdefault(loc,[]).append(t)
  if 'Chronic obstructive pulmonary disease' in t:pages[loc]=(pn+1,scale)
num=r'([\d,]+\.\d+)'
triple=rf'\s*{num}\s*\(\s*{num}\s+to\s+{num}\s*\)'
result=[]
for loc,parts in groups.items():
 if loc in small:continue
 t=' '.join(parts);m=re.search(r'Chronic obstructive pulmonary disease'+triple*8,t)
 if not m:continue
 page,scale=pages[loc];n=[float(v.replace(',',''))*scale for v in m.groups()[15:18]]
 result.append(dict(location=loc,pdf_page=page,unit_multiplier=scale,published_2040=n[0],published_lo=n[1],published_hi=n[2],study_adult_2040=our[loc]))
assert result and len(set(r['location'] for r in result))==len(result)
with (b/'derived/foreman_published_2040.csv').open('w',newline='',encoding='utf8') as f:
 wr=csv.DictWriter(f,fieldnames=result[0]);wr.writeheader();wr.writerows(result)
print(len(result),'matched for display;',next(r for r in result if r['location']=='China'))
print('Eligible without extracted row:',set(our)-small-{r['location'] for r in result})

