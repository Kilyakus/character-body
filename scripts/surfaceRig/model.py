"""Update actual rig, point attributes, seam solver and shader in a loaded model (Blender 5)."""
import bpy,json,math,heapq
from mathutils import Matrix,Vector
from pathlib import Path
D=bpy.data

def group(o,name,weights):
 g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
 g.remove(list(range(len(o.data.vertices))))
 for i,w in weights.items():
  if w>0:g.add([int(i)],float(w),'REPLACE')

def channel(o,name,typ,values):
 a=o.data.attributes.get(name) or o.data.attributes.new(name,typ,'POINT');assert a.data_type==typ
 for i,x in values.items():setattr(a.data[int(i)],{'FLOAT_VECTOR':'vector','FLOAT_COLOR':'color'}.get(typ,'value'),x)

def pin(b,ids,names,target):
 root=b.vertex_groups[target];ids=set(ids);groups={g.index:g for g in b.vertex_groups if g.name in names}
 for i in ids:
  weights={w.group:w.weight for w in b.data.vertices[i].groups};total=sum(weights.get(j,0)for j in groups)
  if total:
   for j,g in groups.items():
    if j in weights:g.remove([i])
   root.add([i],min(1,total+weights.get(root.index,0)),'REPLACE')

def physics(b,d,c,meta):
 for side,g in zip('LR',d['grab76'][:2]):
  edges=c['edges'][g['label']];graph={r[0]:r[1:-1]for r in edges};boundary={r[0]for r in edges if r[-1]==-1};w=g['w'];W={}
  for i,x in zip(w[::2],w[1::2]):
   t=max(0,min(1,(x-.18)/.82));W[i]=t*t*(3-2*t)
  dist={i:0 if i in boundary or not W[i] else 1 for i in graph};q=[(0,i)for i in graph if not dist[i]];heapq.heapify(q);vs=b.data.vertices
  while q:
   x,i=heapq.heappop(q)
   if x>dist[i]:continue
   for j in graph[i]:
    y=x+(vs[i].co-vs[j].co).length
    if y<dist[j]:dist[j]=y;heapq.heappush(q,(y,j))
  for i in W:
   t=min(1,dist[i]/c['falloff']);W[i]=min(W[i],t*t*(3-2*t))
  g['limit']=c['breastLimit'];g['chest54']=True;g['w']=[v for i in sorted(W)for v in (i,round(W[i],7))];group(b,'Grab.Breast.'+side,W);group(b,'Pin.Breast.'+side,dict.fromkeys(boundary,1));pin(b,boundary,{'Breast_'+side+x for x in ('','_Root','.001','.002')},'Chest')
 if not meta:return
 for side,pairs in c['ears'].items():
  weights={i:min(w,c['ear'][str(i)]) for i,w in pairs};group(b,'Grab.Ear.'+side,weights);pin(b,[i for i,w in weights.items() if w<=.17],{'Ear_'+side,'Ear_'+side+'.1'},'Head')
 for name,g in zip(['Cheek.L','Cheek.R','Jaw'],c['face']):
  w=g['w'];group(b,'Grab.'+name,{meta['faceIndices'][i]:x for i,x in zip(w[::2],w[1::2])})
 assert 'Челюсть открыть' in b.data.shape_keys.key_blocks

