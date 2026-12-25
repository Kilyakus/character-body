import bpy,runpy,sys,json
from pathlib import Path
p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];m=o.data;d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
c=dict(travel=.009,rate=15,acceleration=.00065,clearance=.0018,reach=.045,legs=[]);s['grab']['module']['passive']=c
for side in 'LR':
 idx=b.vertex_groups['Upper_leg_'+side].index;ids=[v.index for v in b.data.vertices if any(a.group==idx and a.weight>.18 for a in v.groups)];assert ids;c['legs'].append(ids);print(side,len(ids))
 a=b.data.attributes.get('Sac.Thigh.'+side) or b.data.attributes.new('Sac.Thigh.'+side,'BOOLEAN','POINT');mask=set(ids);a.data.foreach_set('value',[i in mask for i in range(len(b.data.vertices))])
w=[0.]*len(m.vertices)
for ch in d['grab76'][5:7]:
 for i,x in zip(ch['w'][::2],ch['w'][1::2]):w[i]=min(1,w[i]+x)
a=m.attributes.get('Sac.Free') or m.attributes.new('Sac.Free','FLOAT','POINT');a.data.foreach_set('value',w)
t=o.modifiers['Kinetica · Grab'].node_group
if not t.nodes.get('Sac · Gravity'):
 g=Graph(t);L=g.link;axis=g.node('ShaderNodeCombineXYZ',-1,94)
 for k,expr in enumerate(['sin(y)','-sin(x)*cos(y)','1-cos(x)*cos(y)']):
  v=g.node('ShaderNodeValue',-3,93+k);drv=v.outputs[0].driver_add('default_value').driver
  for key in 'xy':
   var=drv.variables.new();var.name=key;var.type='TRANSFORMS';r=var.targets[0];r.id=bpy.data.objects['BodyRig'];r.transform_type='ROT_'+key.upper();r.transform_space='WORLD_SPACE';r.rotation_mode='XYZ'
  drv.expression=f'({expr})*{c["travel"]}';L(v.outputs[0],axis.inputs[k])
 q=g.filters([('Sac.Gravity',axis.outputs[0],15,15,[])],'Sac · Gravity',94)[0];attr=g.node('GeometryNodeInputNamedAttribute',16,94);attr.data_type='FLOAT';attr.inputs['Name'].default_value='Sac.Free';out=next(n for n in t.nodes if n.type=='GROUP_OUTPUT');move=g.node('GeometryNodeSetPosition',19,94);L(out.inputs[0].links[0].from_socket,move.inputs[0]);L(g.vec('SCALE',q,attr.outputs[0],17,94),move.inputs['Offset']);L(move.outputs[0],out.inputs[0])
t=o.modifiers['Kinetica · Body Contact'].node_group
if not t.nodes.get('Sac · L'):
 g=Graph(t);L=g.link;out=next(n for n in t.nodes if n.type=='GROUP_OUTPUT');geo=out.inputs[0].links[0].from_socket;body=next(n for n in t.nodes if n.type=='OBJECT_INFO').outputs['Geometry'];pos=g.node('GeometryNodeInputPosition',20,24).outputs[0];n=g.node('GeometryNodeInputNormal',20,25).outputs[0];attr=g.node('GeometryNodeInputNamedAttribute',20,26);attr.data_type='FLOAT';attr.inputs['Name'].default_value='Sac.Free';active=g.op('GREATER_THAN',attr.outputs[0],0.,21,26)
 for j,side in enumerate('LR'):
  g.row=30+10*j;mask=g.node('GeometryNodeInputNamedAttribute',19,0);mask.data_type='BOOLEAN';mask.inputs['Name'].default_value='Sac.Thigh.'+side;sep=g.node('GeometryNodeSeparateGeometry',20,0);sep.domain='POINT';L(body,sep.inputs[0]);L(mask.outputs[0],sep.inputs['Selection']);sample=g.node('GeometryNodeSampleNearestSurface',22,2);sample.data_type='FLOAT_VECTOR';L(sep.outputs[0],sample.inputs['Mesh']);L(n,sample.inputs['Value']);L(pos,sample.inputs['Sample Position']);normal=g.vec('NORMALIZE',sample.outputs['Value'],None,23,3);near=g.node('GeometryNodeProximity',22,0);near.target_element='FACES';L(sep.outputs[0],near.inputs['Geometry']);L(pos,near.inputs['Sample Position']);delta=g.vec('SUBTRACT',pos,near.outputs['Position'],23,1);depth=g.vec('DOT_PRODUCT',delta,normal,24,2);push=g.op('MAXIMUM',0.,g.op('SUBTRACT',c['clearance'],depth,25,2),26,2);local=g.op('LESS_THAN',near.outputs['Distance'],c['reach'],25,0);move=g.node('GeometryNodeSetPosition',30,0);move.name='Sac · '+side;L(geo,move.inputs[0]);L(g.op('MULTIPLY',active,local,27,0),move.inputs['Selection']);L(g.vec('SCALE',normal,push,28,2),move.inputs['Offset']);geo=move.outputs[0]
 L(geo,out.inputs[0]);assert all(l.is_valid for l in t.links)
if not t.nodes.get('Sac · Boundary'):
 g=Graph(t);L=g.link;body=next(n for n in t.nodes if n.type=='OBJECT_INFO').outputs['Geometry'];full=g.node('GeometryNodeProximity',22,52);full.name='Sac · Boundary';full.target_element='FACES';L(body,full.inputs['Geometry']);pos=g.node('GeometryNodeInputPosition',21,53).outputs[0];L(pos,full.inputs['Sample Position'])
 for j,side in enumerate('LR'):
  move=t.nodes['Sac · '+side];selection=move.inputs['Selection'].links[0].from_socket;local=selection.node.inputs[1].links[0].from_node;dist=local.inputs[0].links[0].from_socket
  test=g.op('LESS_THAN',dist,g.op('ADD',full.outputs['Distance'],.0001,24,52+j*2),25,52+j*2);L(g.op('MULTIPLY',selection,test,27,52+j*2),move.inputs['Selection'])
d['physics']['grab']=s['grab'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
