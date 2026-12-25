"""Refresh provenance only; the browser loads the project FBX itself."""
import hashlib,re,sys
from pathlib import Path

def stamp(fbx,page,dst):
 with fbx.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 s=page.read_text();assert 'id="studio-files"' in s and '/FBX/'+fbx.name in s
 s=re.sub(r'(<meta name="model-sha256" content=")[a-f0-9]+',lambda m:m[1]+digest,s)
 if fbx.stem=='Body':
  module=(Path(__file__).resolve().parents[2]/'src/response.js').read_text().replace('export function','function')
  i=s.index('/*ResponseStart*/');j=s.index('/*ResponseEnd*/',i)
  s=s[:i]+'/*ResponseStart*/\n'+module+s[j:]
 dst.write_text(s)
if __name__=='__main__':stamp(*map(Path,sys.argv[-3:]))
