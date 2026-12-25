import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];d=json.loads(b['BodySchema']);a=b.find_armature();K=b.data.shape_keys.key_blocks
W=[dict(zip(c['w'][::2],c['w'][1::2]))for c in d['grab76'][:2]];F=[[tuple(f.vertices)for f in b.data.polygons if any(w.get(i,0)>0 for i in f.vertices)]for w in W];ids=[i for i,t in W[0].items() if t>.8];print('core',len(ids));b.data.calc_loop_triangles();T=np.array([tuple(f.vertices)for f in b.data.loop_triangles if any(i in W[0]for i in f.vertices)])
for mod in list(b.modifiers)[2:]:mod.show_viewport=False
def geo(cm):
 a['Рост']=cm;a.update_tag();bpy.context.view_layer.update();v=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices;q=np.empty(3*len(v),'f');v.foreach_get('co',q);return q.reshape(-1,3)*a.scale.x
for size in [0,.25,.5,.75,1]:
 for close in [0,1]:
  K['Размер груди'].value=size;K['Грудь · Сведение'].value=close;b.data.shape_keys.update_tag();ref=geo(172);r=np.ptp(ref[ids],axis=0)
  for cm in [150,172,185,202]:
   q=geo(cm);l,h=[BVHTree.FromPolygons(q.tolist(),f)for f in F];pairs=len(l.overlap(h));rat=np.ptp(q[ids],axis=0)/r;target=q[13663,0]/ref[13663,0]
   def normals(p):
    x,y,z=p[T].transpose(1,0,2);return np.cross(y-x,z-x)
   flips=((normals(ref)*normals(q)).sum(axis=1)<0).sum();print(size,close,cm,rat.round(4),round(target,4),pairs,flips)
   assert pairs==0 and flips==0 and max(abs(rat-target))<.001 and np.ptp(rat)<.001
