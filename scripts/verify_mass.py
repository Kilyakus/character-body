import bpy,json,sys
from pathlib import Path
src=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False);b=bpy.data.objects['Body'];r=b.find_armature();m=json.loads(b['MassSchema']);print('DEFAULTS',m['defaults']);assert m==json.loads(b['PhysicsSchema'])['mass'];print('MASS_DRIVERS',len(m['segments']))
def test():
 bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();ev=b.evaluated_get(deps);tot={'head':0,'body':0}
 for row in m['segments']:
  arm=bpy.data.objects[row['rig']].evaluated_get(deps);kg=arm.pose.bones[row['bone']]['Вес кости'];assert kg>=0;tot[row['group']]+=kg
 for name,v in [('Вес головы',tot['head']),('Вес тела',tot['body']),('Вес персонажа',sum(tot.values()))]:
  if name in b:assert abs(ev[name]-v)<1e-4,(name,v,ev[name])
 print('MASS',tot,sum(tot.values()));return tot
base=test()
for obj,key,group in [(r,'Рост','body'),(b,'Ширина лица','head'),(b,'Модуль','body')]:
 if key not in obj:continue
 v=obj[key];obj[key]=(not v) if key=='Модуль' else v+(.3 if obj==b else 5);obj.update_tag();assert test()[group]!=base[group];obj[key]=v;obj.update_tag();bpy.context.view_layer.update()
if 'BodySchema' in b:
 keys=b.data.shape_keys
 for name in ['Размер груди','Беременность']:
  k=keys.key_blocks[name];v=k.value;k.value=.8 if v<.7 else .2;keys.update_tag();assert test()['body']!=base['body'];k.value=v;keys.update_tag()
print('PASS mass')
