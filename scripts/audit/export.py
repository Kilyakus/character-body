import bpy,sys,json
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-2]).resolve()),use_scripts=False)
b=bpy.data.objects['Body'];m=b.data;m.calc_loop_triangles();c=json.loads(b['PhysicsSchema'])['contact'];assert c['springRig']['count']==len(m.vertices)
Path(sys.argv[-1]).write_text(json.dumps([c['springRig'],c['handIK'],[x for v in m.vertices for x in v.co],[list(e.vertices) for e in m.edges],[list(t.vertices) for t in m.loop_triangles]]))
