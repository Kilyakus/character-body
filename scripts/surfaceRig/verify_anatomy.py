import sys,json,bpy,math,numpy as np
from pathlib import Path
from anatomy import xyz
path=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False);b=bpy.data.objects['Body'];r=b.find_armature();K=b.data.shape_keys;keys=K.key_blocks;profile=json.loads(b['AnatomyProfile']);assert profile==json.loads(b['BodySchema'])['physics']['contact']['springRig']['anatomy']==json.loads(b['PhysicsSchema'])['contact']['springRig']['anatomy']
for obj in bpy.data.objects:
 if obj.type=='MESH' and obj!=b:
  for m in obj.modifiers:m.show_viewport=False
def update():r.update_tag();b.update_tag();bpy.context.view_layer.update()
def mesh():
 update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;return xyz(m)
original=[(m,m.show_viewport) for m in b.modifiers]
base=mesh();print(len(base),len(keys),len(r.data.bones),len(K.animation_data.drivers),len(profile['groups']))
assert len(base)==len(b.data.vertices)
for k in profile['keys']:
 q=r.pose.bones[k['bone']];q.rotation_mode='XYZ';q.rotation_euler=(-math.radians(k['flex']),0,-math.radians(k['lateral']));update();key=keys[k['name']];print(key.name,key.value)
 assert key.value>.999 and abs(sum(keys[x['name']].value for x in profile['keys'])-1)<1e-4
 if k['name']=='PSD.Hip.R.124.+19':
  on=mesh();key.mute=True;off=mesh();key.mute=False;print('native peak',np.linalg.norm(on-off,axis=1).max());assert np.linalg.norm(on-off,axis=1).max()>.005
  if '--capture' in sys.argv:
   np.save('/tmp/on'+path.stem,on);np.save('/tmp/off'+path.stem,off)
 q.rotation_euler=(0,0,0);update()
for m in b.modifiers:m.show_viewport=False
for side in 'LR':
 q=r.pose.bones['Upper_leg_'+side];q.rotation_mode='XYZ'
 for deg in range(0,126,5):
  q.rotation_euler=(-math.radians(deg),0,math.radians(9));update();v=sum(keys[x['name']].value for x in profile['keys']);assert v<1.0001 and (deg<90 or v>.999)
 q.rotation_euler=(0,0,0)
for m,v in original:m.show_viewport=v
assert np.max(np.abs(mesh()-base))<1e-5
assert all(d.driver.is_valid for d in K.animation_data.drivers if 'PSD.Hip.' in d.data_path)
print('PASS native',path.name)
