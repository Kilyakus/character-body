export function shortPose(length,pose,[range,limit,minimum]){
 if(length>=range||pose>=limit)return [length,pose];
 const t=pose/limit,fade=(1-t)**2*(1+2*t),w=(1-length/range)**2;
 return [length+minimum*w*fade,pose+(limit-pose)*w];
}
// Local inertial deflection per segment. Independent of rendering and contact projection.
export function pelvicResponse(cfg,count){
 const links=Array.from({length:count},()=>({x:[0,0,0],v:[0,0,0]}));
 function reset(){for(const q of links){q.x.fill(0);q.v.fill(0)}}
 function advance(dt,left,right,stiff){
  if(!left||!right){reset();return}
  for(let j=0;j<count;j++){
   const q=links[j],w=cfg.rate+cfg.rateGain*stiff-j*(cfg.falloff-stiff),z=cfg.damping+cfg.dampingGain*stiff;
   const d=w*z,f=w*Math.sqrt(1-z*z),c=Math.cos(f*dt),s=Math.sin(f*dt)/f,k=Math.exp(-d*dt);
   for(let i=0;i<3;i++){
    const a=(left[i]+right[i])*.5;
    const target=-(cfg.travel-cfg.stiffGain*stiff)*(1+cfg.tipGain*j)*Math.tanh(a/cfg.scale);
    const x=q.x[i]-target,v=q.v[i];
    q.x[i]=target+k*((c+d*s)*x+s*v);q.v[i]=k*((c-d*s)*v-w*w*s*x);
   }
  }
 }
 return {links,reset,advance};
}
function hang67(a,pose,t,l,data,restTilt,tiltLinks){let g=data.grab76.find(x=>x.root),profile=pose.contact67;if(!g||!profile||!t)return;let angle=0;for(let i=1;i<profile.length;i++){let [x,y]=profile[i-1],[u,v]=profile[i];if(l<=u){angle=y+(v-y)*(l-x)/(u-x);break}}
 angle=(angle-.8981408364*restTilt)*t;
 const n=tiltLinks.length,band=data.physics?.tiltResponse?.blend||.07;
 if(!angle&&!tiltLinks.some(q=>q.angle!==restTilt||q.side))return;
 let x=0,y=0,z=0;for(let j of g.root){x+=a[j*3]/g.root.length;y+=a[j*3+1]/g.root.length;z+=a[j*3+2]/g.root.length}
 const dx=a[3*g.tip]-x,dy=a[3*g.tip+1]-y,dz=a[3*g.tip+2]-z,den=dx*dx+dy*dy+dz*dz||1;
 for(let j=0;j<g.w.length;j+=2){
  const i=g.w[j]*3,weight=g.w[j+1];let u=a[i+1]-y,v=a[i+2]-z;
  let lateral=a[i]-x;const along=(lateral*dx+u*dy+v*dz)/den;
  for(let k=n-1;k>=0;k--){
   const f=k/n,r=Math.max(0,Math.min(1,(along-f+band)/(2*band))),mix=k?r*r*r*(r*(6*r-15)+10):1;
   const h=((k?tiltLinks[k-1].side:0)-tiltLinks[k].side)*t*weight*mix;
   if(!h)continue;
   const c=Math.cos(h),s=Math.sin(h),du=lateral-dx*f,dv=v-dz*f;lateral=dx*f+c*du+s*dv;v=dz*f-s*du+c*dv;
  }
  a[i]=x+lateral;
  for(let k=n-1;k>0;k--){
   const f=k/n,r=Math.max(0,Math.min(1,(along-f+band)/(2*band))),mix=r*r*r*(r*(6*r-15)+10);
   const h=-.8981408364*(tiltLinks[k].angle-tiltLinks[k-1].angle)*t*weight*mix;
   if(!h)continue;
   const c=Math.cos(h),s=Math.sin(h),du=u-dy*f,dv=v-dz*f;u=dy*f+c*du-s*dv;v=dz*f+s*du+c*dv;
  }
  const h=angle*weight,c=Math.cos(h),s=Math.sin(h);a[i+1]=y+c*u-s*v;a[i+2]=z+s*u+c*v
 }}
