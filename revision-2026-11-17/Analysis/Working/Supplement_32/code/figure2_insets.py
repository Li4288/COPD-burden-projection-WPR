"""Draw the four outcome panels from Natural Earth map units and the fitted rate changes."""
import csv, json, math
from pathlib import Path
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfgen.canvas import Canvas
import pypdfium2 as pdfium

root=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((root.parent/"country_changes.csv").open(encoding="utf-8-sig")))
codes=dict(zip(["American Samoa","Australia","Brunei Darussalam","Cambodia","China","Cook Islands","Fiji","Guam","Indonesia","Japan","Kiribati","Lao People's Democratic Republic","Malaysia","Marshall Islands","Micronesia (Federated States of)","Mongolia","Nauru","New Zealand","Niue","Northern Mariana Islands","Palau","Papua New Guinea","Philippines","Republic of Korea","Samoa","Singapore","Solomon Islands","Tokelau","Tonga","Tuvalu","Vanuatu","Viet Nam"],
               "ASM AUS BRN KHM CHN COK FJI GUM IDN JPN KIR LAO MYS MHL FSM MNG NRU NZL NIU MNP PLW PNG PHL KOR WSM SGP SLB TKL TON TUV VUT VNM".split()))
outcomes=["Deaths","DALYs","Prevalence","Incidence"]
rates={(codes[r["location"]],r["outcome"]):float(r["annual"]) for r in rows}
assert len(rates)==128 and all(math.isfinite(v) for v in rates.values())
sparse={codes[r["location"]] for r in csv.DictReader((root/"derived/pooled_locations.csv").open())}
# Each rectangle is a continuous geographic window. Label anchors select actual
# mapped land near the indicated longitude and latitude; label positions use frame fractions.
windows=[
 ("Maritime Southeast Asia",(100,-5,121,9),[
  ("SGP","Singapore",103.82,1.34,.03,.25),("BRN","Brunei",114.7,4.6,.68,.84)]),
 ("Western Micronesia",(131,4,150,21),[
  ("PLW","Palau",134.5,7.4,.04,.34),("GUM","Guam",144.78,13.45,.50,.36),("MNP","N. Marianas",145.75,15.2,.45,.86)]),
 ("Central Micronesia",(155,-3,177,13),[
  ("FSM","Pohnpei (FSM)",158.2,6.9,.02,.68),("MHL","Marshall Is.",171.2,7.1,.56,.84),
  ("NRU","Nauru",166.93,-.52,.23,.10),("KIR","Kiribati",172.98,1.45,.65,.31)]),
 ("Melanesia",(153,-22,172,-4),[
  ("PNG","Bougainville (PNG)",155.5,-6.3,.03,.84),("SLB","Solomon Is.",160.1,-9.6,.44,.58),("VUT","Vanuatu",167.2,-15.4,.48,.13)]),
 ("Fiji, Tuvalu and Tonga",(175,-23,188,-5),[
  ("FJI","Fiji",178.0,-17.8,.03,.39),("TUV","Tuvalu",179.2,-8.5,.46,.83),("TON","Tonga",184.8,-21.1,.55,.19)]),
 ("Central Polynesia",(185,-24,204,-6),[
  ("TKL","Tokelau",188.15,-9.2,.03,.86),("WSM","Samoa",188.2,-13.85,.03,.65),
  ("ASM","Am. Samoa",189.3,-14.3,.41,.52),("NIU","Niue",190.1,-19.05,.08,.18),("COK","Cook Is.",200.2,-21.2,.67,.28)])]
data=json.loads((root/"cache/inset_boundaries.geojson").read_text(encoding="utf8"))
polygons=[]
def bbox(r):
 return min(p[0] for p in r),min(p[1] for p in r),max(p[0] for p in r),max(p[1] for p in r)
def intersects(a,b):
 return a[0]<=b[2] and b[0]<=a[2] and a[1]<=b[3] and b[1]<=a[3]
def area(r):
 return abs(sum(x*y1-x1*y for (x,y),(x1,y1) in zip(r,r[1:])))/2
for f in data["features"]:
 prop=f["properties"];code=prop["GU_A3"]
 if code in ("PNX","PNB","KNX"):code=prop["ADM0_A3"]
 geo=f["geometry"];parts=geo["coordinates"] if geo["type"]=="MultiPolygon" else [geo["coordinates"]]
 for part in parts:
  rings=[[(x%360,y) for x,y,*_ in ring] for ring in part]
  box=bbox(rings[0])
  if box[2]-box[0]>180 or not intersects(box,(40,-65,256,74)):continue
  polygons.append((code,rings,box,area(rings[0])))
assert set(codes.values()) <= {p[0] for p in polygons}

def thin(r,t):
 if not t:return r
 result=[r[0]]
 for x,y in r[1:-1]:
  if abs(x-result[-1][0])+abs(y-result[-1][1])>=t:result.append((x,y))
 result.append(r[-1])
 return result if len(result)>=4 else r
lo=HexColor("#20637e");mid=HexColor("#fff8e9");hi=HexColor("#ae4232")
span=max(abs(v) for v in rates.values())
def fill(v):
 end=hi if v>=0 else lo
 frac=min(abs(v)/span,1)
 return Color(*(a+(b-a)*frac for a,b in zip(mid.rgb(),end.rgb())))
