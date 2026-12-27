// MassSchema v1. No driver expressions or executable input are evaluated.
export function massReport(profile,controls={}){
 const m=profile?.mass??profile;
 if(m?.version!==1||!m.segments)throw Error('MassSchema v1 required');
 const v={height:172,build:0,width:0,jaw:0,length:.5,enabled:0,belly:0,size:0,...m.defaults,...controls};
 const scale=(v.height/m.referenceHeightCm)**3;
 if(!Number.isFinite(scale)||scale<=0)throw RangeError('height in cm');
 const out={head:0,body:0,character:0,bones:Object.create(null)};
 for(const {bone,group,kg,rule} of m.segments){
  let value=kg;
  if(rule==='face')value*=Math.max(.5,1+.08*v.width+.025*v.jaw);
  if(rule==='belly')value+=9*Math.max(0,v.belly)**2;
  if(rule==='breast')value*=.18+1.64*Math.max(0,v.size)**2;
  if(rule==='module')value*=Number(v.enabled)*(.55+.9*v.length);
  value*=scale*(group==='body'?1+.1*v.build:1);
  if(!Number.isFinite(value)||value<0||bone in out.bones)throw Error('Invalid mass: '+bone);
  out.bones[bone]=value;out[group]+=value;
 }
 out.character=out.head+out.body;return out;
}