def contact(b,o,c):
 rows=c['seam'];B=b.data;M=o.data
 # Obtain evaluated index maps, including the variant with masked and welded vertices.
 orig=b['Вульва'];channel(b,'Bind.Source','INT',{i:i for i in range(len(B.vertices))});ids=[]
 for state in [True,False]:
  b['Вульва']=state;b.update_tag();bpy.context.view_layer.update();q=b.evaluated_get(bpy.context.evaluated_depsgraph_get());ids.append({v.value:i for i,v in enumerate(q.data.attributes['Bind.Source'].data)})
 b['Вульва']=orig;b.update_tag();bpy.context.view_layer.update();assert len(ids[0])>len(ids[1]);print('Contact topology',list(map(len,ids)))
 uv={};layer=B.uv_layers['UVMap']
 for f in B.polygons:
  if not set(f.vertices).intersection({22306,21248}) and f.index not in c['allowed']:continue
  for j in f.loop_indices:uv[B.loops[j].vertex_index]=layer.data[j].uv.copy()
 # Anatomia may re-order polygons during weld. Match by original vertex sets, not new face numbers.
 approved={frozenset(face) for face in c['faces']};present={frozenset(f.vertices):f.index for f in B.polygons if frozenset(f.vertices) in approved};assert len(present)==len(approved)
 for j in present.values():
  for l in B.polygons[j].loop_indices:uv[B.loops[l].vertex_index]=layer.data[l].uv.copy()
 assert all(any(set(r[1:4])<=f for f in approved) for r in rows)
 for k in range(3):
  for state,m in enumerate(ids):channel(o,'Bind.%d.%d'%(state,k),'INT',{r[0]:m[r[1+k]] for r in rows})
  channel(o,'Bind.W'+str(k),'FLOAT',{r[0]:r[4+k] for r in rows})
 for name,col in [('Bind.Strength',7),('Bind.Offset',11),('Bind.Normal',8)]:channel(o,name,'FLOAT',{r[0]:r[col]for r in rows})
 channel(o,'Bind.UV','FLOAT_VECTOR',{r[0]:(*sum((uv[r[1+j]]*r[4+j]for j in range(3)),Vector((0,0))),0)for r in rows});channel(o,'Bind.Blend','FLOAT',{r[0]:float(r[7]==1) for r in rows})
 channel(o,'SeamOpacity','FLOAT_COLOR',{i:(1,1,1,1)for i in range(len(M.vertices))});channel(o,'SeamOpacity','FLOAT_COLOR',{r[0]:(r[9],)*3+(1,)for r in rows});channel(o,'RearShadow','FLOAT_COLOR',{i:(0,0,0,1)for i in range(len(M.vertices))});channel(o,'RearShadow','FLOAT_COLOR',{i:(w,w,w,1)for i,w in c['shadow'].items()});group(o,'RearShadow',c['shadow']);group(o,'BodySeam-1',{r[0]:r[7]for r in rows})
 delta={}
 for i,j,x,y,z in c['contour']:
  for a,sign in [(i,-1),(j,1)]:delta[a]=(sign*x*.001,-y*.001,-z*.001)
 channel(o,'Contour.mm','FLOAT_VECTOR',delta)
 # Replace unrestricted closest-surface modifiers, including normal transfer.
 for mod in list(o.modifiers):
  if mod.type in ('SHRINKWRAP','DATA_TRANSFER') or mod.name=='BodySeam-1':
   if mod.type=='SHRINKWRAP':mod.driver_remove('offset')
   o.modifiers.remove(mod)
 g=D.node_groups.new('BodySeam-1 • 136 faces','GeometryNodeTree');mod=o.modifiers.new('BodySeam-1','NODES');mod.node_group=g
 for way in ['INPUT','OUTPUT']:g.interface.new_socket(name='Geometry',in_out=way,socket_type='NodeSocketGeometry')
 def node(t,**kw):
  n=g.nodes.new(t)
  for k,v in kw.items():setattr(n,k,v)
  return n
 def link(s,n,i):
  if isinstance(s,(float,int)):n.inputs[i].default_value=s
  else:g.links.new(s,n.inputs[i])
 def attr(s,t='FLOAT'):
  n=node('GeometryNodeInputNamedAttribute',data_type=t);n.inputs['Name'].default_value=s;n.label=s;return n.outputs[0]
 def vec(op,x,y=None):
  n=node('ShaderNodeVectorMath',operation=op);link(x,n,0)
  if y!=None:link(y,n,'Scale' if op=='SCALE' else 1)
  return n.outputs[0]
 def scale(x,t):return vec('SCALE',x,t)
 def sub(x,y):return vec('SUBTRACT',x,y)
 def add(x,y):return vec('ADD',x,y)
 src=node('NodeGroupInput');dst=node('NodeGroupOutput');body=node('GeometryNodeObjectInfo',transform_space='RELATIVE');body.inputs['Object'].default_value=b;geo=body.outputs['Geometry'];size=node('GeometryNodeAttributeDomainSize',component='MESH');link(geo,size,'Geometry');closed=node('ShaderNodeMath',operation='LESS_THAN');link(size.outputs['Point Count'],closed,0);link(len(B.vertices),closed,1);pos=node('GeometryNodeInputPosition').outputs[0];P=[]
 for j in range(3):
  sw=node('GeometryNodeSwitch',input_type='INT');link(closed.outputs[0],sw,'Switch');link(attr('Bind.0.'+str(j),'INT'),sw,'False');link(attr('Bind.1.'+str(j),'INT'),sw,'True');n=node('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT');link(geo,n,'Geometry');link(pos,n,'Value');link(sw.outputs[0],n,'Index');P.append(n.outputs[0])
 norm=vec('NORMALIZE',vec('CROSS_PRODUCT',sub(P[1],P[0]),sub(P[2],P[0])))
 target=scale(norm,attr('Bind.Offset'))
 for i,p in enumerate(P):target=add(target,scale(p,attr('Bind.W'+str(i))))
 offset=add(scale(sub(target,pos),attr('Bind.Strength')),attr('Contour.mm','FLOAT_VECTOR'));n=node('GeometryNodeSetPosition');link(src.outputs[0],n,'Geometry');link(offset,n,'Offset');link(n.outputs[0],dst,0)
 levels={};counts={}
 def place(n):
  if n in levels:return levels[n]
  x=max([place(l.from_node)+1 for a in n.inputs for l in a.links]+[0]);levels[n]=x;n.location=(x*225,-counts.get(x,0)*260);counts[x]=counts.get(x,0)+1;return x
 place(dst)

