"""Script-free contact flow: integrate projected area in rest-model axes."""
import bpy,runpy
from pathlib import Path
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
def install(b,profile):
 # Smooth only contact offsets, never the uncompressed mesh.
 tree=b.modifiers['Kinetica · Limb contact'].node_group
 if not tree.nodes.get('Flow · Offset'):
  move=next(n for n in tree.nodes if n.bl_idname=='GeometryNodeSetPosition');off=move.inputs['Offset'];original=off.links[0].from_socket
  g=Graph(tree);n=g.node('GeometryNodeBlurAttribute',15,8);n.name='Flow · Offset';n.data_type='FLOAT_VECTOR';n.inputs['Iterations'].default_value=profile['blend']['iterations'];g.link(original,n.inputs['Value'])
  mix=g.node('ShaderNodeMix',16,9);mix.data_type='VECTOR';mix.inputs[0].default_value=profile['blend']['relax'];g.link(original,mix.inputs[4]);g.link(n.outputs['Value'],mix.inputs[5]);g.link(mix.outputs[1],off)
 # Add a lateral correction to the existing native seat modifier. In the
 # floor variant pressure and tangent response are local to each region.
 for seat in [True,False]:
  name='Kinetica · Seat' if seat else 'Kinetica · Floor Flow'
  if seat:
   t=b.modifiers[name].node_group
   if t.nodes.get('Flow · Projected area'):continue
   src=next(n for n in t.nodes if n.type=='GROUP_INPUT').outputs;move=next(n for n in t.nodes if n.bl_idname=='GeometryNodeSetPosition');xyz=move.inputs['Offset'].links[0].from_node
   old=xyz.inputs['X'].links[0].from_socket;pressure=xyz.inputs['Z'].links[0].from_socket
  else:
   if name in b.modifiers:continue
   t=bpy.data.node_groups.new(name,'GeometryNodeTree');b.modifiers.new(name,'NODES').node_group=t
   for io in ['INPUT','OUTPUT']:t.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
   for k,tp,val in [('Enabled','Bool',False),('Floor Z','Float',.04762)]:t.interface.new_socket(name=k,in_out='INPUT',socket_type='NodeSocket'+tp).default_value=val
   src=t.nodes.new('NodeGroupInput').outputs;move=t.nodes.new('GeometryNodeSetPosition');xyz=t.nodes.new('ShaderNodeCombineXYZ');sw=t.nodes.new('GeometryNodeSwitch');sw.input_type='GEOMETRY';L=t.links.new;L(src['Geometry'],move.inputs[0]);L(xyz.outputs[0],move.inputs['Offset']);L(src['Enabled'],sw.inputs[0]);L(src['Geometry'],sw.inputs[1]);L(move.outputs[0],sw.inputs[2]);L(sw.outputs[0],t.nodes.new('NodeGroupOutput').inputs[0]);old=0
  g=Graph(t);L=g.link;N=g.node;v=profile['volume'];base=len(t.nodes)
  def op(kind,a,b):return g.op(kind,a,b,20+(len(t.nodes)-base)%14,12+(len(t.nodes)-base)//14*2)
  def mul(a,b):return op('MULTIPLY',a,b)
  def attr(name):
   n=N('GeometryNodeInputNamedAttribute',17,len(t.nodes)//6);n.data_type='FLOAT';n.inputs['Name'].default_value=name;return n.outputs['Attribute']
  def integrate(f):
   n=N('GeometryNodeAttributeStatistic',35,len(t.nodes)//6);n.data_type='FLOAT';n.domain='FACE';L(src['Geometry'],n.inputs['Geometry']);L(mul(area,f),n.inputs['Attribute']);return n.outputs['Sum']
  area=N('GeometryNodeInputMeshFaceArea',17,8).outputs[0];area.node.name='Flow · Projected area';norm=N('ShaderNodeSeparateXYZ',17,10);L(N('GeometryNodeInputNormal',16,10).outputs[0],norm.inputs[0]);nx,nz=norm.outputs['X'],norm.outputs['Z']
  result=old
  if seat:groups=['Flow.'+k+'.'+s for k in ('Thigh','Glute') for s in 'LR']
  else:
   groups=['Soft.Abdomen','Soft.Arm.L','Soft.Arm.R','Grab.Breast.L','Grab.Breast.R'];pos=N('ShaderNodeSeparateXYZ',15,8);L(N('GeometryNodeInputPosition',14,8).outputs[0],pos.inputs[0]);depth=op('MAXIMUM',0,op('SUBTRACT',src['Floor Z'],pos.outputs['Z']));pressure=0
   import json
   mats=json.loads(b['PhysicsSchema'])['contact']['materials']
   for key in groups:pressure=op('MAXIMUM',pressure,op('MINIMUM',depth,mul(attr(key),mats[key.split('.')[1]]['limit'])))
   L(pressure,xyz.inputs['Z'])
  for key in groups:
   weight=attr(key);kind=key.split('.')[1];cap=v['seatLimit'] if seat else v['floorLimit'][kind]
   loss=integrate(mul(weight,op('SUBTRACT',mul(mul(-1,nz),pressure),mul(nx,old))))
   shape=mul(weight,nx);capacity=integrate(mul(nx,shape));ratio=op('DIVIDE',mul(loss,v['seat' if seat else 'floor']),op('MAXIMUM',capacity,.00005))
   amount=op('MINIMUM',cap,op('MAXIMUM',0,ratio));result=op('ADD',result,mul(shape,amount))
  L(result,xyz.inputs['X']);assert all(l.is_valid for l in t.links)