// Sac.L/R share a single authored support patch. Only the shaft's
// relaxation displacement is masked; size, gravity and hand loads stay live.
function supportMask(data){
 const spec=data.physics.grab.module,patch=new Set(spec.patchFaces.flat()),config=spec.response.support,adj=new Map();
 for(const [i,j] of config.edges){
  if(!adj.has(i))adj.set(i,new Set());if(!adj.has(j))adj.set(j,new Set());
  adj.get(i).add(j);adj.get(j).add(i);
 }
 return {patch,adj,pins:new Set(config.pins),config};
}
function blendSupport(p,rest,support108){
 const {patch,adj,pins,config}=support108;
 // Extend the correction, not the absolute coordinates. Measure distance on
 // the undeformed mesh; preserve both the socket and the far shaft tangent.
 const dist=new Float64Array(p.length/3).fill(Infinity),queue=[...patch],width=config.width;
 for(const i of patch)dist[i]=0;
 const length=(i,j)=>Math.max(.00001,Math.hypot(rest[3*i]-rest[3*j],rest[3*i+1]-rest[3*j+1],rest[3*i+2]-rest[3*j+2]));
 for(let k=0;k<queue.length;k++){const i=queue[k];for(const j of adj.get(i)||[]){
  const d=dist[i]+length(i,j);if(d<width&&d<dist[j]&&!pins.has(j)){dist[j]=d;queue.push(j)}
 }}
 const delta=new Float32Array(p.length),next=new Float32Array(p.length),rows=[];
 for(const i of new Set(queue)){
  const t=dist[i]/width,w=1-t*t*t*(10-15*t+6*t*t);
  for(let k=3*i;k<3*i+3;k++)delta[k]=(rest[k]-p[k])*w;
  if(!patch.has(i))rows.push([3*i,[...adj.get(i)].map(j=>[3*j,1/length(i,j)]),w]);
 }
 // Keep the anatomical contour; relax only the change in displacement.
 for(let pass=0;pass<config.iterations;pass++){
  for(const [i,neighbors,w] of rows)for(let k=1;k<=2;k++){
   let sum=0,total=0;for(const [j,c] of neighbors){sum+=delta[j+k]*c;total+=c}
   next[i+k]=delta[i+k]+config.gain*Math.min(1,config.boundary*w)*(sum/total-delta[i+k]);
  }
  for(const [i] of rows){delta[i+1]=next[i+1];delta[i+2]=next[i+2]}
 }
 for(let i=0;i<p.length;i++)p[i]+=delta[i];
}
export function bindResponse(data){
 const cfg=data.physics.grab.module.response;
 if(cfg?.version!==2)throw Error('Требуется Body 1.27 / Anatomia 0.9.17: response v2');
 const support108=supportMask(data);
 function deform(m,xyz,v,restTilt,tiltLinks){
 const preserve=m.name==='Dick'&&support108&&v['Замок']<2&&v['Эрекция']<1?xyz.slice():null;
 const test=data.lengthTest,pose=test?.pose73;
 if(pose&&m.name==='Dick'&&(test.primary||v[test.toggle])&&v['Замок']<2){
  const x=v[test.value]*(1-(test.contraction||0)*(1-v[pose.value]**(test.ease75?3:1))),lim=t=>Math.max(0,Math.min(1,t)),t=1-v[pose.value],u66=lim((v[test.value]-.1)/.43),h66=pose.hang?1-u66*u66*(3-2*u66):0,mix=lim((x-.2)/.55),g=Math.SQRT2*Math.sin(t*Math.PI/4),s=g*Math.sin((t-1)*Math.PI/4),c=g*Math.cos((t-1)*Math.PI/4);
  if(t>0)for(let k=0,i=0;k<xyz.length;k+=3,i+=2){const y=xyz[k+1]-pose.origin[1],z=xyz[k+2]-pose.origin[2],dy=pose.soft[i]*(1-mix)+pose.long[i]*mix+(h66?pose.hang[i]*h66:0)-z-y,dz=pose.soft[i+1]*(1-mix)+pose.long[i+1]*mix+(h66?pose.hang[i+1]*h66:0)+y-z;xyz[k+1]+=c*dy-s*dz;xyz[k+2]+=s*dy+c*dz}
  if(t>0&&test.relax81){const buf=new Float32Array(xyz.length);for(let j=0;j<8;j++){buf.set(xyz);for(const [i,a,b,w,hp=1] of test.relax81)for(let h=1;h<=2;h++){const k=i*3+h;xyz[k]+=.44*t*w*Math.max(hp,lim((v[test.opening]-.15)/.45))*(buf[a*3+h]+buf[b*3+h]-2*buf[k])}}}
  hang67(xyz,pose,t,v[test.value],data,restTilt,tiltLinks);
 }
 if(preserve)blendSupport(xyz,preserve,support108);
}
 function shape(u,test){const length=test.value,pose=test.pose73.value;[u[length],u[pose]]=shortPose(u[length],u[pose],cfg.short)}
 function supportFace(a,b,c){return support108.patch.has(a)&&support108.patch.has(b)&&support108.patch.has(c)}
 function contactWeight(t){const w=Math.min(1,t*cfg.contactLever);return w**4*(5-4*w)}
 return {pullGain:size=>pullGain(data.physics.breastDynamics?.pull,size),grips:createGrips(data.physics.breastDynamics?.pull),regions:softRegions(data.physics.regions),deform,shape,supportFace,patch:support108.patch,contactWeight,spring:cfg.spring,createMotion:()=>pelvicResponse(cfg.spring,data.physics.grab.module.linkRig.names.length)};
}
// Sparse region solver. Mesh indices, attachment, limits and material response
// are authored on the model. Integrate displacements, never last frame's skin.
// Body-local coordinates: -Y points forward, +Z points up. Scale only
// dynamic offsets, never the shape key or the reference mesh.
export function tissueOffset(r,x,values){
 const d=r.directional;if(!d)return x;
 const p=Math.max(0,Math.min(1,values?.[d.control]??0)),lo=d.minimum;
 const free=lo+(1-lo)*p,press=lo+(1-lo)*(1-p);
 return [x[0]*free,x[1]*(x[1]>0?press:free),x[2]*(x[2]<0?lo:free)];
}
export function softRegions(specs){
 const states=specs.map(r=>({r,x:[0,0,-r.travel],v:[0,0,0],size:0,goal:[0,0,0]}));
 function advance(dt,gravity,pulse,values,sample){let active=false;
  for(const q of states){const {r,x,v,goal}=q,load=sample?.(r.name,gravity),down=load?.down??gravity;
   q.size=values[r.size]||0;const scale=1+r.gain*Math.max(-1,Math.min(1,q.size));
   const rate=r.rate,decay=Math.exp(-rate*dt);
   for(let j=0;j<3;j++)goal[j]=scale*(down[j]*(r.travel+pulse*r.acceleration)-r.acceleration*(load?.local[j]??0));
   const cap=Math.min(1,r.limit/(Math.hypot(...goal)||1));
   for(let j=0;j<3;j++){
    const target=cap*goal[j],err=x[j]-target,step=(v[j]+rate*err)*dt;
    x[j]=target+(err+step)*decay;v[j]=(v[j]-rate*step)*decay;
    if(Math.abs(x[j]-target)+Math.abs(v[j])/rate<1e-7){x[j]=target;v[j]=0}else active=true;
   }
  }return active
 }
 function apply(a,values,wake){for(const q of states){const {r}=q,x=tissueOffset(r,q.x,values);
  if((values[r.size]||0)!==q.size)wake();
  for(let i=0;i<r.w.length;i+=2){const k=r.w[i]*3,w=r.w[i+1];a[k]+=w*x[0];a[k+1]+=w*x[1];a[k+2]+=w*x[2]}
 }}
 return {advance,apply,states};
}
// Local hand constraints use surface distance at pick time, not world-space
// proximity. The rest of the region remains available to gravity and inertia.
export function localGrip(region,p,tri,bary){
 const {radius,core,edges}=region.grip,adj=new Map(),dist=new Map(),queue=[];
 const center=[0,1,2].map(k=>tri.reduce((s,v,i)=>s+p[3*v+k]*bary[i],0));
 for(const [a,b] of edges){
  if(!adj.has(a))adj.set(a,[]);if(!adj.has(b))adj.set(b,[]);
  adj.get(a).push(b);adj.get(b).push(a);
 }
 function relax(v,d){if(d>=radius||d>=(dist.get(v)??Infinity))return;dist.set(v,d);queue.push(v)}
 for(const i of tri)if(adj.has(i))relax(i,Math.hypot(p[3*i]-center[0],p[3*i+1]-center[1],p[3*i+2]-center[2]));
 for(let i=0;i<queue.length;i++){
  const v=queue[i],a=3*v;
  for(const u of adj.get(v)){const b=3*u;relax(u,dist.get(v)+Math.hypot(p[a]-p[b],p[a+1]-p[b+1],p[a+2]-p[b+2]))}
 }
 // A flat core and C2 shoulder avoid a cloth-like cusp. Average across
 // edge directions to soften the diamond pattern of the original quad grid.
 const profile=new Map();for(const [i,d] of dist){const u=Math.max(0,(d-core)/(radius-core));profile.set(i,1-u*u*u*(10-15*u+6*u*u))}
 const pairs=[];for(const [i,w] of profile){const near=adj.get(i),avg=near.reduce((sum,j)=>sum+(profile.get(j)||0),0)/near.length;
  const q=w+.48*w*(1-w)*4*(avg-w);pairs.push(3*i,q*region.weights[i])}
 return pairs;
}
export function pullGain(profile,size=0){
 if(!profile)return 1;
 return profile.minimum+(1-profile.minimum)*Math.min(1,Math.max(0,size/profile.full));
}
export function createGrips(profile){
 let patches=[];
 function begin(hit){const {g,points,tri,bary}=hit;
  // Convert a little of a sliding gesture to normal lift, never amplify
  // a perpendicular pull. Freeze the normal at acquisition, just like the mask.
  const edge=i=>[0,1,2].map(k=>points[3*tri[i]+k]-points[3*tri[0]+k]);
  const [a,b,c]=edge(1),[d,e,f]=edge(2),normal=[b*f-c*e,c*d-a*f,a*e-b*d];
  const {s:sy,c:cy,a:cp,b:sp}=hit.cam,sign=normal[0]*sy*cp-normal[1]*cy*cp+normal[2]*sp<0?-1:1;
  const scale=sign/(Math.hypot(...normal)||1);for(let i=0;i<3;i++)normal[i]*=scale;
  // Split the load rather than adding two full displacements at the tip.
  // Breast bulk uses its own existing layered spring, never a second copy.
  const whole=hit.whole&&g.whole,follow=whole?1:g.follow||0;
  const patch={g,normal,pairs:whole?[]:localGrip(g,points,tri,bary),gain:1-follow,x:[0,0,0],v:[0,0,0]};
  if(!whole)patches.push(patch);
  if(follow&&!g.chest54){const pairs=[];for(let i=0;i<g.w.length;i+=2)pairs.push(3*g.w[i],g.w[i+1]);
   patches.push({g,pairs,gain:follow,leader:patch,normal:whole?[0,0,0]:normal,x:[0,0,0],v:[0,0,0]})}
  return patch}
 function advance(dt,hold){let moving=false;
  patches=patches.filter(q=>{const held=hold?.grip===(q.leader||q),rate=held?(q.leader&&q.gain<1?24:42):q.g.rate,decay=Math.exp(-rate*dt);let active=false;
   let target=hold?.goal,stretch=0,cap=1;
   if(held){const len=Math.hypot(...target),dot=q.normal.reduce((s,n,i)=>s+n*target[i],0);
    stretch=.28*Math.sqrt(Math.max(0,len*len-dot*dot));cap=Math.min(1,q.g.limit/(Math.sqrt(Math.max(0,len*len+stretch*stretch+2*stretch*dot))||1))}
   for(let i=0;i<3;i++){const goal=held?(target[i]+stretch*q.normal[i])*cap*q.gain:0,err=q.x[i]-goal,step=(q.v[i]+rate*err)*dt;
    q.x[i]=goal+(err+step)*decay;q.v[i]=(q.v[i]-rate*step)*decay;
    if(Math.abs(q.x[i]-goal)+Math.abs(q.v[i])/rate>1e-6)active=true;else{q.x[i]=goal;q.v[i]=0}}
   moving||=active;return held||active});return moving}
 function apply(p,values){for(const q of patches){const {pairs}=q,x=tissueOffset(q.g,q.x,values),gain=q.g.chest54?pullGain(profile,values?.["Размер груди"]):1;for(let j=0;j<pairs.length;j+=2){const i=pairs[j],w=pairs[j+1]*gain;p[i]+=x[0]*w;p[i+1]+=x[1]*w;p[i+2]+=x[2]*w}}}
 return {begin,advance,apply,reset(){patches=[]}};
}
