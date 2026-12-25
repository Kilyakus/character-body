"""Local tissue response. Fix crossover of the authored morph separately from dynamic displacement."""
from pathlib import Path
import bpy,math,runpy
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']

def correct_morph(b,data):
 if b.get('BreastContactVersion',0)>=1:return
 keys=b.data.shape_keys.key_blocks;rest=keys[0].data;full=keys['Размер груди'].data;inner=keys['Грудь · Сведение'].data
 ids=set(i for ch in data['grab76'][:2] for i in ch['w'][::2]);count=0
 for i in ids:
  x=rest[i].co.x;sign=1 if x>0 else -1;dist=sign*full[i].co.x;delta=sign*(inner[i].co.x-x)
  if dist<1e-5 or delta>=0:continue
  band=min(.006,dist*.85);end=dist+delta
  if end>=band:continue
  # A smooth positive gap scaled to the available width, including the fixed border.
  adjusted=band/(2-end/band);fix=sign*(adjusted-end);inner[i].co.x+=fix;keys['↳ Авто · Грудь 3'].data[i].co.x-=fix;count+=1
 b['BreastContactVersion']=1;print('BreastInner: protected vertices',count)

def install(b,data,spec):
 correct_morph(b,data);tree=b.modifiers['Grab • Anchored'].node_group
 cfg=spec['breastDynamics']['contact']=dict(inwardFree=.0105,travelMin=.0115,travelExtra=.032,backFree=.002,backExtra=.003,inwardResistance=.28,backResistance=.76,spread=.56,bulge=.56,bulgeMin=.29,diagonal=.46,softZone=.40)
 if tree.nodes.get('Kinetica · Medial L'):return
 g=Graph(tree);op=g.op;node=g.node;link=g.link
 size=next(n for n in tree.nodes if n.type=='VALUE' and any(f.data_path==n.outputs[0].path_from_id('default_value') and 'Размер груди' in f.driver.variables[0].targets[0].data_path for f in tree.animation_data.drivers))
 for side,sign in [('L',1.),('R',-1.)]:
  g.row=195 if side=='L' else 210
  attr=next(n for n in tree.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute' and n.inputs['Name'].default_value=='Grab.Breast.'+side)
  weight=attr.outputs['Attribute']
  # Locate the first position stage downstream of this weight, independent of node layout.
  seen=set();todo=[attr];sink=None
  while todo:
   n=todo.pop()
   if n in seen:continue
   seen.add(n)
   if n.type=='SET_POSITION':sink=n;break
   todo.extend(e.to_node for output in n.outputs for e in output.links)
  assert sink is not None
  original=sink.inputs['Offset'].links[0].from_socket
  sep=node('ShaderNodeSeparateXYZ',34,0);link(original,sep.inputs[0]);x=op('MULTIPLY',sep.outputs[0],sign,35,0);y=sep.outputs[1]
  inward=op('MAXIMUM',0.,op('SUBTRACT',op('MULTIPLY',x,-1.,36,0),op('MULTIPLY',weight,cfg['inwardFree'],36,1),37,0),38,0)
  free=op('ADD',cfg['backFree'],op('MULTIPLY',cfg['backExtra'],size.outputs[0],35,3),36,3)
  back=op('MAXIMUM',0.,op('SUBTRACT',y,op('MULTIPLY',free,weight,37,3),38,3),39,3)
  dx=op('ADD',op('ADD',x,op('MULTIPLY',inward,cfg['inwardResistance'],40,0),41,0),op('MULTIPLY',back,cfg['spread'],40,1),42,0)
  sideForce=op('ADD',cfg['bulgeMin'],op('MULTIPLY',cfg['bulge']-cfg['bulgeMin'],size.outputs[0],38,5),39,5)
  dy=op('SUBTRACT',op('SUBTRACT',y,op('MULTIPLY',inward,sideForce,40,3),41,3),op('MULTIPLY',back,cfg['backResistance'],41,4),42,3)
  dy=op('SUBTRACT',dy,op('MULTIPLY',cfg['diagonal'],op('MINIMUM',inward,back,40,11),41,11),42,11)
  reach=op('MULTIPLY',weight,op('ADD',cfg['travelMin'],op('MULTIPLY',cfg['travelExtra'],size.outputs[0],39,9),40,9),41,9)
  dx=op('MAXIMUM',dx,op('MULTIPLY',reach,-1.,42,9),43,10)
  coords=node('ShaderNodeSeparateXYZ',39,6);link(node('GeometryNodeInputPosition',38,6).outputs[0],coords.inputs[0]);width=op('MAXIMUM',0.,op('MULTIPLY',coords.outputs[0],sign,40,6),41,6)
  band=op('MULTIPLY',width,cfg['softZone'],42,6);pressure=op('MAXIMUM',0.,op('SUBTRACT',band,op('ADD',width,dx,43,0),44,0),45,0)
  adjust=op('DIVIDE',op('MULTIPLY',pressure,pressure,46,1),op('ADD',band,pressure,46,2),47,1)
  result=node('ShaderNodeCombineXYZ',50,1);result.name='Kinetica · Medial '+side;result.label='Контакт · '+side
  link(op('MULTIPLY',sign,op('ADD',dx,adjust,48,1),49,1),result.inputs[0]);link(dy,result.inputs[1]);link(sep.outputs[2],result.inputs[2]);link(result.outputs[0],sink.inputs['Offset'])
