import {createBodyModelBuilder} from './model.js';
import {BODY_BONE_MAP, BODY_BONE_PARTS, buildBodyBindings, BodyPartForBone} from './bindings.js';
export * from './bindings.js';
export * from './assets.js';
export {createBodyModelBuilder};
export const BODY_PLUGIN_ID='character-body', BODY_VERSION='1.53.0';
export function createBody({THREE, FBXLoader, ...defaults}={}) {
  const build=options=>createBodyModelBuilder(THREE,FBXLoader)({...defaults,...options});
  return Object.freeze({id:BODY_PLUGIN_ID,version:BODY_VERSION,build,
    async buildGroup(options){return (await build(options)).group;},
    boneMap:BODY_BONE_MAP,boneParts:BODY_BONE_PARTS,bindings:buildBodyBindings,partForBone:BodyPartForBone});
}
export function buildBodyModel(options) { return createBody(options).build(); }
export default Object.freeze({id:BODY_PLUGIN_ID,version:BODY_VERSION,create:createBody,build:buildBodyModel});
export {massReport} from './mass.js';
