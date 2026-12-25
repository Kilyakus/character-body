"""Build sparse soft tissue masks and native region dynamics before assembly."""
import bpy,sys,math,json,runpy
from pathlib import Path
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
def build(b):
 d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);m=b.data;name='Kinetica · Regions'
 if b.modifiers.get(name):
  if s['regions'][-1].get('directional'):return
  old=b.modifiers[name];tree=old.node_group;b.modifiers.remove(old);bpy.data.node_groups.remove(tree)
  for r in s['regions']:b.vertex_groups.remove(b.vertex_groups['Soft.'+r['name']])
 pins=set(i for row in d['seam'] for i in row[1:4])|set(d['female']['remove']);regions=[]
 def smooth(x):x=min(1,max(0,x));return x*x*(3-2*x)
 def band(x,a,b,c,d):return smooth((x-a)/(b-a))*smooth((d-x)/(d-c))
 def add(key,label,bone,side,rate,travel,inertia,limit,size):
  key+=('.'+side if side else '');label+=(' · '+('Л' if side=='L' else 'П') if side else '');weights=[];sign=-1 if side=='R' else 1
  for v in m.vertices:
   if v.index in pins:continue
   x,y,z=v.co;x*=sign;w={b.vertex_groups[g.group].name:g.weight for g in v.groups};leg=w.get('Upper_leg_'+side,0);arm=sum(w.get(n+side,0) for n in ['Upper_arm_','Upper_arm_Twist_']);butt=sum(w.get('Butt_'+side+n,0) for n in ['','.001'])
   if key.startswith('Glute'):q=band(x,.003,.05,.105,.17)*band(z,.755,.827,.88,.968)*smooth((y-.045)/.076)*min(1,(leg+butt+w.get('Hips',0))*1.5)
   elif key.startswith('Thigh'):q=band(z,.54,.62,.705,.809)*smooth((x-.005)/.028)*smooth(leg/.8)*(1-.75*smooth((y-.04)/.06)*smooth((z-.7)/.08))
   elif key.startswith('Arm'):q=band(x,.128,.19,.255,.318)*smooth(arm/.65)*(.45+.55*smooth((1.24-z)/.05))
   else:q=band(z,.867,.93,.977,1.068)*smooth((.113-abs(x))/.07)*smooth((-y-.004)/.038)*min(1,1.3*(w.get('Hips',0)+w.get('Spine',0)+w.get('Chest',0)))
   if q>.0005:weights.append((v.index,q))
  maximum=max(q for i,q in weights);assert maximum>.25 and len(weights)>12,(key,maximum,len(weights));group=b.vertex_groups.new(name='Soft.'+key);pairs=[]
  for i,q in weights:
   value=round(q/maximum,6);group.add([i],value,'REPLACE');pairs.extend([i,value])
  print(key,len(weights),maximum,flush=True);regions.append(dict(mesh='Body',name=key,label=label,bone=bone,soft=True,w=pairs,rate=rate,travel=travel,acceleration=inertia,limit=limit,size=size))
 for side,prefix in [('L','left'),('R','right')]:
  add('Glute','Ягодица','hips',side,16,.005,.0012,.031,'Hip_big');add('Thigh','Бедро',prefix+'UpperLeg',side,21,.0026,.00068,.022,'Up leg_big');add('Arm','Плечо',prefix+'UpperArm',side,25,.002,.00049,.017,'Shrink_Upper_arm')
 add('Abdomen','Живот','spine','',19,.0035,.00084,.026,'Waist_wide')
 t=bpy.data.node_groups.new(name,'GeometryNodeTree');mod=b.modifiers.new(name,'NODES');b.modifiers.move(len(b.modifiers)-1,1)
 for io in ['INPUT','OUTPUT']:t.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
 for j,side in enumerate('LR'):
  ch=d['grab76'][j];assert ch['chest54'];regions.append(dict(name='Pinch.Breast.'+side,label=ch['label'],rate=14,w=ch['w'],limit=ch['limit']))
 t.interface.new_socket(name='Whole',in_out='INPUT',socket_type='NodeSocketBool').description='Захват всей зоны, кроме рук и ног'
 for r in regions:
  a=t.interface.new_socket(name=r['name'],in_out='INPUT',socket_type='NodeSocketVector');a.min_value=-r['limit'];a.max_value=r['limit'];a.description=r['label']+' · локальное смещение, м'
 g=Graph(t);node=g.node;op=g.op;vec=g.vec;L=g.link;src=node('NodeGroupInput',-12,1);dst=node('NodeGroupOutput',28,0);rig=b.find_armature()
 def transform(prefix,y):
  out=node('ShaderNodeCombineXYZ',-9,y)
  for i,axis in enumerate('XYZ'):
   a=node('ShaderNodeValue',-10,y+i);driver=a.outputs[0].driver_add('default_value').driver;v=driver.variables.new();v.name='u';v.type='TRANSFORMS';r=v.targets[0];r.id=rig;r.transform_type=prefix+'_'+axis;r.transform_space='WORLD_SPACE';r.rotation_mode='XYZ';driver.expression='u';L(a.outputs[0],out.inputs[i])
  return out.outputs[0]
 rot=transform('ROT',-8);loc=transform('LOC',-4)
 def local(q,x,y):
  a=node('ShaderNodeVectorRotate',x,y);a.rotation_type='EULER_XYZ';a.invert=True;L(rot,a.inputs['Rotation']);L(q,a.inputs['Vector']);return a.outputs[0]
 start=node('GeometryNodeSimulationInput',-7,-5);end=node('GeometryNodeSimulationOutput',0,-5);start.pair_with_output(end);end.name='Region · Acceleration'
 for k in ['Origin','Velocity','Acceleration']:end.state_items.new('VECTOR',k)
 L(loc,start.inputs['Origin']);L(loc,end.inputs['Origin']);inv=op('DIVIDE',1,start.outputs['Delta Time'],-6,-1);vel=vec('SCALE',vec('SUBTRACT',loc,start.outputs['Origin'],-5,-4),inv,-4,-4);L(vel,end.inputs['Velocity']);acc=vec('SCALE',vec('SUBTRACT',vel,start.outputs['Velocity'],-3,-4),inv,-2,-4);L(acc,end.inputs['Acceleration']);load=local(end.outputs['Acceleration'],2,-6);down=node('ShaderNodeCombineXYZ',0,-9);down.inputs[2].default_value=-1;gravity=local(down.outputs[0],2,-9)
 def cap(v,lim,x,y):return vec('SCALE',vec('NORMALIZE',v,None,x,y),op('MINIMUM',vec('LENGTH',v,None,x,y+1),lim,x+1,y+1),x+2,y)
 load=cap(load,13,4,-6);targets=[]
 for i,r in enumerate(regions[:7]):
  y=5*i;drive=vec('ADD',vec('SCALE',gravity,r['travel'],4,y),vec('SCALE',load,-r['acceleration'],4,y+1),5,y);size=node('ShaderNodeValue',5,y+2);dr=size.outputs[0].driver_add('default_value').driver;v=dr.variables.new();v.name='q';ref=v.targets[0];key=r['size']
  if key in b:ref.id=b;ref.data_path='["'+key+'"]'
  else:key=next(c['target'] for c in d['controls'] if c['name']==key);ref.id_type='KEY';ref.id=m.shape_keys;ref.data_path='key_blocks["'+key+'"].value';assert key in m.shape_keys.key_blocks,key
  r['gain']=-.3 if key.startswith('Shrink') else .55;dr.expression='1+'+str(r['gain'])+'*min(1,max(-1,q))';goal=vec('SCALE',drive,size.outputs[0],7,y);targets.append((r['name'],cap(goal,r['limit'],9,y),r['rate'],r['rate'],[]))
 states=g.filters(targets,'Region · Springs',40);offset=None
 # Separate global inertia and local manipulation. A point index is stable
 # through posing; path length follows the surface rather than passing through it.
 edge=node('GeometryNodeInputMeshEdgeVertices',13,-9);cost=vec('DISTANCE',edge.outputs[2],edge.outputs[3],14,-9).node.outputs['Value'];idx=node('GeometryNodeInputIndex',14,-6).outputs[0]
 controls=[(r['name'],cap(src.outputs[r['name']],r['limit'],10,85+4*i),42,r['rate'],[]) for i,r in enumerate(regions)]
 hands=g.filters(controls,'Region · Local grip',120)
 for i,(r,q) in enumerate(zip(regions,states+[None,None])):
  y=i*6;radius={'Pinch':.058,'Arm':.061,'Thigh':.082,'Glute':.076,'Abdomen':.078}[r['name'].split('.')[0]];weights=dict(zip(r['w'][::2],r['w'][1::2]));peak=max(weights,key=weights.get);core=radius*.21
  r['grip']=dict(radius=radius,core=core,index=peak,edges=[list(e.vertices) for e in m.edges if all(v in weights for v in e.vertices)])
  socket=t.interface.new_socket(name='Point.'+r['name'],in_out='INPUT',socket_type='NodeSocketInt');socket.min_value=0;socket.max_value=len(m.vertices)-1;socket.default_value=peak;socket.description='Индекс точки захвата · '+r['label']
  eq=node('FunctionNodeCompare',15,y);eq.data_type='INT';eq.operation='EQUAL';L(idx,eq.inputs[0]);L(src.outputs[socket.name],eq.inputs[1]);paths=node('GeometryNodeInputShortestEdgePaths',16,y);L(eq.outputs[0],paths.inputs[0]);L(cost,paths.inputs[1]);fall=node('ShaderNodeMapRange',17,y);fall.interpolation_type='SMOOTHERSTEP';fall.clamp=True;fall.inputs[1].default_value=core;fall.inputs[2].default_value=radius;fall.inputs[3].default_value=1;fall.inputs[4].default_value=0;L(paths.outputs['Total Cost'],fall.inputs[0]);
  kind=r['name'].split('.')[0];r['whole']=kind not in ('Arm','Thigh');r['follow']={'Glute':.34,'Pinch':.42}.get(kind,0.)
  factor=fall.outputs[0]
  if r['whole']:
   follow=op('MAXIMUM',r['follow'],src.outputs['Whole'],18,y+1);factor=op('ADD',follow,op('MULTIPLY',factor,op('SUBTRACT',1.,follow,19,y+1),20,y+1),21,y+1)
  if kind=='Pinch':
   ch=d['grab76'][i-7];ch.update(grip=r['grip'],follow=r['follow'],whole=True,rate=14);s['grab']['channels'][r['name'][6:]].update(grip=r['grip'],follow=r['follow'],whole=True);d['physics']['grab']=s['grab']
  n=node('GeometryNodeInputNamedAttribute',18,y+3);n.data_type='FLOAT';n.inputs['Name'].default_value=('Grab.'+r['name'][6:] if kind=='Pinch' else 'Soft.'+r['name']);drag=vec('SCALE',hands[i],factor,19,y);motion=drag if q is None else vec('ADD',q,drag,20,y)
  if kind=='Abdomen':
   r['directional']=dict(control='Pregnant',minimum=.1)
   value=node('ShaderNodeValue',21,65);driver=value.outputs[0].driver_add('default_value').driver;var=driver.variables.new();var.name='p';ref=var.targets[0];ref.id_type='KEY';ref.id=m.shape_keys;ref.data_path='key_blocks["Беременность"].value';driver.expression='min(1,max(0,p))'
   split=node('ShaderNodeSeparateXYZ',22,65);L(motion,split.inputs[0]);x,yv,z=split.outputs;join=node('ShaderNodeCombineXYZ',28,65)
   amount=op('MULTIPLY',.9,value.outputs[0],22,66);outward=op('ADD',.1,amount,23,66);inward=op('SUBTRACT',1.,amount,23,67)
   def axis(v,neg,pos,row):return op('ADD',op('MULTIPLY',op('MINIMUM',v,0.,24,row),neg,25,row),op('MULTIPLY',op('MAXIMUM',v,0.,24,row+1),pos,25,row+1),26,row)
   for j,a in enumerate([op('MULTIPLY',x,outward,25,63),axis(yv,outward,inward,65),axis(z,.1,outward,68)]):L(a,join.inputs[j])
   motion=join.outputs[0]
  v=vec('SCALE',motion,n.outputs['Attribute'],21,y);offset=v if offset is None else vec('ADD',offset,v,22+i,y)
 out=node('GeometryNodeSetPosition',27,0);L(src.outputs[0],out.inputs[0]);L(offset,out.inputs['Offset']);L(out.outputs[0],dst.inputs[0]);assert all(l.is_valid for l in t.links);mod.node_group=t
 s['regions']=d['physics']['regions']=regions[:7];b['PhysicsSchema']=json.dumps(s,separators=(',',':'));b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'))
if __name__=='__main__':
 p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);build(bpy.data.objects['Body']);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
