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
assert len(profiles['handIK'])==2
for g in profiles['head']:
 i=g['grip']['index'];n=np.array(b.data.vertices[i].normal);setprop('Point',tuple(base[i]));setprop('Normal',tuple(n));setprop('Depth',.012);setprop('Enabled',True);delta=xyz()-base;print(g['name'],np.linalg.norm(delta[i]));assert .001<np.linalg.norm(delta[i])<.007;setprop('Enabled',False)
rig=b.find_armature();from mathutils import Vector
for side in 'LR':
 bone=rig.pose.bones['Lower_arm_'+side];ik=bone.constraints['Hand.IK.'+side];assert ik.influence==0 and ik.target;start=bone.tail.copy();target=start+Vector((-.12 if side=='L' else .12,-.135,-.12));ik.target.location=target;ik.influence=1;bpy.context.view_layer.update();print(side,(bone.tail-target).length);assert (bone.tail-target).length<.005;ik.influence=0;bpy.context.view_layer.update();assert (bone.tail-start).length<1e-5
for side in 'LR':
 h=rig.pose.bones['Hand_'+side];q=rig.pose.bones['Lower_arm_'+side];ctrl=q.constraints['Hand.IK.'+side].target
 assert abs(q.ik_max_x-8*np.pi/180)<1e-5
 p=h.matrix.copy();elbow=q.tail.copy();ctrl['Bend']=42.;ctrl['Roll']=38.;ctrl.update_tag();bpy.context.view_layer.update();change=(p.to_quaternion().rotation_difference(h.matrix.to_quaternion())).angle;print(side,'rotation',change);assert change>.5 and (elbow-q.tail).length<1e-6
 ctrl['Bend']=ctrl['Roll']=0.;ctrl.update_tag();bpy.context.view_layer.update();assert (p.to_quaternion().rotation_difference(h.matrix.to_quaternion())).angle<.001
