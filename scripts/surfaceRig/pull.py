import bpy,json,sys
from pathlib import Path
def install(b,spec):
 spec['breastDynamics']['pull']={'minimum':.1,'full':.5}
 for mod,prefix in [('Grab • Anchored',''),('Kinetica · Regions','Pinch.')]:
  if mod not in b.modifiers:continue
  tree=b.modifiers[mod].node_group
  if tree.nodes.get('Kinetica · Pull gain'):continue
  src=next(n for n in tree.nodes if n.type=='GROUP_INPUT');gain=tree.nodes.new('ShaderNodeValue');gain.name='Kinetica · Pull gain';gain.location=(-1100,-1820);dr=gain.outputs[0].driver_add('default_value').driver;v=dr.variables.new();v.name='s';ref=v.targets[0];ref.id_type='KEY';ref.id=b.data.shape_keys;ref.data_path='key_blocks["Размер груди"].value';dr.expression='0.1+0.9*min(1,max(0,2*s))'
  for i,side in enumerate('LR'):
   port=src.outputs[prefix+'Breast.'+side]
   if not prefix:port=next(l.to_node for l in port.links if l.to_node.type=='SEPXYZ').outputs[0].links[0].to_node.outputs[0]
   dest=[l.to_socket for l in port.links];assert dest
   scale=tree.nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.location=(-830,-1800-i*240);tree.links.new(port,scale.inputs[0]);tree.links.new(gain.outputs[0],scale.inputs['Scale'])
   for t in dest:tree.links.new(scale.outputs[0],t)
if __name__=='__main__':
 p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);install(b,s);d['physics']['breastDynamics']=s['breastDynamics'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
