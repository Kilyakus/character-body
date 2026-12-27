"""Editable contact material, collision masks and hand calibration. SI units.
Install once on the merged rig. Recompile from ID properties and painted data,
never regenerate existing groups or overwrite user values during an export.
"""
import bpy,json,math,sys,os
from pathlib import Path

DIGITS=('Thumb','Index','Middle','Ring','Little')
PARTS=('Proximal','Intermediate','Distal')
FIELDS={'compliance':(0.001,1,'Compliance, dimensionless'), 'limit':(.00001,.1,'Maximum local compression, metres'), 'recovery':(0.01,100,'Return rate, 1/s'), 'redistribute':(0,1,'Redistributed volume fraction')}

def dump(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def add(obj,key,x,lo,hi,description,install):
 if key not in obj:
  if not install:raise ValueError(f'Missing {obj.name}: {key}')
  obj[key]=float(x)
  obj.id_properties_ui(key).update(min=lo,max=hi,description=description,default=float(x),precision=5)
 v=float(obj[key]);
 if not lo<=v<=hi:raise ValueError(f'{obj.name} {key} outside [{lo},{hi}]: {v}')
 return v

def weights(b,name,digits=6):
 idx=b.vertex_groups[name].index
 a=[v for vert in b.data.vertices for g in vert.groups if g.group==idx and g.weight>0 for v in (vert.index,round(g.weight,digits))]
 if not a:raise ValueError('Empty weight group: '+name)
 return a

def ramp(x):
 t=max(0,min(x,1));return t*t*(3-2*t)

def install_groups(b):
 if not b.vertex_groups.get('Soft.Back'):
  g=b.vertex_groups.new(name='Soft.Back')
  for i,pt in enumerate(b.data.shape_keys.key_blocks[0].data):
   x,y,z=pt.co;w=ramp((y-.005)/.04)*ramp((.165-abs(x))/.05)*ramp((z-.83)/.12)*ramp((1.25-z)/.07)
   if w>1e-7:g.add([i],w,'REPLACE')

def driver(b,name,low,high):
 key='Kinetica.Evaluated.'+name
 if key in b:return
 b[key]=float(b[high]);fc=b.driver_add('["'+key+'"]');d=fc.driver;d.type='SCRIPTED'
 for label,target in [('e','Эрекция'),('a',low),('b',high)]:
  v=d.variables.new();v.name=label;v.type='SINGLE_PROP';v.targets[0].id=b;v.targets[0].data_path='["'+target+'"]'
 d.expression='a+(b-a)*min(1,max(0,e))'

def sync(b,install=False):
 schema=json.loads(b['BodySchema']);phys=json.loads(b['PhysicsSchema']);contact=schema['physics']['contact'];rig=b.find_armature()
 obj=bpy.data.objects['Dick']
 if install:
  install_groups(b)
  if not obj.vertex_groups.get('Contact.Module'):
   g=obj.vertex_groups.new(name='Contact.Module');g.add([row[0] for row in phys['grab']['module']['linkRig']['skin'] if row[1]>.08],1.,'REPLACE')
 def prop(k,*args):return add(b,'Kinetica.'+k,*args,install)
 materials=contact['materials']
 for name,m in materials.items():
  for k,spec in FIELDS.items():
   if k in m:m[k]=prop(name+'.'+k,m[k],*spec)
 f=contact['friction'];f['coefficient']=prop('Friction',f['coefficient'],0,2,'Surface friction coefficient');f['travel']=prop('StickTravel',f['travel'],0,.05,'Skin travel before slip, m')
 back={k:prop('Back.'+k,v,*FIELDS[k]) for k,v in [('limit',.009),('compliance',.4)]}
 back['group']='Soft.Back';back['w']=weights(b,'Soft.Back',8)
 palm={k:prop('Palm.'+k,v,*FIELDS[k]) for k,v in [('limit',.0015),('compliance',.11)]}
 dyn={'group':'Contact.Module','w':weights(obj,'Contact.Module'),'control':schema['lengthTest']['pose73']['value'],'soft':'Breast','hard':'Palm','interpolation':'linear'}
 for k,x,y in [('limit',.014,palm['limit']),('barrier',.0025,.0007),('travel',.042,.016),('transfer',.88,.52)]:
  hi=1 if k=='transfer' else .1;unit='ratio' if hi==1 else 'm'
  dyn[k]=[prop('Module.'+k+'.Soft',x,.00001,hi,'At 0%, '+unit),palm['limit'] if k=='limit' else prop('Module.'+k+'.Hard',y,.00001,hi,'At 100%, '+unit)]
  if dyn[k][0]<dyn[k][1]:raise ValueError('Reversed endpoints '+k)
  if install:driver(b,k,'Kinetica.Module.'+k+'.Soft','Kinetica.Palm.limit' if k=='limit' else 'Kinetica.Module.'+k+'.Hard')
 if install:driver(b,'compliance','Kinetica.Breast.compliance','Kinetica.Palm.compliance')
 if materials['Breast']['compliance']<palm['compliance']:raise ValueError('Breast must be softer than palm')
 surface=dict(strain=prop('Strain',.36,.01,.95,'Maximum relative contact displacement per edge'),spread=prop('Spread',.32,.01,2,'Compression falloff in m per metre'),support=prop('Support',.032,.001,.1,'Pressure-supported frame reach budget, m'))
 hands={}
 for side,label in [('L','left'),('R','right')]:
  joints=[]
  for i,digit in enumerate(DIGITS):
   for j,part in enumerate(PARTS):
    name=f'{digit} {part}_{side}';bone=rig.pose.bones[name];assert b.vertex_groups.get(name) and bone.bone.use_deform
    def joint(k,x,lo,hi,desc):return add(bone,'Rephlexia.'+k,x,lo,hi,desc,install)
    row=dict(bone=name,group=name,axis='contact-tangent',restLength=round(bone.bone.length,8))
    for k,v,lo,hi,desc in [('padLimit',.0015,.00001,.012,'Compression of this pad, m'),('release',0,0,.4,'Additional opening time constant, s; zero follows grip'),('min',-.4,-2,0,'Minimum additive flexion, rad'),('max',2.1,0,2.8,'Maximum additive flexion, rad'),('curl',([.66,1.22,.82] if i else [.59,.78,.60])[j],0,2.6,'Wrap flexion, rad'),('pad',[.12,.24,.14][j],0,1,'Flat contact flexion, rad'),('radius',.007-.001*j,.001,.02,'Inter-digit clearance radius, m'),('axisOffset',0,-1.57,1.57,'Axis correction about local bone Y, rad'),('resistance',1,.05,10,'Angular resistance multiplier')]:row[k]=joint(k,v,lo,hi,desc)
    if j==0:row['opposition']=joint('opposition',.045 if i else .29,0,1.5,'Opposition at full grip, rad')
    joints.append(row)
  hands[label]=joints
 damping=prop('Chain.Damping',phys['chains'][0]['damping'],0,100,'Chain damping, 1/s')
 acceleration=prop('Chain.Inertia',phys['grab']['module']['passive']['acceleration'],0,.01,'Acceleration response')
 profile=dict(version=1,units='m rad s',back=back,palm=palm,module=dyn,surface=surface,hands=hands)
 for p in [schema['physics'],phys]:
  p['chains'][0]['damping']=damping;p['grab']['module']['passive']['acceleration']=acceleration
  if 'MassSchema' in b:
   p['mass']=json.loads(b['MassSchema']);g=p['contact']['grip']={k:float(b['Kinetica.Grip.'+k]) for k in ['Static','Sliding','ForceN','Torsion']}
   assert 0<=g['Sliding']<=g['Static'] and g['ForceN']>0
  p['contact'].update(materials=materials,friction=f,interaction=profile)
  for row in p['regions']:row['w']=weights(b,'Soft.'+row['name'])
 changed=False
 for k,o in [('BodySchema',schema),('PhysicsSchema',phys)]:
  if json.loads(b[k])!=o:b[k]=dump(o);changed=True
 return changed

if __name__=='__main__':
 src=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False);b=bpy.data.objects['Body']
 changed=sync(b,'--install' in sys.argv)
 if changed or '--install' in sys.argv:
  import gc,ctypes
  gc.collect()
  if sys.platform=="linux":ctypes.CDLL(None).malloc_trim(0)
  tmp=src.with_name('.sync-'+src.name);bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False);os.replace(tmp,src)
 print('Interaction profile v1:', 'updated' if changed else 'current')
