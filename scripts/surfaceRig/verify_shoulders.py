"""Check native rest joints, skin and posed surfaces without saving the test poses."""
from pathlib import Path
import bpy,sys,math,json,numpy as np
from mathutils import Matrix
src=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
b=bpy.data.objects['Body'];a=b.find_armature();assert a.data['ClavicleBinding']==1
out={};indices=[]
for side in 'LR':
 c=a.data.bones['Shoulder_'+side];h=a.data.bones['Upper_arm_'+side];assert h.use_connect and h.parent==c and (c.tail_local-h.head_local).length<1e-6 and abs(c.tail_local.z-1.2195)<1e-6 and c.head_local.z>c.tail_local.z
 target=(b.matrix_world.inverted()@a.matrix_world)@h.head_local;target.z+=.027
 v=min(b.data.vertices,key=lambda v:(v.co-target).length);w={b.vertex_groups[t.group].name:t.weight for t in v.groups};assert w['Shoulder_'+side]>.40
 indices.append(v.index);out[side]=[v.index,*[round(w[n],6)for n in ['Chest','Shoulder_'+side,'Upper_arm_'+side]]]
print('native weights',out)
def vertices():
 bpy.context.view_layer.update();g=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;p=np.empty(len(g.vertices)*3,'f');g.vertices.foreach_get('co',p);return p.reshape(-1,3)
for height in [150,172,202]:
 a['Рост']=height;a.update_tag();base=vertices();assert np.isfinite(base).all()
 for angle in [20,45,74,0]:
  for side,sign in [('L',1),('R',-1)]:
   p=a.pose.bones['Upper_arm_'+side];rot=p.bone.matrix_local.to_3x3();p.rotation_mode='QUATERNION';p.rotation_quaternion=(rot.inverted()@Matrix.Rotation(math.radians(sign*angle),3,'Y')@rot).to_quaternion()
  q=vertices();d=q[indices]-base[indices];assert np.isfinite(q).all() and abs(d[0,2]-d[1,2])<.002
  if angle==74:print('pose',height,'shoulder delta mm',d*1000);assert d[:,2].max()<0
  if angle==0:assert abs(d).max()<1e-5
