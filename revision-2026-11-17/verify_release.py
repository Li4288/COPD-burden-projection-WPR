from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parent
items=json.loads((p/"release_manifest.json").read_text(encoding="utf8"))
for x in items:
 f=p/x["path"]
 assert f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==x["sha256"],x["path"]
print("PASS",len(items),"released files verified")
