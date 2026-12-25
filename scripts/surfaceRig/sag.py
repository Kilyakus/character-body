"""Add a size-dependent world gravity preload to the existing five springs."""
import bpy,json,sys,runpy
from pathlib import Path

def install(b,spec):
 cfg=spec['breastDynamics'];cfg.update(sagMin=.0001,sagMax=.010,sagStart=.5,downMin=.009,downSlope=.093)
 tree=b.modifiers['Grab • Anchored'].node_group
 if tree.nodes.get('Kinetica · Sag threshold'):return
 if tree.nodes.get('Kinetica · Static sag'):
  total=tree.nodes['Kinetica · Static sag'];gravity=total.inputs[0].links[0].from_socket
  targets=[l.to_socket for l in total.outputs[0].links]
  for t in targets:tree.links.new(gravity,t)
  old=total.inputs[1].links[0].from_node;load=old.inputs['Scale'].links[0].from_node;gain=load.inputs[1].links[0].from_node;square=gain.inputs[0].links[0].from_node
  for n in [total,old,load,gain,square]:tree.nodes.remove(n)
 graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph'](tree);graph.row=96
 # Locate the local down vector and original displacement relative to upright.
 for sub in list(tree.nodes):
  if sub.type!='VECT_MATH' or sub.operation!='SUBTRACT' or not sub.inputs[0].links:continue
  rot=sub.inputs[0].links[0].from_node
  if rot.bl_idname!='ShaderNodeVectorRotate' or not sub.inputs[1].links or not rot.inputs['Vector'].links:continue
  if sub.inputs[1].links[0].from_node!=rot.inputs['Vector'].links[0].from_node:continue
  src=sub.outputs[0].links[0].to_node
  if src.operation=='SCALE' and src.inputs['Scale'].is_linked:break
 else:raise RuntimeError('Missing gravity response')
 gravity=src.outputs[0];targets=[l.to_socket for l in gravity.links];assert len(targets)==3
 travel=src.inputs['Scale'].links[0].from_node;size=travel.inputs[1].links[0].from_node.inputs[0].links[0].from_socket
 op=graph.op;vec=graph.vec
 t=op('MAXIMUM',0.,op('SUBTRACT',op('MULTIPLY',size,2.,3,0),1.,4,0),5,0)
 active=op('SUBTRACT',1.,op('LESS_THAN',size,cfg['sagStart']-1e-7,6,-2),7,-2)
 load=op('ADD',op('MULTIPLY',active,cfg['sagMin'],7,-1),op('MULTIPLY',op('MULTIPLY',t,t,6,0),cfg['sagMax']-cfg['sagMin'],7,0),8,0)
 load.node.name='Kinetica · Sag threshold'
 sag=vec('SCALE',rot.outputs[0],load,9,0);total=vec('ADD',gravity,sag,10,1);total.node.name=total.node.label='Kinetica · Static sag'
 for t in targets:graph.link(total,t)
 # Protect shallow folds against extreme downward pulls without limiting gravity.
 src=next(n for n in tree.nodes if n.type=='GROUP_INPUT')
 for j,side in enumerate('LR'):
  graph.row=86+4*j;control=src.outputs['Breast.'+side];dest=[l.to_socket for l in control.links]
  sep=graph.node('ShaderNodeSeparateXYZ',4,0);graph.link(control,sep.inputs[0]);out=graph.node('ShaderNodeCombineXYZ',8,0)
  for i in [0,1]:graph.link(sep.outputs[i],out.inputs[i])
  limit=op('ADD',-cfg['downMin'],op('MULTIPLY',size,-cfg['downSlope'],5,1),6,1)
  graph.link(op('MAXIMUM',sep.outputs[2],limit,7,1),out.inputs[2])
  for t in dest:graph.link(out.outputs[0],t)
def update(b):
 d=json.loads(b['BodySchema']);spec=json.loads(b['PhysicsSchema']);install(b,spec)
 weights=runpy.run_path(str(Path(__file__).with_name('breast.py')))['weights']
 for ch,side in zip(d['grab76'][:2],'LR'):weights(b,ch,side)
 d['physics']['breastDynamics']=spec['breastDynamics'];b['PhysicsSchema']=json.dumps(spec,separators=(',',':'));b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'))
if __name__=='__main__':
 src=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False);update(bpy.data.objects['Body']);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(src),compress=True)
