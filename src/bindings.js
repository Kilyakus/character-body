export const BODY_BONE_MAP = Object.freeze({
  "root": "Hips",
  "hips": "Hips",
  "spine": "Spine",
  "chest": "Chest",
  "neck": "Neck",
  "head": "Head",
  "lShoulder": "Shoulder_L",
  "lUpperArm": "Upper_arm_L",
  "lLowerArm": "Lower_arm_L",
  "lHand": "Hand_L",
  "lUpperLeg": "Upper_leg_L",
  "lLowerLeg": "lower_leg_L",
  "lFoot": "Foot_L",
  "rShoulder": "Shoulder_R",
  "rUpperArm": "Upper_arm_R",
  "rLowerArm": "Lower_arm_R",
  "rHand": "Hand_R",
  "rUpperLeg": "Upper_leg_R",
  "rLowerLeg": "lower_leg_R",
  "rFoot": "Foot_R"
});
export const BODY_BONE_PARTS = Object.freeze({
  "Hips": "hips",
  "Spine": "spine",
  "Chest": "chest",
  "Neck": "chest",
  "Head": "head",
  "Shoulder_L": "lShoulder",
  "Upper_arm_L": "lArm",
  "Lower_arm_L": "lArm",
  "Hand_L": "lHand",
  "Upper_leg_L": "lLeg",
  "lower_leg_L": "lLeg",
  "Foot_L": "lFoot",
  "Shoulder_R": "rShoulder",
  "Upper_arm_R": "rArm",
  "Lower_arm_R": "rArm",
  "Hand_R": "rHand",
  "Upper_leg_R": "rLeg",
  "lower_leg_R": "rLeg",
  "Foot_R": "rFoot",
  "Breast_L": "chest",
  "Breast_R": "chest",
  "Butt_L": "hips",
  "Butt_R": "hips"
});
export function findBodyBone(skeleton, name) {
  return skeleton?.bones?.find(b => b.name === name) ?? null;
}
export function buildBodyBindings(input) {
  const skeleton = input?.skeleton ?? input;
  const bindings = {}, missingIds = [];
  for (const [key,boneName] of Object.entries(BODY_BONE_MAP)) {
    const bone = findBodyBone(skeleton,boneName);
    bindings[key] = {bone,boneName};
    if (!bone) missingIds.push(key);
  }
  return {bindings, missingIds, missing: missingIds.length};
}
export function BodyPartForBone(bone) {
  for (let node=bone; node; node=node.parent) {
    if (Object.hasOwn(BODY_BONE_PARTS,node.name)) return BODY_BONE_PARTS[node.name];
  }
  return null;
}
