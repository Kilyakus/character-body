"""Gate the proximal arc by penetration of the unconstrained rigid pose."""
import bpy,json,sys,runpy
from pathlib import Path
p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];s=json.loads(b['PhysicsSchema']);d=json.loads(b['BodySchema']);arc=s['grab']['module']['ventralArc'];arc.update(contactTravel=.012);assert len(s['grab']['module']['patchFaces'])==236
for c in d['controls']:
 if c['name'] in ['Длина','Ball_Large']:c['default']=d['defs'][c['name']]=.5
b['Длина']=.5;b.id_properties_ui('Длина').update(default=.5);o.data.shape_keys.key_blocks['Размер мошонки'].value=.5
t=o.modifiers['Kinetica · Grab'].node_group;Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
if not t.nodes.get('Hinge · Contact'):
 g=Graph(t);g.row=148;L=g.link;rot=t.nodes['Vector Rotate.004'];probe=g.node('ShaderNodeVectorRotate',1,1);probe.rotation_type='AXIS_ANGLE';L(t.nodes['Vector Rotate.003'].outputs[0],probe.inputs['Vector']);L(t.nodes['Math.050'].outputs[0],probe.inputs['Angle'])
 for key in ('Center','Axis'):L(rot.inputs[key].links[0].from_socket,probe.inputs[key])
 info=g.node('GeometryNodeObjectInfo',1,4);info.transform_space='RELATIVE';info.inputs['Object'].default_value=b
 origin=g.node('ShaderNodeVectorMath',2,1);origin.operation='ADD';origin.inputs[1].default_value=(0,-.35,0);L(probe.outputs[0],origin.inputs[0]);ray=g.node('GeometryNodeRaycast',3,2);L(info.outputs['Geometry'],ray.inputs['Target Geometry']);L(origin.outputs[0],ray.inputs['Source Position']);ray.inputs['Ray Direction'].default_value=(0,1,0);ray.inputs['Ray Length'].default_value=.50
 depth=g.op('MULTIPLY',g.op('SUBTRACT',.35,ray.outputs['Hit Distance'],4,0),ray.outputs['Is Hit'],5,1);stat=g.node('GeometryNodeAttributeStatistic',6,1);stat.data_type='FLOAT';stat.domain='POINT';L(t.nodes['Group Input'].outputs[0],stat.inputs['Geometry']);L(depth,stat.inputs['Attribute']);L(g.op('GREATER_THAN',t.nodes['Math.090'].outputs[0],.4,4,4),stat.inputs['Selection']);ramp=g.node('ShaderNodeMapRange',7,2);ramp.name='Hinge · Contact';ramp.interpolation_type='SMOOTHSTEP';ramp.inputs['From Max'].default_value=arc['contactTravel'];L(stat.outputs['Max'],ramp.inputs[0]);part=t.nodes['Math.094'];L(g.op('MULTIPLY',t.nodes['Math.093'].outputs[0],ramp.outputs[0],8,2),part.inputs[0]);assert all(l.is_valid for l in t.links)
d['physics']['grab']=s['grab'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
