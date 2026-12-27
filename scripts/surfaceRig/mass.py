"""Disjoint segment estimates. Driver inputs use model-space controls, not the animated pose."""
import bpy,json,os,sys,gc,ctypes
from pathlib import Path
face={'Head':4.04,'Eye_L':.008,'Eye_R':.008,'Tongue':.042,'Tongue1':.028}
def segment(n,hasFace):
 if hasFace and (n in face or n.startswith(('Cheek','Ear_'))):
  return 'head',face.get(n,0 if 'Root' in n else .006 if n.startswith('Ear') else .075),'face'
 if n.startswith(('DICK','Kinetica.Link')):return 'body',.028 if n.startswith('Kinetica.Link') else 0,'module'
 if n.startswith('Breast'):return 'body',0 if 'Root' in n else .105,'breast'
 if n.startswith('Butt'):return 'body',0 if 'Root' in n or 'PB' in n else .32,'base'
 if ' Proximal' in n or ' Intermediate' in n or ' Distal' in n:return 'body',(.013 if ' Proximal' in n else .007 if ' Intermediate' in n else .005),'base'
 name=n[:-2] if n.endswith(('_L','_R')) else n
 masses={'Hips':8.3,'Chest':11.4,'Spine':6.2,'Neck':1.05,'Shoulder':.42,'Upper_arm':1.72,'Lower_arm':.98,'Hand':.245,'Upper_leg':6.25,'lower_leg':2.9,'Foot':.79,'Toe':.095}
 return 'body',masses.get(name,0),'belly' if name=='Spine' else 'base'
def put(owner,k,v,maxv):
 owner[k]=float(v);owner.id_properties_ui(k).update(min=0.,max=maxv,precision=4,description='Расчётная масса, кг. Управляется драйвером')
 return '["'+k+'"]'
def bind(owner,k,v,inputs,expr=None,maxv=40.):
 path=put(owner,k,v,maxv);owner.driver_remove(path);d=owner.driver_add(path).driver;d.type='SCRIPTED' if expr else 'SUM'
 for name,obj,attr in inputs:
  var=d.variables.new();var.type='SINGLE_PROP';var.name=name;t=var.targets[0];t.id_type='KEY' if isinstance(obj,bpy.types.Key) else 'OBJECT';t.id=obj;t.data_path=attr
 if expr:d.expression=expr
 return owner.id_data,owner.path_from_id(path) if isinstance(owner,bpy.types.PoseBone) else path
