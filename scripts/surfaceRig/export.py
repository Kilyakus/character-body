"""Export the editable mesh and native shape keys, plus the live binding schema."""
import bpy,sys,functools,json
from pathlib import Path
import io_scene_fbx.export_fbx_bin as exporter
exporter.cache=functools.lru_cache(maxsize=4)
src,out=map(Path,sys.argv[-2:]);src=src.resolve();out=out.resolve();out.parent.mkdir(parents=True,exist_ok=True);D=bpy.data
bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False);b=D.objects['Body'];a=D.objects.get('ModuleRig');d=json.loads(b['BodySchema']);assert len(d['surfaceRig']['allowed'])==136
for obj in bpy.context.scene.objects:
 obj.hide_set(False)
 for name in ['hide_render','hide_viewport']:obj.driver_remove(name);setattr(obj,name,False)
bpy.context.view_layer.update()
if a:
 w=a.matrix_world.copy();a.parent=None;a.matrix_world=w;bpy.context.view_layer.update()
for slot,file in ([(0,'Preview011.png')] if a else [(0,'Preview011.png'),(1,'Preview.png'),(2,'Face Overlays.png')]):
 mat=b.data.materials[slot];tree=mat.node_tree;tree.nodes.clear();im=tree.nodes.new('ShaderNodeTexImage');im.image=next(i for i in D.images if Path(i.filepath).name==file);bs=tree.nodes.new('ShaderNodeBsdfPrincipled');output=tree.nodes.new('ShaderNodeOutputMaterial');bs.inputs['Roughness'].default_value=.59;bs.inputs['Specular IOR Level'].default_value=.24;tree.links.new(im.outputs[0],bs.inputs[0]);tree.links.new(bs.outputs[0],output.inputs[0]);
 if slot==2:tree.links.new(im.outputs['Alpha'],bs.inputs['Alpha'])
# Blender procedural materials are not portable FBX shaders. Keep all color layers and supply a PBR fallback.
o=D.objects['Dick'];t=o.data.materials[0].node_tree;bs=t.nodes['Principled BSDF'];print('maps',[(n.image.name,n.image.filepath)for n in t.nodes if n.type=='TEX_IMAGE' and n.image]);bs.inputs[0].default_value=(*b['Цвет · Кожа'],1)
bpy.ops.export_scene.fbx(filepath=str(out),use_custom_props=True,bake_anim=False,use_mesh_modifiers=False,path_mode='RELATIVE',object_types={'ARMATURE','MESH'},add_leaf_bones=False,use_visible=False,colors_type='LINEAR')
