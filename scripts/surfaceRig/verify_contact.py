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
polys=[list(f.vertices) for f in o.data.polygons if set(f.vertices)<=active];mod=o.modifiers['Kinetica · Body Contact'];before=after=0
for length in [0,.1,.19,.5,1.]:
 b[schema['lengthTest']['value']]=length;b.update_tag()
 for angle in [0,90,150,170,180]:
  r.rotation_euler.x=math.radians(angle);r.update_tag();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();B=b.evaluated_get(dg);M=o.matrix_world.inverted()@B.matrix_world
  surface=BVHTree.FromPolygons([M@v.co for v in B.data.vertices],[list(f.vertices) for f in B.data.polygons]);pair=[]
  for enabled in [False,True]:
   mod.show_viewport=enabled;bpy.context.view_layer.update();pts=[v.co.copy() for v in o.evaluated_get(dg).data.vertices];hits=len(BVHTree.FromPolygons(pts,polys).overlap(surface));pair.append(hits)
   if not enabled:raw=pts
  delta=[(p-q).length for p,q in zip(pts,raw)]
  assert max(d for i,d in enumerate(delta) if i not in active)<1e-6
  if angle==0:assert max(delta)<.002 # socket guard may act even when the torso is clear
  print(length,angle,pair,round(max(delta)*1000,3));before+=pair[0];after+=pair[1]
print('pairs',before,after);assert before>0 and after==0
