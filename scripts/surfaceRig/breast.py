"""Five serial displacement increments per side. Gravity and rig acceleration are local."""
import bpy,heapq,math,runpy
from pathlib import Path
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']

def weights(body,ch,side):
 # Use the expanded shape as a stable surface coordinate even at zero size.
 vertices=body.data.shape_keys.key_blocks['Размер груди'].data
 old=dict(zip(ch['w'][::2],ch['w'][1::2]));adj={i:[] for i in old};boundary={i for i,w in old.items() if not w}
 for edge in body.data.edges:
  i,j=edge.vertices
  if i in adj and j in adj:adj[i].append(j);adj[j].append(i)
  elif i in adj:boundary.add(i)
  elif j in adj:boundary.add(j)
 dist={i:0. if i in boundary else float('inf') for i in adj};queue=[(0.,i) for i in boundary];heapq.heapify(queue)
 while queue:
  d,i=heapq.heappop(queue)
  if d>dist[i]:continue
  for j in adj[i]:
   cost=d+(vertices[i].co-vertices[j].co).length
   if cost<dist[j]:dist[j]=cost;heapq.heappush(queue,(cost,j))
 group=body.vertex_groups['Grab.Breast.'+side];group.remove(list(adj));values=[]
 for i,d in dist.items():
  assert math.isfinite(d);t=min(1,d/.115);# Release the lower arc while leaving the actual attachment at zero.
  x,y,z=vertices[i].co
  def smooth(k):
   k=max(0,min(1,k));return k*k*(3-2*k)
  lower=smooth((1.112-z)/.048)*smooth((abs(x)-.012)/.035)*smooth((.134-abs(x))/.04)
  w=round(t*t*(3-2*t)+lower*.95*t*(1-t)**2,7);values.extend((i,w))
  if w:group.add([i],w,'REPLACE')
 ch['w']=values;ch['limit']=.034

