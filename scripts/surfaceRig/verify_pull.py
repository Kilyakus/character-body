from pathlib import Path
import bpy,json,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];cfg=json.loads(b['PhysicsSchema'])['regions'];assert cfg==json.loads(b['BodySchema'])['physics']['regions'] and len(cfg)==7
# Only the tested pre-skin deformation, at rest. Skip the expensive unrelated module rig.
for o in bpy.data.objects:
 if o.type=='MESH' and o!=b:
  for m in o.modifiers:m.show_viewport=False
mod=b.modifiers['Kinetica · Regions'];assert all(l.is_valid for l in mod.node_group.links)
for m in b.modifiers:
 if m!=mod:m.show_viewport=False
def xyz():
 b.update_tag();bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
key=b.data.shape_keys.key_blocks['Размер груди']
for name,prefix in [('Kinetica · Regions','Pinch.'),('Grab • Anchored','')]:
 mod=b.modifiers[name];mod.show_viewport=True
 for size,gain in [(0,.1),(.25,.55),(.5,1),(1,1)]:
  key.value=size;base=xyz()
  for side in 'LR':
   sock=getattr(mod.properties.inputs,mod.node_group.interface.items_tree[prefix+'Breast.'+side].identifier);sock.value=(.005,0,0);peak=np.max(abs((xyz()-base)[:,0]));sock.value=(0,0,0);print(name,size,side,peak*1000);assert abs(peak-.005*gain)<1e-6
 mod.show_viewport=False
