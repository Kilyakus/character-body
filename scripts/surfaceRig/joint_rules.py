"""Synchronize editable pose bone properties with both FBX schemas before assembly."""
def sync(rig,cfg):
 bones=[rig.pose.bones[n] for n in cfg['linkRig']['names']];root=bones[0]
 def prop(b,key,value):
  if key not in b:b[key]=value
  return b[key]
 cfg['limits']=[prop(b,'swing_rad',cfg['rigidLimit'] if not i else .37) for i,b in enumerate(bones)]
 cfg['pivots']=[prop(b,'pivot_fraction',i/len(bones)) for i,b in enumerate(bones)]
 cfg['rigidLimit']=cfg['limits'][0];cfg['ventralLimit']=prop(root,'preferred_rad',cfg['ventralLimit'])
 cfg['direction']=[prop(root,'axis_'+k,v) for k,v in zip('xyz',[-1.,0.,0.])]
 cfg['power']=prop(root,'direction_power',2.);cfg['width']=prop(root,'blend_width',.07)
 for k in ('gain','iterations'):cfg['fold'][k]=prop(root,'fold_'+k,cfg['fold'][k])
 assert abs(sum(x*x for x in cfg['direction'])-1)<1e-6 and 0<cfg['width']<=1 and cfg['power']>0
 assert all(0<=x<=3.141593 for x in cfg['limits']+[cfg['ventralLimit']]) and all(0<=x<=1 for x in cfg['pivots'])
 assert 0<=cfg['fold']['iterations']<=32 and cfg['fold']['gain']>=0
if __name__=='__main__':
 import bpy,json,sys,os
 path=os.path.realpath(sys.argv[-1]);bpy.ops.wm.open_mainfile(filepath=path,use_scripts=False)
 b=bpy.data.objects['Body'];s=json.loads(b['PhysicsSchema']);d=json.loads(b['BodySchema']);sync(bpy.data.objects['ModuleRig'],s['grab']['module']);d['physics']['grab']=s['grab']
 b['PhysicsSchema']=json.dumps(s,separators=(',',':'));b['BodySchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'))
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
