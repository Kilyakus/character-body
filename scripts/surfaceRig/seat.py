"""Post-armature horizontal support. Blender object space, Z up."""
import bpy,json,sys,runpy
from pathlib import Path
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
def install(b,s):
 cfg=s['contact']['seat']=dict(version=1,groups=['Glute.L','Glute.R','Thigh.L','Thigh.R'],band=.055,spread=.44,loadRate=22.,attribute='Kinetica.SeatPressure')
 name='Kinetica · Seat'
 if b.modifiers.get(name):return
 tree=bpy.data.node_groups.new(name,'GeometryNodeTree');mod=b.modifiers.new(name,'NODES');mod.node_group=tree
 for io in ('INPUT','OUTPUT'):tree.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
 for k,typ,val in [('Enabled','Bool',False),('Seat Z','Float',.42),('Load','Float',1.)]:
  a=tree.interface.new_socket(name=k,in_out='INPUT',socket_type='NodeSocket'+typ);a.default_value=val
  if k=='Load':a.min_value=0;a.max_value=1
 g=Graph(tree);N=g.node;L=g.link;src=N('NodeGroupInput',-5,0).outputs
 def op(kind,a,b,x):return g.op(kind,a,b,x,len(tree.nodes)%15)
 def mul(a,b,x):return op('MULTIPLY',a,b,x)
 def mx(a,b,x):return op('MAXIMUM',a,b,x)
 def mn(a,b,x):return op('MINIMUM',a,b,x)
 split=N('ShaderNodeSeparateXYZ',-3,3);L(N('GeometryNodeInputPosition',-4,4).outputs[0],split.inputs[0]);depth=op('SUBTRACT',src['Seat Z'],split.outputs['Z'],-2)
 reach=mn(1,mx(0,op('ADD',1,mul(depth,1/cfg['band'],-1),0),1),2)
 pressure=spread=0
 for j,key in enumerate(cfg['groups']):
  mat=s['contact']['materials'][key.split('.')[0]];attr=N('GeometryNodeInputNamedAttribute',-4,6+j*2);attr.data_type='FLOAT';attr.inputs['Name'].default_value='Soft.'+key
  w=mul(attr.outputs['Attribute'],src['Load'],0);p=mul(w,mn(mat['limit'],mul(mx(0,depth,1),mat['compliance'],2),3),4)
  pressure=mx(pressure,p,5+j);stats=N('GeometryNodeAttributeStatistic',6,2+j*4);stats.domain='POINT';stats.data_type='FLOAT';L(src['Geometry'],stats.inputs['Geometry']);L(p,stats.inputs['Attribute'])
  amount=mul(mul(w,stats.outputs['Max'],8),mat['redistribute']*cfg['spread']*(1 if key.endswith('.L') else -1),9);spread=op('ADD',spread,amount,10+j)
 store=N('GeometryNodeStoreNamedAttribute',14,1);store.data_type='FLOAT';store.domain='POINT';store.inputs['Name'].default_value=cfg['attribute'];L(src['Geometry'],store.inputs['Geometry']);L(pressure,store.inputs['Value'])
 xyz=N('ShaderNodeCombineXYZ',15,4);L(mul(spread,reach,14),xyz.inputs['X']);L(pressure,xyz.inputs['Z']);move=N('GeometryNodeSetPosition',16,1);L(store.outputs[0],move.inputs[0]);L(xyz.outputs[0],move.inputs['Offset']);sw=N('GeometryNodeSwitch',17,0);sw.input_type='GEOMETRY';L(src['Enabled'],sw.inputs[0]);L(src['Geometry'],sw.inputs[1]);L(move.outputs[0],sw.inputs[2]);L(sw.outputs[0],N('NodeGroupOutput',18,0).inputs[0]);assert all(l.is_valid for l in tree.links)
if __name__=='__main__':
 p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];s=json.loads(b['PhysicsSchema']);d=json.loads(b['BodySchema']);install(b,s);d['physics']['contact']['seat']=s['contact']['seat'];b['PhysicsSchema']=json.dumps(s,separators=(',',':'));b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
