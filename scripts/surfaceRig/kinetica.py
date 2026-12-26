import bpy,json
def install():
 b=bpy.data.objects['Body'];d=json.loads(b['BodySchema']);g=next(c for c in d['grab76'] if c.get('root'))
 spec=dict(version=1,tiltResponse=dict(type='critical',omega=14.,rates=[18.,16.,14.,12.,10.],blend=.07,axis='X',lateralAxis='Y'),engine='Kinetica',units='m',up='Z',gravity=[0,0,-9.81],hz=120,maxSteps=8,chains=[dict(mesh=g['mesh'],root=g['root'],tip=g['tip'],weights=g['w'],segments=5,iterations=12,damping=9,contactMesh='Body',clearance=.002,contactFalloff=.04,contactMode='frontAndNearest',socketThreshold=.45,socketGap=.00025)])
 import runpy
 from pathlib import Path
 spec['grab']=runpy.run_path(str(Path(__file__).with_name('grab.py')))['install'](b,bpy.data.objects['Dick'])
 # Preserve the module bindings imported from Body while rebuilding head controls.
 previous=d.get('physics',{}).get('grab',{})
 if d.get("physics",{}).get("regions"):spec["regions"]=d["physics"]["regions"]
 for key in ('handW','fold','patchFaces','passive','ventralLimit','invertAngle','hingeRate','shakeGain','linkRig','response'):
  if key in previous.get('module',{}):spec['grab']['module'][key]=previous['module'][key]
 for ch in d['grab76']:
  if ch.get('patch'):
   name=ch['patch'];spec['grab']['channels'][name]=previous['channels'][name]
   assert spec['grab']['channels'][name]['weights']==ch['w'] and spec['grab']['module']['patchFaces']
 runpy.run_path(str(Path(__file__).with_name('breast.py')))['build'](b,d,spec)
 for j,key in enumerate(['Breast.L','Breast.R']):spec['grab']['channels'][key]['weightSource']='BodySchema.grab76.'+str(j)+'.w'
 runpy.run_path(str(Path(__file__).with_name('guard.py')))['install'](b,d,spec)
 runpy.run_path(str(Path(__file__).with_name('proportion.py')))['install'](b,d)
 runpy.run_path(str(Path(__file__).with_name('sag.py')))['install'](b,spec)
 runpy.run_path(str(Path(__file__).with_name('pull.py')))['install'](b,spec)
 runpy.run_path(str(Path(__file__).with_name('contact_probe.py')))['install'](b,spec)
 runpy.run_path(str(Path(__file__).with_name('limbs.py')))['install'](b,spec)
 runpy.run_path(str(Path(__file__).with_name('hand_ik.py')))['install'](b,spec)
 runpy.run_path(str(Path(__file__).with_name('seat.py')))['install'](b,spec)
 for j,key in enumerate(['Breast.L','Breast.R']):
  if 'grip' in d['grab76'][j]:spec['grab']['channels'][key].update({k:d['grab76'][j][k] for k in ('grip','follow','whole')})
 b['PhysicsSchema']=json.dumps(spec,separators=(',',':'));d['physics']=dict(spec,chains=[{k:v for k,v in spec['chains'][0].items() if k!='weights'}]);b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'))
 install_response(bpy.data.objects['Dick'].modifiers[0].node_group,spec['tiltResponse'],g['tip'])
 install_contact(b,bpy.data.objects['Dick'],spec['chains'][0])
 runpy.run_path(str(Path(__file__).with_name('spatial.py')))['install'](bpy.data.objects['Dick'],spec)

