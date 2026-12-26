import bpy,json,sys
from pathlib import Path
from mathutils import Vector

def install(b,s):
 r=b.find_armature();tf=b.matrix_world.inverted()@r.matrix_world;arms=[];cfg=s['contact'];cfg['friction']=dict(coefficient=.32,travel=.0035);cfg['head']=[]
 # Only diffuse the two transitions along connected neck edges. Keep the
 # welded contour and all facial weights fixed; never cross the jaw gap.
 if not b.get('NeckBlend128'):
  names3=['Chest','Neck','Head'];ids3=[b.vertex_groups[n].index for n in names3];weights={};active=set()
  for v in b.data.vertices:
   if v.index>=23854:continue
   vals={g.group:g.weight for g in v.groups};row=[vals.get(i,0.) for i in ids3];total=sum(row)
   if total>.999:
    weights[v.index]=[w/total for w in row]
    if row[1]>.001:active.add(v.index)
  ring={i:[] for i in active}
  for e in b.data.edges:
   i,j=e.vertices
   if i in active and j in weights:ring[i].append(j)
   if j in active and i in weights:ring[j].append(i)
  orig=weights.copy()
  for _ in range(9):
   nxt=weights.copy()
   for i,near in ring.items():
    if not near:continue
    nxt[i]=[.12*orig[i][k]+.28*weights[i][k]+.60*sum(weights[j][k] for j in near)/len(near) for k in range(3)]
   weights=nxt
  # Enforce a metric fade from the fixed head edge, not a ring count:
  # the final chin edge is only 4.6 mm long, unlike the back of the neck.
  dist={i:(0 if w[2]>.999 else 1.) for i,w in orig.items()}
  for _ in range(20):
   for i,near in ring.items():
    for j in near:dist[i]=min(dist[i],dist[j]+(b.data.vertices[i].co-b.data.vertices[j].co).length)
  for i in active:
   t=max(0.,1.-dist[i]/.058);h=max(weights[i][2],t*t*(3-2*t));c=min(weights[i][0],1.-h);weights[i]=[c,1.-h-c,h]
  for i in active:
   for g,w in zip(ids3,weights[i]):b.vertex_groups[g].add([i],w,'REPLACE')
  b['NeckBlend128']=len(active)
 # Smooth only mixed deform weights, keeping unrelated facial, soft and
 # accessory groups intact. Short edges have higher conductance.
 if not b.get('JointBlend129'):
  total129=0;verts=b.data.vertices;adj=[[] for v in verts]
  for e in b.data.edges:
   i,j=e.vertices;w=1/max(.0005,(verts[i].co-verts[j].co).length)**1.6;adj[i].append((j,w));adj[j].append((i,w))
  for names129,steps in [(['Hips','Upper_leg_L','Upper_leg_R','Hip_socket_L','Hip_socket_R'],65),(['Hips','Spine','Chest'],6)]+[([n+'_'+side if n!='Chest' else n for n in names0],npass) for side in 'LR' for names0,npass in [(['Chest','Shoulder','Upper_arm','Upper_arm_Twist'],16),(['Upper_arm','Upper_arm_Twist','Lower_arm','Lower_arm_Twist'],7),(['Lower_arm','Lower_arm_Twist','Hand'],12)]]:
   gs=[b.vertex_groups[n] for n in names129];ids129=[g.index for g in gs];val={};mass={};mix=set()
   for v in verts:
    raw={x.group:x.weight for x in v.groups};a=[raw.get(k,0.) for k in ids129];m=sum(a)
    if m<.15:continue
    i=v.index;mass[i]=m;val[i]=[x/m for x in a]
    if max(a)<.998*m:mix.add(i)
   region=mix|{j for i in mix for j,w in adj[i] if j in val}
   if steps>=12:region|={j for i in region for j,w in adj[i] if j in val}
   links={i:[(j,w) for j,w in adj[i] if j in val] for i in region};orig=val.copy()
   for _ in range(steps):
    updates={}
    for i,near in links.items():
     if not near:continue
     den=sum(w for j,w in near);updates[i]=[.005*orig[i][k]+.295*val[i][k]+.70*sum(w*val[j][k] for j,w in near)/den for k in range(len(gs))]
    val.update(updates)
   for i in region:
    for g,x in zip(gs,val[i]):
     if x>1e-6 or any(q.group==g.index for q in verts[i].groups):g.add([i],min(1.,x*mass[i]),'REPLACE')
   total129+=len(region)
  b['JointBlend129']=total129
 # Blender normalizes all deform influences before applying the armature.
 deform={g.index for g in b.vertex_groups if g.name in r.data.bones and r.data.bones[g.name].use_deform}
 sums=[sum(a.weight for a in v.groups if a.group in deform) for v in b.data.vertices]
 for side in 'LR':
  upper=r.pose.bones['Upper_arm_'+side];lower=r.pose.bones['Lower_arm_'+side];hand=r.pose.bones['Hand_'+side];tag='Hand.IK.'+side
  if not lower.constraints.get(tag):
   goal=bpy.data.objects.new(tag,None);bpy.context.scene.collection.objects.link(goal);goal.parent=r;goal.location=lower.tail;goal.empty_display_type='SPHERE';goal.empty_display_size=.022;goal.show_in_front=True
   ik=lower.constraints.new('IK');ik.name=tag;ik.target=goal;ik.chain_count=2;ik.use_stretch=False;ik.influence=0
  from math import radians
  # Physio joint-limits: the elbow hinge is mirrored about local Z.
  limits=dict(elbow=150,extension=8,elbowTwist=10,shoulder=165,shoulderTwist=50,bend=80,extend=70,roll=80)
  flex=(-150,8) if side=='L' else (-8,150)
  for bone,ranges in [(upper,[(-165,165),(-50,50),(-165,165)]),(lower,[(-8,8),(-10,10),flex])]:
   for axis,(lo,hi) in zip('xyz',ranges):
    setattr(bone,'use_ik_limit_'+axis,True);setattr(bone,'ik_min_'+axis,radians(lo));setattr(bone,'ik_max_'+axis,radians(hi))
  lower.ik_stiffness_x=.92;lower.ik_stiffness_y=.94;upper.ik_stiffness_y=.55;lower.constraints[tag].iterations=500
  ctrl=lower.constraints[tag].target
  for prop,bound in [('Bend',80),('Roll',80)]:
   ctrl[prop]=0.;ctrl.id_properties_ui(prop).update(min=-70 if prop=='Bend' else -bound,max=bound)
  if not hand.constraints.get('Kinetica · Wrist'):
   wrist=bpy.data.objects.new('Wrist.'+side,None);bpy.context.scene.collection.objects.link(wrist);wrist.parent=r;wrist.location=lower.tail;wrist.empty_display_size=.009;wrist.rotation_mode='XYZ'
   for axis,prop in enumerate(['Bend','Roll']):
    dr=wrist.driver_add('rotation_euler',axis).driver;v=dr.variables.new();v.name='angle';v.targets[0].id=ctrl;v.targets[0].data_path='["'+prop+'"]';dr.expression='angle*0.0174532925199433'
   copy=hand.constraints.new('COPY_ROTATION');copy.name='Kinetica · Wrist';copy.target=wrist;copy.owner_space='LOCAL';copy.target_space='LOCAL';copy.mix_mode='AFTER'
  palm=[]
  names=[{x.name for x in [hand.bone,*hand.bone.children_recursive]},{'Lower_arm_'+side,'Lower_arm_Twist_'+side},{'Upper_arm_'+side,'Upper_arm_Twist_'+side}];lookup={g.index:k for k,row in enumerate(names) for g in b.vertex_groups if g.name in row};skin=[];ids=[]
  for v in b.data.vertices:
   if v.index>=27050:break
   w=[0.,0.,0.]
   for a in v.groups:
    if a.group in lookup and a.group in deform:w[lookup[a.group]]+=a.weight/(sums[v.index] or 1.)
   if sum(w)<.00001:continue
   if w[0]>.00001:palm.extend([v.index,round(w[0],6)])
   ids.append(v.index);skin.extend([v.index,round(w[2],6),round(w[1]+w[0],6)])
  def ring(pt):
   q=tf@pt;return sorted(ids,key=lambda i:abs(b.data.vertices[i].co.x-q.x)*5+(b.data.vertices[i].co-q).length)[:22]
  # A sparse set of surface samples includes the fingertips and forearm.
  cells={};probes=[]
  for i in ids:
   v=b.data.vertices[i].co
   if abs(v.x)<.158:continue
   width=.013 if abs(v.x)>.51 else (.016 if abs(v.x)<.35 else .022);cell=tuple(round(x/width) for x in v)
   if cell not in cells:cells[cell]=i
  probes=list(cells.values())
  arms.append(dict(side=side,probes=probes,upperProbes=[i for i in probes if abs(b.data.vertices[i].co.x)<.35],skin=skin,palm=palm,limits=limits,anchors=[ring(v) for v in [upper.head,lower.head,lower.tail,hand.tail]],bones=[upper.name,lower.name,hand.name]))
  for kind,label,limit,radius,mat in [('Cheek','Щека',.008,.023,(.62,.005,.36,24)),('Ear','Ухо',.012,.017,(.72,.006,.22,19))]:
   key=kind+'.'+side;g=b.vertex_groups.get('Grab.'+key)
   if not g:continue
   weights={v.index:round(a.weight,6) for v in b.data.vertices for a in v.groups if a.group==g.index and a.weight>.00001};edges=[list(e.vertices) for e in b.data.edges if all(i in weights for i in e.vertices)];c,h,v,t=mat;cfg['materials'][kind]=dict(compliance=c,limit=h,redistribute=v,recovery=t)
   cfg['head'].append(dict(name=key,mesh='Body',label=label+' · '+('Л' if side=='L' else 'П'),w=[q for row in weights.items() for q in row],limit=limit,rate=t,soft=True,whole=True,face54=True,follow=.18,grip=dict(radius=radius,core=radius*.22,edges=edges,index=max(weights,key=weights.get))))
 for mod in b.modifiers:
  if mod.type=='ARMATURE':mod.use_deform_preserve_volume=True
 cfg['handIK']=arms
 exclude=set(i for arm in arms for i in arm['skin'][::3]);allowed=set()
 for v in b.data.vertices:
  if v.index in exclude:continue
  if v.index>=27050 or v.co.z>.47:allowed.add(v.index)
 cfg['guard']=dict(vertices=sorted(allowed),maxDepth=.012,breastDepth=.023,passes=8,slideClearance=.00035)
 # Export hierarchical skin weights and rest frame from the actual armature.
 names=['Spine','Chest','Neck','Head']+[n+'_'+side for side in 'LR' for n in ['Shoulder','Upper_arm','Upper_leg','lower_leg','Foot']]
 limitsRig=json.loads(Path(__file__).with_name('joints.json').read_text());rows=[]
 for name in names:
  bone=r.data.bones[name];parent=bone.parent
  while parent and parent.name not in names:parent=parent.parent
  chain={x.name for x in [bone,*bone.children_recursive]};groups={g.index for g in b.vertex_groups if g.name in chain};skin=[]
  for v in b.data.vertices:
   w=sum(g.weight for g in v.groups if g.group in groups and g.group in deform)/(sums[v.index] or 1.)
   if w>.0001:skin.extend([v.index,round(min(1,w),4)])
  a=tf@bone.head_local;c=tf@bone.tail_local
  def sample(q):
   ids=sorted(range(len(b.data.vertices)),key=lambda i:(b.data.vertices[i].co-q).length_squared)[:24];avg=sum((b.data.vertices[i].co for i in ids),Vector())/len(ids);return [ids,list(q-avg)]
  rows.append(dict(name=name,parent=parent.name if parent else '',skin=skin,a=sample(a),b=sample(c)))
  key=dict(Spine='waist',Chest='chest',Neck='neck',Head='head',Shoulder='clavicle',Upper_arm='shoulder',Upper_leg='hip',lower_leg='knee',Foot='ankle')[name.removesuffix('_L').removesuffix('_R')]
  spec=limitsRig[key];rows[-1]['joint']=key;pose=r.pose.bones[name]
  if key=='shoulder':continue
  if key=='knee':
   from math import degrees
   neutral=degrees((bone.tail_local-bone.head_local).angle(bone.parent.tail_local-bone.parent.head_local));ranges=[(-neutral,spec['flex']-neutral),(0,0),(0,0)];pose.lock_ik_y=True;pose.lock_ik_z=True
  elif key=='ankle':ranges=[(-spec['relative']['dorsi'],spec['relative']['plantar']),(-spec['twist'],spec['twist']),(-spec['lateral'],spec['lateral'])]
  elif key=='hip':ranges=[(-spec['cone'],30),(-spec['twist'],spec['twist']),(-65,65)]
  else:ranges=[(-spec['cone'],spec['cone'])]*3
  for axis,(lo,hi) in zip('xyz',ranges):
   setattr(pose,'use_ik_limit_'+axis,True);setattr(pose,'ik_min_'+axis,radians(lo));setattr(pose,'ik_max_'+axis,radians(hi))
 for root in [r.pose.bones['Hips']]:root.lock_location=(True,)*3;root.lock_rotation=(True,)*3;root.lock_rotation_w=True;root.lock_rotations_4d=True
 cfg['springRig']=dict(limits=limitsRig,root='Hips',locked=True,rows=rows,count=len(b.data.vertices),hip=sample(tf@r.data.bones['Hips'].head_local))

 import runpy
 runpy.run_path(str(Path(__file__).with_name('correctives.py')))['install'](b,cfg['springRig'],arms)
 # Capsule radii from the central section of each deform bone, in mesh space.
 import statistics
 capsules={}
 for side in 'LR':
  for prefix in ['Upper_arm','Lower_arm','Hand','Upper_leg','lower_leg','Foot']:
   name=prefix+'_'+side;bone=r.data.bones[name];a=tf@bone.head_local;d=tf@bone.tail_local-a;axis=d.normalized()
   groups={g.index for g in b.vertex_groups if g.name==name or g.name==prefix+'_Twist_'+side}
   radii=[]
   for v in b.data.vertices:
    if sum(g.weight for g in v.groups if g.group in groups)<.45:continue
    x=v.co-a;along=x.dot(axis)
    if .28*d.length<along<.72*d.length:radii.append((x-axis*along).length)
   if not radii:raise ValueError(name)
   capsules[name]=dict(radius=round(statistics.median(radii),5),length=round(d.length,5))
 cfg['springRig']['capsules']=capsules
 print('Capsules',capsules)

if __name__=='__main__':
 p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);install(b,s);d['physics']['contact']=s['contact'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
