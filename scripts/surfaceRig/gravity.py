import bpy,json
D=bpy.data
# Contact-limited rest angle, in radians; keys use the displayed length.
profile=[[0,.248],[.04,.25],[.08,.193],[.12,.15],[.16,.133],[.2,.133],[.28,.134],[.32,.131],[.36,.115],[.4,.087],[.48,.067],[.56,.032],[.64,.006],[.68,0],[1,0]]
def install():
 b=D.objects['Body'];o=D.objects['Dick'];g=o.modifiers[0].node_group
 if g.nodes.get('GravityPivot'):return
 data=json.loads(b['BodySchema']);ch=next(c for c in data['grab76'] if c.get('root'));data['lengthTest']['pose73']['contact67']=profile;b['BodySchema']=json.dumps(data,separators=(',',':'),ensure_ascii=False)
 a=o.data.attributes.new('GravityWeight','FLOAT','POINT')
 for i,w in zip(ch['w'][::2],ch['w'][1::2]):a.data[i].value=w
 L=g.links.new;out=g.nodes['Group Output'];src=out.inputs[0].links[0].from_socket;x,y=out.location;out.location.x+=2000
 def node(kind,u,v):
  n=g.nodes.new(kind);n.location=(x+u,y+v);return n
 pos=node('GeometryNodeInputPosition',0,-180);center=node('ShaderNodeVectorMath',450,-250);center.operation='ADD'
 for j,id in enumerate(ch['root']):
  n=node('GeometryNodeSampleIndex',230,-200-290*j);n.data_type='FLOAT_VECTOR';n.domain='POINT';n.inputs['Index'].default_value=id;L(src,n.inputs['Geometry']);L(pos.outputs[0],n.inputs['Value']);L(n.outputs['Value'],center.inputs[j])
 mid=node('ShaderNodeVectorMath',660,-210);mid.operation='SCALE';mid.inputs['Scale'].default_value=.5;L(center.outputs[0],mid.inputs[0]);mid.name='GravityPivot'
 def val(expr,label,u,v):
  n=node('ShaderNodeValue',u,v);n.label=label;d=n.outputs[0].driver_add('default_value').driver
  for var,prop in [('h','Длина'),('e','Эрекция'),('k','Замок'),('r',None)]:
   if var not in expr:continue
   z=d.variables.new();z.name=var
   if prop:z.targets[0].id=b;z.targets[0].data_path='["'+prop+'"]'
   else:
    z.type='TRANSFORMS';t=z.targets[0];t.id=D.objects['BodyRig'];t.transform_type='ROT_X';t.rotation_mode='XYZ';t.transform_space='WORLD_SPACE'
  d.expression=expr;return n.outputs[0]
 def math(op,a,b,u,v):
  n=node('ShaderNodeMath',u,v);n.operation=op;L(a,n.inputs[0]);L(b,n.inputs[1]);return n.outputs[0]
 total=val('-min(3.14159265,abs(r))*0.8981408364','Наклон · X',0,-900)
 for i in range(0,len(profile)-1,4):
  expr=('.248' if not i else '0')+''.join(f'+({(v-u)/(b1-a1):.8g})*min({b1-a1:.6g},max(0,h-{a1}))' for (a1,u),(b1,v) in zip(profile[i:i+4],profile[i+1:i+5]));assert len(expr)<255;total=math('ADD',total,val(expr,'Контакт',40+200*(i//4),-1150),240+200*(i//4),-880)
 gain=val('(1-e)*(k<2)','Свободный ход',900,-1160);weight=node('GeometryNodeInputNamedAttribute',1000,-440);weight.data_type='FLOAT';weight.inputs['Name'].default_value='GravityWeight';theta=math('MULTIPLY',math('MULTIPLY',total,gain,1090,-910),weight.outputs['Attribute'],1300,-690)
 rot=node('ShaderNodeVectorRotate',1500,-220);rot.rotation_type='X_AXIS';L(pos.outputs[0],rot.inputs['Vector']);L(mid.outputs[0],rot.inputs['Center']);L(theta,rot.inputs['Angle']);setp=node('GeometryNodeSetPosition',1750,0);L(src,setp.inputs['Geometry']);L(rot.outputs[0],setp.inputs['Position']);L(setp.outputs[0],out.inputs[0]);b.update_tag();bpy.context.view_layer.update()
