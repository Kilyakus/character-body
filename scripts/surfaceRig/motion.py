import bpy,runpy,json,sys
from pathlib import Path
p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];s=json.loads(b['PhysicsSchema']);d=json.loads(b['BodySchema']);cfg=s['grab']['module'];cfg.update(invertAngle=.785398163,hingeRate=11.,shakeGain=.063);assert 'Sac.L' in s['grab']['channels'] and cfg['ventralLimit']==1.48
d['controls']=[c for c in d['controls'] if c['name']!='Напряжение'];d['defs']['Напряжение']=d['defs']['Крайняя плоть'];d['linkedMorphs']={'Напряжение':'Крайняя плоть'}
k=o.data.shape_keys.key_blocks['Напряжение'];k.driver_remove('value');drv=k.driver_add('value').driver;v=drv.variables.new();v.name='opening';v.targets[0].id=b;v.targets[0].data_path='["Крайняя плоть"]';drv.expression='opening'
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
def value(g,x,y,expr,tilt=False):
 n=g.node('ShaderNodeValue',x,y);drv=n.outputs[0].driver_add('default_value').driver
 for key in ('exy' if tilt else 'e'):
  v=drv.variables.new();v.name=key;r=v.targets[0]
  if key=='e':r.id=b;r.data_path='["Эрекция"]'
  else:v.type='TRANSFORMS';r.id=bpy.data.objects['BodyRig'];r.transform_type='ROT_'+key.upper();r.transform_space='WORLD_SPACE';r.rotation_mode='XYZ'
 drv.expression=expr;return n.outputs[0]
t=o.modifiers['Kinetica · Grab'].node_group
if not t.nodes.get('Hinge · Gravity'):
 g=Graph(t);L=g.link;src=g.node('ShaderNodeCombineXYZ',-1,106);L(value(g,-3,106,'-.3926990817*e*(1-cos(x)*cos(y))',True),src.inputs[0]);q=g.filters([('Inversion',src.outputs[0],11,11,[])],'Hinge · Gravity',106)[0];g.row=106
 rot=t.nodes['Vector Rotate.004'];axis=rot.inputs['Axis'].links[0].from_socket;mag=rot.inputs['Angle'].links[0].from_node;cap=next(l.from_node for i in mag.inputs for l in i.links if l.from_node.type=='MATH' and l.from_node.operation=='MINIMUM');length=cap.inputs[0].links[0].from_node;unit=t.nodes['Sacral hinge'].inputs[1].links[0].from_node
 targets=[l.to_socket for l in list(axis.links) if l.to_node==rot or l.to_node==length or (l.to_node.type=='VECT_MATH' and l.to_node.operation=='NORMALIZE')]
 # Use a separate vector for the base only. Keep relative joint angles unmodified.
 hold=g.op('MINIMUM',1.,g.op('MULTIPLY',g.vec('LENGTH',axis,None,16,1),2.,17,1),18,1);blend=g.op('SUBTRACT',1.,hold,19,1);vel=t.nodes['Hinge · Gravity'].outputs['v Inversion'];offset=g.vec('ADD',q,g.vec('SCALE',vel,.15,16,3),17,3);total=g.vec('ADD',axis,g.vec('SCALE',offset,blend,20,2),21,1)
 for sock in targets:L(total,sock)
 assert all(l.is_valid for l in t.links)
t=o.modifiers['Kinetica · Body Contact'].node_group
if not t.nodes.get('Hinge · Section'):
 g=Graph(t);L=g.link;g.row=60;gain=value(g,2,0,'e*e*(3-2*e)');stats=t.nodes['Attribute Statistic'];offset=t.nodes['Set Position'].inputs['Offset'].links[0].from_node;mul=offset.inputs['Y'].links[0].from_node;old=mul.inputs[0].links[0].from_socket;delta=g.op('SUBTRACT',stats.outputs['Max'],old,4,0);res=g.op('ADD',old,g.op('MULTIPLY',delta,gain,5,0),6,0);res.node.name='Hinge · Section';L(res,mul.inputs[0]);nearest=t.nodes['Set Position.001'].inputs['Offset'];prior=nearest.links[0].from_socket;L(g.vec('SCALE',prior,g.op('SUBTRACT',1.,gain,6,2),7,2),nearest)
d['physics']['grab']=s['grab'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
