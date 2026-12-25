import bpy,sys,json,runpy
from pathlib import Path
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
def install(b,s):
 mats={k:dict(compliance=c,limit=h,redistribute=v,recovery=r) for k,c,h,v,r in [('Breast',.92,.031,.61,16),('Glute',.82,.028,.58,17),('Thigh',.65,.019,.46,21),('Arm',.53,.013,.37,24),('Abdomen',.87,.026,.51,19)]}
 mats['Breast']['pull']=s['breastDynamics']['pull'];s['contact']=dict(version=3,anchored=True,fixedPlane=True,materials=mats,radius=.055,minimum=.025,maximum=.105,depth=.036,tools=['sphere','plane'])
 head=['Cheek.L','Cheek.R','Ear.L','Ear.R'] if b.vertex_groups.get('Grab.Cheek.L') else []
 if head:
  for k,c,h,v,r in [('Cheek',.62,.005,.36,24),('Ear',.72,.006,.22,19)]:mats[k]=dict(compliance=c,limit=h,redistribute=v,recovery=r)
 name='Kinetica · Contact'
 if name in b.modifiers:
  old=b.modifiers[name];tree=old.node_group
  if tree.interface.items_tree.get('Anchor') and not head:return
  b.modifiers.remove(old);bpy.data.node_groups.remove(tree)
 t=bpy.data.node_groups.new(name,'GeometryNodeTree');mod=b.modifiers.new(name,'NODES');b.modifiers.move(len(b.modifiers)-1,b.modifiers.find('Kinetica · Regions')+1)
 for io in ['INPUT','OUTPUT']:t.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
 for k,kind,val in [('Enabled','Bool',False),('Plane','Bool',False),('Fixed','Bool',False),('Anchor','Int',-1),('Point','Vector',(0,-.1,1)),('Normal','Vector',(0,-1,0)),('Radius','Float',.055),('Depth','Float',0.)]:
  q=t.interface.new_socket(name=k,in_out='INPUT',socket_type='NodeSocket'+kind);q.default_value=val
  if kind=='Int':q.min_value=-1;q.max_value=len(b.data.vertices)-1;q.description='Индекс вершины для привязки плоскости к телу; -1 — ручные координаты'
  if kind=='Float':q.min_value=.025 if k=='Radius' else 0;q.max_value=.105 if k=='Radius' else .036
 g=Graph(t);node=g.node;op=g.op;vec=g.vec;L=g.link;src=node('NodeGroupInput',-10,0).outputs
 def mul(a,b):return op('MULTIPLY',a,b,5,len(t.nodes)%37)
 def ramp(v,a,b):
  n=node('ShaderNodeMapRange',6,len(t.nodes)%37);n.interpolation_type='SMOOTHERSTEP';L(v,n.inputs[0]);
  for j,x in enumerate([a,b],1):
   if isinstance(x,float):n.inputs[j].default_value=x
   else:L(x,n.inputs[j])
  return n.outputs[0]
 def sub(a,b):return op('SUBTRACT',a,b,3,len(t.nodes)%37)
 def mx(a,b):return op('MAXIMUM',a,b,8,len(t.nodes)%37)
 def mn(a,b):return op('MINIMUM',a,b,9,len(t.nodes)%37)
 anchor=mul(mul(src['Fixed'],src['Plane']),op('GREATER_THAN',src['Anchor'],-.5,-9,8))
 def attached(field,manual,row):
  sample=node('GeometryNodeSampleIndex',-8,row);sample.data_type='FLOAT_VECTOR';sample.domain='POINT';L(src['Geometry'],sample.inputs['Geometry']);L(field,sample.inputs['Value']);L(src['Anchor'],sample.inputs['Index']);switch=node('GeometryNodeSwitch',-7,row);switch.input_type='VECTOR';L(anchor,switch.inputs[0]);L(manual,switch.inputs[1]);L(sample.outputs['Value'],switch.inputs[2]);return switch.outputs[0]
 pos=node('GeometryNodeInputPosition',-10,2).outputs[0];center=attached(pos,src['Point'],10);axis=attached(node('GeometryNodeInputNormal',-10,14).outputs[0],src['Normal'],14)
 n=vec('NORMALIZE',axis,None,-8,1);d=vec('SUBTRACT',pos,center,-8,2);z=vec('DOT_PRODUCT',d,n,-7,2);rad=vec('LENGTH',vec('SUBTRACT',d,vec('SCALE',n,z,-6,2),-5,2),None,-4,2);R=src['Radius'];u=op('DIVIDE',rad,R,-3,1);D=src['Depth'];plane=src['Plane'];sphere=sub(1.,plane);sag=mul(mul(sphere,R),sub(1.,op('SQRT',mx(0.,sub(1.,mul(u,u))),None,4,1)));edge=sub(1.,ramp(u,.8,1.));gate=mul(edge,ramp(z,-.055,-.025));fixed=mul(src['Fixed'],plane);cap=op('ADD',D,mul(fixed,sub(.036,D)),3,7);pen=mul(gate,mn(cap,mx(0.,sub(op('ADD',z,D,2,1),sag))))
 softness=limit=volume=0.
 val=node('ShaderNodeValue',-7,8);dr=val.outputs[0].driver_add('default_value').driver;v=dr.variables.new();v.name='p';ref=v.targets[0];ref.id_type='KEY';ref.id=b.data.shape_keys;ref.data_path='key_blocks["Беременность"].value';dr.expression='1-.9*min(1,max(0,p))'
 size=node('ShaderNodeValue',-7,10);dr=size.outputs[0].driver_add('default_value').driver;v=dr.variables.new();v.name='s';ref=v.targets[0];ref.id_type='KEY';ref.id=b.data.shape_keys;ref.data_path='key_blocks["Размер груди"].value';dr.expression='0.1+0.9*min(1,max(0,2*s))'
 for j,key in enumerate([r['name'] for r in s['regions']]+['Breast.L','Breast.R']+head):
  attr=node('GeometryNodeInputNamedAttribute',-5,6+j*2);attr.data_type='FLOAT';attr.inputs['Name'].default_value=('Grab.' if key.startswith(('Breast','Cheek','Ear')) else 'Soft.')+key;w=attr.outputs['Attribute'];m=mats[key.split('.')[0]]
  if key.startswith('Breast'):w=mul(w,size.outputs[0])
  if key=='Abdomen':w=mul(w,val.outputs[0])
  softness=mx(softness,mul(w,m['compliance']));limit=mx(limit,mul(w,m['limit']));volume=mx(volume,mul(w,m['redistribute']))
 pressure=mn(limit,mul(softness,pen));ring=mul(ramp(u,.85,1.06),sub(1.,ramp(u,1.06,1.47)));ring=mul(ring,sub(1.,ramp(op('ABSOLUTE',z,None,4,2),.018,.047)));bulge=mul(mul(mul(volume,ring),mn(limit,D)),.21);shift=vec('SCALE',n,sub(bulge,pressure),12,3)
 store=node('GeometryNodeStoreNamedAttribute',13,5);store.data_type='FLOAT';store.domain='POINT';store.inputs['Name'].default_value='Kinetica.Pressure';L(src['Geometry'],store.inputs['Geometry']);L(pressure,store.inputs['Value']);move=node('GeometryNodeSetPosition',14,3);L(store.outputs[0],move.inputs[0]);L(shift,move.inputs['Offset']);sw=node('GeometryNodeSwitch',15,3);sw.input_type='GEOMETRY';L(src['Enabled'],sw.inputs[0]);L(src['Geometry'],sw.inputs[1]);L(move.outputs[0],sw.inputs[2]);L(sw.outputs[0],node('NodeGroupOutput',16,3).inputs[0]);assert all(l.is_valid for l in t.links);mod.node_group=t
if __name__=='__main__':
 p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);install(b,s);d['physics']['contact']=s['contact'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
