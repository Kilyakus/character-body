"""Native Kinetica response. Socket vectors are local offsets or axis times angle."""
import bpy

def install(body,obj):
 m=body.modifiers['Grab • Anchored'];tree=m.node_group
 cfg={'model':'critical','module':{'hold':[46,41,36,31,26],'release':[14,12.45,10.9,9.35,7.8],'rigidLimit':.34},'channels':{}}
 for s in tree.interface.items_tree:
  if s.in_out!='INPUT' or s.name=='Geometry':continue
  kind=s.name.split('.')[0];hold,release={'Ear':(28,17),'Cheek':(42,20),'Breast':(42,14)}[kind]
  cfg['channels'][s.name]=dict(hold=hold,release=release,limit=float(s.max_value))
 if not tree.nodes.get('Kinetica · Handles'):
  graph=Graph(tree);src=next(n for n in tree.nodes if n.type=='GROUP_INPUT');targets=[]
  for name,c in cfg['channels'].items():
   v=src.outputs[name];targets.append((name,v,c['hold'],c['release'],[l.to_socket for l in v.links]))
  graph.filters(targets)
 if not obj.modifiers.get('Kinetica · Grab'):module(body,obj,cfg['module'])
 secondary(body,cfg,bpy.data.objects['BodyRig'])
 return cfg

class Graph:
 def __init__(self,tree):self.tree=tree;self.link=tree.links.new;self.row=0
 def node(self,kind,x,y):
  n=self.tree.nodes.new(kind);n.location=(x*210,(y+self.row)*-230);return n
 def op(self,kind,a,b,x,y,vector=False):
  n=self.node('ShaderNodeVectorMath' if vector else 'ShaderNodeMath',x,y);n.operation=kind
  for value,sock in [(a,n.inputs[0]),(b,n.inputs['Scale'] if kind=='SCALE' else n.inputs[1])]:
   if value is None:continue
   if isinstance(value,(int,float)):sock.default_value=value
   else:self.link(value,sock)
  return n.outputs['Value'] if kind in ['LENGTH','DOT_PRODUCT'] else n.outputs[0]
 def vec(self,*args):return self.op(*args,vector=True)
 def filters(self,targets,name="Kinetica · Handles",row=16):
  self.row=row;start=self.node('GeometryNodeSimulationInput',0,0);end=self.node('GeometryNodeSimulationOutput',15,0);start.pair_with_output(end);end.name=name;end.label=name
  for key,*_ in targets:
   for label in (key,'v '+key):end.state_items.new('VECTOR',label)
  dt=start.outputs['Delta Time'];result=[]
  for key,goal,hold,release,outputs in targets:
   self.link(goal,start.inputs[key]);p=start.outputs[key];v=start.outputs['v '+key];op=self.op;vec=self.vec
   held=op('GREATER_THAN',vec('LENGTH',goal,None,1,0),1e-7,2,0)
   w=op('ADD',release,op('MULTIPLY',held,hold-release,3,0),4,0)
   decay=op('POWER',2.718281828,op('MULTIPLY',op('MULTIPLY',w,dt,5,0),-1,6,0),7,0)
   err=vec('SUBTRACT',p,goal,4,1);rate=vec('ADD',v,vec('SCALE',err,w,5,1),6,1);move=vec('SCALE',rate,dt,7,1)
   q=vec('ADD',goal,vec('SCALE',vec('ADD',err,move,8,1),decay,9,1),10,1)
   speed=vec('SCALE',vec('SUBTRACT',v,vec('SCALE',move,w,8,2),9,2),decay,10,2)
   self.link(q,end.inputs[key]);self.link(speed,end.inputs['v '+key]);result.append(end.outputs[key]);self.row+=4
   for socket in outputs:self.link(end.outputs[key],socket)
  self.row=0;return result

