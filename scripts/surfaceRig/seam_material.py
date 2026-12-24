"""Blender-only attachment shading. No changes to geometry, morphs or Studio data."""
import bpy,numpy as np, re
D=bpy.data

def solid(o,t,uv,w):
 # Rasterize the UV correspondence into a separate Workbench atlas, in linear light.
 node=t.nodes['Image Texture'];dst=D.images.get('SeamSolid.png')
 if dst and dst.packed_file:
  node.image=dst;t.nodes.active=node;return
 src=D.images['Dick'];src.use_fake_user=True
 def pixels(im):
  W,H=im.size;assert W and H
  a=np.empty(W*H*4,'f');im.pixels.foreach_get(a);return a.reshape(H,W,4)
 img=pixels(src);skin=pixels(D.images['Preview011.png']);H,W=img.shape[:2];mesh=o.data;mesh.calc_loop_triangles();layer=mesh.uv_layers['UVMap'].data
 weights=np.zeros((H,W),'f');paint=np.zeros_like(img);protected=np.zeros_like(weights,bool)
 for tri in mesh.loop_triangles:
  ids=list(tri.vertices);xy=np.array([layer[i].uv[:] for i in tri.loops])*[W,H]-.5
  A=np.vstack((xy.T,np.ones(3)))
  if abs(np.linalg.det(A))<1e-7:continue
  x,y=np.maximum(0,np.floor(xy.min(0)).astype(int));X,Y=np.minimum([W,H],np.ceil(xy.max(0)).astype(int)+1)
  if X<=x or Y<=y:continue
  j,i=np.mgrid[y:Y,x:X].reshape(2,-1);b=np.linalg.inv(A)@np.array([i,j,np.ones_like(i)]);ok=b.min(0)>=-1e-6;i=i[ok];j=j[ok];b=b[:,ok]
  if not w[ids].any():protected[j,i]=True;continue
  a=w[ids]@b;xy=(uv[ids,:2].T@b)*np.array(skin.shape[:2][::-1])[:,None]-.5;u,v=np.floor(xy).astype(int);s,r=(xy-[u,v])[:,:,None];color=(1-r)*((1-s)*skin[v,u]+s*skin[v,u+1])+r*((1-s)*skin[v+1,u]+s*skin[v+1,u+1]);weights[j,i]=a*a*(3-2*a);paint[j,i]=color
 for _ in range(3):
  prev=weights.copy()
  for axis in [0,1]:
   for shift in [-1,1]:
    a=np.roll(prev,shift,axis);mask=(prev==0)&(a>weights)&~protected
    j,i=np.where(mask);weights[j,i]=a[j,i];paint[j,i]=paint[(j-(axis==0)*shift)%H,(i-(axis==1)*shift)%W]
 weights[protected]=0;assert (weights>.5).sum()>20
 img[:,:,:3]+=(paint[:,:,:3]-img[:,:,:3])*weights[:,:,None];print('Solid seam pixels',np.count_nonzero(weights))
 dst=D.images.new('SeamSolid.png',W,H,alpha=True);dst.colorspace_settings.name='sRGB';dst.pixels.foreach_set(img.ravel());dst.update();dst.filepath_raw=src.filepath.rsplit('/',1)[0]+'/SeamSolid.png';dst.file_format='PNG';dst.pack();node.image=dst;t.nodes.active=node

