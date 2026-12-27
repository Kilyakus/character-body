"""Exercise driver endpoints and a non-persistent artist edit in memory."""
import sys,bpy,json
from pathlib import Path
from interaction import sync
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False)
b=bpy.data.objects['Body'];r=b.find_armature()
def read():return json.loads(b['BodySchema'])['physics']['contact']['interaction']
assert not sync(b)
config=read();assert config==json.loads(b['PhysicsSchema'])['contact']['interaction']
assert len(config['back']['w'])>200 and sum(map(len,config['hands'].values()))==30
for value in [0,.5,1]:
 b['Эрекция']=value;b.update_tag();bpy.context.view_layer.update()
 prop=b.evaluated_get(bpy.context.evaluated_depsgraph_get())
 for field in ['compliance','limit','travel','barrier','transfer']:
  lo,hi=(b['Kinetica.Breast.compliance'],b['Kinetica.Palm.compliance']) if field=='compliance' else config['module'][field]
  result=prop['Kinetica.Evaluated.'+field];print(value,field,result)
  assert abs(result-(lo+(hi-lo)*value))<1e-6
bone=r.pose.bones['Index Intermediate_L'];bone['Rephlexia.curl']=.93
b['Kinetica.Back.limit']=.012
index=config['back']['w'][0];b.vertex_groups['Soft.Back'].add([index],.42,'REPLACE')
assert sync(b);edited=read();assert edited['hands']['left'][4]['curl']==.93 and edited['back']['limit']==.012 and abs(edited['back']['w'][1]-.42)<1e-6
assert edited['hands']['right']==config['hands']['right'];print('PASS interaction profile, hand edit and Weight Paint')
