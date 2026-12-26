import fs from 'node:fs';import {pathToFileURL} from 'node:url';
const {springPose,armChain}=await import(pathToFileURL(process.argv[2]));
const [rig,arms,p,E,T]=JSON.parse(fs.readFileSync(process.argv[3]));
function length(p,a,b){a*=3;b*=3;return Math.hypot(p[a]-p[b],p[a+1]-p[b+1],p[a+2]-p[b+2])}
function area(p,a,b,c){a*=3;b*=3;c*=3;let x=p[b]-p[a],y=p[b+1]-p[a+1],z=p[b+2]-p[a+2],u=p[c]-p[a],v=p[c+1]-p[a+1],w=p[c+2]-p[a+2];return .5*Math.hypot(y*w-z*v,z*u-x*w,x*v-y*u)}
const base=E.map(e=>length(p,...e)),A=T.map(t=>area(p,...t)),rows=[];
function test(key,pose,fn){let q=p.slice();fn(q);if(!q.every(Number.isFinite))throw Error(key);let max=1,min=1,n=0,m=0,peak=[],flat=[],loss=0;
 for(let j=0;j<E.length;j++){if(base[j]<.0005)continue;const [a,b]=E[j],l=length(q,a,b),r=l/base[j];if(r>max){max=r;peak=[a,b]}if(r>2)n++;if(r<.5)loss++}
 for(let j=0;j<T.length;j++){if(A[j]<.0000001)continue;const [a,b,c]=T[j],r=area(q,a,b,c)/A[j];if(r<min){min=r;flat=[a,b,c]}if(r<.25)m++}
 rows.push({key,pose,max,min,n,m,loss,peak,flat})}
for(const row of rig.rows)for(const d of [[.32,0,0],[-.32,0,0],[0,.4,.25],[0,-.4,.25],[0,.1,-.42],[0,-.1,-.42],[0,.22,.64],[0,-.22,.64]])test(row.name,d,q=>springPose(q,rig,{[row.name]:d}));
for(const arm of arms){arm.correctives=rig.correctives;const s=arm.side==='L'?1:-1,A=armChain(p.slice(),arm,null).shoulder;
 for(const x of [-.12,.03,.24])for(const y of [-.23,.12])for(const z of [-.25,0,.25]){let t=[s*x,y,z];test('Reach_'+arm.side,t,q=>armChain(q,arm,A.map((v,i)=>v+t[i])))}
 for(const a of [-70,0,80])for(const b of [-80,0,80])if(a||b)test('Wrist_'+arm.side,[a,b],q=>armChain(q,arm,null,[a,b]))}
console.log(JSON.stringify({vertices:p.length/3,edges:E.length,triangles:T.length,checkedEdges:base.filter(x=>x>=.0005).length,checkedTriangles:A.filter(x=>x>=1e-7).length,rows}))
