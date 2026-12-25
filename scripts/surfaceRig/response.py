"""Upgrade the editable Body module before assembly. No frame handlers."""
from pathlib import Path
import bpy,json,sys,runpy,heapq,math
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph']
def install():
 b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];m=o.data;d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);cfg=s['grab']['module'];pose=o.modifiers[0].node_group
 if pose.nodes.get('Support · Rest'):return
 # Native remapping is upstream of morphs and GN; dynamic stiffness stays raw.
 for key,expr in [('Length','l+.1*max(0,1-l/.2)**2*max(0,1-2*e)**2*(1+4*e)*(k<2)'),('Pose','e+max(0,.5-e)*max(0,1-l/.2)**2*(k<2)')]:
  name='Shape.'+key;b[name]=.5;dr=b.driver_add('["'+name+'"]').driver
  for var,prop in zip('lek',['Длина','Эрекция','Замок']):
   v=dr.variables.new();v.name=var;v.targets[0].id=b;v.targets[0].data_path='["'+prop+'"]'
  dr.expression=expr
 for ob in [m.shape_keys,pose]:
  for fc in ob.animation_data.drivers:
   for var in fc.driver.variables:
    for r in var.targets:
     if r.id==b and r.data_path in ['["Длина"]','["Эрекция"]']:r.data_path='["Shape.Length"]' if 'Длина' in r.data_path else '["Shape.Pose"]'
 patch=set(sum(cfg['patchFaces'],[]));adj=[set() for _ in m.vertices];dist=[math.inf]*len(adj);pins={r[0] for r in d['seam'] if r[7]==1}
 for e in m.edges:
  i,j=e.vertices;adj[i].add(j);adj[j].add(i)
 queue=[(0,i)for i in patch];heapq.heapify(queue)
 while queue:
  x,i=heapq.heappop(queue)
  if x>=dist[i] or x>=.024 or i in pins:continue
  dist[i]=x
  for j in adj[i]:heapq.heappush(queue,(x+(m.vertices[i].co-m.vertices[j].co).length,j))
 def attr(name,vals):m.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',vals)
 attr('Support.Mask',[float(i in patch) for i in range(len(adj))]);attr('Support.Blend',[1-t**3*(10-15*t+6*t*t) for t in [min(1,a/.024) for a in dist]])
 cfg['response']={'version':2,'short':[.2,.5,.1],'support':{'width':.024,'iterations':12,'gain':.82,'boundary':6,'pins':sorted(pins),'edges':[list(e.vertices) for e in m.edges]},'spring':{'rate':18,'rateGain':9,'falloff':1.45,'damping':.61,'dampingGain':.13,'travel':.31,'stiffGain':.21,'tipGain':.08,'scale':6,'lever':.05,'held':.18,'spinFilter':18,'spinThreshold':.01},'contactLever':2}
 def named(name,j):
  n=g.node('GeometryNodeInputNamedAttribute',1,j);n.data_type='FLOAT';n.inputs['Name'].default_value=name;return n.outputs['Attribute']
 def source(t):return next(n for n in t.nodes if n.type=='GROUP_INPUT').outputs[0]
 def output(t):return next(n for n in t.nodes if n.type=='GROUP_OUTPUT').inputs[0]
 g=Graph(pose);g.row=150;L=g.link;end=output(pose);prev=end.links[0].from_socket;pos=g.node('GeometryNodeInputPosition',0,2).outputs[0];sample=g.node('GeometryNodeSampleIndex',2,0);sample.data_type='FLOAT_VECTOR';sample.domain='POINT';L(source(pose),sample.inputs['Geometry']);L(pos,sample.inputs['Value']);L(g.node('GeometryNodeInputIndex',0,0).outputs[0],sample.inputs['Index']);delta=g.vec('SUBTRACT',sample.outputs['Value'],pos,3,0);w=named('Support.Blend',4);mask=named('Support.Mask',6);corr=g.vec('SCALE',delta,w,4,0)
 # Jacobi extension with Dirichlet boundaries on the sac and outer edge.
 gain=g.op('MULTIPLY',g.op('SUBTRACT',1,mask,4,6),g.op('MINIMUM',1,g.op('MULTIPLY',6,w,4,4),5,4),6,6)
 for k in range(12):
  x=6+k*3;n=g.node('GeometryNodeBlurAttribute',x,0);n.data_type='FLOAT_VECTOR';n.inputs['Iterations'].default_value=1;L(corr,n.inputs['Value']);mix=g.node('ShaderNodeMix',x+1,0);mix.data_type='VECTOR';L(gain,mix.inputs[0]);L(corr,mix.inputs[4]);L(n.outputs[0],mix.inputs[5]);corr=mix.outputs[1]
 move=g.node('GeometryNodeSetPosition',44,0);move.name='Support · Rest';L(prev,move.inputs[0]);L(corr,move.inputs['Offset']);L(move.outputs[0],end)
 # Add the exact support patch to the existing socket ray target.
 t=o.modifiers['Kinetica · Body Contact'].node_group;g=Graph(t);g.row=150;L=g.link;ray=t.nodes['Raycast'];dst=ray.inputs['Target Geometry'];body=dst.links[0].from_socket;sep=g.node('GeometryNodeSeparateGeometry',3,1);sep.domain='POINT';L(source(t),sep.inputs[0]);L(named('Support.Mask',1),sep.inputs['Selection']);join=g.node('GeometryNodeJoinGeometry',5,1);join.name='Support · Contact';L(body,join.inputs[0]);L(sep.outputs[0],join.inputs[0]);L(join.outputs[0],dst)
 # Sample world yaw and position once per simulation frame. Differentiate
 # wrapped yaw and world translations, transform inertial load to local axes.
 t=o.modifiers['Kinetica · Grab'].node_group;g=Graph(t);g.row=140;L=g.link;op=g.op;vec=g.vec
 def world(kind,i):
  n=g.node('ShaderNodeValue',-4,i);dr=n.outputs[0].driver_add('default_value').driver;v=dr.variables.new();v.name='u';v.type='TRANSFORMS';r=v.targets[0];r.id=bpy.data.objects['BodyRig'];r.transform_type=kind;r.transform_space='WORLD_SPACE';r.rotation_mode='XYZ';dr.expression='u';return n.outputs[0]
 yaw=world('ROT_Z',0);loc=g.node('ShaderNodeCombineXYZ',-2,2)
 for i,k in enumerate('XYZ'):L(world('LOC_'+k,i+2),loc.inputs[i])
 start=g.node('GeometryNodeSimulationInput',0,0);end=g.node('GeometryNodeSimulationOutput',13,0);start.pair_with_output(end);end.name='Kinetica · Pelvis'
 for kind,key in [('FLOAT','Heading'),('VECTOR','Origin'),('VECTOR','Speed'),('VECTOR','Load')]:end.state_items.new(kind,key)
 for k,a in [('Heading',yaw),('Origin',loc.outputs[0])]:L(a,start.inputs[k]);L(a,end.inputs[k])
 inv=op('DIVIDE',1,start.outputs['Delta Time'],2,5);diff=op('SUBTRACT',yaw,start.outputs['Heading'],2,0);angle=op('ARCTAN2',op('SINE',diff,0,3,0),op('COSINE',diff,0,3,1),4,0);spin=op('MULTIPLY',angle,inv,5,0)
 speed=vec('SCALE',vec('SUBTRACT',loc.outputs[0],start.outputs['Origin'],2,2),inv,3,2);L(speed,end.inputs['Speed']);acc=vec('SCALE',vec('SUBTRACT',speed,start.outputs['Speed'],4,2),inv,5,2);rotate=g.node('ShaderNodeVectorRotate',6,3);rotate.rotation_type='Z_AXIS';rotate.invert=True;L(acc,rotate.inputs['Vector']);L(yaw,rotate.inputs['Angle']);turn=g.node('ShaderNodeCombineXYZ',7,1);L(op('MULTIPLY',spin,.39,6,0),turn.inputs[0]);total=vec('ADD',rotate.outputs[0],turn.outputs[0],8,1);gain=op('DIVIDE',-.31,op('MAXIMUM',6,vec('LENGTH',total,None,9,3),10,3),11,3);L(vec('SCALE',total,gain,12,1),end.inputs['Load'])
 src=t.nodes['Kinetica · Handles'];targets=[]
 for j in range(5):
  key='Link '+str(j+1);old=src.outputs[key];targets.append((old,[l.to_socket for l in old.links]))
 ctrl=g.node('ShaderNodeValue',14,1);dr=ctrl.outputs[0].driver_add('default_value').driver
 for key,prop in [('e','Эрекция'),('k','Замок')]:
  v=dr.variables.new();v.name=key;v.targets[0].id=b;v.targets[0].data_path='["'+prop+'"]'
 dr.expression='(1-.67741935*e)*(k<2)';axis=g.node('ShaderNodeCombineXYZ',14,4);axis.inputs[1].default_value=-1;torque=vec('CROSS_PRODUCT',axis.outputs[0],end.outputs['Load'],15,2);goal=vec('SCALE',torque,ctrl.outputs[0],16,2)
 states=g.filters([('Turn '+str(j),goal,18-j*1.45,18-j*1.45,[])for j in range(5)]+[('Sac load',end.outputs['Load'],15,15,[])],'Kinetica · Motion',155)
 for j,(old,dests) in enumerate(targets):
  combined=vec('ADD',old,states[j],30,180+j*2)
  for dst in dests:L(combined,dst)
 old=t.nodes['Sac · Gravity'].outputs[1];dests=[l.to_socket for l in old.links];added=vec('ADD',old,vec('SCALE',states[-1],.0126,28,194),29,194)
 for dst in dests:L(added,dst)
 for mod in o.modifiers:
  if mod.type=='NODES':assert all(l.is_valid for l in mod.node_group.links),mod.name
 d['physics']['grab']=s['grab'];b['PhysicsSchema']=json.dumps(s,separators=(',',':'));b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b.update_tag();bpy.context.view_layer.update()
if __name__=='__main__':
 p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);install();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
