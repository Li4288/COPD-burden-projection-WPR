from pathlib import Path
from copy import deepcopy
import sys,json,re,hashlib
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.path.insert(0,str(Path.cwd()/'tmp/renderdeps'))
import aspose.words as aw
import pypdfium2 as pdfium
from pypdf import PdfReader
from PIL import Image,ImageDraw
from lxml import etree

ROOT=Path('output/JTD_full_revision_20261110/Revised_documents')
QA=Path('tmp/full_revision/qa');QA.mkdir(parents=True,exist_ok=True)
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def xp(el,expr):return etree.XPath(expr,namespaces=NS)(el)

def clone_chunk(source,elements,dest):
 d=Document(source)
 for s in d.sections:
  ln=s._sectPr.find(qn('w:lnNumType'))
  if ln is not None:s._sectPr.remove(ln)
 for el in list(d.element.body):
  if el.tag!=qn('w:sectPr'):d.element.body.remove(el)
 for el in elements:
  e=deepcopy(el)
  # A chunk starts at the same paragraph boundary as the final document page.
  for b in xp(e,'.//w:pageBreakBefore'):b.getparent().remove(b)
  for b in xp(e,'.//w:br[@w:type="page"]'):b.getparent().remove(b)
  d.element.body.sectPr.addprevious(e)
 d.save(dest)
 return d

def render_test(source,elements,path):
 clone_chunk(source,elements,path)
 a=aw.Document(str(path));a.layout_options.comment_display_mode=aw.layout.CommentDisplayMode.HIDE
 pdf=path.with_suffix('.pdf');a.save(str(pdf))
 reader=PdfReader(pdf);texts=[p.extract_text() for p in reader.pages]
 if any('truncated here' in x for x in texts):raise RuntimeError('Evaluation truncated '+str(path))
 return len(reader.pages),texts

def page_boundaries(source):
 d=Document(source);pages=[];group=[];forced=False
 blocks=[]
 for el in d.element.body:
  if el.tag==qn('w:sectPr'):continue
  if xp(el,'.//w:br[@w:type="page"]'):
   if group:blocks.append(group);group=[]
   continue
  if xp(el,'./w:pPr/w:pageBreakBefore[not(@w:val="0") and not(@w:val="false")]') and group:blocks.append(group);group=[]
  group.append(el)
 if group:blocks.append(group)
 # Greedy fit at paragraph boundaries. Test only at a conservative text threshold
 # or after adding tables to reduce renderer calls without skipping any page.
 test=QA/'candidate.docx'
 for block in blocks:
  active=[]
  for el in block:
   text=''.join(xp(el,'.//w:t/text() | .//m:t/text()'))
   if not text.strip() and not xp(el,'.//w:drawing | .//w:pict') and el.tag!=qn('w:tbl'):continue
   candidate=active+[el]
   n,tx=render_test(source,candidate,test)
   if n>1 and active:
    # Keep an ending heading with its following text where possible.
    carry=[]
    while active and active[-1].tag==qn('w:p'):
     e=active[-1];s=xp(e,'./w:pPr/w:pStyle/@w:val');t=''.join(xp(e,'.//w:t/text()'))
     keep=xp(e,'./w:pPr/w:keepNext[not(@w:val="0") and not(@w:val="false")]')
     if keep or (s and s[0].lower().startswith('heading')) or (len(t)<90 and t and not t.endswith('.')):carry.insert(0,active.pop())
     else:break
    if active:pages.append(active)
    active=carry+[el]
    n,tx=render_test(source,active,test)
    if n>1: # A long single block is permitted to paginate naturally and inspected.
     pages.append(active);active=[]
   else:active=candidate
  if active:pages.append(active)
 return pages

def process(source):
 stem=source.stem;manifest=QA/(stem+'_pages.json')
 input_hash=hashlib.sha256(source.read_bytes()).hexdigest()
 record=[]
 pages=page_boundaries(source)
 final=Document(source)
 for el in list(final.element.body):
  if el.tag!=qn('w:sectPr'):final.element.body.remove(el)
 for i,group in enumerate(pages,1):
  if i>1:
   p=OxmlElement('w:p');r=OxmlElement('w:r');br=OxmlElement('w:br');br.set(qn('w:type'),'page');r.append(br);p.append(r);final.element.body.sectPr.addprevious(p)
  for el in group:
   e=deepcopy(el)
   for b in xp(e,'.//w:pageBreakBefore'):b.getparent().remove(b)
   for b in xp(e,'.//w:br[@w:type="page"]'):b.getparent().remove(b)
   final.element.body.sectPr.addprevious(e)
  chunk=QA/(stem+f'_page_{i:02d}.docx')
  n,texts=render_test(source,group,chunk)
  pp=pdfium.PdfDocument(chunk.with_suffix('.pdf'))
  for j in range(len(pp)):
   pg=pp[j];bmp=pg.render(scale=1.5);bmp.to_pil().save(QA/(stem+f'_page_{i:02d}_{j+1}.png'));bmp.close();pg.close()
  pp.close()
  record.append({'page_group':i,'rendered_pages':n,'body_elements':len(group),'characters':sum(map(len,texts)),'text':texts})
 final.save(source)
 manifest.write_text(json.dumps({'file':str(source),'input_sha256':input_hash,'output_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'pages':record},ensure_ascii=False,indent=2),encoding='utf8')
 print(stem,len(record),'groups',sum(r['rendered_pages'] for r in record),'pages',flush=True)
 # Two pages per contact sheet. Full-size PNGs are retained for direct inspection.
 pngs=sorted(QA.glob(stem+'_page_*.png'))
 for start in range(0,len(pngs),2):
  ims=[Image.open(p).convert('RGB') for p in pngs[start:start+2]]
  w=max(i.width for i in ims);h=max(i.height for i in ims)
  canvas=Image.new('RGB',(w*2,h+40),'#dddddd');draw=ImageDraw.Draw(canvas)
  for k,im in enumerate(ims):canvas.paste(im,(k*w,40));draw.text((k*w+10,10),pngs[start+k].name,fill='black')
  canvas.save(QA/(stem+f'_contact_{start//2+1:02d}.jpg'),quality=88)
 return record

if __name__=='__main__':
 selected=sys.argv[1:]
 files=[ROOT/x for x in selected] if selected else sorted(ROOT.glob('*.docx'))
 for file in files:process(file)
