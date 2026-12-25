import sys,bpy,json,math
from pathlib import Path
from mathutils import Vector
p=Path(sys.argv[-1]);bpy.ops.wm.open_mainfile(filepath=str(p.resolve()),use_scripts=False);D=bpy.data;b=D.objects['Body'];o=D.objects['Dick'];d=json.loads(b['BodySchema']);c=d['surfaceRig'];print('keys:',len(b.data.shape_keys.key_blocks),len(o.data.shape_keys.key_blocks),'groups',[g.name for g in b.vertex_groups if g.name.startswith(('Grab','Pin.'))]);print('rig',len(D.objects['BodyRig'].data.bones),'max shadow',max(x.color[0]for x in o.data.attributes['RearShadow'].data));b['Модуль']=True
for state in [True,False]:
 b['Вульва']=state;b.update_tag();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();bo=b.evaluated_get(dg);mo=o.evaluated_get(dg);P=mo.matrix_world.inverted()@bo.matrix_world;ids={x.value:i for i,x in enumerate(bo.data.attributes['Bind.Source'].data)};err=[]
 extras=set(range(22180,22294))|set(range(22941,23055));assert extras<=set(d['female']['remove']);assert (extras & set(ids))==(extras if state else set())
 for r in d['seam']:
  if r[7]!=1:continue
  a,x,y=[P@bo.data.vertices[ids[i]].co for i in r[1:4]];n=(x-a).cross(y-a).normalized();v=a*r[4]+x*r[5]+y*r[6]+n*r[11];err.append((v-mo.data.vertices[r[0]].co).length)
 print('vulva',state,'anchors',len(err),'max error (mm)',max(err)*1000,'active',mo.hide_viewport,'world',(mo.matrix_world@mo.data.vertices[250].co)[:]);assert len(err)==68 and max(err)<2e-6
 assert all(math.isfinite(x) for v in mo.data.vertices for x in v.co)
for g in d['grab76'][:2]:
 w=dict(zip(g['w'][::2],g['w'][1::2]));assert all(w[r[0]]==0 for r in c['edges'][g['label']] if r[-1]==-1)
# Native, script-free Geometry Nodes displacement. Inspect the evaluated body in local space.
import numpy as np
b['Вульва']=True;b.update_tag();bpy.context.view_layer.update();mod=b.modifiers['Grab • Anchored']
def points():
 b.update_tag();bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
base=points()
for s in mod.node_group.interface.items_tree:
 if s.in_out!='INPUT' or s.name=='Geometry':continue
 sock=getattr(mod.properties.inputs,s.identifier);sock.value=(.005,0,0);q=points();dr=np.linalg.norm(q-base,axis=1);print('native',s.name,'peak mm',dr.max()*1000);assert (.00049 if s.name.startswith('Breast') else .0005)<dr.max()<.0052
 if s.name.startswith('Breast'):
  g=b.vertex_groups['Pin.'+s.name].index;ids=[v.index for v in b.data.vertices if any(w.group==g for w in v.groups)];assert dr[ids].max()<1e-6
 sock.value=(0,0,0)
assert np.max(abs(points()-base))<1e-6

assert o.modifiers[0].node_group.nodes['Kinetica · Angle'].type=='SIMULATION_OUTPUT'
assert json.loads(b['PhysicsSchema'])['tiltResponse']==d['physics']['tiltResponse']
