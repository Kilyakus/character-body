import bpy,json,sys,math
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);b=bpy.data.objects['Body'];r=b.find_armature();spec=json.loads(b['PhysicsSchema'])['contact']['springRig'];keys=b.data.shape_keys.key_blocks
for name,s in spec['correctives'].items():
 bone=r.pose.bones[name];bone.rotation_mode='XYZ';key=keys['Corrective.'+name];sign=-1 if name.startswith('Upper_leg') else s.get('sign',1);d=s['data'];err=max(abs(key.data[d[j]].co[k]-keys[0].data[d[j]].co[k]-d[j+1+k])for j in range(0,len(d),4)for k in range(3));print(name,err);assert err<1e-6
 for a,expected in [(0,0),(-.45,0),((s['start']+s['peak'])/2,.5),(s['peak'],1),(0,0)]:
  bone.rotation_euler[2 if name.startswith('Lower_arm') else 0]=a*sign;r.update_tag();bpy.context.view_layer.update();print(round(key.value,5),end=' ');assert abs(key.value-expected)<.001
 print()