def build(body,data,spec):
 cfg=dict(rates=[24.,21.5,19.,16.5,14.],damping=.54,hold=42.,holdDamping=.84,gravityMin=.010,gravityMax=.021,depth=.66,maxOffset=.043,acceleration=.00145,maxAcceleration=13.)
 spec['breastDynamics']=cfg
 for ch,side in zip(data['grab76'][:2],'LR'):
  weights(body,ch,side);c=spec['grab']['channels']['Breast.'+side];c.update(gravityTravel=cfg['gravityMin'],limit=ch['limit'],model='fiveLayer')
 tree=body.modifiers['Grab • Anchored'].node_group
 if tree.nodes.get('Kinetica · Breast'):return
 g=Graph(tree);node=g.node;link=g.link;op=g.op;vec=g.vec;src=next(n for n in tree.nodes if n.type=='GROUP_INPUT')
 rig=bpy.data.objects['BodyRig'];g.row=100
 def driver(kind,col):
  a=node('ShaderNodeCombineXYZ',col,3)
  for i,axis in enumerate('XYZ'):
   val=node('ShaderNodeValue',col-1,3+i);dr=val.outputs[0].driver_add('default_value').driver;z=dr.variables.new();z.name='q';z.type='TRANSFORMS';s=z.targets[0];s.id=rig;s.transform_type=kind+'_'+axis;s.rotation_mode='XYZ';s.transform_space='WORLD_SPACE';dr.expression='q';link(val.outputs[0],a.inputs[i])
  return a.outputs[0]
 loc=driver('LOC',0);rot=driver('ROT',3)
 def local(value,i,j):
  a=node('ShaderNodeVectorRotate',i,j);a.rotation_type='EULER_XYZ';a.invert=True;link(rot,a.inputs['Rotation']);link(value,a.inputs['Vector']);return a.outputs[0]
 def clamp(v,cap,i,j):return vec('SCALE',vec('NORMALIZE',v,None,i,j),op('MINIMUM',vec('LENGTH',v,None,i,j+1),cap,i+1,j+1),i+2,j)
 start=node('GeometryNodeSimulationInput',1,0);end=node('GeometryNodeSimulationOutput',27,0);start.pair_with_output(end);end.name='Kinetica · Breast';end.label='Kinetica · Грудь · L/R'
 for label in ['Location','Speed']+[f'{side}{i}.{q}' for side in 'LR' for i in range(5) for q in 'xv']:end.state_items.new('VECTOR',label)
 link(loc,start.inputs['Location']);link(loc,end.inputs['Location']);dt=start.outputs['Delta Time'];inv=op('DIVIDE',1.,dt,2,0);speed=vec('SCALE',vec('SUBTRACT',loc,start.outputs['Location'],2,1),inv,3,0);link(speed,end.inputs['Speed'])
 accel=vec('SCALE',vec('SUBTRACT',speed,start.outputs['Speed'],4,0),inv,5,0)
 inertia=vec('SCALE',clamp(local(accel,6,0),cfg['maxAcceleration'],7,0),-cfg['acceleration'],10,0)
 size=node('ShaderNodeValue',5,5);dr=size.outputs[0].driver_add('default_value').driver;z=dr.variables.new();z.name='s';t=z.targets[0];t.id_type='KEY';t.id=body.data.shape_keys;t.data_path='key_blocks["Размер груди"].value';dr.expression='min(1,max(0,s))'
 travel=op('ADD',cfg['gravityMin'],op('MULTIPLY',size.outputs[0],cfg['gravityMax']-cfg['gravityMin'],6,5),7,5)
 down=node('ShaderNodeCombineXYZ',5,3);down.inputs[2].default_value=-1
 gravity=vec('SCALE',vec('SUBTRACT',local(down.outputs[0],6,3),down.outputs[0],7,3),travel,8,3)
 force=vec('ADD',gravity,inertia,11,2)
 for side in 'LR':
  key='Breast.'+side;control=src.outputs[key];socket=tree.interface.items_tree[key];socket.min_value=-.034;socket.max_value=.034
  attribute=next(n for n in tree.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute' and n.inputs['Name'].default_value=='Grab.'+key)
  weight=attribute.outputs['Attribute'];sink=attribute.outputs['Attribute'].links[0].to_node.outputs[0].links[0].to_node.outputs[0].links[0].to_node.outputs[0].links[0].to_node
  assert sink.type=='SET_POSITION'
  g.row+=8;held=op('GREATER_THAN',vec('LENGTH',control,None,9,1),1e-7,10,1);goal=vec('ADD',force,control,12,1);initial=vec('ADD',gravity,control,12,2);total=None
  for i,rate in enumerate(cfg['rates']):
   g.row+=6;label=f'{side}{i}.';X=label+'x';V=label+'v';link(initial,start.inputs[X]);x=start.outputs[X];v=start.outputs[V]
   def switch(a,b,j):return op('ADD',a,op('MULTIPLY',held,b-a,13,j),14,j)
   d=switch(rate*cfg['damping'],cfg['hold']*cfg['holdDamping'],0)
   freq=switch(rate*math.sqrt(1-cfg['damping']**2),cfg['hold']*math.sqrt(1-cfg['holdDamping']**2),1)
   k=switch(rate**2,cfg['hold']**2,2);phase=op('MULTIPLY',dt,freq,15,1);co=op('COSINE',phase,None,16,1);si=op('DIVIDE',op('SINE',phase,None,16,2),freq,17,2)
   decay=op('POWER',math.e,op('MULTIPLY',op('MULTIPLY',dt,d,15,0),-1.,16,0),17,0)
   e=vec('SUBTRACT',x,goal,17,3);ds=op('MULTIPLY',d,si,18,1)
   dx=vec('ADD',vec('SCALE',e,op('ADD',co,ds,19,1),20,1),vec('SCALE',v,si,20,2),21,1)
   dv=vec('SUBTRACT',vec('SCALE',v,op('SUBTRACT',co,ds,19,3),20,3),vec('SCALE',e,op('MULTIPLY',k,si,19,4),20,4),21,3)
   link(vec('ADD',goal,vec('SCALE',dx,decay,22,1),23,1),end.inputs[X]);link(vec('SCALE',dv,decay,22,3),end.inputs[V])
   ramp=op('MINIMUM',.2,op('MAXIMUM',0.,op('SUBTRACT',weight,.2*i,28,1),29,1),30,1)
   portion=vec('SCALE',clamp(end.outputs[X],cfg['maxOffset'],28,3),ramp,31,2)
   total=portion if total is None else vec('ADD',total,portion,32,2)
  scale=node('ShaderNodeVectorMath',33,2);scale.operation='MULTIPLY';scale.inputs[1].default_value=(1,cfg['depth'],1);link(total,scale.inputs[0]);link(scale.outputs[0],sink.inputs['Offset'])