def shading(o,c):
 mat=o.data.materials[0];tree=mat.node_tree;bs=tree.nodes['Principled BSDF'];old=bs.inputs['Base Color'].links[0].from_socket
 def n(t,x,y,label):
  a=tree.nodes.new(t);a.location=(x,y);a.label=label;return a
 def attr(name,x,y):
  a=n('ShaderNodeAttribute',x,y,name);a.attribute_name=name;return a
 link=tree.links.new;X,Y=bs.location;bs.location.x=X+1120;tree.nodes['Material Output'].location.x+=1120
 uv=attr('Bind.UV',X,Y-350);tex=n('ShaderNodeTexImage',X+190,Y-350,'Body · mapped skin');tex.image=D.images['Preview011.png'];link(uv.outputs['Vector'],tex.inputs['Vector']);blend=n('ShaderNodeMixRGB',X+510,Y,'Seam · matched skin');link(attr('Bind.Blend',X+250,Y+180).outputs['Fac'],blend.inputs[0]);link(old,blend.inputs[1]);tint=n('ShaderNodeMixRGB',X+490,Y-650,'Skin · tone');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;link(tex.outputs[0],tint.inputs[1]);link(tint.outputs[0],blend.inputs[2]);body=D.objects['Body']
 for k,base in enumerate(body['Цвет · Кожа']):
  drv=tint.inputs[2].driver_add('default_value',k).driver;var=drv.variables.new();var.name='tone';var.targets[0].id=body;var.targets[0].data_path='["Цвет · Кожа"][%d]'%k;drv.expression='tone/'+str(base)
 shadow=n('ShaderNodeMixRGB',X+830,Y,'Rear occlusion');shadow.blend_type='MULTIPLY';shadow.inputs[2].default_value=tuple((1-x)**2.2 for x in c['shadowRGB'])+(1,);link(attr('RearShadow',X+520,Y-340).outputs['Fac'],shadow.inputs[0]);link(blend.outputs[0],shadow.inputs[1]);link(shadow.outputs[0],bs.inputs['Base Color']);mat.surface_render_method='DITHERED';mat.use_backface_culling=False

