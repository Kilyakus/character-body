"""Bind contact links to the module rig and build the Blender field solver.
Run on Body before assembly. No frame handler or Python execution at playback.
"""
import bpy,sys,json,runpy,math
from pathlib import Path
from mathutils import Vector
p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False)
b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];m=o.data;rig=o.find_armature();d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);c=s['chains'][0];cl=s['grab']['module'];cl.pop('ventralArc',None)
N=c['segments'];assert N==5 and len(cl['patchFaces'])==236
names=['Kinetica.Link.%02d'%(i+1) for i in range(N)];base=sum((m.vertices[j].co for j in c['root']),Vector())/2;arm=m.vertices[c['tip']].co-base
weights=dict(zip(c['weights'][::2],c['weights'][1::2]));ax=[min(1,max(0,(v.co-base).dot(arm)/arm.length_squared)) for v in m.vertices]
# Derive the longitudinal frames from the undeformed mesh. Use the same partition
# for Blender skinning, the Geometry Nodes field and the portable FBX solver.
ids=[i for i,w in weights.items() if w>.999];assert len(ids)>1000
frames=[c['root'],[c['tip']]]
# Bind skin weights at the authored default (the Basis predates the length morph).
if not m.attributes.get('Kinetica.U'):
 old_state=b['Модуль'];b['Модуль']=True;b.update_tag();bpy.context.view_layer.update()
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());xyz=[v.co.copy() for v in ev.data.vertices];origin=(xyz[17]+xyz[28])/2;span=xyz[964]-origin
 ax=[max(0.,min(1.,(q-origin).dot(span)/span.length_squared)) for q in xyz];b['Модуль']=old_state;b.update_tag();bpy.context.view_layer.update()
else:ax=[a.value for a in m.attributes['Kinetica.U'].data]
if not rig.data.bones.get(names[0]):
 rig.hide_set(False);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones;prev=eb['DICK.Root'];start=prev.tail.copy();end=eb['DICKBIG.002'].tail.copy()
 for i,name in enumerate(names):
  bone=eb.new(name);bone.parent=prev;bone.head=start.lerp(end,i/N);bone.tail=start.lerp(end,(i+1)/N);bone.use_connect=True;bone.use_deform=True;prev=bone
 bpy.ops.object.mode_set(mode='OBJECT')
 for j,name in enumerate(names):rig.data.bones[name]['KineticaSegment']=j
# Transfer axial influences only; preserve lateral, seam and accessory bindings.
groups=[o.vertex_groups.get(n) or o.vertex_groups.new(name=n) for n in names];old=[o.vertex_groups[n] for n in ['DICK','DICKBIG.001','DICKBIG.002']];oldids={g.index for g in old}
if not m.attributes.get('Kinetica.U'):
 for i in ids:
  total=sum(x.weight for x in m.vertices[i].groups if x.group in oldids)
  if total<=0:continue
  for g in old:g.remove([i])
  for j,g in enumerate(groups):
   gain=max(0,1-abs(min(N-1,max(0,ax[i]*N-.5))-j));
   if gain:g.add([i],min(1,total*gain),'REPLACE')
 m.attributes.new('Kinetica.U','FLOAT','POINT').data.foreach_set('value',ax)
# Save actual normalized bone weights rather than regenerating them in the viewer.
rows=[]
for i in ids:
 inf=[(j,x.weight) for x in m.vertices[i].groups for j,g in enumerate(groups) if x.group==g.index and x.weight>0];total=sum(x for _,x in inf)
 if total:rows.append([i,round(ax[i],6),*sum(([j,round(x/total,6)] for j,x in inf),[])])
