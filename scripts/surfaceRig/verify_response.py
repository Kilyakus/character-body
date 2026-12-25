import bpy,sys,json,numpy as np
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];s=json.loads(b['PhysicsSchema']);c=s['grab']['module'];assert c['response']==json.loads(b['BodySchema'])['physics']['grab']['module']['response'];ids=list(set(sum(c['patchFaces'],[])));assert len(ids)==257
for obj in [*bpy.data.objects,*bpy.data.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
b['Модуль']=True;b['Замок']=0
sc=bpy.context.scene
def points():
 b.update_tag();bpy.context.view_layer.update();m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;p=np.array([v.co[:]for v in m.vertices]);assert p.shape==(2095,3) and np.isfinite(p).all();return p
ps=[]
for l,e in [(0.,0.),(.1,.5),(.5,1.),(.5,0.)]:
 b['Длина']=l;b['Эрекция']=e;sc.frame_set(1);p=points();ps.append(p);print(l,e,b['Shape.Length'],b['Shape.Pose'],p[964],flush=True)
print('short mm',abs(ps[1]-ps[0]).max()*1000,'sac mm',abs(ps[2][ids]-ps[3][ids]).max()*1000)
r=bpy.data.objects['BodyRig'];r.rotation_mode='XYZ';r.rotation_euler.z=0.;r.keyframe_insert(data_path='rotation_euler',frame=1);r.rotation_euler.z=1.6;r.keyframe_insert(data_path='rotation_euler',frame=15)
for f in range(1,41):
 sc.frame_set(f);p=points()
 if f in (1,8,14,40):print('turn',f,p[964],flush=True)
 if f==1:base=p
 if f==14:peak=abs(p-base).max()
print('peak',peak,'end',abs(p-base).max());assert abs(ps[1]-ps[0]).max()<1e-5 and peak>.0001