def handles(b,c):
 # Input vectors are local metres, clamped before weighting. Native pose/morphs stay editable.
 old=b.modifiers.get('Grab • Anchored')
 if old:b.modifiers.remove(old)
 tree=D.node_groups.new('Grab • Anchored','GeometryNodeTree');mod=b.modifiers.new('Grab • Anchored','NODES');mod.node_group=tree
 for way in ('INPUT','OUTPUT'):tree.interface.new_socket(name='Geometry',in_out=way,socket_type='NodeSocketGeometry')
 def make(t,x,y):
  n=tree.nodes.new(t);n.location=(x,y);return n
 src=make('NodeGroupInput',0,0);dst=make('NodeGroupOutput',1900,0);prev=src.outputs[0];link=tree.links.new
 for j,g in enumerate(g for g in b.vertex_groups if g.name.startswith('Grab.') and g.name!='Grab.Jaw'):
  cap=c['breastLimit'] if 'Breast' in g.name else c['earLimit'] if 'Ear' in g.name else .009
  s=tree.interface.new_socket(name=g.name[5:],in_out='INPUT',socket_type='NodeSocketVector');s.min_value=-cap;s.max_value=cap;s.subtype='TRANSLATION'
  y=-j*480;vec=src.outputs[s.name];norm=make('ShaderNodeVectorMath',220,y);norm.operation='NORMALIZE';link(vec,norm.inputs[0]);length=make('ShaderNodeVectorMath',220,y-190);length.operation='LENGTH';link(vec,length.inputs[0]);cl=make('ShaderNodeMath',420,y-170);cl.operation='MINIMUM';cl.inputs[1].default_value=cap;link(length.outputs['Value'],cl.inputs[0]);weight=make('GeometryNodeInputNamedAttribute',420,y-340);weight.data_type='FLOAT';weight.inputs['Name'].default_value=g.name;factor=make('ShaderNodeMath',610,y-200);factor.operation='MULTIPLY';link(cl.outputs[0],factor.inputs[0]);link(weight.outputs[0],factor.inputs[1]);scale=make('ShaderNodeVectorMath',800,y);scale.operation='SCALE';link(norm.outputs[0],scale.inputs[0]);link(factor.outputs[0],scale.inputs['Scale']);off=scale.outputs[0]
  if 'Breast' in g.name:
   mult=make('ShaderNodeVectorMath',990,y);mult.operation='MULTIPLY';mult.inputs[1].default_value=(1,c['depth'],1);link(off,mult.inputs[0]);off=mult.outputs[0]
  add=make('GeometryNodeSetPosition',1200+j*180,y);link(prev,add.inputs['Geometry']);link(off,add.inputs['Offset']);prev=add.outputs[0]
 link(prev,dst.inputs[0]);mod.node_group=None;mod.node_group=tree;b.modifiers.move(len(b.modifiers)-1,0)

def install(meta=None):
 c=json.loads(Path(__file__).with_name('profile.json').read_text());b=D.objects['Body'];o=D.objects['Dick'];d=json.loads(b['BodySchema']);old=d.get('surfaceRig');d['seam']=c.pop('seam');d['surfaceRig']=c
 if meta:
  for item in d['objects'][1:]:
   a=D.objects[item['name']];a.matrix_parent_inverse=Matrix.Identity(4);a.matrix_basis=Matrix(item['world'])
 else:
  for t in ['face','ear','ears']:del c[t]
 if not old:physics(b,d,c,meta)
 elif meta and 'ear' not in old:
  tmp=dict(d,grab76=[]);physics(b,tmp,c,meta)
 extras=set(range(22180,22294))|set(range(22941,23055))
 assert not any((i in extras)!=(j in extras) for i,j in (e.vertices for e in b.data.edges))
 b.vertex_groups['Вульва · внутренняя сетка'].add(sorted(extras),1.,'REPLACE')
 d['female']['remove']=sorted(set(d['female']['remove'])|extras)
 for mod in o.modifiers:
  if mod.type=='NODES' and mod.node_group.animation_data:
   for fc in mod.node_group.animation_data.drivers:
    if '*min(1,max(0,(b-.14)/.39))**2*(3-2*min(1,max(0,(b-.14)/.39)))' in fc.driver.expression:fc.driver.expression=fc.driver.expression.replace('*min(1,max(0,(b-.14)/.39))**2*(3-2*min(1,max(0,(b-.14)/.39)))','')
 handles(b,c)
 contact(b,o,dict(c,seam=d['seam']))
 if not old:shading(o,c)
 import runpy
 runpy.run_path(str(Path(__file__).with_name("seam_material.py")))["apply"]()
 b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['SurfaceRigVersion']=1
 runpy.run_path(str(Path(__file__).with_name('gravity.py')))['install']()
 runpy.run_path(str(Path(__file__).with_name("kinetica.py")))["install"]()
 bpy.context.view_layer.update()
if __name__=='__main__':
 import sys,gc,ctypes
 src,out=map(Path,sys.argv[-2:]);bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),use_scripts=False);meta=json.loads(src.with_name('assembly.json').read_text()) if src.stem=='Anatomia' else None;install(meta);bpy.context.preferences.filepaths.save_version=0;gc.collect()
 if sys.platform=='linux':ctypes.CDLL(None).malloc_trim(0)
 bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()),compress=True,relative_remap=False)
