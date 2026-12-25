"""Lateral joint angles in the bind frame; surface distance after deep contact recovery."""
import bpy,runpy
from pathlib import Path
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']

def lateral(o,cfg):
 tree=o.modifiers[0].node_group
 if tree.nodes.get('Kinetica · Lateral'):return
 g=Graph(tree);link=g.link
 target=g.node('ShaderNodeValue',-2,86);target.label='Боковой наклон · Y';d=target.outputs[0].driver_add('default_value').driver
 v=d.variables.new();v.name='y';v.type='TRANSFORMS';t=v.targets[0];t.id=bpy.data.objects['BodyRig'];t.transform_type='ROT_Y';t.rotation_mode='XYZ';t.transform_space='WORLD_SPACE';d.expression='-asin(max(-1,min(1,sin(y))))'
 axis=g.node('ShaderNodeCombineXYZ',-1,86);link(target.outputs[0],axis.inputs[1]);rates=cfg['rates'];states=g.filters([(f'Side {i}',axis.outputs[0],w,w,[]) for i,w in enumerate(rates)],'Kinetica · Lateral',87)
 angles=[]
 for i,q in enumerate(states):
  a=g.node('ShaderNodeSeparateXYZ',16,87+2*i);link(q,a.inputs[0]);angles.append(a.outputs[1])
 last=tree.nodes['Kinetica · Link 5'];point=last.inputs['Vector'].links[0].from_socket
 root=tree.nodes['GravityPivot'].outputs[0];gain=next(n for n in tree.nodes if n.label=='Свободный ход').outputs[0]
 attr=g.node('GeometryNodeInputNamedAttribute',16,99);attr.data_type='FLOAT';attr.inputs['Name'].default_value='GravityWeight';weight=g.op('MULTIPLY',gain,attr.outputs[0],17,99)
 for i in reversed(range(len(rates))):
  g.row=108-4*i;center=root;angle=angles[i]
  if i:
   ref=tree.nodes[f'Kinetica · Link {i+1}'];center=ref.inputs['Center'].links[0].from_socket;mask=ref.inputs['Angle'].links[0].from_node.inputs[1].links[0].from_socket
   angle=g.op('MULTIPLY',g.op('SUBTRACT',angle,angles[i-1],18,1),mask,19,1)
  a=g.node('ShaderNodeVectorRotate',21,1);a.rotation_type='Y_AXIS';a.label=f'Боковое звено {i+1}'
  link(point,a.inputs['Vector']);link(center,a.inputs['Center']);link(g.op('MULTIPLY',angle,weight,20,1),a.inputs['Angle']);point=a.outputs[0]
 link(point,last.inputs['Vector'])

def contact(o,cfg):
 tree=o.modifiers['Kinetica · Body Contact'].node_group
 if tree.nodes.get('Kinetica · Distance'):return
 g=Graph(tree);link=g.link;out=next(n for n in tree.nodes if n.type=='GROUP_OUTPUT');out.location.x+=2000
 src=out.inputs[0].links[0].from_socket;selection=src.node.inputs['Selection'].links[0].from_socket
 body=next(n for n in tree.nodes if n.type=='OBJECT_INFO').outputs['Geometry'];pos=g.node('GeometryNodeInputPosition',14,3).outputs[0]
 near=g.node('GeometryNodeProximity',14,1);near.target_element='FACES';near.name='Kinetica · Distance';link(body,near.inputs['Geometry']);link(pos,near.inputs['Sample Position'])
 delta=g.vec('SUBTRACT',pos,near.outputs['Position'],15,2);unit=g.vec('NORMALIZE',delta,None,16,2)
 amount=g.op('MAXIMUM',0.,g.op('SUBTRACT',cfg['clearance'],near.outputs['Distance'],16,1),17,1)
 move=g.node('GeometryNodeSetPosition',19,0);link(src,move.inputs['Geometry']);link(selection,move.inputs['Selection']);link(g.vec('SCALE',unit,amount,18,2),move.inputs['Offset']);link(move.outputs[0],out.inputs[0])

def install(o,spec):
 lateral(o,spec['tiltResponse']);contact(o,spec["chains"][0]);socket_guard(o,spec["chains"][0])

def socket_guard(o,cfg):
 tree=o.modifiers['Kinetica · Body Contact'].node_group
 if tree.nodes.get('Kinetica · Socket'):return
 g=Graph(tree);g.row=10;link=g.link;src=next(n for n in tree.nodes if n.type=='GROUP_INPUT').outputs[0]
 weight=next(n for n in tree.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute').outputs['Attribute']
 fixed=g.op('LESS_THAN',weight,cfg['socketThreshold'],0,0);sep=g.node('GeometryNodeSeparateGeometry',1,0);sep.domain='POINT';sep.name='Kinetica · Socket';link(src,sep.inputs['Geometry']);link(fixed,sep.inputs['Selection'])
 body=next(n for n in tree.nodes if n.type=='OBJECT_INFO').outputs['Geometry'];ray=next(n for n in tree.nodes if n.type=='RAYCAST')
 shift=g.node('GeometryNodeSetPosition',2,0);link(sep.outputs[0],shift.inputs['Geometry']);shift.inputs['Offset'].default_value=(0,cfg['clearance']-cfg['socketGap'],0)
 join=g.node('GeometryNodeJoinGeometry',3,1);link(body,join.inputs[0]);link(shift.outputs[0],join.inputs[0]);link(join.outputs[0],ray.inputs['Target Geometry'])
