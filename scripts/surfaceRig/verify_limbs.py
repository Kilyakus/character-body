from pathlib import Path
import bpy,json,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];s=json.loads(b['PhysicsSchema']);spec=s['contact']['limbs'];assert spec==json.loads(b['BodySchema'])['physics']['contact']['limbs'];assert len(spec['sources'])==8
for o in bpy.data.objects:
 if o.type=='MESH':
  for mod in o.modifiers:mod.show_viewport=False
mod=b.modifiers['Kinetica · Limb contact'];assert all(l.is_valid for l in mod.node_group.links)
# Translate the actual hand surface toward the abdomen in the evaluated pose.
for key in b.data.shape_keys.key_blocks[1:]:key.value=0
ids=list(set(spec['sources'][0]['tri']));test=b.shape_key_add(name='Contact test',from_mix=False);test.value=1
r=next(r for r in s['regions'] if r['name']=='Abdomen');i=r['grip']['index'];pt=np.array(b.data.vertices[i].co);n=np.array(b.data.vertices[i].normal);n/=np.linalg.norm(n);v=np.array([b.data.vertices[j].co[:] for j in ids]);j=np.argmin(v@n);print('point',pt,n,v[j]);orig=v[j].copy()
def xyz(on):
 mod.show_viewport=on;b.update_tag();bpy.context.view_layer.update();m=b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;a=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
base=xyz(False);assert np.max(abs(base-xyz(True)))<1e-6
for dist in [.05,-.004,-.008,.05]:
 for k,a in zip(ids,v):test.data[k].co=tuple(a+pt+n*dist-orig)
 a=xyz(False);z=xyz(True);peak=np.linalg.norm(z[i]-a[i]);print(dist,peak,np.linalg.norm((z-a)[r['w'][::2]],axis=1).max());assert peak<1e-6 if dist>0 else peak>1e-5
