"""Author the clavicle rest pose and transfer superior deltoid support once, in Body.blend."""
from pathlib import Path
import bpy,sys

def smooth(t):
 t=max(0,min(t,1));return t*t*(3-2*t)

def install():
 b=bpy.data.objects['Body'];rig=b.find_armature()
 if rig.data.get('ClavicleBinding',0)>=1:return
 assert rig.name=='BodyRig' and 'FaceSchema' not in b
 bpy.context.view_layer.objects.active=rig;rig.hide_set(False);rig.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT');bones=rig.data.edit_bones
 for s in 'LR':
  c=bones['Shoulder_'+s];a=bones['Upper_arm_'+s];assert a.parent==c
  a.use_connect=True;c.head.z=1.224;c.tail.z=1.2195;a.head=c.tail
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 for s in 'LR':
  arm,clav,chest,twist=[b.vertex_groups[n]for n in ('Upper_arm_'+s,'Shoulder_'+s,'Chest','Upper_arm_Twist_'+s)]
  changed=0
  for v in b.data.vertices:
   x,y,z=v.co;x*=1 if s=='L' else -1
   if not(.046<x<.15 and z>1.221):continue
   w={g.group:g.weight for g in v.groups};blend=smooth((z-1.221)/.023)*smooth((x-.046)/.04)*smooth((.15-x)/.041)
   if w.get(arm.index,0)<=.0001 or w.get(clav.index,0)<=.0001:continue
   moved=0
   for g,share in [(arm,.24),(twist,.24),(chest,.42)]:
    old=w.get(g.index,0);delta=old*blend*share
    if delta:g.add([v.index],old-delta,'REPLACE');moved+=delta
   clav.add([v.index],w[clav.index]+moved,'REPLACE');changed+=1
  print('clavicle',s,changed);assert changed>20
 rig.data['ClavicleBinding']=1
if __name__=='__main__':
 src=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False);install();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(src),compress=True)
