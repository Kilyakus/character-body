"""Publish and validate an engine-neutral profile from the saved Blender and FBX pair."""
from pathlib import Path
import bpy,sys,json,hashlib,numpy as np
from io_scene_fbx import parse_fbx
src,file=map(lambda x:Path(x).resolve(),sys.argv[-2:]);bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
b=bpy.data.objects['Body'];profile=json.loads(b['AnatomyProfile']);keys=b.data.shape_keys.key_blocks
f,_=parse_fbx.parse(str(file));objects=next(i for i in f.elems if i.id==b'Objects').elems
shapes={i.props[1].split(b'\0')[0].decode():i for i in objects if i.id==b'Geometry' and i.props[2]==b'Shape'}
props={p.props[0]:p.props[-1] for obj in objects if obj.id==b'Model' for group in obj.elems if group.id==b'Properties70' for p in group.elems if p.id==b'P'}
assert json.loads(props[b'AnatomyProfile'])==profile==json.loads(props[b'BodySchema'])['physics']['contact']['springRig']['anatomy']
labels=[k['name'] for k in profile['keys']]+['Corrective.'+name for name in profile['preexisting']];errors=[]
for key in labels:
 d={c.id:c.props[0] for c in shapes[key].elems if c.props};ids=np.array(d[b'Indexes']);delta=np.asarray(d[b'Vertices']).reshape(-1,3)
 expected=np.array([np.array(keys[key].data[i].co)-np.array(keys[0].data[i].co) for i in ids]);errors.append(abs(expected-delta).max());assert len(ids)>1 and errors[-1]<1e-6,(key,errors[-1])
print('FBX checked',len(labels),'max delta error',max(errors))
profile['fbxSHA256']=hashlib.sha256(file.read_bytes()).hexdigest();profile['drivers']={}
for fc in b.data.shape_keys.animation_data.drivers:
 if not any('"'+key+'"' in fc.data_path for key in labels):continue
 dr=fc.driver;profile['drivers'][fc.data_path.split('"')[1]]=dict(expression=dr.expression,inputs={v.name:[v.targets[0].bone_target,v.targets[0].transform_type,v.targets[0].rotation_mode,v.targets[0].transform_space] for v in dr.variables})
assert len(profile['drivers'])==len(labels)
physics=json.loads(b['PhysicsSchema']);profile['materials']=physics['contact']['materials'];profile['maskWeights']={}
for name in profile['groups']:
 g=b.vertex_groups[name].index;profile['maskWeights'][name]=[a for v in b.data.vertices for w in v.groups if w.group==g and w.weight>0 for a in (v.index,round(w.weight,7))]
profile['joints']=physics['contact']['springRig']['limits'];profile['topology']={'mesh':'Body','vertices':len(b.data.vertices),'indices':'original control points before UV splits'}
profile.update(mass=physics['mass'],grip=physics['contact']['grip'])
for key in [b'PhysicsSchema',b'BodySchema']:
 cfg=json.loads(props[key]);cfg=cfg.get('physics',cfg);assert cfg['mass']==profile['mass'] and cfg['contact']['grip']==profile['grip']
interaction=physics['contact']['interaction']
assert interaction==json.loads(props[b'BodySchema'])['physics']['contact']['interaction']==json.loads(props[b'PhysicsSchema'])['contact']['interaction']
profile.update(interaction=interaction,friction=physics['contact']['friction'],chainDamping=physics['chains'][0]['damping'],chainInertia=physics['grab']['module']['passive']['acceleration'])
for row in physics['regions']:profile['maskWeights']['Soft.'+row['name']]=row['w']
file.with_suffix('.anatomy.json').write_text(json.dumps(profile,ensure_ascii=False,separators=(',',':')))
