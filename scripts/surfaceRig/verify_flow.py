import json
import bpy,sys,numpy as np
from pathlib import Path
from anatomy import xyz
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body']
for obj in bpy.data.objects:
 if obj.type=='MESH':
  for m in obj.modifiers:m.show_viewport=False
floor=b.modifiers['Kinetica · Floor Flow'];floor.show_viewport=True
for name in ['Kinetica · Floor Flow','Kinetica · Limb contact','Kinetica · Seat']:
 t=b.modifiers[name].node_group;assert all(l.is_valid for l in t.links)
for key in ['Grab.Breast.L','Grab.Breast.R','Soft.Arm.L','Soft.Arm.R','Soft.Abdomen']:assert key in b.vertex_groups
def point():
 b.update_tag();bpy.context.view_layer.update();return xyz(b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
def setp(name,v):getattr(floor.properties.inputs,floor.node_group.interface.items_tree[name].identifier).value=v
a=b.shape_key_add(name="Prone test",from_mix=False);a.value=1;co=xyz(b.data);co=co[:,[0,2,1]].copy();co[:,1]*=-1;a.data.foreach_set("co",co.astype("f").ravel())
setp('Floor Z',-.4);base=point();setp('Enabled',True);assert np.max(abs(point()-base))<1e-6
# Bring a horizontal test plane into the middle of the abdominal mask.
setp('Floor Z',-.025);delta=point()-base;print('floor X/Z mm',abs(delta[:,0]).max()*1000,delta[:,2].max()*1000)
assert 0<abs(delta[:,0]).max()<.00401 and 0<delta[:,2].max()<max(json.loads(b['PhysicsSchema'])['contact']['materials'][k]['limit'] for k in ['Abdomen','Breast','Arm'])+1e-6 and abs(delta[:,1]).max()<1e-6
setp('Enabled',False);assert np.max(abs(point()-base))<1e-6
print('PASS floor flow')