def apply():
 o=D.objects['Dick'];mesh=o.data;mat=mesh.materials[0];t=mat.node_tree;g=D.objects['Body'].data.materials[0].node_tree
 uv=np.array([v.vector[:] for v in mesh.attributes['Bind.UV'].data]);w=np.array([v.value for v in mesh.attributes['Bind.Blend'].data]);faces=[list(f.vertices)for f in mesh.polygons if w[list(f.vertices)].any()];ids=np.unique(sum(faces,[]));valid=ids[uv[ids,0]>0];pos=np.array([v.co[:] for v in mesh.vertices]);missing=ids[uv[ids,0]==0]
 for i in missing:
  local=np.intersect1d(valid,sum([f for f in faces if i in f],[]));assert len(local);uv[i]=np.average(uv[local],axis=0,weights=1/np.maximum(1e-7,np.linalg.norm(pos[local]-pos[i],axis=1)));mesh.attributes['Bind.UV'].data[int(i)].vector=uv[i]
 print('seam faces / repaired UV',len(faces),len(missing));assert np.all((uv[ids,:2]>[.44,.38])&(uv[ids,:2]<[.56,.48]))
 bs=t.nodes['Principled BSDF'];skin=g.nodes.get('Anatomia Skin');ref=(skin.node_tree if skin else g).nodes['Principled BSDF']
 for name in ['Roughness','Specular IOR Level','IOR','Subsurface Weight']:
  bs.inputs[name].default_value=ref.inputs[name].default_value
 mat.surface_render_method='BLENDED';mat.use_transparency_overlap=False
 solid(o,t,uv,w)
 # Recreate the actual body albedo graph, including live colour and shape drivers.
 group=t.nodes.get('SeamSkin')
 if group:t.nodes.remove(group)
 for name in ['Mix (Legacy).002','Image Texture.003']:
  n=t.nodes.get(name)
  if n and n.label in ['Skin · tone','Body · mapped skin']:
   if n.type=='MIX_RGB':n.inputs[2].driver_remove('default_value')
   t.nodes.remove(n)
 tree=D.node_groups.new('Seam · Body Albedo','ShaderNodeTree');tree.interface.new_socket(name='UV',in_out='INPUT',socket_type='NodeSocketVector');tree.interface.new_socket(name='Skin',in_out='OUTPUT',socket_type='NodeSocketColor');start=tree.nodes.new('NodeGroupInput');end=tree.nodes.new('NodeGroupOutput');start.location=(-2200,0);end.location=(3200,0);copied={}
 def clone(src):
  if src.name in copied:return copied[src.name]
  n=tree.nodes.new(src.bl_idname);n.name=src.name;n.location=src.location;n.label=src.label;copied[src.name]=n
  for k in ['operation','mode','blend_type','use_clamp','use_alpha','image','interpolation','extension','projection','projection_blend']:
   if hasattr(src,k):setattr(n,k,getattr(src,k))
  for a,b in [(src.inputs,n.inputs),(src.outputs,n.outputs)]:
   for x,y in zip(a,b):
    if hasattr(x,'default_value'):y.default_value=x.default_value
  for i,sock in enumerate(src.inputs):
   if sock.is_linked:
    l=sock.links[0];up=clone(l.from_node);tree.links.new(up.outputs[list(l.from_node.outputs).index(l.from_socket)],n.inputs[i])
  if src.type=='TEX_IMAGE' and not src.inputs[0].is_linked:tree.links.new(start.outputs[0],n.inputs[0])
  return n
 last=g.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node;tree.links.new(clone(last).outputs[0],end.inputs[0]);
 for f in g.animation_data.drivers:
  if f.data_path.split('"')[1] in copied:
   assert tree.path_resolve(f.data_path) is not None;tree.animation_data_create().drivers.from_existing(src_driver=f)
 group=t.nodes.new('ShaderNodeGroup');group.name='SeamSkin';group.node_tree=tree;group.label='Кожа тела · стык';group.location=t.nodes['Attribute'].location.copy();group.location.x+=230;t.links.new(t.nodes['Attribute'].outputs['Vector'],group.inputs[0]);t.links.new(group.outputs[0],t.nodes['Mix (Legacy).001'].inputs[2]);t.nodes.active=t.nodes['Image Texture'];print('skin',len(copied),len(tree.animation_data.drivers),bs.inputs['Roughness'].default_value)
if __name__=='__main__':
 import sys,os
 p=os.path.abspath(sys.argv[1]);bpy.ops.wm.open_mainfile(filepath=p,use_scripts=False);apply();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=p,compress=True)
