"""Medial separation, signed patch-volume change and fixed border under opposing loads."""
import bpy,sys,numpy as np,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False)
D=bpy.data;b=D.objects['Body'];sc=bpy.context.scene
for obj in [*D.objects,*D.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
for mod in list(b.modifiers)[1:]:mod.show_viewport=False
schema=json.loads(b['BodySchema']);spec=json.loads(b['PhysicsSchema'])
m=b.modifiers[0];socks=[getattr(m.properties.inputs,m.node_group.interface.items_tree['Breast.'+s].identifier)for s in 'LR'];key=b.data.shape_keys;sc.frame_set(1)
W=[dict(zip(c['w'][::2],c['w'][1::2]))for c in schema['grab76'][:2]];faces=[[tuple(f.vertices)for f in b.data.polygons if any(w.get(i,0)>0 for i in f.vertices)]for w in W];print('shared',len(set(W[0])&set(W[1])),[len(f) for f in faces]);b.data.calc_loop_triangles();F=np.array([tuple(t.vertices) for t in b.data.loop_triangles if any(W[0].get(i,0)>0 for i in t.vertices)]);
def geo(x,y):
 for sign,s in zip([1,-1],socks):s.value=(-x*sign,y,0)
 b.update_tag();bpy.context.view_layer.update();g=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(3*len(g.vertices),'f');g.vertices.foreach_get('co',a);return a.reshape(-1,3).astype('d')
def vol(q):
 a,c,d=(q[F]-[.05,-.04,1.13]).transpose(1,0,2);return np.sum(np.cross(a,c)*d)/6*1e6
fixed=sorted({i for w in W for i,k in w.items() if k==0});total=0;worst=0;turned=0
def normals(p):
 a,b,c=p[F].transpose(1,0,2);return np.cross(b-a,c-a)
for size in [0,.49,.5,.75,1]:
 key.key_blocks['Размер груди'].value=size;key.update_tag();base=geo(0,0);normal=normals(base)
 for dz in [-.034,.034]:
  for s in socks:s.value=(0,0,dz)
  b.update_tag();bpy.context.view_layer.update();v=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices;p=np.empty(3*len(v),'f');v.foreach_get('co',p);q=p.reshape(-1,3);flips=((normals(q)*normal).sum(1)<0).sum();print(size,dz,flips,(q[[11766,11718,11798,11519,11520],2]-base[[11766,11718,11798,11519,11520],2]).round(5))
  assert not flips and np.max(np.abs(q[fixed]-base[fixed]))<1e-6
  if dz>0:assert q[11519,2]-base[11519,2]>.004 and q[11798,2]-base[11798,2]>.008
sizes=[0,.49,.5,.51,.75,1]
def rest():
 out=[]
 for size in sizes:
  key.key_blocks['Размер груди'].value=size;key.update_tag();out.append(geo(0,0))
 return np.array(out)
with_load=rest();tree=m.node_group;n=tree.nodes['Kinetica · Static sag'];tree.links.remove(n.inputs[1].links[0]);n.inputs[1].default_value=(0,0,0);tree.update_tag();without=rest();diff=with_load-without
for size,delta in zip(sizes,diff):
 expected=0 if size<.5 else .0001+.0099*(2*size-1)**2
 for weights in W:
  error=max(abs(delta[i,2]+expected*w) for i,w in weights.items());assert error<1e-6,error
 print('sag',size,round(-1000*delta[:,2].min(),4),'mm')