assert len(rows)==len(ids),(len(rows),len(ids));print('bindings',len(rows),flush=True)
s['grab']['module']['linkRig']=dict(names=names,frames=frames,skin=rows,angularLimit=.49,bendCompliance=.000012,contactCompliance=1e-10,iterations=12,reach=.04,rate=32)
# Remove the pose-dependent seven-angle arc entirely, restore the single free hinge.
t=o.modifiers['Kinetica · Grab'].node_group
if t.nodes.get('Hinge · Contact'):
 rot=t.nodes['Vector Rotate.004'];t.links.new(t.nodes['Vector Rotate.003'].outputs[0],rot.inputs['Vector']);t.links.new(t.nodes['Math.050'].outputs[0],rot.inputs['Angle'])
 for node in list(t.nodes):
  if node.location.y<=-118*230:t.nodes.remove(node)
Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph'];t=o.modifiers['Kinetica · Body Contact'].node_group
if not t.nodes.get('Kinetica · Links'):
 g=Graph(t);g.row=68;L=g.link;node=g.node;vec=g.vec;op=g.op;src=t.nodes['Group Input'].outputs[0];pos=node('GeometryNodeInputPosition',0,0).outputs[0];active=t.nodes['Set Position'].inputs['Selection'].links[0].from_socket;depth=t.nodes['Attribute Statistic'].inputs['Attribute'].links[0].from_socket
 def sample(i,j):
  a=node('GeometryNodeSampleIndex',1,j);a.data_type='FLOAT_VECTOR';a.domain='POINT';a.inputs['Index'].default_value=i;L(src,a.inputs['Geometry']);L(pos,a.inputs['Value']);return a.outputs['Value']
 def xyz(y,x,j):
  a=node('ShaderNodeCombineXYZ',x,j);L(y,a.inputs[1]);return a.outputs[0]
 loads=[];skin=[]
 origin=vec('SCALE',vec('ADD',sample(17,0),sample(28,2),2,1),.5,3,1);arm=vec('SUBTRACT',sample(964,4),origin,4,3)
 diff=vec('SUBTRACT',pos,origin,4,5);u=op('DIVIDE',vec('DOT_PRODUCT',diff,arm,5,5),vec('DOT_PRODUCT',arm,arm,5,3),6,4)
 coord=op('MINIMUM',N-1,op('MAXIMUM',0.,op('SUBTRACT',op('MULTIPLY',u,N,7,4),.5,8,4),9,4),10,4)
 centers=[origin]+[vec('ADD',origin,vec('SCALE',arm,k/N,4,12*k),5,12*k) for k in range(1,N+1)]
 for k in range(N):
  g.row=68+k*12;w=op('MAXIMUM',0.,op('SUBTRACT',1.,op('ABSOLUTE',op('SUBTRACT',coord,k,1,8),0.,2,8),3,8),4,8);skin.append(w)
  stat=node('GeometryNodeAttributeStatistic',6,6);stat.domain='POINT';stat.data_type='FLOAT';L(src,stat.inputs['Geometry']);L(op('MULTIPLY',active,op('GREATER_THAN',w,.05,4,10),5,9),stat.inputs['Selection']);L(depth,stat.inputs['Attribute']);loads.append(stat.outputs['Max'])
 # Per-link unilateral load. Propagate reactions to adjacent joints, never a global peak.
 # The hard distance projection uses the current shape/pose, not bind lengths.
 prev=centers[0];acc=None;den=None
 for k in range(N):
  g.row=68+k*12;load=loads[k];left=loads[k-1] if k else 0.;right=loads[k+1] if k+1<N else load
  adjacent=op('MULTIPLY',op('ADD',left,right,7,5),.5,8,5);push=op('MAXIMUM',load,adjacent,9,5)
  v=vec('SUBTRACT',centers[k+1],centers[k],8,0);desired=vec('ADD',centers[k+1],xyz(op('MULTIPLY',push,-1.,10,5),11,4),12,3);direction=vec('NORMALIZE',vec('SUBTRACT',desired,prev,13,3),None,14,3)
  unit=vec('NORMALIZE',v,None,10,0);dot=vec('DOT_PRODUCT',unit,direction,15,2);axis=vec('CROSS_PRODUCT',unit,direction,15,4);theta=op('ARCTAN2',vec('LENGTH',axis,None,16,4),dot,17,3);angle=op('MINIMUM',.49,theta,18,3)
  def rotate(q,j):
   a=node('ShaderNodeVectorRotate',19,j);a.rotation_type='AXIS_ANGLE';L(q,a.inputs['Vector']);L(axis,a.inputs['Axis']);L(angle,a.inputs['Angle']);return a.outputs[0]
  disp=vec('SUBTRACT',vec('ADD',prev,rotate(vec('SUBTRACT',pos,centers[k],12,7),7),20,7),pos,21,7);part=vec('SCALE',disp,skin[k],22,7);acc=part if acc is None else vec('ADD',acc,part,23,7);den=skin[k] if den is None else op('ADD',den,skin[k],23,9);prev=vec('ADD',prev,rotate(v,1),21,1)
 g.row=135;move=node('GeometryNodeSetPosition',26,0);move.name='Kinetica · Links';L(src,move.inputs[0]);L(active,move.inputs['Selection']);L(vec('SCALE',acc,op('DIVIDE',1.,den,24,3),25,1),move.inputs['Offset'])
 # Recast on the solved mesh only for residual skin clearance, not to bend the pose.
 first=t.nodes['Set Position'];L(move.outputs[0],first.inputs[0]);offset=first.inputs['Offset'].links[0].from_node;neg=offset.inputs['Y'].links[0].from_node;L(depth,neg.inputs[0]);assert all(l.is_valid for l in t.links)
 # Remove detached legacy global depth controls.
 keep=set()
 def visit(n):
  if n.name in keep:return
  keep.add(n.name)
  for inp in n.inputs:
   for l in inp.links:visit(l.from_node)
 visit(next(n for n in t.nodes if n.type=='GROUP_OUTPUT'))
 for n in list(t.nodes):
  if n.name not in keep:t.nodes.remove(n)
runpy.run_path(str(Path(__file__).with_name('joint_rules.py')))['sync'](rig,cl)
d['physics']['grab']=s['grab'];b['PhysicsSchema']=json.dumps(s,separators=(',',':'));b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
