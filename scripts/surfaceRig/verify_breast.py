"""Rig translation, independent pins, intermediate geometry and gravity versus size."""
import bpy,sys,numpy as np,math,json
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False)
D=bpy.data;b=D.objects['Body'];r=D.objects['BodyRig'];sc=bpy.context.scene
for obj in [*D.objects,*D.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
for mod in list(b.modifiers)[1:]:mod.show_viewport=False
r.rotation_mode='XYZ';r.rotation_euler=(0,0,0);start=r.delta_location.z
schema=json.loads(b['BodySchema']);spec=json.loads(b['PhysicsSchema']);assert spec['breastDynamics']==schema['physics']['breastDynamics']
weights={i:w for ch in schema['grab76'][:2] for i,w in zip(ch['w'][::2],ch['w'][1::2])};fixed=[i for i,w in weights.items() if w==0];assert len(fixed)>=100
ids=[i for i,w in weights.items() if w>.99];fs=np.array([tuple(f.vertices[:3]) for f in b.data.polygons if set(f.vertices)&weights.keys()]);tip=18850
for f in range(1,51):
 t=min(1,(f-1)/11);r.delta_location.z=start+.042*(1-math.cos(2*math.pi*t));r.keyframe_insert(data_path='delta_location',frame=f)
def points():
 m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
def normals(a):
 x,y,z=a[fs].transpose(1,0,2);return np.cross(y-x,z-x)
for size in [0,.5,1]:
 key=b.data.shape_keys;key.key_blocks['Размер груди'].value=size;key.update_tag();sc.frame_set(1);base=points();n=normals(base)
 for angle in [90,-90,180]:
  r.rotation_euler.x=math.radians(angle);r.update_tag();bpy.context.view_layer.update();q=points();move=q-base;print('size / angle / surface mm',size,angle,(move[tip]*1000).round(2));assert np.abs(move[fixed]).max()<1e-6;assert not np.any((normals(q)*n).sum(1)<0)
 r.rotation_euler.x=0;r.update_tag();bpy.context.view_layer.update()
sc.frame_set(1);base=points();n=normals(base);track=[]
for frame in range(1,51):
 sc.frame_set(frame);q=points();delta=q-base;assert np.abs(delta[fixed]).max()<1e-6;assert not np.any((normals(q)*n).sum(1)<0);track.append(float(delta[tip,2]*1000))
print('translation mm',min(track),max(track),track[-1],'pins',len(fixed));assert min(track)<-1 and max(track)>1 and abs(track[-1])<.01
