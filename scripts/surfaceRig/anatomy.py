"""Compile the editable rest mesh into native pose-space keys and a portable contact profile."""
from pathlib import Path
import sys,json,math,bpy,numpy as np
from mathutils import Vector
smooth=lambda u: np.clip(u,0,1)**2*(3-2*np.clip(u,0,1))
profile=dict(version=1,space='mesh Z up, metres',fold=dict(bend=[-.16,.66],forward=[.32,.4],front=[.015,.12],local=[.32,.25],spread=[.02,.15],strength=[.86,.54,.26,.45],curve=[.22,.59]),volume=dict(seat=.92,seatLimit=.006,floor=.90,floorLimit={'Breast':.003,'Arm':.002,'Abdomen':.004},split=[.056,.126]),blend=dict(iterations=8,holdPasses=5,hold=.05,relax=.62,fade=[1,1,.74,.25,0]),toe=dict(lift=.59,edge=.115,rate=34),keys=[])
def xyz(m):
 data=m.vertices if hasattr(m,'vertices') else m.data
 out=np.empty(len(data)*3,'f');data.foreach_get('co',out);return out.reshape(-1,3).astype(float)
def setxyz(k,x):k.data.foreach_set('co',np.ascontiguousarray(x,dtype='f').ravel())
def rot(p,axis,t):
 c=np.cos(t)[:,None];return p*c+np.cross(axis,p)*np.sin(t)[:,None]+(p@axis)[:,None]*axis*(1-c)
def group(b,name,w):
 g=b.vertex_groups.get(name) or b.vertex_groups.new(name=name);g.remove(list(range(len(w))))
 for i in np.where(w>1e-6)[0]:g.add([int(i)],float(w[i]),'REPLACE')
def drive(k,r,bone,expression):
 k.driver_remove('value');dr=k.driver_add('value').driver
 for name,axis in [('a','X'),('s','Z')]:
  v=dr.variables.new();v.name=name;v.type='TRANSFORMS';t=v.targets[0];t.id=r;t.bone_target=bone;t.transform_type='ROT_'+axis;t.transform_space='LOCAL_SPACE';t.rotation_mode='XYZ'
 assert len(expression)<255;dr.expression=expression

