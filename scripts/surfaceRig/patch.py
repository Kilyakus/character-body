import bpy,json,sys,runpy,math
from pathlib import Path
p=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];m=o.data
ids=[i for tok in '14 16-18 31-36 39-43 45-144 146-201 205 219-220 223 228-231 233 235-236 238-242 244 290 292-303 306-308 310 312 315 317 667 672 675-686 721 727-738 740'.split() for i in range(int(tok.split('-')[0]),1+int(tok.split('-')[-1]))];faces=[list(m.polygons[i].vertices) for i in ids];V=set(sum(faces,[]));d=json.loads(b['BodySchema']);fixed={r[0] for r in d['seam'] if r[7]==1}
assert len(V)==257 and not V&fixed and len(ids)==236 and faces[0]==[327,321,159,158] and faces[-1]==[162,738,741,95]
s=json.loads(b['PhysicsSchema']);tree=o.modifiers['Kinetica · Grab'].node_group
A=[set() for v in m.vertices]
for x,y in (e.vertices for e in m.edges):A[x].add(y);A[y].add(x)
# Distance from fixed exterior in mesh space, not distance from the main chain.
import heapq
Q=[(0.,i) for i in range(len(A)) if i not in V];D={}
while Q:
 r,i=heapq.heappop(Q)
 if i in D:continue
 D[i]=r
 for j in A[i]:
  if j not in D:heapq.heappush(Q,(r+(m.vertices[i].co-m.vertices[j].co).length,j))
ch=d['grab76'][5:7];names=['Sac.L','Sac.R'];controls=[];fields=[];cfg=s['grab']['module'];cfg['patchFaces']=faces
for idx,(c,name) in enumerate(zip(ch,names)):
 sign=1 if sum(m.vertices[i].co.x*x for i,x in zip(c['w'][::2],c['w'][1::2]))>0 else -1
 weights=[0.]*len(A)
 for i in V:
  u=min(1,D[i]/.046);x=m.vertices[i].co.x*sign
  weights[i]=(.045+.955*u*u*(3-2*u))*(.27+.73/(1+math.exp(-x/.008)))
 for _ in range(5):
  old=weights.copy()
  for i in V:weights[i]=.5*old[i]+.5*sum(old[j] for j in A[i])/len(A[i])
 c.update(w=[v for i in sorted(V) for v in (i,round(weights[i],7))],patch=name,limit=.032,label='Мошонка · '+('Л' if idx==0 else 'П'))
 s['grab']['channels'][name]=dict(hold=42,release=14,limit=.032,weights=c['w']);print(name,len(V),min(c['w'][1::2]),max(weights),flush=True)
 attr=m.attributes.get(name) or m.attributes.new(name,'FLOAT','POINT');attr.data.foreach_set('value',weights)
 if tree.nodes.get('Kinetica · Sac'):continue
 socket=tree.interface.new_socket(name=name,in_out='INPUT',socket_type='NodeSocketVector');socket.min_value=-.032;socket.max_value=.032
 src=next(n for n in tree.nodes if n.type=='GROUP_INPUT');controls.append((name,src.outputs[name],42,14,[]))
if controls:
 Graph=runpy.run_path(str(Path(__file__).with_name('grab.py')))['Graph'];G=Graph(tree);result=G.filters(controls,'Kinetica · Sac',80);G.row=80
 out=next(n for n in tree.nodes if n.type=='GROUP_OUTPUT');geo=out.inputs[0].links[0].from_socket
 for j,name in enumerate(names):
  attr=G.node('GeometryNodeInputNamedAttribute',16,3*j);attr.data_type='FLOAT';attr.inputs['Name'].default_value=name
  move=G.node('GeometryNodeSetPosition',19+j,3*j);G.link(geo,move.inputs['Geometry']);G.link(G.vec('SCALE',result[j],attr.outputs[0],17,3*j),move.inputs['Offset']);geo=move.outputs[0]
 G.link(geo,out.inputs[0])
d['physics']['grab']=s['grab'];b['PhysicsSchema']=json.dumps(s,separators=(',',':'));b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p))
