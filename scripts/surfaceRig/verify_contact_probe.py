from pathlib import Path
import bpy,json,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];cfg=json.loads(b['PhysicsSchema'])['regions'];assert cfg==json.loads(b['BodySchema'])['physics']['regions'] and len(cfg)==7
# Only the tested pre-skin deformation, at rest. Skip the expensive unrelated module rig.
for o in bpy.data.objects:
 if o.type=='MESH' and o!=b:
  for m in o.modifiers:m.show_viewport=False
mod=b.modifiers['Kinetica · Contact'];assert all(l.is_valid for l in mod.node_group.links)
for m in b.modifiers:
 if m!=mod:m.show_viewport=False
def xyz():
 b.update_tag();bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
base=xyz();schema=json.loads(b['BodySchema']);profiles=schema['physics']['contact'];assert profiles==json.loads(b['PhysicsSchema'])['contact']
def setprop(k,v):getattr(mod.properties.inputs,mod.node_group.interface.items_tree[k].identifier).value=v
setprop('Enabled',True);setprop('Depth',.015)
for r in cfg+schema['grab76'][:2]:
 i=r['grip']['index'];p=base[i];n=np.array(b.data.vertices[i].normal);setprop('Point',tuple(p));setprop('Normal',tuple(n));
 for plane in [False,True]:
  setprop('Plane',plane);delta=(xyz()-base)@n;print(r['label'],plane,delta.min(),delta.max());assert delta[i]<-.001 and abs(delta).max()<.016
setprop('Enabled',False);assert abs(xyz()-base).max()<1e-7
key=b.data.shape_keys.key_blocks['Размер груди'];setprop('Depth',.036)
for size,gain in [(0,.1),(.25,.55),(.5,1),(1,1)]:
 key.value=size;setprop('Enabled',False);base=xyz();setprop('Enabled',True)
 for ch in schema['grab76'][:2]:
  i=ch['grip']['index'];n=np.array(b.data.vertices[i].normal);setprop('Normal',tuple(n));setprop('Point',tuple(base[i]));
  for plane in (False,True):
   setprop('Plane',plane);peak=-(xyz()[i]-base[i])@n;print(size,plane,peak);assert abs(peak-.031*gain)<1e-6
setprop('Fixed',True);setprop('Depth',0.);setprop('Point',tuple(base[i]-n*.01));assert -(xyz()[i]-base[i])@n>.008
setprop('Point',tuple(base[i]+n*.01));assert abs((xyz()[i]-base[i])@n)<1e-6
setprop('Point',(8.,8.,8.));setprop('Anchor',i);setprop('Depth',.012)
for size in [1.,.5,.25,0.]:
 key.value=size;setprop('Enabled',False);base=xyz();setprop('Enabled',True);delta=xyz()-base;peak=np.linalg.norm(delta[i]);print('Anchor',size,peak);assert abs(peak-.012*.92*(.1+.9*min(1,2*size)))<1e-5
