"""From the saved editable .blend, rebuild FBX, then stamp hashes."""
from pathlib import Path
import os,subprocess,sys,json,hashlib
from tempfile import TemporaryDirectory
here=Path(__file__).resolve().parent;root=here.parents[1];k='Anatomia' if (root/'Anatomia-Studio.html').exists() else 'Body';r=root/'reference/models'/('anatomia' if k=='Anatomia' else 'body');src=r/'Blender/Anatomia.blend' if k=='Anatomia' else r/'Blender/Body.blend';fbx=r/'FBX/Anatomia.fbx' if k=='Anatomia' else r/'FBX/Body.fbx';html=root/(k+'-Studio.html');report=root/'model-release.json';env=dict(os.environ,MALLOC_ARENA_MAX='2',MALLOC_MMAP_THRESHOLD_='131072',OPENBLAS_NUM_THREADS='1')
def run(name,*args):subprocess.run([sys.executable,str(here/name),*map(str,args)],env=env,check=True)
if '--stamp-only' not in sys.argv:
 run('joint_rules.py',src)
 run("interaction.py",src);run("verify_interaction.py",src)
 run('verify.py',src);run('verify_anatomy.py',src)
 with TemporaryDirectory(dir=fbx.parent) as tmp:
  # Keep texture paths relative to their final folder during export.
  fresh=fbx.with_name('.next-'+fbx.name)
  try:
   run('export.py',src,fresh);staged=Path(tmp)/fbx.name;fresh.replace(staged);page=Path(tmp)/html.name;run('embed.py',staged,html,page);staged.replace(fbx);page.replace(html)
  finally:fresh.unlink(missing_ok=True)
 run('profile.py',src,fbx)
sidecar=fbx.with_suffix('.anatomy.json')
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(fbx).encode()in html.read_bytes()[:300]
d={'version':json.loads((root/'package.json').read_text())['modelVersion'],'sha256':{f.relative_to(root).as_posix():sha(f) for f in (src,fbx,html,sidecar)}}
if k=='Anatomia':
 data=json.loads((r/'assembly.json').read_text());d['sources']={n:data['sources'][Path(n).name]for n in ['character-body/reference/models/body/Blender/Body.blend','character-face/reference/models/head/Blend/Face.blend']}
for key in json.loads(report.read_text())['sha256']:
 if key not in d['sha256']:d['sha256'][key]=sha(root/key)
report.write_text(json.dumps(d,indent=2)+'\n');run('check_release.py')