def install(b):
 rig=b.find_armature();hasBody='BodySchema' in b;hasFace='FaceSchema' in b;rows=[];groups={'head':[],'body':[]};params={}
 def control(name,obj,path):params[name]=(name,obj,path)
 if hasBody:
  control('height',rig,'["Рост"]');control('build',rig,'["Мужественность"]');control('size',b.data.shape_keys,'key_blocks["Размер груди"].value');control('belly',b.data.shape_keys,'key_blocks["Беременность"].value');control('length',b,'["Длина"]');control('enabled',b,'["Модуль"]')
 if hasFace:control('width',b,'["Ширина лица"]');control('jaw',b,'["Ширина челюсти"]')
 defaults={k:float(o.path_resolve(path)) for k,(_,o,path) in params.items()}
 for arm in [rig,bpy.data.objects.get('ModuleRig')]:
  if not arm:continue
  for bone in arm.pose.bones:
   group,base,kind=segment(bone.name,hasFace);expr=str(base);names=[]
   if base:
    if kind=='face':expr+='*max(.5,1+.08*width+.025*jaw)';names+=['width','jaw']
    elif kind=='breast':expr+='*(.18+1.64*max(0,size)**2)';names+=['size']
    elif kind=='belly':expr='('+expr+'+9*max(0,belly)**2)';names+=['belly']
    elif kind=='module':expr+='*enabled*(.55+.9*length)';names+=['enabled','length']
    if hasBody:
     expr+='*(height/172)**3';names+=['height']
     if group=='body':expr+='*(1+.1*build)';names+=['build']
   obj,path=bind(bone,'Вес кости',base,[params[n] for n in names],expr)
   groups[group].append(('m'+str(len(rows)),obj,path));rows.append(dict(bone=bone.name,rig=arm.name,group=group,kg=base,rule=kind))
 totals=[]
 for g,k in [('head','Вес головы'),('body','Вес тела')]:
  if groups[g]:totals.append((g,*bind(b,k,0,groups[g],maxv=20. if g=='head' else 220.)))
 if hasBody and hasFace:bind(b,'Вес персонажа',0,totals,maxv=240.)
 for key,v,hi in [('Static',.72,2.),('Sliding',.48,2.),('ForceN',78.,300.),('Torsion',.012,.06)]:
  k='Kinetica.Grip.'+key
  if k not in b:b[k]=v;b.id_properties_ui(k).update(min=0.,max=hi,precision=4)
 profile=dict(version=1,units='kg',referenceHeightCm=172,defaults=defaults,segments=rows,inputs={k:path for k,(_,obj,path) in params.items()},rules={'scale':'(height/172)^3','body':'1+0.1*build','face':'max(0.5,1+0.08*width+0.025*jaw)','breast':'0.18+1.64*size^2','belly':'add 9*belly^2 before scaling','module':'enabled*(0.55+0.9*length)'})
 b['MassSchema']=json.dumps(profile,separators=(',',':'));text=bpy.data.texts.get('Kinetica_Mass.py') or bpy.data.texts.new('Kinetica_Mass.py');text.from_string(Path(__file__).with_name('mass_panel.py').read_text());text.use_fake_user=True;text.use_module=True
 b.update_tag();rig.update_tag();bpy.context.view_layer.update();bpy.context.scene.frame_set(bpy.context.scene.frame_current)
 return profile
def publish(b):
 profile=json.loads(b['MassSchema']);grip={k:float(b['Kinetica.Grip.'+k]) for k in ['Static','Sliding','ForceN','Torsion']};assert 0<=grip['Sliding']<=grip['Static'] and grip['ForceN']>0
 for key in ['PhysicsSchema','BodySchema' if 'BodySchema' in b else 'FaceSchema']:
  s=json.loads(b[key]);p=s if key=='PhysicsSchema' else s['physics'];p['mass']=profile;p['contact']['grip']=grip;b[key]=json.dumps(s,ensure_ascii=False,separators=(',',':'));del s,p
if __name__=='__main__':
 src=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False);b=bpy.data.objects['Body'];profile=install(b);publish(b)
 def check():
  bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();ev=b.evaluated_get(deps);sums={'body':0,'head':0};arms={}
  for row in profile['segments']:
   name=row['rig'];arms.setdefault(name,bpy.data.objects[name].evaluated_get(deps));v=arms[name].pose.bones[row['bone']]['Вес кости'];assert v>=0;sums[row['group']]+=v
  for g,k in [('head','Вес головы'),('body','Вес тела')]:
   if k in ev:assert abs(ev[k]-sums[g])<.0001,(k,ev[k],sums)
  if 'Вес персонажа' in ev:assert abs(ev['Вес персонажа']-sum(sums.values()))<.0001
  print('MASS',len(profile['segments']),sums,flush=True);return sum(sums.values())
 before=check();assert before>1;r=b.find_armature();obj,key=(r,'Рост') if 'Рост' in r else (b,'Ширина лица');old=obj[key];obj[key]=old+(.25 if obj==b else 5);obj.update_tag();assert check()>before;obj[key]=old;obj.update_tag();assert abs(check()-before)<1e-4
 gc.collect()
 if sys.platform=='linux':ctypes.CDLL(None).malloc_trim(0)
 tmp=src.with_name('.mass.blend');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False);os.replace(tmp,src)