def install_response(tree,response,tip):
 # Exact critically damped spring for a target held constant over a frame.
 # Only the angle and angular speed are cached, never the deformed mesh.
 if tree.nodes.get('Kinetica · Link 5'):return
 target=next(n for n in tree.nodes if n.label=='Наклон · X').outputs[0]
 old=tree.nodes.get('Kinetica · Angle')
 if old:
  for edge in list(old.outputs['Angle'].links):tree.links.new(target,edge.to_socket)
  seen=set()
  def remove(n):
   if n==target.node or n in seen:return
   seen.add(n)
   for socket in n.inputs:
    for edge in socket.links:remove(edge.from_node)
  remove(old)
  for n in seen:tree.nodes.remove(n)
 consumers=[l.to_socket for l in target.links];link=tree.links.new
 x,y=target.node.location
 def node(kind,i,j):
  n=tree.nodes.new(kind);n.location=(x+205*i,y-750-240*j);return n
 start=node('GeometryNodeSimulationInput',0,1);end=node('GeometryNodeSimulationOutput',8,1);start.pair_with_output(end)
 end.name='Kinetica · Angle';end.label='Kinetica · Наклон';start.label='Угол и скорость'
 def op(kind,a,b,i,j):
  m=node('ShaderNodeMath',i,j);m.operation=kind
  for k,arg in enumerate([a,b]):
   if isinstance(arg,(float,int)):m.inputs[k].default_value=arg
   else:link(arg,m.inputs[k])
  return m.outputs[0]
 rates=response['rates'];count=len(rates);dt=start.outputs['Delta Time'];angles=[]
 for j,omega in enumerate(rates):
  A='Angle' if not j else f'Angle {j+1}';V='Velocity' if not j else f'Velocity {j+1}'
  for key in [A,V]:end.state_items.new('FLOAT',key)
  link(target,start.inputs[A]);v=start.outputs[V];y-=800
  err=op('SUBTRACT',start.outputs[A],target,1,1)
  rate=op('ADD',v,op('MULTIPLY',err,omega,2,1),3,1)
  decay=op('POWER',2.718281828,op('MULTIPLY',dt,-omega,1,0),2,0)
  move=op('MULTIPLY',rate,dt,4,1)
  angle=op('ADD',target,op('MULTIPLY',decay,op('ADD',err,move,5,0),6,0),7,0)
  speed=op('MULTIPLY',decay,op('SUBTRACT',v,op('MULTIPLY',move,omega,5,2),6,2),7,2)
  link(angle,end.inputs[A]);link(speed,end.inputs[V])
  angles.append(end.outputs[A])
 for socket in consumers:link(angles[0],socket)
 # Inverse order: distal rotations first, so each pivot is still in rest coordinates.
 pivot=tree.nodes['GravityPivot'].outputs[0]
 base=next(n for n in tree.nodes if n.bl_idname=='ShaderNodeVectorRotate' and n.inputs['Center'].is_linked and n.inputs['Center'].links[0].from_node==pivot.node)
 pos=base.inputs['Vector'].links[0].from_socket
 weight=base.inputs['Angle'].links[0].from_node.inputs[1].links[0].from_socket
 gain=next(n for n in tree.nodes if n.label=='Свободный ход').outputs[0]
 geo=base.outputs[0].links[0].to_node.inputs['Geometry'].links[0].from_socket
 x+=1850;y+=3700
 def vec(kind,a,b,i,j):
  m=node('ShaderNodeVectorMath',i,j);m.operation=kind;link(a,m.inputs[0]);socket=m.inputs['Scale'] if kind=='SCALE' else m.inputs[1]
  if isinstance(b,float):socket.default_value=b
  else:link(b,socket)
  return m.outputs['Value' if kind=='DOT_PRODUCT' else 'Vector']
 sample=node('GeometryNodeSampleIndex',0,0);sample.data_type='FLOAT_VECTOR';sample.domain='POINT';sample.inputs['Index'].default_value=tip;link(geo,sample.inputs['Geometry']);link(pos,sample.inputs['Value'])
 arm=vec('SUBTRACT',sample.outputs['Value'],pivot,1,0);offset=vec('SUBTRACT',pos,pivot,1,1)
 u=op('DIVIDE',vec('DOT_PRODUCT',offset,arm,2,0),vec('DOT_PRODUCT',arm,arm,2,1),3,0)
 factor=op('MULTIPLY',gain,weight,3,2);point=pos
 for j in reversed(range(1,count)):
  fraction=j/count;w=response['blend'];y-=1150
  center=vec('ADD',pivot,vec('SCALE',arm,fraction,4,0),5,0)
  mix=node('ShaderNodeMapRange',4,1);mix.interpolation_type='SMOOTHERSTEP';link(u,mix.inputs['Value']);mix.inputs['From Min'].default_value=fraction-w;mix.inputs['From Max'].default_value=fraction+w
  delta=op('SUBTRACT',angles[j],angles[j-1],4,3)
  turn=op('MULTIPLY',op('MULTIPLY',delta,factor,5,3),mix.outputs[0],6,2)
  rot=node('ShaderNodeVectorRotate',7,1);rot.name=f'Kinetica · Link {j+1}';rot.label=rot.name;rot.rotation_type='X_AXIS';link(point,rot.inputs['Vector']);link(center,rot.inputs['Center']);link(turn,rot.inputs['Angle']);point=rot.outputs[0]
 link(point,base.inputs['Vector'])