def module(body,obj,c):
 name='Kinetica · Grab';tree=bpy.data.node_groups.new(name,'GeometryNodeTree');mod=obj.modifiers.new(name,'NODES')
 for way in ('INPUT','OUTPUT'):tree.interface.new_socket(name='Geometry',in_out=way,socket_type='NodeSocketGeometry')
 s=tree.interface.new_socket(name='Поворот',in_out='INPUT',socket_type='NodeSocketVector');s.min_value=-3.141593;s.max_value=3.141593;s.description='Вектор поворота в радианах. Ноль — отпустить.'
 g=Graph(tree);node=g.node;op=g.op;vec=g.vec;link=g.link;src=node('NodeGroupInput',0,0);geo=src.outputs[0];target=src.outputs['Поворот']
 filters=g.filters([(f'Link {i+1}',target,h,r,[]) for i,(h,r) in enumerate(zip(c['hold'],c['release']))])
 import json
 bind=next(z for z in json.loads(body['BodySchema'])['grab76'] if z.get('root'));pos=node('GeometryNodeInputPosition',0,1).outputs[0]
 def sample(index,j):
  a=node('GeometryNodeSampleIndex',1,j);a.data_type='FLOAT_VECTOR';a.domain='POINT';a.inputs['Index'].default_value=index;link(geo,a.inputs['Geometry']);link(pos,a.inputs['Value']);return a.outputs['Value']
 pivot=vec('SCALE',vec('ADD',sample(bind['root'][0],1),sample(bind['root'][1],3),2,1),.5,3,1)
 arm=vec('SUBTRACT',sample(bind['tip'],5),pivot,4,2);relative=vec('SUBTRACT',pos,pivot,4,1);u=op('DIVIDE',vec('DOT_PRODUCT',arm,relative,5,1),vec('DOT_PRODUCT',arm,arm,5,2),6,1)
 weight=node('GeometryNodeInputNamedAttribute',4,4);weight.data_type='FLOAT';weight.inputs['Name'].default_value='GravityWeight'
 gain=node('ShaderNodeValue',2,7);drv=gain.outputs[0].driver_add('default_value').driver
 for key,prop in [('e','Эрекция'),('k','Замок')]:
  v=drv.variables.new();v.name=key;v.targets[0].id=body;v.targets[0].data_path='["'+prop+'"]'
 drv.expression='(1-e)*(k<2)';flex=gain.outputs[0];limit=op('ADD',c['rigidLimit'],op('MULTIPLY',flex,3.14159265-c['rigidLimit'],3,7),4,7)
 point=pos
 for i in reversed(range(5)):
  g.row=40+(4-i)*5;turn=filters[i];center=pivot;w=weight.outputs['Attribute']
  if i:
   f=i/5;turn=vec('SUBTRACT',turn,filters[i-1],16,1);center=vec('ADD',pivot,vec('SCALE',arm,f,16,0),17,0)
   mix=node('ShaderNodeMapRange',16,2);mix.interpolation_type='SMOOTHERSTEP';mix.inputs['From Min'].default_value=f-.07;mix.inputs['From Max'].default_value=f+.07;link(u,mix.inputs['Value']);w=op('MULTIPLY',op('MULTIPLY',w,flex,17,3),mix.outputs[0],18,3)
  magnitude=op('MINIMUM',vec('LENGTH',turn,None,17,1),.37 if i else limit,18,1)
  rot=node('ShaderNodeVectorRotate',20,1);rot.rotation_type='AXIS_ANGLE';link(point,rot.inputs['Vector']);link(center,rot.inputs['Center']);link(turn,rot.inputs['Axis']);link(op('MULTIPLY',w,magnitude,19,1),rot.inputs['Angle']);point=rot.outputs[0]
 out=node('GeometryNodeSetPosition',21,0);link(geo,out.inputs['Geometry']);link(point,out.inputs['Position']);link(out.outputs[0],node('NodeGroupOutput',22,0).inputs[0]);mod.node_group=tree;obj.modifiers.move(len(obj.modifiers)-1,1)

def secondary(body,cfg,rig):
 # Equilibrium relative to the authored upright pose. Inverse XYZ rotation
 # transforms world down into the local rig axes; world yaw cancels out.
 tree=body.modifiers['Grab • Anchored'].node_group
 for key,c in cfg['channels'].items():
  c['gravityTravel']={'Breast':.005,'Ear':.0015,'Cheek':.0008}[key.split('.')[0]]
 if tree.nodes.get('Kinetica · Gravity'):return
 g=Graph(tree);handles=tree.nodes['Kinetica · Handles'];vec=g.node('ShaderNodeCombineXYZ',-3,4)
 for i,expr in enumerate(('sin(y)','-sin(x)*cos(y)','1-cos(x)*cos(y)')):
  val=g.node('ShaderNodeValue',-4,3+i);driver=val.outputs[0].driver_add('default_value').driver
  for axis in 'xy':
   z=driver.variables.new();z.name=axis;z.type='TRANSFORMS';t=z.targets[0];t.id=rig;t.transform_type='ROT_'+axis.upper();t.rotation_mode='XYZ';t.transform_space='WORLD_SPACE'
  driver.expression=expr;g.link(val.outputs[0],vec.inputs[i])
 tasks=[];consumers=[]
 for i,(key,c) in enumerate(cfg['channels'].items()):
  target=g.vec('SCALE',vec.outputs[0],c['gravityTravel'],-2,6+i)
  tasks.append((key,target,c['release'],c['release'],[]));consumers.append([l.to_socket for l in handles.outputs[key].links])
 result=g.filters(tasks,'Kinetica · Gravity',46)
 for i,((key,c),sockets) in enumerate(zip(cfg['channels'].items(),consumers)):
  offset=g.vec('ADD',handles.outputs[key],result[i],17,10+i)
  for socket in sockets:g.link(offset,socket)
