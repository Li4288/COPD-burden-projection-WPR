from pathlib import Path
import hashlib, json, csv, shutil
import pypdfium2 as pdfium
from docx import Document

B=Path.cwd(); P=B/'output/JTD_nonnegative_primary_revision_20261113/Review_package'
Q=B/'tmp/nonnegative_primary_qa/Main_figures';Q.mkdir(parents=True,exist_ok=True)
W=P/'Analysis/Working';S=W/'Supplement_32'
figs={}
for i in range(1,6):
    f=P/f'Figures/Fig.{i}.pdf'
    src=S/'Fig.2_regional.pdf' if i==2 else S/f'Fig.{i}.pdf' if i in [1,3] else W/f'Fig.{i}.pdf'
    assert f.read_bytes()==src.read_bytes(), (f,src)
    d=pdfium.PdfDocument(f);assert len(d)==1
    page=d[0];img=page.render(scale=min(2.5,2400/max(page.get_size()))).to_pil()
    img.save(Q/f'Fig.{i}.png')
    figs[f.name]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'pages':len(d),'source':str(src.relative_to(P))}
    d.close()

doc=Document(P/'Submission_documents/Table_1.docx')
print('Table1 shape:',[(len(t.rows),len(t.columns)) for t in doc.tables])
print('Table1 first rows:', [[c.text for c in r.cells] for r in doc.tables[0].rows[:6]])
rows=list(csv.DictReader((W/'Table1_data.csv').open(encoding='utf-8-sig')))
print('CSV first row:',rows[0])
(Q/'figure_checks.json').write_text(json.dumps(figs,ensure_ascii=False,indent=2),encoding='utf8')
files=list(P.rglob('*'));files=[f for f in files if f.is_file()]
print('Package files',len(files),'size MB',round(sum(f.stat().st_size for f in files)/1e6,1))
print('Largest files:',[(str(f.relative_to(P)),round(f.stat().st_size/1e6,1)) for f in sorted(files,key=lambda f:f.stat().st_size,reverse=True)[:8]])
