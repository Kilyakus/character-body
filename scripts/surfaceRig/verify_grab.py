"""Exercise saved sockets with animated target, hold and release. Does not save."""
from pathlib import Path
import bpy,sys,json,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False)
D=bpy.data;b=D.objects['Body'];o=D.objects['Dick'];sc=bpy.context.scene
for obj in [*D.objects,*D.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
schema=json.loads(b['BodySchema']);spec=json.loads(b['PhysicsSchema']);assert spec['grab']==schema['physics']['grab']
b['Модуль']=True;b['Замок']=0;b['Эрекция']=0.;b[schema['lengthTest']['value']]=.7;b['Вульва']=True;b.update_tag()
for obj,name in [(o,'Kinetica · Grab'),(b,'Grab • Anchored')]:
 mod=obj.modifiers[name];assert all(l.is_valid for l in mod.node_group.links)
 for s in mod.node_group.interface.items_tree:
  if s.in_out!='INPUT' or s.name=='Geometry':continue
  sock=getattr(mod.properties.inputs,s.identifier);amount=.018 if s.name.startswith("Sac.") else -.6 if obj==o else .005
  for frame,q in [(1,0),(2,amount),(12,amount),(13,0),(60,0)]:
   sock.value=(q,0,0);assert sock.keyframe_insert(data_path='value',frame=frame)
  peak={};pinned=0
  for f in range(1,61):
   sc.frame_set(f);m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
   if f not in [1,2,12,13,20,60]:continue
   pts=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',pts);pts=pts.reshape(-1,3)
   if f==1:
    rest=pts.copy()
    if obj==o:fixed=[r[0] for r in schema['seam'] if r[7]==1];center=pts[spec['chains'][0]['root']].mean(0)
    else:
     group=b.vertex_groups['Grab.'+s.name];moving={v.index for v in b.data.vertices if any(w.group==group.index and w.weight>0 for w in v.groups)};fixed=[i for i,id in enumerate(m.attributes['Bind.Source'].data) if id.value not in moving]
   dr=np.linalg.norm(pts-rest,axis=1);peak[f]=float(dr.max());pinned=max(pinned,float(dr[fixed].max()))
   if obj==o:assert np.linalg.norm(pts[spec['chains'][0]['root']].mean(0)-center)<2e-6
  print(s.name,'mm',[(i,round(v*1000,5))for i,v in peak.items()],'outside',pinned,flush=True)
  assert 0<peak[2]<peak[12] and peak[12]>peak[13]>peak[20]>peak[60] and peak[60]<.00001 and pinned<2e-6
  obj.animation_data.action=None;sock.value=(0,0,0);obj.update_tag()
