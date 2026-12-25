"""Check the saved native tilt simulation in an isolated Blender process, without saving."""
import bpy,sys,json,math
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False)
D=bpy.data;sc=bpy.context.scene;b=D.objects['Body'];o=D.objects['Dick'];r=D.objects['BodyRig'];r.rotation_mode='XYZ'
for obj in [*D.objects,*D.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
schema=json.loads(b['BodySchema']);spec=json.loads(b['PhysicsSchema']);chain=spec['chains'][0];b['Модуль']=True;b['Замок']=0;b[schema['lengthTest']['value']]=.7;b['Эрекция']=0.;b.update_tag()
# Isolate angular response from the subsequent contact correction, tested in verify_contact.py.
o.modifiers["Kinetica · Body Contact"].show_viewport=False
if "--solver-only" in sys.argv:
 for modifier in list(o.modifiers)[1:]:modifier.show_viewport=False
for i,angle in [(0,0),(1,0),(2,180),(30,180),(31,0),(60,0)]:
 r.rotation_euler.x=math.radians(angle);r.keyframe_insert(data_path='rotation_euler',frame=sc.frame_start+i)
trajectory=[];roots=[];samples=[]
for i in range(61):
 sc.frame_set(sc.frame_start+i);ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());pts=ev.data.vertices
 center=(pts[chain['root'][0]].co+pts[chain['root'][1]].co)*.5;roots.append(center);samples.append([pt.co.copy()-center for pt in pts]);trajectory.append(pts[chain['tip']].co-center)
assert max((p-roots[0]).length for p in roots)<1e-5
assert .001<(trajectory[2]-trajectory[0]).length<(trajectory[30]-trajectory[0]).length
assert (trajectory[60]-trajectory[0]).length<1e-5
print('180° / return, mm:',[(i,round((trajectory[i]-trajectory[0]).length*1000,4)) for i in [0,2,5,15,30,31,60]])

# Compare the full-weight tip with the analytic endpoint of five equal links.
from mathutils import Matrix
rates=spec['tiltResponse']['rates'];assert len(rates)==chain['segments']==5
for frame in [2,3,5,9,16]:
 dt=(frame-1)*sc.render.fps_base/sc.render.fps
 expected=trajectory[0]*0
 for rate in rates:
  theta=-.8981408364*math.pi*(1-(1+rate*dt)*math.exp(-rate*dt))
  expected+=(Matrix.Rotation(theta,3,'X')@trajectory[0])/len(rates)
 error=(expected-trajectory[frame]).length
 print('link endpoint',frame,error*1000,'mm');assert error<.0001
assert max((a-b).length for a,b in zip(samples[0],samples[-1]))<.00005
# Check each weighted vertex, not just the endpoint, during the transient.
# Seam vertices are rebound to the body downstream; check their anchors in verify.py.
seam={row[0] for row in schema["seam"]}
arm=trajectory[0];band=spec['tiltResponse']['blend'];n=len(rates)
for frame in [2,5,9]:
 dt=(frame-1)*sc.render.fps_base/sc.render.fps
 angles=[-.8981408364*math.pi*(1-(1+w*dt)*math.exp(-w*dt)) for w in rates]
 errors=[]
 for idx,weight in zip(chain['weights'][::2],chain['weights'][1::2]):
  if idx in seam and "--solver-only" not in sys.argv:continue
  q=samples[0][idx].copy();along=q.dot(arm)/arm.length_squared
  for j in reversed(range(1,n)):
   u=max(0,min(1,(along-j/n+band)/(2*band)));blend=u**3*(10-15*u+6*u*u);pivot=arm*(j/n)
   q=pivot+Matrix.Rotation((angles[j]-angles[j-1])*blend*weight,3,'X')@(q-pivot)
  q=Matrix.Rotation(angles[0]*weight,3,'X')@q
  errors.append((q-samples[frame][idx]).length)
 print('surface',frame,len(errors),max(errors)*1000,'mm')
 assert max(errors)<.00005
