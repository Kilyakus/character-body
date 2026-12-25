from pathlib import Path
import bpy,json,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];cfg=json.loads(b['PhysicsSchema'])['regions'];assert cfg==json.loads(b['BodySchema'])['physics']['regions'] and len(cfg)==7
# Only the tested pre-skin deformation, at rest. Skip the expensive unrelated module rig.
for o in bpy.data.objects:
 if o.type=='MESH' and o!=b:
  for m in o.modifiers:m.show_viewport=False
mod=b.modifiers['Kinetica · Regions'];assert all(l.is_valid for l in mod.node_group.links)
for m in b.modifiers:
 if m!=mod:m.show_viewport=False
def xyz():
 b.update_tag();bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
b.data.shape_keys.key_blocks["Размер груди"].value=.5
base=xyz();assert len(base)==len(b.data.vertices)
def prop(name):return getattr(mod.properties.inputs,mod.node_group.interface.items_tree[name].identifier)
for j,ch in enumerate(json.loads(b['BodySchema'])['grab76'][:2]):cfg.append(dict(ch,name='Pinch.Breast.'+'LR'[j]))
for r in cfg:
 name=r['name'];ids=r['w'][::2];weights=np.array(r['w'][1::2]);center=r['grip']['index'];dist=np.linalg.norm(base[ids]-base[center],axis=1);far=dist>r['grip']['radius']+.0001
 sock=prop(name);sock.value=(.005,0,0);prop('Whole').value=False;a=(xyz()-base)[ids,0];prop('Whole').value=True;z=(xyz()-base)[ids,0];sock.value=(0,0,0);assert np.max(abs(a[far]-.005*weights[far]*r['follow']))<1e-6,name
 assert np.max(abs(z-(.005*weights*(.1 if name=="Abdomen" else 1) if r['whole'] else a)))<1e-6,name
 print(name,round(max(abs(a-z))*1000,3))
assert np.max(abs(xyz()-base))<1e-6
r=next(x for x in cfg if x['name']=='Abdomen');i=r['grip']['index'];sock=prop('Abdomen');key=b.data.shape_keys.key_blocks['Беременность']
for p in [0,.5,1]:
 key.value=p;prop('Whole').value=True;sock.value=(0,0,0);zero=xyz()[i].copy();free=.1+.9*p
 for whole in [False,True]:
  prop('Whole').value=whole
  for sign in [-1,1]:
   sock.value=(sign*.005,sign*.005,sign*.012);delta=xyz()[i]-zero;expected=[sign*.005*free,sign*.005*(free if sign<0 else 1-.9*p),-.0012 if sign<0 else (.012-r['travel'])*free+r['travel']*.1];print(p,whole,delta);assert np.max(abs(delta-expected))<1e-6,(delta,expected)
