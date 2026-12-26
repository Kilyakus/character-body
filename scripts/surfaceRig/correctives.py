"""Bounded edge-strain correctives in rest space; bake once on Body."""
import numpy as np

def bake(rig,points,edges,tris,arms):
 p=np.asarray(points,dtype=float).reshape(-1,3);edges=np.asarray(edges);out={}
 extra=[]
 for arm in arms:
  side=arm['side'];skin=arm['skin'];elbow=[x for i in range(0,len(skin),3)for x in (skin[i],skin[i+2])]
  for name,joint,weights,idx in [('Lower_arm_', 'elbow',elbow,1),('Hand_','wrist',arm['palm'],2)]:
   extra.append(dict(name=name+side,joint=joint,skin=weights,a=[arm['anchors'][idx],[0.,0.,0.]]))
 for n in rig['rows']+extra:
  if n['joint'] not in ('hip','shoulder','knee','elbow','wrist'):continue
  hip=n['joint']=='hip';side=1 if n['name'].endswith('L') else -1
  axis=np.array([-1.,0.,0.] if hip else [0.,-side,0.]);peak=np.deg2rad(122 if hip else 85);start=np.deg2rad(22 if hip else 16)
  joint=n['joint'];sign=1
  if joint=='knee':axis=np.array([1.,0.,0.]);peak=np.deg2rad(140);start=np.deg2rad(35)
  if joint=='elbow':axis=np.array([0.,0.,-side]);peak=np.deg2rad(130);start=np.deg2rad(35);sign=-side
  if joint=='wrist':axis=np.array([0.,-side,0.]);peak=np.deg2rad(75);start=np.deg2rad(18)
  ids,off=n['a'];pivot=p[ids].mean(axis=0)+off;w=np.zeros(len(p));w[n['skin'][::2]]=n['skin'][1::2]
  dist=np.linalg.norm(p-pivot,axis=1);radius=.155 if hip else .115
  if joint in ('elbow','wrist','knee'):radius=dict(elbow=.063,wrist=.053,knee=.097)[joint]
  mask=np.clip((radius-dist)/.045,0,1)*np.clip(w*10,0,1)*np.clip((1-w)*10,0,1)
  if hip:mask*=np.clip((p[:,0]*side+.004)/.024,0,1)
  a,b=edges[(mask[edges].max(axis=1)>0)].T
  def norm(x):return np.linalg.norm(x,axis=1)
  def rotate(x,t):
   c=np.cos(t)[:,None];return x*c+np.cross(axis,x)*np.sin(t)[:,None]+np.sum(x*axis,axis=1)[:,None]*axis*(1-c)
  base=norm(p[a]-p[b]);posed=rotate(p-pivot,w*peak)+pivot;v=posed.copy();ix=np.unique(np.r_[a,b]);strength=1./np.maximum(.0008,base)**1.6;degree=np.bincount(np.r_[a,b],weights=np.r_[strength,strength],minlength=len(p));cap=.012 if hip else .008
  if joint in ('elbow','wrist','knee'):cap=dict(elbow=.005,wrist=.003,knee=.008)[joint]
  faces=np.asarray(tris);i,j,k=faces[(mask[faces].max(axis=1)>0)].T
  rest=norm(np.cross(p[j]-p[i],p[k]-p[i]));valid=rest>2e-7;i,j,k,rest=i[valid],j[valid],k[valid],rest[valid]
  for _ in range(150):
   d=v[b]-v[a];l=norm(d);force=strength[:,None]*d*((l-np.clip(l,base*.85,base*1.12))/np.maximum(1e-9,l))[:,None]
   delta=np.zeros_like(v);np.add.at(delta,a,force);np.add.at(delta,b,-force)
   normal=np.cross(v[j]-v[i],v[k]-v[i]);area=norm(normal);normal/=np.maximum(area,1e-12)[:,None]
   g=np.cross(v[j]-v[k],normal);h=np.cross(v[k]-v[i],normal);f=-g-h
   amount=np.maximum(.54*rest-area,0)/np.maximum(norm(g)**2+norm(h)**2+norm(f)**2,1e-12)
   for ids,grad in [(i,g),(j,h),(k,f)]:np.add.at(delta,ids,grad*(.65*degree[ids]*amount)[:,None])
   x=(v[ix]-posed[ix])*.998+.78*delta[ix]/degree[ix,None];v[ix]=posed[ix]+x*np.minimum(1.,mask[ix]*cap/np.maximum(norm(x),1e-9))[:,None]
  raw=rotate(v-posed,-w*peak);data=[]
  for i in np.where(norm(raw)>.000003)[0]:data.extend([int(i),*raw[i].round(7).tolist()])
  out[n['name']]=dict(sign=sign,axis=axis.tolist(),start=float(start),peak=float(peak),data=data)
 return out

if __name__=='__main__':
 import json,sys
 rig,arms,p,e,tris=json.load(open(sys.argv[1]));rig['correctives']=bake(rig,p,e,tris,arms);d=json.load(open(sys.argv[1]));d[0]=rig;json.dump(d,open(sys.argv[2],'w'));print([(k,len(g['data'])//4) for k,g in rig['correctives'].items()])

def install(b,rig,arms):
 m=b.data;m.calc_loop_triangles();keys=m.shape_keys.key_blocks;basis=keys[0];r=b.find_armature()
 # Joined models inherit Body keys; do not re-solve over the facial weld.
 if len(m.vertices)==23854:
  shapes=bake(rig,[list(v.co)for v in basis.data],[list(e.vertices)for e in m.edges],[list(t.vertices)for t in m.loop_triangles],arms)
 else:
  import json
  shapes=json.loads(b['BodySchema'])['physics']['contact']['springRig']['correctives']
 for name,s in shapes.items():
  label='Corrective.'+name;key=keys.get(label) or b.shape_key_add(name=label,from_mix=False);key.relative_key=basis
  if len(m.vertices)==23854:
   for i,v in enumerate(basis.data):key.data[i].co=v.co
   d=s['data']
   for j in range(0,len(d),4):
    i=d[j];key.data[i].co=tuple(x+y for x,y in zip(basis.data[i].co,d[j+1:j+4]))
  key.driver_remove('value');dr=key.driver_add('value').driver;v=dr.variables.new();v.name='a';v.type='TRANSFORMS';target=v.targets[0];target.id=r;target.bone_target=name;ax='Z' if name.startswith('Lower_arm') else 'X';target.transform_type='ROT_'+ax;target.transform_space='LOCAL_SPACE';target.rotation_mode='SWING_TWIST_'+ax
  sign=-1 if name.startswith('Upper_leg') else s.get('sign',1);u=f"min(1,max(0,({sign}*a-{s['start']:.8f})/{s['peak']-s['start']:.8f}))";dr.expression=f'{u}**2*(3-2*{u})'
 rig['correctives']=shapes
