"""Re-embed a fresh FBX into an existing synchronized Studio shell. No mesh data taken from the previous HTML."""
import base64,json,re,sys,zlib,subprocess,tempfile,hashlib
from pathlib import Path

def enc(b):return base64.b64encode(zlib.compress(b,4))
def replace_data(s,data):
 a=s.index(b'const data=')+11;b=s.index(b',textures={',a);return s[:a]+json.dumps(data,separators=(',',':')).encode()+s[b:]
def embed(fbx,page,dst):
 s=page.read_bytes();digest=hashlib.sha256(fbx.read_bytes()).hexdigest()
 if fbx.stem=='Body':
  with tempfile.TemporaryDirectory() as tmp:
   prefix=Path(tmp)/'body';subprocess.run(['node',str(Path(__file__).with_name('cache.cjs')),str(fbx),str(prefix)],check=True);data=json.loads(prefix.with_suffix('.json').read_text());blob=prefix.with_suffix('.bin').read_bytes()
  assert 'surfaceRig' in data
  base=bytearray();keys=bytearray()
  for m in data['meshes']:
   for field in ('base','ids','uv','tri','edges'):
    r=m[field];p,n=r;r[0]=len(base);base.extend(blob[p:p+n*4])
  for m in data['meshes']:
   for r in m['keys'].values():
    p,n=r;r[0]=len(base)+len(keys);keys.extend(blob[p:p+4*n])
  assert len(keys)%16==0 and len(base)+len(keys)==len(blob);s=replace_data(s,data);a=s.index(b'async function getMesh()');b=s.index(b'function safeSetup',a);s=s[:a]+b"async function getMesh(){let first=unpack('"+enc(base)+b"'),raw=new Uint8Array("+str(len(blob)).encode()+b");raw.set(first);pending=()=>{let b=unpack('"+enc(b''.join(keys[i::16]for i in range(16)))+b"'),n=b.length/16;for(let i=0;i<16;i++)for(let j=0;j<n;j++)raw[first.length+16*j+i]=b[n*i+j];redraw(true)};return raw}\n"+s[b:]
 else:
  a=s.index(b'>',s.index(b'<script type="application/octet-stream"'))+1;b=s.index(b'</script>',a);s=s[:a]+base64.b64encode(fbx.read_bytes())+s[b:]
 s=re.sub(b'<meta name="model-sha256" content="[a-f0-9]+">',b'',s);s=s.replace(b'<head>',b'<head><meta name="model-sha256" content="'+digest.encode()+b'">',1);assert digest.encode() in s;dst.write_bytes(s)
if __name__=='__main__':embed(*map(Path,sys.argv[-3:]))
