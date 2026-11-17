import sys,json,pathlib,concurrent.futures,hashlib,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
RAW=ROOT/'inputs'/'NHANES';RAW.mkdir(parents=True,exist_ok=True)
tasks=[]
for year,suffix in [(2007,'E'),(2009,'F'),(2011,'G')]:
    for stem in ['DEMO','OCQ','SMQ','SMQFAM','SPX','MCQ']:
        name=f'{stem}_{suffix}'
        tasks.append((year,name))
def get(item):
    year,name=item;path=RAW/(name+'.xpt')
    url=f'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{year}/DataFiles/{name}.xpt'
    try:
        if not path.exists():
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(req,timeout=40) as r:data=r.read()
            if not data.startswith(b'HEADER RECORD'):raise ValueError('not SAS XPORT')
            path.write_bytes(data)
        data=path.read_bytes()
        return dict(name=name,cycle=year,url=url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),status='downloaded')
    except Exception as e:return dict(name=name,cycle=year,url=url,status='failed',error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:out=list(pool.map(get,tasks))
(ROOT/'inputs'/'NHANES_source_manifest.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
for r in out:print(json.dumps(r))
if any(r['status']!='downloaded' for r in out):sys.exit(1)
