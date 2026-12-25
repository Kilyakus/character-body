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
for sz in [0,.25,.5,.75,1]:
 for close in [0,.5,1]:
  key.key_blocks['Размер груди'].value=sz;key.key_blocks['Грудь · Сведение'].value=close;key.update_tag();base=geo(0,0);n=normals(base)
  for x,y in [(0,0),(.034,0),(0,.034),(.024,.024),(.034,.034),(.02,0)]:
   q=geo(x,y);pts=q.tolist();a,c=[BVHTree.FromPolygons(pts,f)for f in faces];hits=len(a.overlap(c));total+=hits
   assert np.max(np.abs((q-base)[fixed]))<1e-6
   flips=((normals(q)*n).sum(1)<0).sum();turned+=int(flips)
   loss=vol(base)-vol(q);worst=max(worst,loss/vol(base))
   if hits or flips or (sz in [0,1] and close==0):print('size',sz,close,x,y,'pairs',hits,'flips',flips,'loss',round(loss,2))
print('total pairs',total,'worst relative patch loss',worst,'turned',turned);assert not total and not turned and worst<.18
# Transient check: combine lateral and inward pressure, then release both handles.
for s in socks:
 for f,x,y in [(1,0,0),(2,.034,0),(8,.034,0),(13,.024,.024),(17,.024,.024),(18,0,0),(50,0,0)]:
  s.value=((-1 if s==socks[0] else 1)*x,y,0);assert s.keyframe_insert(data_path='value',frame=f)
key.key_blocks['Размер груди'].value=1.;key.key_blocks['Грудь · Сведение'].value=1.;key.update_tag();hits=0;peak=0
for i in range(1,51):
 sc.frame_set(i);mesh=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;p=np.empty(3*len(mesh.vertices),'f');mesh.vertices.foreach_get('co',p);q=p.reshape(-1,3)
 if i==1:rest=q.copy();normal=normals(rest)
 pts=q.tolist();l,r=[BVHTree.FromPolygons(pts,f) for f in faces];hits+=len(l.overlap(r));peak=max(peak,np.abs(q-rest).max());assert np.abs(q[fixed]-rest[fixed]).max()<1e-6
 assert not np.any((normals(q)*normal).sum(1)<0)
print('animation',hits,peak,np.abs(q-rest).max());assert hits==0 and peak>.01 and np.abs(q-rest).max()<1e-5