sea=HexColor("#f2f6f7");land=HexColor("#d8dedf");ink=HexColor("#20343b");muted=HexColor("#52646b")
c=Canvas(str(root/"Fig.2_regional.pdf"),pagesize=(1080,1060),pageCompression=1)
c.setTitle("Figure 2 | COPD rate changes and geographic insets")
def label(x,y,s,size=9,bold=False,color=ink):
 c.setFillColor(color);c.setFont("Helvetica-Bold" if bold else "Helvetica",size);c.drawString(x,y,s)
def viewport(x,y,w,h,bounds,outcome,labels=None):
 x0,y0,x1,y1=bounds;cx=(x0+x1)/2;cy=(y0+y1)/2;aspect=math.cos(math.radians(cy))
 scale=min(w/((x1-x0)*aspect),h/(y1-y0));sx=scale*aspect;sy=scale
 def point(a,b):return x+w/2+(a-cx)*sx,y+h/2+(b-cy)*sy
 extent=(cx-w/(2*sx),cy-h/(2*sy),cx+w/(2*sx),cy+h/(2*sy))
 c.saveState();c.setFillColor(sea);c.rect(x,y,w,h,fill=1,stroke=0)
 clip=c.beginPath();clip.rect(x,y,w,h);c.clipPath(clip,stroke=0);seen=set()
 for code,rings,box,_ in polygons:
  if not intersects(box,extent):continue
  eligible=(code,outcome) in rates
  c.setFillColor(fill(rates[code,outcome]) if eligible else land)
  c.setStrokeColor(HexColor("#61767a") if eligible else HexColor("#aab8ba"))
  c.setLineWidth(.22)
  path=c.beginPath()
  for ring in rings:
   rr=thin(ring,.055 if labels is None else .002)
   path.moveTo(*point(*rr[0]))
   for a,b in rr[1:]:path.lineTo(*point(a,b))
   path.close()
  c.drawPath(path,fill=1,stroke=1,fillMode=0)
  if eligible:seen.add(code)
 if labels:
  for code,name,lon,lat,fx,fy in labels:
   candidates=[p for p in polygons if p[0]==code and intersects(p[2],bounds)]
   assert candidates, (name,bounds)
   ring=min(candidates,key=lambda p:(.5*(p[2][0]+p[2][2])-lon)**2+(.5*(p[2][1]+p[2][3])-lat)**2)[1][0]
   a,b=min(ring,key=lambda q:(q[0]-lon)**2+(q[1]-lat)**2)
   ax,ay=point(a,b);assert x<=ax<=x+w and y<=ay<=y+h
   tx=x+fx*w;ty=y+fy*h;sz=7.3
   title=name+("*" if code in sparse else "")
   width=c.stringWidth(title,"Helvetica-Bold",sz)
   c.setLineWidth(.37);c.setStrokeColor(muted);c.line(ax,ay,max(tx,min(ax,tx+width)),ty-1)
   c.setFillColor(sea);c.rect(tx-1,ty-1,width+2,sz+1,stroke=0,fill=1)
   label(tx,ty,title,sz,True)
   value=round(rates[code,outcome],1) or 0.0
   label(tx,ty-7.3,f"{value:+.1f}%",7,color=muted)
 c.restoreState();c.setStrokeColor(HexColor("#c5d1d4"));c.setLineWidth(.45);c.rect(x,y,w,h,stroke=1)
 return seen
label(26,1025,"Change in adult age-standardized COPD rates",24,True)
label(27,1005,"Reference projections for 32 Western Pacific locations, 2023–2050",12,color=muted)
# A single continuous color scale for all four panels.
lx,ly,lw=741,1017,290
label(lx,1033,"Average annual change (%)",10,True)
for j in range(180):
 c.setFillColor(fill(span*(2*j/179-1)));c.rect(lx+lw*j/180,ly,lw/180+.02,6,stroke=0,fill=1)
for tick in (-2,-1,0,1,2):
 tx=lx+lw*(tick+span)/(2*span);c.setFillColor(muted);c.setFont("Helvetica",8);c.drawCentredString(tx,ly-11,str(tick))
for i,outcome in enumerate(outcomes):
 x=26+(i%2)*526;top=976-(i//2)*449
 label(x,top,"ABCD"[i]+"   "+outcome,16,True)
 main=(73,-49,210,56)
 seen=viewport(x+72,top-177,360,168,main,outcome)
 for k,(name,box,labels) in enumerate(windows):
  left=x+(k%3)*170;ytop=top-195-(k//3)*116
  label(left,ytop,name,10,True)
  seen.update(viewport(left,ytop-101,162,95,box,outcome,labels))
 assert set(codes.values())<=seen
 c.setStrokeColor(HexColor("#d7e0e1"));c.line(x,top-424,x+504,top-424)
label(26,65,"Reading the maps",10,True)
label(26,49,"Each inset shows a continuous geographic area. Labels give the location-wide annual change, rounded to one decimal place; island positions follow their mapped coastlines.",9.4)
label(26,34,"* Sparse-data location: projected rates are less reliable. Gray land is outside the analysis. Boundaries: Natural Earth 1:10m, v5.1.1.",9.4,color=muted)
c.showPage();c.save()
pdf=pdfium.PdfDocument(str(root/"Fig.2_regional.pdf"))
pdf[0].render(scale=2).to_pil().save(root/"fig/Fig.2_regional.png")

