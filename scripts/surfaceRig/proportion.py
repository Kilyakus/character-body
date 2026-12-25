"""Isotropic soft tissue growth from the rib cage's transverse height morph."""
import bpy,json,sys,runpy
from pathlib import Path

def install(b,d):
 g=d['growth'];keys=b.data.shape_keys.key_blocks;basis=keys[0].data;name,end=g['heightKeys'][1]
 # Side wall at chest level, outside the movable tissue.
 i=13663;rate=g['breastScale']['rate'] if 'breastScale' in g else round((keys[name].data[i].co.x/basis[i].co.x-1)/end,6)
 assert 1.4<rate<1.7
 cfg=g['breastScale']=dict(rate=rate,center=[0,-.058,1.13],translation=[0,-.0825,0],weights=[])
 tree=b.modifiers['Grab • Anchored'].node_group
 def sm(x):
  x=min(1,max(0,x));return x*x*(3-2*x)
 # Fade through the thoracic wall, not the much narrower grab boundary.
 group=b.vertex_groups.get('Growth.Chest') or b.vertex_groups.new(name='Growth.Chest')
 bs=[x.name for x in b.find_armature().data.bones if x.use_deform and x.name in b.vertex_groups]
 for v in b.data.vertices:
  x,y,z=basis[v.index].co;y-=.042
  w=round(sm((.142-abs(x))/.046)*sm((.026-y)/.057)*sm((z-1.015)/.078)*sm((1.225-z)/.062),7)
  if not w:continue
  group.add([v.index],w,'REPLACE');cfg['weights'].extend([v.index,w])
  if not b.get('ChestWidthBinding'):
   # Let the soft tissue follow its non-stretching attachment, not the spine's axial scale.
   if z<1.226:
    chest=b.vertex_groups['Chest'];weights={t.group:t.weight for t in v.groups};cw=weights.get(chest.index,0);fraction=w*sm((1.215-z)/.045)*sm((-.016-y)/.034)*sm((z-1.028)/.045)
    if cw and fraction:
     chest.add([v.index],cw*(1-fraction),'REPLACE')
     for side,f in [('L',sm(.5+x/.015)),('R',sm(.5-x/.015))]:
      r=b.vertex_groups['Breast_'+side+'_Root']
      if f:r.add([v.index],weights.get(r.index,0)+cw*fraction*f,'REPLACE')
   row=[(bs.index(b.vertex_groups[t.group].name),t.weight)for t in v.groups if t.weight and b.vertex_groups[t.group].name in bs];total=sum(u for _,u in row);g['weights'][v.index]=[k for j,u in row for k in (j,round(u/total,7))]
   for key,step in g['heightKeys']:
    pt=keys[key].data[v.index];pt.co.x=x+(pt.co.x-x)*(1-w);pt.co.y=pt.co.y*(1-w)+(y+.042-.0825*step)*w
 b['ChestWidthBinding']=1
 if tree.nodes.get('Anatomia · Chest proportions'):return
 Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph'];h=Graph(tree);h.row=-14
 src=next(n for n in tree.nodes if n.type=='GROUP_INPUT').outputs[0];targets=[l.to_socket for l in src.links];assert targets
 pos=h.node('GeometryNodeInputPosition',-10,0).outputs[0];v=h.node('ShaderNodeValue',-11,2);dr=v.outputs[0].driver_add('default_value').driver;z=dr.variables.new();z.name='cm';z.targets[0].id=b.find_armature();z.targets[0].data_path='["Рост"]';dr.expression=f'.48*(cm/100-1.72)*{g["ref"]}/(1.72+.52*(cm/100-1.72))';delta=v.outputs[0]
 scale=h.op('MULTIPLY',delta,rate,-9,3);offset=None
 for idx,sign in enumerate([1]):
  y=idx*6;attr=h.node('GeometryNodeInputNamedAttribute',-11,y+4);attr.data_type='FLOAT';attr.inputs['Name'].default_value='Growth.Chest'
  origin=h.node('ShaderNodeCombineXYZ',-7,y+1)
  for j,(base,slope) in enumerate(zip(cfg['center'],cfg['translation'])):
   base+=.042 if j==1 else 0;sgn=sign if j==0 else 1
   if slope:h.link(h.op('ADD',base*sgn,h.op('MULTIPLY',delta,slope*sgn,-9,y+j+1),-8,y+j+1),origin.inputs[j])
   else:origin.inputs[j].default_value=base
  vec=h.vec('SUBTRACT',pos,origin.outputs[0],-6,y);shift=h.vec('SCALE',vec,h.op('MULTIPLY',scale,attr.outputs['Attribute'],-6,y+2),-5,y);offset=shift if offset is None else h.vec('ADD',offset,shift,-4,2)
 move=h.node('GeometryNodeSetPosition',-3,1);move.name=move.label='Anatomia · Chest proportions';h.link(src,move.inputs['Geometry']);h.link(offset,move.inputs['Offset'])
 for t in targets:h.link(move.outputs[0],t)
if __name__=='__main__':
 path=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False);b=bpy.data.objects['Body'];d=json.loads(b['BodySchema']);install(b,d);b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
