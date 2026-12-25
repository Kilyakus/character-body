"""Validate contact rig, real deform weights, clearance and no motion without load."""
from pathlib import Path
import bpy,sys,json,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];r=o.find_armature();sc=bpy.context.scene;s=json.loads(b['PhysicsSchema']);d=json.loads(b['BodySchema']);cfg=s['grab']['module'];rig=cfg['linkRig'];assert rig==d['physics']['grab']['module']['linkRig'] and 'ventralArc' not in cfg
assert len(cfg['patchFaces'])==236 and d['defs']['Длина']==d['defs']['Ball_Large']==.5
for i,n in enumerate(rig['names']):
 bone=r.data.bones[n];assert bone.use_deform and (not i or bone.parent.name==rig['names'][i-1]);j=o.vertex_groups[n].index;assert any(a.group==j and a.weight>0 for v in o.data.vertices for a in v.groups)
assert all(abs(sum(row[3::2])-1)<.00001 for row in rig['skin'])
mod=o.modifiers['Kinetica · Grab'];tree=o.modifiers['Kinetica · Body Contact'].node_group;assert not mod.node_group.nodes.get('Hinge · Contact');assert all(l.is_valid for l in tree.links)
for obj in [*bpy.data.objects,*bpy.data.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
b['Модуль']=True;b['Эрекция']=1.;b['Крайняя плоть']=.7;b.update_tag();inp=next(v for v in mod.node_group.interface.items_tree if v.name=='Поворот');sock=getattr(mod.properties.inputs,inp.identifier)
for f,a in [(1,0),(2,-1.48),(16,-1.48),(17,0),(50,0)]:sock.value=(a,0,0);sock.keyframe_insert(data_path='value',frame=f)
def xyz():
 m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;pts=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',pts);assert np.isfinite(pts).all();return pts.reshape(-1,3)
for f in range(1,51):
 sc.frame_set(f)
 if f==1:rest=xyz()
 if f in [1,16,50]:
  q=xyz();node=tree.nodes['Kinetica · Links'];node.mute=True;tree.update_tag();before=xyz();node.mute=False;tree.update_tag();print(f,'solver mm',1000*np.linalg.norm(q-before,axis=1).max(),'tip mm',np.linalg.norm(q[964]-rest[964])*1000,flush=True)
  if f==1:assert np.max(abs(q-before))<.00001
  if f==16:assert np.linalg.norm(q[964]-rest[964])>.025
  if f==50:assert np.max(abs(q-rest))<.0001
assert abs(o.data.shape_keys.key_blocks['Напряжение'].value-.7)<.0001
