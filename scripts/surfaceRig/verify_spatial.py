"""Compare the evaluated meshes before/after directed contact, without saving."""
import bpy,sys,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False)
D=bpy.data;sc=bpy.context.scene;b=D.objects['Body'];o=D.objects['Dick'];r=D.objects['BodyRig'];r.rotation_mode='XYZ'
for obj in [*D.objects,*D.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
schema=json.loads(b['BodySchema']);spec=json.loads(b['PhysicsSchema']);chain=spec['chains'][0];b['Модуль']=True;b['Замок']=0;b['Эрекция']=0.;b[schema['lengthTest']['opening']]=0.;b.update_tag();sc.frame_set(sc.frame_start)
active={i for i,w in zip(chain['weights'][::2],chain['weights'][1::2]) if w>.999};assert active.isdisjoint(chain['root'])
polys=[list(f.vertices) for f in o.data.polygons if set(f.vertices)<=active];mod=o.modifiers['Kinetica · Body Contact'];before=after=0;self0=self1=0;outside=[list(f.vertices) for f in o.data.polygons if active.isdisjoint(f.vertices)]
for length in [0,.1,.19,.5,1.]:
 b[schema['lengthTest']['value']]=length;b.update_tag()
 for angle,side in [(0,0),(0,45),(0,90),(0,-90),(90,45),(135,65),(180,0),(180,-60)]:
  r.rotation_euler.y=math.radians(side);r.rotation_euler.x=math.radians(angle);r.update_tag();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();B=b.evaluated_get(dg);M=o.matrix_world.inverted()@B.matrix_world
  surface=BVHTree.FromPolygons([M@v.co for v in B.data.vertices],[list(f.vertices) for f in B.data.polygons]);pair=[]
  for enabled in [False,True]:
   mod.show_viewport=enabled;bpy.context.view_layer.update();pts=[v.co.copy() for v in o.evaluated_get(dg).data.vertices];hits=len(BVHTree.FromPolygons(pts,polys).overlap(surface));pair.append(hits)
   if not enabled:raw=pts
  delta=[(p-q).length for p,q in zip(pts,raw)]
  assert max(d for i,d in enumerate(delta) if i not in active)<1e-6
  def socket(q):return len(BVHTree.FromPolygons(q,polys).overlap(BVHTree.FromPolygons(q,outside)))
  u,v=socket(raw),socket(pts);self0+=u;self1+=v
  if abs(side)==90:assert pts[chain['tip']].x*side>0
  print(length,angle,side,'body',pair,'socket',u,v);before+=pair[0];after+=pair[1]
print('total body',before,after,'socket',self0,self1);assert before>0 and after==0 and self1<self0