def install_contact(body,obj,c):
 # Project against the posed body in module space, before the seam is re-bound.
 name='Kinetica · Body Contact'
 if obj.modifiers.get(name):return
 mod=obj.modifiers.new(name,'NODES');obj.modifiers.move(len(obj.modifiers)-1,obj.modifiers.find('BodySeam-1'))
 tree=bpy.data.node_groups.new(name,'GeometryNodeTree');mod.node_group=tree;link=tree.links.new
 for io in ['INPUT','OUTPUT']:tree.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
 def node(kind,i,j):
  a=tree.nodes.new(kind);a.location=(220*i,-260*j);return a
 def connect(a,s):
  if isinstance(a,(float,int,tuple)):s.default_value=a
  else:link(a,s)
 def op(kind,x,y,i,j):
  a=node('ShaderNodeMath',i,j);a.operation=kind;connect(x,a.inputs[0]);connect(y,a.inputs[1]);return a.outputs[0]
 geo=node('NodeGroupInput',0,0).outputs[0];info=node('GeometryNodeObjectInfo',0,1);info.transform_space='RELATIVE';info.inputs['Object'].default_value=body
 pos=node('GeometryNodeInputPosition',0,3).outputs[0];origin=node('ShaderNodeVectorMath',1,3);origin.operation='ADD';link(pos,origin.inputs[0]);origin.inputs[1].default_value=(0,-.35,0)
 ray=node('GeometryNodeRaycast',2,1);link(info.outputs['Geometry'],ray.inputs['Target Geometry']);link(origin.outputs[0],ray.inputs['Source Position']);ray.inputs['Ray Direction'].default_value=(0,1,0);ray.inputs['Ray Length'].default_value=.50
 attr=node('GeometryNodeInputNamedAttribute',0,5);attr.data_type='FLOAT';attr.inputs['Name'].default_value='GravityWeight';active=op('GREATER_THAN',attr.outputs['Attribute'],.999,1,5)
 depth=op('MAXIMUM',op('SUBTRACT',.35+c['clearance'],ray.outputs['Hit Distance'],3,2),0.,4,2)
 depth=op('MULTIPLY',depth,ray.outputs['Is Hit'],5,2)
 stats=node('GeometryNodeAttributeStatistic',6,1);stats.data_type='FLOAT';stats.domain='POINT';link(geo,stats.inputs['Geometry']);link(active,stats.inputs['Selection']);link(depth,stats.inputs['Attribute'])
 def z(v,i,j):
  a=node('ShaderNodeSeparateXYZ',i,j);link(v,a.inputs[0]);return a.outputs['Z']
 roots=[]
 for i,idx in enumerate(c['root']):
  a=node('GeometryNodeSampleIndex',2,5+2*i);a.data_type='FLOAT_VECTOR';a.domain='POINT';a.inputs['Index'].default_value=idx;link(geo,a.inputs['Geometry']);link(pos,a.inputs['Value']);roots.append(z(a.outputs['Value'],3,5+2*i))
 center=op('MULTIPLY',op('ADD',*roots,4,5),.5,5,5);dist=op('SUBTRACT',z(pos,4,4),center,6,4);dist=op('ABSOLUTE',dist,0.,7,4)
 ramp=node('ShaderNodeMapRange',8,4);ramp.interpolation_type='SMOOTHSTEP';ramp.inputs['From Max'].default_value=c['contactFalloff'];link(dist,ramp.inputs['Value'])
 # Spread pressure over the section rather than flattening only the penetrating vertices.
 shift=op('MAXIMUM',depth,op('MULTIPLY',stats.outputs['Max'],ramp.outputs[0],9,3),10,2)
 offset=node('ShaderNodeCombineXYZ',12,2);link(op('MULTIPLY',shift,-1.,11,2),offset.inputs['Y'])
 move=node('GeometryNodeSetPosition',13,0);link(geo,move.inputs['Geometry']);link(active,move.inputs['Selection']);link(offset.outputs[0],move.inputs['Offset']);link(move.outputs[0],node('NodeGroupOutput',14,0).inputs[0])
