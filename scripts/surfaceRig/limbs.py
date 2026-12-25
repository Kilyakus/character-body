import bpy,sys,json,runpy
from pathlib import Path
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
def install(b,s):
 name='Kinetica · Limb contact';old=json.loads(b['BodySchema'])['physics']['contact'].get('limbs')
 pairs=[['Breast.L','Breast.R'],['Thigh.L','Thigh.R'],['Glute.L','Glute.R'],['Abdomen','Thigh.L'],['Abdomen','Thigh.R']]
 if old and (not old.get('spread') or 'Cheek' in s['contact']['materials']) and name in b.modifiers:
  prev=b.modifiers[name];tree=prev.node_group;b.modifiers.remove(prev);bpy.data.node_groups.remove(tree)
  for source in old['sources']:
   mask=b.vertex_groups.get('Contact.'+source['name'])
   if mask:b.vertex_groups.remove(mask)
 if old and name in b.modifiers:s['contact']['limbs']=old;return
 m=b.data;rig=b.find_armature();m.calc_loop_triangles();sources=[]
 for side in 'LR':
  for kind,bone in [('Hand','Hand'),('Forearm','Lower_arm'),('Arm','Upper_arm'),('Thigh','Upper_leg')]:
   key=kind+'.'+side;group=bone+'_'+side;names={group,bone+'_Twist_'+side}
   if kind=='Hand':names.update(x.name for x in rig.data.bones[group].children_recursive)
   groups={g.index for g in b.vertex_groups if g.name in names};ids=set()
   for v in m.vertices:
    if sum(w.weight for w in v.groups if w.group in groups)<.24:continue
    if kind=='Arm' and abs(v.co.x)<.148:continue
    if kind=='Thigh' and v.co.z>.787:continue
    ids.add(v.index)
   tri=[i for face in m.loop_triangles if all(i in ids for i in face.vertices) for i in face.vertices];print(key,len(ids),len(tri)//3,flush=True);assert len(tri)>90
   mask=b.vertex_groups.new(name='Contact.'+key);mask.add(list(ids),1.,'REPLACE');sources.append(dict(name=key,tri=tri))
 s['contact']['limbs']=dict(reach=.032,alignment=.22,sources=sources,pairs=pairs,softAlignment=.35,spread=.55)
 t=bpy.data.node_groups.new(name,'GeometryNodeTree');mod=b.modifiers.new(name,'NODES');b.modifiers.move(len(b.modifiers)-1,next(i for i,x in enumerate(b.modifiers) if x.type=='ARMATURE')+1)
 for io in ['INPUT','OUTPUT']:t.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
 t.interface.new_socket(name='Enabled',in_out='INPUT',socket_type='NodeSocketBool').default_value=True
 g=Graph(t);node=g.node;L=g.link;op=g.op;vec=g.vec;src=node('NodeGroupInput',-12,0).outputs;geo=src[0];pos=node('GeometryNodeInputPosition',-10,2).outputs[0];normal=node('GeometryNodeInputNormal',-10,4).outputs[0];inside=vec('SCALE',normal,-1.,-9,4)
 def attr(key,y):
  n=node('GeometryNodeInputNamedAttribute',-9,y);n.data_type='FLOAT';n.inputs['Name'].default_value=key;return n.outputs['Attribute']
 def driver(key,expr,y):
  n=node('ShaderNodeValue',-7,y);dr=n.outputs[0].driver_add('default_value').driver;v=dr.variables.new();v.name='s';ref=v.targets[0];ref.id_type='KEY';ref.id=m.shape_keys;ref.data_path='key_blocks["'+key+'"].value';dr.expression=expr;return n.outputs[0]
 weights={};mats=s['contact']['materials']
 for j,kind in enumerate(['Breast','Abdomen','Glute','Thigh','Arm']+(['Cheek','Ear'] if 'Cheek' in mats else [])):
  y=4*j+6;prefix=('Grab.' if kind in ('Breast','Cheek','Ear') else 'Soft.')+kind
  w=attr(prefix,y) if kind=='Abdomen' else op('MAXIMUM',attr(prefix+'.L',y),attr(prefix+'.R',y+1),-8,y)
  if kind=='Breast':w=op('MULTIPLY',w,driver('Размер груди','0.1+0.9*min(1,max(0,2*s))',y+2),-6,y)
  if kind=='Abdomen':w=op('MULTIPLY',w,driver('Беременность','1-.9*min(1,max(0,s))',y+2),-6,y)
  weights[kind]=w
 total=0.
 for j,kinds in enumerate([['Hand','Forearm'],['Arm'],['Thigh']]):
  y=35+j*16;mask=0.
  for l,kind in enumerate(kinds):
   for h,side in enumerate('LR'):mask=op('MAXIMUM',mask,attr('Contact.'+kind+'.'+side,y+2*l+h),-6+2*l+h,y)
  sep=node('GeometryNodeSeparateGeometry',-2,y);sep.domain='POINT';L(geo,sep.inputs[0]);L(mask,sep.inputs['Selection']);ray=node('GeometryNodeRaycast',0,y);ray.data_type='FLOAT';L(sep.outputs[0],ray.inputs['Target Geometry']);L(pos,ray.inputs['Source Position']);L(inside,ray.inputs['Ray Direction']);ray.inputs['Ray Length'].default_value=.032
  facing=vec('DOT_PRODUCT',ray.outputs['Hit Normal'],inside,2,y);gate=op('MULTIPLY',ray.outputs['Is Hit'],op('GREATER_THAN',facing,.22,3,y),4,y);depth=op('MULTIPLY',gate,ray.outputs['Hit Distance'],5,y)
  for l,(k,w) in enumerate(weights.items()):
   if k=='Arm' or (j==2 and k in ['Cheek','Ear']) or (j==2 and k in ['Glute','Thigh','Abdomen']):continue
   r=mats[k];row=y+2*l;amount=op('MULTIPLY',w,op('MINIMUM',r['limit'],op('MULTIPLY',depth,r['compliance'],6,row),7,row),8,row);total=op('MAXIMUM',total,amount,9+l,row)
 # Carry a hand load over the neighbouring mobile tissue, without adding
 # a second displacement at the contact centre or moving the pinned rim.
 diffuse=node('GeometryNodeBlurAttribute',13,80);diffuse.data_type='FLOAT';diffuse.inputs['Iterations'].default_value=8;L(total,diffuse.inputs['Value']);total=op('MAXIMUM',total,op('MULTIPLY',diffuse.outputs['Value'],op('MULTIPLY',weights['Breast'],.55,14,81),15,80),16,80)
 # Both directions see the same post-pose surface. The hit carries the other
 # side's interpolated compliance, so identical mobile patches split 50:50.
 maps={};rays={};support=0.
 for j,key in enumerate(dict.fromkeys(k for pair in pairs for k in pair)):
  y=90+j*9;kind=key.split('.')[0];mat=mats[kind];w=attr(('Grab.' if kind=='Breast' else 'Soft.')+key,y)
  if kind=='Breast':w=op('MULTIPLY',w,driver('Размер груди','0.1+0.9*min(1,max(0,2*s))',y+3),-6,y)
  if kind=='Abdomen':w=weights['Abdomen']
  mobile=op('MULTIPLY',w,mat['compliance'],-5,y);limit=op('MULTIPLY',w,mat['limit'],-5,y+1);maps[key]=(mobile,limit);support=op('MAXIMUM',support,op('MULTIPLY',w,mat['redistribute'],-5,y+2),-4,y+2)
  sep=node('GeometryNodeSeparateGeometry',-3,y);sep.domain='POINT';L(geo,sep.inputs[0]);L(op('GREATER_THAN',w,.00001,-4,y),sep.inputs['Selection']);ray=node('GeometryNodeRaycast',0,y);ray.data_type='FLOAT';L(sep.outputs[0],ray.inputs['Target Geometry']);L(mobile,ray.inputs['Attribute']);L(pos,ray.inputs['Source Position']);L(inside,ray.inputs['Ray Direction']);ray.inputs['Ray Length'].default_value=.032
  facing=vec('DOT_PRODUCT',ray.outputs['Hit Normal'],inside,2,y);gate=op('MULTIPLY',ray.outputs['Is Hit'],op('GREATER_THAN',facing,.35,3,y),4,y);rays[key]=(op('MULTIPLY',gate,ray.outputs['Hit Distance'],5,y),ray.outputs['Attribute'])
 pressure=0.
 for j,(a,c) in enumerate(pairs):
  for l,(target,source) in enumerate([(a,c),(c,a)]):
   y=90+j*10+5*l;mobile,limit=maps[target];depth,other=rays[source];share=op('DIVIDE',mobile,op('MAXIMUM',.00001,op('ADD',mobile,other,6,y),7,y),8,y);amount=op('MINIMUM',limit,op('MULTIPLY',depth,share,9,y),10,y);pressure=op('MAXIMUM',amount,pressure,11,y)
 blur=node('GeometryNodeBlurAttribute',12,100);blur.data_type='FLOAT';blur.inputs['Iterations'].default_value=3;L(pressure,blur.inputs['Value']);ring=op('MAXIMUM',0.,op('SUBTRACT',blur.outputs['Value'],pressure,13,100),14,100);lift=op('MULTIPLY',support,op('MINIMUM',.0025,ring,15,100),16,100);total=op('SUBTRACT',op('MAXIMUM',total,pressure,17,100),op('MULTIPLY',lift,op('LESS_THAN',total,.00001,17,101),18,101),19,100)
 move=node('GeometryNodeSetPosition',15,1);L(geo,move.inputs[0]);L(vec('SCALE',inside,total,14,1),move.inputs['Offset']);sw=node('GeometryNodeSwitch',16,1);sw.input_type='GEOMETRY';L(src['Enabled'],sw.inputs[0]);L(geo,sw.inputs[1]);L(move.outputs[0],sw.inputs[2]);L(sw.outputs[0],node('NodeGroupOutput',17,1).inputs[0]);assert all(l.is_valid for l in t.links);mod.node_group=t
if __name__=='__main__':
 p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);install(b,s);d['physics']['contact']=s['contact'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
