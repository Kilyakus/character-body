"""Check provenance of the model, FBX and Studio without loading Blender."""
from pathlib import Path
import hashlib,json,sys
p=Path(__file__).resolve().parents[2]
def sha(f):
 with f.open('rb')as src:return hashlib.file_digest(src,'sha256').hexdigest()
report=json.loads((p/'model-release.json').read_text())
for key,digest in report['sha256'].items():
 if sha(p/key)!=digest:raise SystemExit('Out of sync: '+key)
fbx=next(k for k in report['sha256']if k.endswith('.fbx'));studio=next(k for k in report['sha256'] if k.endswith('.html'))
assert report['sha256'][fbx].encode() in (p/studio).read_bytes()[:300]
if 'sources' in report:
 for file,digest in report['sources'].items():
  src=p.parent/file
  if src.is_file() and sha(src)!=digest:raise SystemExit('Rebuild from updated '+file)
print('OK:',p.name,report['version'])
