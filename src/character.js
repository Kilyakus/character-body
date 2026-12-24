import {BODY_PLUGIN_ID, BODY_BONE_MAP, BODY_BONE_PARTS, buildBodyModel} from './index.js';
export default Object.freeze({
  id:BODY_PLUGIN_ID, name:'Body', kind:'character', default:false, playable:true,
  model:{source:'fbx:character-body',scaleFactor:1,async build(options){
    const result=await buildBodyModel(options);
    return result.group;
  }},
  rig:{boneMap:BODY_BONE_MAP,boneParts:BODY_BONE_PARTS,preserveFineBones:true},
});
