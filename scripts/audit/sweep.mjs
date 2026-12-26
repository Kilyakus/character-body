import {readFileSync} from 'node:fs';import {pathToFileURL} from 'node:url';import assert from 'node:assert/strict';const {springPose}=await import(pathToFileURL(process.argv[2]));
const [rig,arms,p,E,T]=JSON.parse(readFileSync(process.argv[3]));const plain={...rig,correctives:null};assert.equal(Object.keys(rig.correctives).length,10);
const run=(r,d)=>{const q=p.slice();springPose(q,r,d);return q};assert.deepEqual(run(rig,{}),p);
for(const name of Object.keys(rig.correctives)){if(!name.startsWith("Upper_"))continue;
 const hip=name.startsWith('Upper_leg'),s=name.endsWith('L')?1:-1;let last=0;
 for(let i=0;i<=18;i++){
  const t=i*(hip?120:85)/18*Math.PI/180,d={[name]:hip?[0,-.34*Math.sin(t),.34*(1-Math.cos(t))]:[s*.229*(Math.cos(t)-1),0,.229*Math.sin(t)]};const q=run(rig,d),base=run(plain,d);let peak=0;
  for(let j=0;j<q.length;j+=3)peak=Math.max(peak,Math.hypot(q[j]-base[j],q[j+1]-base[j+1],q[j+2]-base[j+2]));
  assert(peak<=(hip?.01201:.00801));assert(peak>=last-.00001);if(i<=2)assert(peak===0);last=peak
 }
 assert(last>.001);console.log(name,'max mm',last*1000)
}