def install(b):
 r=b.find_armature();keys=b.data.shape_keys.key_blocks;basis=xyz(keys[0]);phys=json.loads(b['PhysicsSchema']);schema=json.loads(b['BodySchema']);rig=phys['contact']['springRig'];profile['keys']=[]
 # Sample the real preserve-volume armature Jacobian. Keep all other modifiers
 # untouched in the saved asset, and never bake animation into the rest mesh.
 mods=[(m,m.show_viewport) for obj in bpy.data.objects if obj.type=='MESH' for m in obj.modifiers];poses=[(q,q.rotation_mode,q.matrix_basis.copy()) for q in r.pose.bones]
 for m,_ in mods:m.show_viewport=m.type=='ARMATURE'
 for q,_,_ in poses:q.matrix_basis.identity();q.matrix_basis=q.matrix_basis.__class__.Identity(4)
 for key in keys:
  if key.name.startswith('PSD.Hip.'):key.driver_remove('value');key.value=0
 sample=b.shape_key_add(name='__Jacobian',from_mix=False);sample.value=1;setxyz(sample,basis)
 def evalmesh():
  b.data.update();r.update_tag();b.update_tag();bpy.context.view_layer.update();return xyz(b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
 rest=evalmesh();print('basis deviation',abs(rest-basis).max(),flush=True)
 tf=b.matrix_world.inverted()@r.matrix_world
 for side in 'LR':
  name='Upper_leg_'+side;bone=r.pose.bones[name];bone.rotation_mode='XYZ';row=next(x for x in rig['rows'] if x['name']==name);w=np.zeros(len(basis));w[row['skin'][::2]]=row['skin'][1::2]
  a=np.array(tf@bone.bone.head_local);length=bone.bone.length;front=smooth(((a[1]-basis[:,1])/length-.015)/.12);local=1-smooth((np.abs(basis[:,2]-a[2])/length-.32)/.25)
  mask=front*local*smooth(w/.075)*smooth((1-w)/.075);group(b,'Fold.Hip.'+side,mask)
  split=smooth(((a[2]-basis[:,2])*1.72/1.391225265-.056)/.126);support=np.zeros(len(basis))
  for region in phys['regions']:
   if region['name'] in ['Glute.'+side,'Thigh.'+side]:
    d=region['w'];support[d[::2]]=np.maximum(support[d[::2]],d[1::2])
  group(b,'Flow.Thigh.'+side,support*split);group(b,'Flow.Glute.'+side,support*(1-split))
  shape=rig['correctives'][name];d=np.array(shape['data']).reshape(-1,4);delta=np.zeros_like(basis);delta[d[:,0].astype(int)]=d[:,1:]
  for flex in [90,107,124]:
   for lateral in [-19,0,19]:
    t=math.radians(flex);s=math.radians(lateral);bone.rotation_euler=(-t,0,-s)
    setxyz(sample,basis);actual=evalmesh();J=[]
    for j in range(3):
     setxyz(sample,basis+.004*np.eye(3)[j]);J.append((evalmesh()-actual)/.004)
    setxyz(sample,basis);J=np.stack(J,axis=2)
    axis=np.array([math.cos(s),0,math.sin(s)]);bend=smooth((-math.cos(t)*math.cos(s)+.16)/.66)*smooth((math.sin(t)-.32)/.4)
    spread=smooth((abs(math.cos(t)*math.sin(s))-.02)/.15)
    weight=w+bend*spread*front*local*(.86-.54*smooth((w-.26)/.45))*(smooth((w-.22)/.59)-w)
    target=rot(basis-a,np.array([0.,1.,0.]),-s*weight)+delta*smooth((t-shape['start'])/(shape['peak']-shape['start']))
    target=rot(target,axis,-t*weight)+a
    # Correct only the inner crease. The rest of the thigh is native skin.
    diff=(target-actual)*mask[:,None];norm=np.linalg.norm(diff,axis=1);diff*=np.minimum(1,.032/np.maximum(norm,1e-9))[:,None]
    ids=np.where(np.linalg.norm(diff,axis=1)>1e-5)[0];out=basis.copy();out[ids]+=np.einsum('ijk,ik->ij',np.linalg.inv(J[ids]),diff[ids]);label='PSD.Hip.%s.%d.%+d'%(side,flex,lateral)
    key=keys.get(label) or b.shape_key_add(name=label,from_mix=False);setxyz(key,out);key.relative_key=keys[0];key.value=0
    profile['keys'].append(dict(name=label,bone=name,flex=flex,lateral=lateral,vertices=len(ids)))
    print(label,len(ids),float(norm.max()),flush=True)
  bone.rotation_euler=(0,0,0)
 b.shape_key_remove(sample)
 for m,v in mods:m.show_viewport=v
 for q,mode,matrix in poses:q.rotation_mode=mode;q.matrix_basis=matrix
 for spec in profile['keys']:
  f=spec['flex'];s=spec['lateral'];u=f'max(0,1-fabs((-a*57.2957795-{f})/17))' if f<124 else 'min(1,max(0,(-a*57.2957795-107)/17))'
  v='max(0,1-fabs(s*3.015567))' if not s else f'min(1,max(0,s*{(-1 if s>0 else 1)*3.015567}))'
  expr=f'({u})**2*(3-2*({u}))*({v})**2*(3-2*({v}))';spec['driver']=expr;drive(keys[spec['name']],r,spec['bone'],expr)
 profile['driverSpace']='XYZ Euler LOCAL_SPACE; a = ROT_X, s = ROT_Z, radians';profile['preexisting']=list(rig['correctives']);profile['groups']=[g.name for g in b.vertex_groups if g.name.startswith(('Flow.','Fold.','Soft.','Grab.','Contact.'))]
 for data in [schema['physics'],phys]:data['contact']['springRig']['anatomy']=profile
 import runpy;runpy.run_path(str(Path(__file__).with_name("flow_nodes.py")))["install"](b,profile)
 b['PhysicsSchema']=json.dumps(phys,separators=(',',':'),ensure_ascii=False);b['BodySchema']=json.dumps(schema,separators=(',',':'),ensure_ascii=False);b['AnatomyProfile']=json.dumps(profile,separators=(',',':'));bpy.context.view_layer.update()
if __name__=='__main__':
 path=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False);install(bpy.data.objects['Body']);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
