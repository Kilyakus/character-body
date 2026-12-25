"""Feather only the hand response over the lower junction; keep passive weights."""
import json, bpy,sys
from pathlib import Path
def install():
 b=bpy.data.objects['Body'];o=bpy.data.objects['Dick'];m=o.data;d=json.loads(b['BodySchema']);s=json.loads(b['PhysicsSchema']);g=next(v for v in d['grab76'] if v.get('root'));w=[0.]*len(m.vertices);w0=g['w']
 for i,x in zip(w0[::2],w0[1::2]):w[i]=x
 adj=[set() for _ in w]
 for e in m.edges:
  i,j=e.vertices;adj[i].add(j);adj[j].add(i)
 fixed={r[0] for r in d['seam']};seeds={i for i in range(len(w)) if not w[i] and any(w[j]>=.44 for j in adj[i])};assert seeds=={138,178,179,678,731},seeds
 # Geodesic taper, with the two movable rows retained above the fold.
 from math import dist
 import heapq
 Q=[(0.,i) for i in sorted(seeds)];D={};out=w.copy()
 while Q:
  r,i=heapq.heappop(Q)
  if i in D or i in fixed or r>=.023 or w[i]>=.76:continue
  D[i]=r;t=r/.023;gain=(1-t)**2*(1+2*t);out[i]+=gain*(.33 if not w[i] else .22*(1-w[i]))
  for j in adj[i]:heapq.heappush(Q,(r+dist(m.vertices[i].co,m.vertices[j].co),j))
 for _ in range(3):
  a=out.copy()
  for i,r in D.items():
   f=.55*(1-(r/.023)**2);out[i]=max(w[i],a[i]*(1-f)+f*sum(a[j] for j in adj[i])/len(adj[i]))
 attr=m.attributes.get('HandWeight') or m.attributes.new('HandWeight','FLOAT','POINT');attr.data.foreach_set('value',out)
 g['handW']=[v for i,x in enumerate(out) if x for v in (i,round(x,7))];s['grab']['module']['handW']=g['handW'];d['physics']['grab']=s['grab'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'))
 tree=o.modifiers['Kinetica · Grab'].node_group
 for n in tree.nodes:
  if n.bl_idname=='GeometryNodeInputNamedAttribute' and n.inputs['Name'].default_value=='GravityWeight':n.inputs['Name'].default_value='HandWeight'
 assert any(n.bl_idname=='GeometryNodeInputNamedAttribute' and n.inputs['Name'].default_value=='HandWeight' for n in tree.nodes)
 # Smooth the posed surface on both sides, only while the grab is active.
 zone={i for i,x in enumerate(w) if 0<x<1 and i not in fixed and i not in g['root'] and m.vertices[i].co.z<.194 and m.vertices[i].co.y<.042}
 levels={i:0 for i in zone}
 for r in range(1,4):
  for i in list(levels):
   for j in adj[i]:
    if j not in fixed and j not in g['root']:levels.setdefault(j,r)
 mask=[0.]*len(w);rows=[]
 for i,r in levels.items():
  f=([.55,.23,0,0] if w[i]==1 else [.94,.84,.48,.15])[r]
  if f:mask[i]=f;rows.append([i,f,*sorted(adj[i])])
 for i in set(j for row in rows for j in row[2:])-set(row[0] for row in rows):rows.append([i,0,*sorted(adj[i])])
 attr=m.attributes.get('HandFold') or m.attributes.new('HandFold','FLOAT','POINT');attr.data.foreach_set('value',mask)
 s['grab']['module']['fold']={'rows':rows,'iterations':5,'gain':1.2};d['physics']['grab']=s['grab'];b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'));b['PhysicsSchema']=json.dumps(s,separators=(',',':'))
 print('Fold',sum(x>0 for x in mask),flush=True)
 if not tree.nodes.get('HandFold'):
  def node(name,x,y):
   n=tree.nodes.new(name);n.location=(x,y);return n
  L=tree.links.new;dst=next(n for n in tree.nodes if n.bl_idname=='GeometryNodeSetPosition');point=dst.inputs['Position'].links[0].from_socket;turn=point.node.inputs['Angle'].links[0].from_node;mag=next(l.from_socket for i in turn.inputs for l in i.links if l.from_node.bl_idname=='ShaderNodeMath' and l.from_node.operation=='MINIMUM')
  field=node('GeometryNodeInputNamedAttribute',4700,-800);field.name='HandFold';field.data_type='FLOAT';field.inputs['Name'].default_value='HandFold'
  mul=node('ShaderNodeMath',4900,-600);mul.operation='MULTIPLY';mul.use_clamp=True;L(mag,mul.inputs[0]);mul.inputs[1].default_value=1.2
  pos=point
  for it in range(5):
   x=5100+it*570;blur=node('GeometryNodeBlurAttribute',x,-400);blur.data_type='FLOAT_VECTOR';blur.inputs['Iterations'].default_value=1;L(pos,blur.inputs['Value']);factor=node('ShaderNodeMath',x,-700);factor.operation='MULTIPLY';L(field.outputs[0],factor.inputs[0]);L(mul.outputs[0],factor.inputs[1]);mix=node('ShaderNodeMix',x+240,-300);mix.data_type='VECTOR';L(factor.outputs[0],mix.inputs[0]);L(pos,mix.inputs[4]);L(blur.outputs[0],mix.inputs[5]);pos=mix.outputs[1]
  L(pos,dst.inputs['Position']);dst.location=(8150,-300);next(n for n in tree.nodes if n.type=='GROUP_OUTPUT').location=(8400,-300)
 print('Hand weights',len(D),sum(not w[i] for i in D),[(i,round(out[i],4))for i in [17,29,178,177,176]],flush=True)
if __name__=='__main__':
 p=str(Path(sys.argv[-1]).resolve());bpy.ops.wm.open_mainfile(filepath=p,use_scripts=False);install();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=p)
