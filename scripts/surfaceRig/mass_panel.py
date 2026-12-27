import bpy
class KINETICA_PT_mass(bpy.types.Panel):
 bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Kinetica';bl_label='Масса · кг'
 def draw(self,context):
  b=bpy.data.objects.get('Body');layout=self.layout
  if not b:return
  def display(owner,key,label):
   if key in owner:
    row=layout.row();row.enabled=False;row.prop(owner,'["'+key+'"]',text=label,slider=True)
  for key in ['Вес персонажа','Вес тела','Вес головы']:display(b,key,key)
  bone=context.active_pose_bone
  if bone:display(bone,'Вес кости','Выбрана · '+bone.name)
  for rig in (b.find_armature(),bpy.data.objects.get('ModuleRig')):
   if not rig:continue
   for p in rig.pose.bones:display(p,'Вес кости',p.name)
  layout.label(text='Расчётная масса, не сила тяжести')
def register():
 old=getattr(bpy.types,'KINETICA_PT_mass',None)
 if old:bpy.utils.unregister_class(old)
 bpy.utils.register_class(KINETICA_PT_mass)
register()
