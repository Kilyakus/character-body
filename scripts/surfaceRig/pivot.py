"""Directional base hinge in pelvis space; preserve the passive chain."""
import bpy,json,sys,runpy
from pathlib import Path
p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];t=o.modifiers['Kinetica · Grab'].node_group;s=json.loads(b['PhysicsSchema']);d=json.loads(b['BodySchema']);cfg=s['grab']['module'];cfg['ventralLimit']=1.48
if not t.nodes.get('Sacral hinge'):
 G=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph'](t);G.row=66
 rot=next(n for n in t.nodes if n.bl_idname=='GeometryNodeSetPosition' and n.inputs['Position'].is_linked);mix=rot.inputs['Position'].links[0].from_node
 while mix.bl_idname=='ShaderNodeMix':mix=mix.inputs[4].links[0].from_node
 assert mix.bl_idname=='ShaderNodeVectorRotate';axis=mix.inputs['Axis'].links[0].from_socket;mul=mix.inputs['Angle'].links[0].from_node;cap=next(l.from_node for i in mul.inputs for l in i.links if l.from_node.bl_idname=='ShaderNodeMath' and l.from_node.operation=='MINIMUM');old=cap.inputs[1].links[0].from_socket
 unit=G.vec('NORMALIZE',axis,None,10,0);sep=G.node('ShaderNodeSeparateXYZ',11,0);G.link(unit,sep.inputs[0]);q=G.op('MAXIMUM',0.,G.op('MULTIPLY',-1.,sep.outputs[0],12,0),13,0);q=G.op('MULTIPLY',q,q,14,0)
 gain=(cfg['ventralLimit']-cfg['rigidLimit'])/(3.14159265-cfg['rigidLimit']);extra=G.op('MULTIPLY',G.op('SUBTRACT',3.14159265,old,13,1),G.op('MULTIPLY',gain,q,15,0),16,1);limit=G.op('ADD',old,extra,17,1);limit.node.name='Sacral hinge';G.link(limit,cap.inputs[1]);assert all(l.is_valid for l in t.links)
assert len(cfg['patchFaces'])==236 and 'passive' in cfg and 'Sac.L' in s['grab']['channels'];d['physics']['grab']=s['grab'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
