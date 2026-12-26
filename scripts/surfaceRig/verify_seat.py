from pathlib import Path
import bpy,json,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];cfg=json.loads(b['PhysicsSchema'])['regions'];assert cfg==json.loads(b['BodySchema'])['physics']['regions'] and len(cfg)==7
# Only the tested pre-skin deformation, at rest. Skip the expensive unrelated module rig.
for o in bpy.data.objects:
 if o.type=='MESH' and o!=b:
  for m in o.modifiers:m.show_viewport=False
mod=b.modifiers['Kinetica · Seat'];assert all(l.is_valid for l in mod.node_group.links)
for m in b.modifiers:
 if m!=mod:m.show_viewport=False
def xyz():
 b.update_tag();bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
base=xyz();schema=json.loads(b['BodySchema']);profiles=schema['physics']['contact'];assert profiles==json.loads(b['PhysicsSchema'])['contact']
def setprop(k,v):getattr(mod.properties.inputs,mod.node_group.interface.items_tree[k].identifier).value=v
assert profiles['seat']['version']==1
setprop('Enabled',True);setprop('Seat Z',.87);setprop('Load',1.);a=xyz()-base;print('native peak',abs(a[:,0]).max(),a[:,2].max());assert abs(a[:,0]).max()>.0001 and a[:,2].max()>.001
setprop('Load',.5);assert abs((xyz()-base)[:,2]-.5*a[:,2]).max()<1e-6
setprop('Load',0.);assert abs(xyz()-base).max()<1e-7
