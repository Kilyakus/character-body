from pathlib import Path
import bpy,json,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];s=json.loads(b['PhysicsSchema']);spec=s['contact']['limbs'];assert spec==json.loads(b['BodySchema'])['physics']['contact']['limbs'];assert len(spec['sources'])==8
for o in bpy.data.objects:
 if o.type=='MESH':
  for mod in o.modifiers:mod.show_viewport=False
mod=b.modifiers['Kinetica · Limb contact'];assert all(l.is_valid for l in mod.node_group.links)
assert len(spec['pairs'])==5
for key in b.data.shape_keys.key_blocks[1:]:key.value=0
test=b.shape_key_add(name='Soft pair test',from_mix=False);test.value=1
def xyz(on):
 mod.show_viewport=on;b.update_tag();bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
base=xyz(False);assert np.max(abs(base-xyz(True)))<1e-6
r={g['name']:g['w'][::2] for g in s['regions']};d=json.loads(b['BodySchema']);r.update({'Breast.'+k:g['w'][::2] for k,g in zip('LR',d['grab76'][:2])})
for key in ['Thigh','Glute','Breast']:
 left,right=r[key+'.L'],r[key+'.R'];ids=left+right
 if key=='Breast':b.data.shape_keys.key_blocks['Размер груди'].value=.75
 for offset in [.0,.018,.0]:
  for i in ids:test.data[i].co.x=base[i,0]-np.sign(base[i,0])*offset
  a=xyz(False);delta=xyz(True)-a;peaks=[np.linalg.norm(delta[ix],axis=1).max() for ix in [left,right]];print(key,offset,peaks,flush=True)
  if offset:assert min(peaks)>1e-6
  else:assert max(peaks)<1e-6
b.data.shape_keys.key_blocks['Размер груди'].value=0
for side in 'LR':
 ids=r['Thigh.'+side];center=r['Abdomen'];v=base[ids];# rotate the front surface to face the abdomen
 u=v.copy();u[:,1]*=-1;u[:,2]*=-1;target=np.array([.035 if side=='L' else -.035,-.052,.95]);u+=target-[u[:,0].mean(),u[:,1].max(),u[:,2].mean()]
 for i,q in zip(ids,u):test.data[i].co=tuple(q)
 delta=xyz(True)-xyz(False);peaks=[np.linalg.norm(delta[ix],axis=1).max() for ix in [ids,center]];print('Abdomen',side,peaks);assert min(peaks)>1e-6
 for i in ids:test.data[i].co=tuple(base[i])
assert np.max(abs(xyz(True)-base))<1e-6
