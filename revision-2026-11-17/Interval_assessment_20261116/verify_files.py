from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parent
rows=json.loads((root/'FILE_MANIFEST.json').read_text(encoding='utf8'))
for r in rows:
 p=root/r['file'];assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'],r['file']
print('VERIFIED',len(rows),'files; SHA256 and bytes match')
