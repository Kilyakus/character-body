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
 return {armEditor,limbs:limbContacts(data),pressureBench,pullGain:size=>pullGain(data.physics.breastDynamics?.pull,size),grips:createGrips(data.physics.breastDynamics?.pull),regions:softRegions(data.physics.regions),deform,shape,supportFace,patch:support108.patch,contactWeight,spring:cfg.spring,createMotion:()=>pelvicResponse(cfg.spring,data.physics.grab.module.linkRig.names.length)};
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
// A finite plane or sphere pressed along the normal of a picked triangle.
// Work only on the connected skin patch. Area weights approximate the volume
// displaced along the probe axis; a bounded rim returns part of it.
export function contactPatch(hit,cfg,plane,radius,view,fixed=false){
 const {g,tri,bary,points:p}=hit,kind=g.chest54?'Breast':g.name.split('.')[0],material=cfg.materials[kind];
 const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),point=i=>[p[3*i],p[3*i+1],p[3*i+2]];
 const origin=[0,1,2].map(k=>tri.reduce((s,v,i)=>s+p[3*v+k]*bary[i],0));
 const [a,b,c]=sub(point(tri[1]),point(tri[0])),[d,e,f]=sub(point(tri[2]),point(tri[0]));
 const axis=[b*f-c*e,c*d-a*f,a*e-b*d],scale=(dot(axis,view)<0?-1:1)/(Math.hypot(...axis)||1),normal=axis.map(x=>x*scale);
 const graph=new Map();for(const [i,j] of g.grip.edges){if(!graph.has(i))graph.set(i,[]);if(!graph.has(j))graph.set(j,[]);graph.get(i).push(j);graph.get(j).push(i)}
 const queue=new Set(fixed?graph.keys():tri),samples=[];
 for(const i of queue){if(!graph.has(i))continue;const v=sub(point(i),origin),z=dot(v,normal),r=Math.sqrt(Math.max(0,dot(v,v)-z*z));if(!fixed&&(r>1.65*radius||Math.abs(z)>.055))continue;
  let area=0;for(const j of graph.get(i)){queue.add(j);const diff=sub(point(j),point(i));area+=dot(diff,diff)}
  if(g.weights[i]>0)samples.push({k:i*3,w:g.weights[i],area:area/graph.get(i).length,r,z,compression:0,rim:0});
 }
 const ease=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)};
 // Limit the compression gradient along actual mesh edges. This prevents
 // the edge of a small, deep stamp from folding a skin triangle over.
 const byIndex=new Map(samples.map(s=>[s.k/3,s])),links=[];
 for(const [i,j] of g.grip.edges){const left=byIndex.get(i),right=byIndex.get(j);if(!left||!right)continue;
  links.push([left,right,.65*Math.hypot(...sub(point(i),point(j)))])}
 let depth=0,velocity=0,peak=0;
 function advance(dt,target){const rate=target>depth?46:material.recovery,err=depth-target,t=(velocity+rate*err)*dt,E=Math.exp(-dt*rate);depth=target+(err+t)*E;velocity=(velocity-rate*t)*E;
  if(Math.abs(depth-target)+Math.abs(velocity)/rate<1e-6){depth=target;velocity=0;return false}return true}
 function apply(out,values,collect){let lost=0,capacity=0;peak=0;
  const gain=kind==='Breast'?pullGain(material.pull,values['Размер груди']):kind==='Abdomen'?1-.9*Math.min(1,Math.max(0,values.Pregnant||0)):1;
  const extent=plane?radius:Math.sqrt(Math.max(0,depth*(2*radius-depth))),width=Math.max(.018,radius*.53);
  for(const s of samples){
   if(fixed){const k=s.k,x=out[k]-origin[0],y=out[k+1]-origin[1],h=out[k+2]-origin[2];s.z=x*normal[0]+y*normal[1]+h*normal[2];s.r=Math.sqrt(Math.max(0,x*x+y*y+h*h-s.z*s.z))}
   const {w,r,z,area}=s,u=r/radius,sag=plane?0:radius*(1-Math.sqrt(Math.max(0,1-u*u)));
   const overlap=Math.min(fixed?cfg.depth:depth,Math.max(0,z+depth-sag))*(fixed?1-ease((z-.042)/.026):1)*(1-ease((u-.8)/.2))*ease((z+.055)/.03);
   s.compression=gain*w*Math.min(material.limit,overlap*material.compliance);
  }
  for(let pass=0;pass<4;pass++)for(const [a,b,max] of links){a.compression=Math.min(a.compression,b.compression+max);b.compression=Math.min(b.compression,a.compression+max)}
  for(const s of samples){const {area,w,r,z}=s;lost+=area*s.compression;peak=Math.max(peak,s.compression);
   const t=(r-extent)/width;s.rim=w*(1-ease((Math.abs(z)-.018)/.029))*ease((t+.12)/.42)*(1-ease((t-.3)/.7))*(1-ease(s.compression/.001));capacity+=s.rim*area;
  }
  const lift=Math.min(peak*.27,material.redistribute*lost/(capacity||1));
  for(const s of samples){const amount=lift*s.rim-s.compression;if(collect){collect(s,amount);continue}for(let j=0;j<3;j++)out[s.k+j]+=amount*normal[j]}
 }
 return {origin,normal,radius,plane,fixed,samples,advance,apply,get peak(){return peak},get depth(){return depth}};
}
// A single rigid disk, anchored on the undeformed contact triangle. Solve
// each candidate against the same pose, never against another zone's output.
export function attachedDisk(h,cfg,radius,view,channels){
 const list=[h.g,...channels.filter(g=>g!==h.g&&g.grip&&g.mesh===h.g.mesh)];
 const patches=list.map(g=>contactPatch({...h,g},cfg,true,radius,view,true));
 const main=patches[0],{origin,normal}=main,{tri,bary}=h;
 const delta=new Float32Array(h.points.length/3|0),touched=[],samples=[];
 let sign=0,peak=0,count=0;
 function anchor(p){const a=3*tri[0],b=3*tri[1],c=3*tri[2];
  for(let k=0;k<3;k++)origin[k]=bary[0]*p[a+k]+bary[1]*p[b+k]+bary[2]*p[c+k];
  const x=p[b]-p[a],y=p[b+1]-p[a+1],z=p[b+2]-p[a+2],u=p[c]-p[a],v=p[c+1]-p[a+1],w=p[c+2]-p[a+2];
  const i=y*w-z*v,j=z*u-x*w,k=x*v-y*u,len=Math.hypot(i,j,k);if(len<1e-10)return;
  if(!sign)sign=i*normal[0]+j*normal[1]+k*normal[2]<0?-1:1;
  normal[0]=sign*i/len;normal[1]=sign*j/len;normal[2]=sign*k/len;
 }
 anchor(h.points);
 function collect(s,amount){const i=s.k/3;if(!amount)return;if(!delta[i])touched.push(i);
  if(!delta[i]||amount<delta[i])delta[i]=amount;
  if(s.compression>.00005)samples.push(s)}
 function apply(p,values){anchor(p);peak=count=0;samples.length=touched.length=0;
  for(const q of patches){let near=false;const reach=(1.65*radius)**2+.07**2;
   for(const {k} of q.samples)if((p[k]-origin[0])**2+(p[k+1]-origin[1])**2+(p[k+2]-origin[2])**2<reach){near=true;break}
   if(!near)continue;
   for(let j=0;j<3;j++){q.origin[j]=origin[j];q.normal[j]=normal[j]}
   q.apply(p,values,collect);if(q.peak>.00005)count++;peak=Math.max(peak,q.peak)
  }
  for(const i of touched){for(let j=0;j<3;j++)p[i*3+j]+=delta[i]*normal[j];delta[i]=0}
 }
 return {origin,normal,plane:true,fixed:true,radius,samples,apply,get peak(){return peak},get count(){return count},get depth(){return main.depth},advance(dt,target){let active=false;for(const q of patches)if(q.advance(dt,target))active=true;return active}};
}
export function pressureBench(canvas,modes,camera,rotate,unroll,tip,refresh,screen){
 const panel=document.createElement('div'),overlay=document.createElement('canvas');
 panel.style.cssText='position:absolute;bottom:4%;left:50%;transform:translateX(-50%);display:none;z-index:8;background:#241d2af5;color:#fff;border-radius:14px;padding:9px 12px;font:12px system-ui;width:min(318px,88%);box-shadow:0 3px 15px #0003';
 panel.innerHTML=`<div style="display:flex;align-items:center;justify-content:space-between"><select aria-label="Форма контакта" style="min-width:0;max-width:46%;background:#483a51;color:white;border-radius:7px;padding:4px"><option>Сфера</option><option>Плоскость</option><option>Закрепить плоскость</option></select><button type="button" role="switch" aria-checked="true" style="display:inline-flex;gap:5px;align-items:center;background:none;border:0;color:white;cursor:pointer;font:12px system-ui;padding:5px 2px;white-space:nowrap"><span aria-hidden="true" style="display:block;width:29px;height:17px;border-radius:12px;position:relative;background:#f694bd"><i style="display:block;border-radius:50%;background:white;width:13px;height:13px;position:absolute;top:2px;left:14px;transition:left .12s"></i></span>Карта давления</button></div><label style="display:flex;gap:8px;align-items:center;margin:6px 0">Радиус<input aria-label="Радиус контакта" type="range" min="25" max="105" step="5" value="55" style="flex:1;width:90px;accent-color:#ffbfda"><span>55 мм</span></label><div style="color:#e4cfe1;text-align:center">Нажмите на тело и тяните вниз</div>`;
 overlay.style.cssText='position:absolute;pointer-events:none;z-index:4;display:none';canvas.parentElement.append(overlay,panel);
 const [shape,slider]=panel.querySelectorAll('select,input'),status=panel.lastElementChild,heat=panel.querySelector('[role=switch]');
 heat.onclick=()=>{const on=heat.getAttribute('aria-checked')!=='true';heat.setAttribute('aria-checked',String(on));heat.firstElementChild.style.background=on?'#f694bd':'#645e70';heat.querySelector('i').style.left=on?'14px':'2px';refresh()};
 slider.oninput=()=>slider.nextElementSibling.textContent=slider.value+' мм';
 let probe=null,enabled=false,shown=false,locked=0;
 const reset=document.createElement('button');reset.type='button';reset.textContent='Снять плоскость';reset.style.cssText='display:none;margin:6px auto 0;padding:4px 10px;border-radius:10px;border:0;color:#40243b;background:#ffd3e6;cursor:pointer';panel.insertBefore(reset,status);
 reset.onclick=()=>{clear();refresh()};shape.onchange=()=>{clear();refresh()};
 function clear(){locked=0;probe=null;slider.disabled=false;reset.style.display='none';overlay.style.display='none';status.textContent=shape.selectedIndex===2?'Коснитесь тела · Тяните вниз и отпустите':'Нажмите на тело и тяните вниз'}
 function show(on){shown=on;panel.style.display=enabled&&shown?'block':'none';clear()}
 function begin(h,cfg,channels){const {s,c,a,b}=h.cam;const fixed=shape.selectedIndex===2;const view=unroll([s*a,-c*a,b]);probe=fixed?attachedDisk(h,cfg,+slider.value/1000,view,channels):contactPatch(h,cfg,shape.selectedIndex!==0,+slider.value/1000,view);locked=h.press=.006;if(fixed){reset.style.display='block';slider.disabled=true}tip.textContent=h.g.label+' · Надавить';return probe}
 function advance(dt,h){if(!probe)return false;if(h?.press!=null)locked=h.press;const active=probe.advance(dt,probe.fixed?locked:h?.press||0);if(!probe.fixed&&!active&&h?.press==null)clear();return active}
 function apply(p,values){if(!probe)return;probe.apply(p,values)}
 function paint(p){if(!probe||!p)return;
  const {origin,normal,radius,depth,peak,plane,samples}=probe,{c,s,a,b,f,X,Y}=camera(),w=canvas.clientWidth,h=canvas.clientHeight;
  if(!w||!h)return;const style=overlay.style;style.display='block';style.left=canvas.offsetLeft+'px';style.top=canvas.offsetTop+'px';style.width=w+'px';style.height=h+'px';
  if(overlay.width!==w*2||overlay.height!==h*2){overlay.width=w*2;overlay.height=h*2}
  const ctx=overlay.getContext('2d');ctx.setTransform(2,0,0,2,0,0);ctx.clearRect(0,0,w,h);
  const pt=[0,0,0];function project(v,k=0){for(let j=0;j<3;j++)pt[j]=v[k+j];rotate(pt);if(screen?.(pt))return [pt[0],pt[1]];return [X+f*(c*pt[0]+s*pt[1]),Y-f*(a*(pt[2]-.686)-b*(s*pt[0]-c*pt[1]))]}
  const [x,y]=project(origin.map((v,j)=>v+normal[j]*((plane?0:radius)-(probe.fixed?depth:peak)))),R=radius*f;
  ctx.beginPath();if(!plane)ctx.arc(x,y,R,0,Math.PI*2);else{const [nx,ny]=project(origin.map((v,j)=>v+normal[j])),[ox,oy]=project(origin);ctx.ellipse(x,y,R,Math.max(1,R*Math.sqrt(Math.max(0,1-((nx-ox)**2+(ny-oy)**2)/(f*f)))),Math.atan2(ny-oy,nx-ox)+Math.PI/2,0,2*Math.PI)}
  ctx.fillStyle='#7edcff26';ctx.fill();ctx.strokeStyle='#a3efff';ctx.lineWidth=1.5;ctx.stroke();
  if(heat.getAttribute('aria-checked')==='true')for(const q of samples){if(q.compression<.00005)continue;const [u,v]=project(p,q.k);ctx.fillStyle=`hsla(${52*(1-q.compression/peak)},100%,57%,.75)`;ctx.beginPath();ctx.arc(u,v,Math.max(1.6,Math.min(6,f*Math.sqrt(q.area)*.6)),0,Math.PI*2);ctx.fill()}
  status.textContent=`Ход ${(depth*1000).toFixed(1)} мм · Вмятие ${(peak*1000).toFixed(1)} мм${probe.fixed?" · Зон: "+probe.count:""}`;
 }
 return {paint,get enabled(){return enabled},choose(i){const repaint=!!probe;enabled=i===2;show(shown);if(repaint)refresh()},show,begin,advance,apply,clear};
}
// One-way contacts on posed skin. BVHs are built lazily and refitted only
// when the limb bounds intersect a compatible deformable region.
// Compile leaf vertex lists once. Keep traversal order and exact bounds;
// one mesh vertex can appear in many faces of the same leaf.
function compileRefit(root,tri){
 const leaves=[],branches=[],indices=[],ends=[];
 function walk(n){if(!n.ids){walk(n.l);walk(n.r);branches.push(n);return}
  const ids=new Set();if(tri){for(const j of n.ids){ids.add(tri[j]);ids.add(tri[j+1]);ids.add(tri[j+2])}}else for(const j of n.ids)ids.add(j);
  for(const i of ids)indices.push(i*3);ends.push(indices.length);leaves.push(n)
 }
 walk(root);const keys=Uint32Array.from(indices),stop=Uint32Array.from(ends);
 return function refit(p){let j=0;
  for(let i=0;i<leaves.length;i++){
   const n=leaves[i];let a=Infinity,b=a,c=a,d=-a,e=d,f=d;
   for(;j<stop[i];j++){const k=keys[j],x=p[k],y=p[k+1],z=p[k+2];if(x<a)a=x;if(y<b)b=y;if(z<c)c=z;if(x>d)d=x;if(y>e)e=y;if(z>f)f=z}
   n.a=a;n.b=b;n.c=c;n.d=d;n.e=e;n.f=f
  }
  for(let i=0;i<branches.length;i++){const n=branches[i],l=n.l,r=n.r;n.a=Math.min(l.a,r.a);n.b=Math.min(l.b,r.b);n.c=Math.min(l.c,r.c);n.d=Math.max(l.d,r.d);n.e=Math.max(l.e,r.e);n.f=Math.max(l.f,r.f)}
 }
}
export function limbContacts(data){
 const cfg=data.physics.contact,spec=cfg?.limbs;if(!spec)return {apply(){}};
 const sources=spec.sources.map(({name,tri})=>({name,leg:name.startsWith('Thigh'),tri,ids:[...new Set(tri)]}));
 const targets=[...(cfg.head||[]),...data.physics.regions,...data.grab76.slice(0,2)].filter(g=>g.grip&&!g.name?.startsWith('Arm')).map(g=>{
  const key=g.chest54?'Breast':g.name.split('.')[0],ids=[],weights=[];
  for(let j=0;j<g.w.length;j+=2)if(g.w[j+1]>0){ids.push(g.w[j]);weights.push(g.w[j+1])}
  const name=g.chest54?'Breast.'+(g.label?.endsWith('Л')?'L':'R'):g.name;
  return {name,key,ids,weights,mask:new Map(ids.map((i,j)=>[i,weights[j]])),tri:[],peers:[],material:cfg.materials[key]}
 });
 const bulk=new Map(),pending=new Map(),soft=new Map(),zones=new Map(targets.map(t=>[t.name,t]));
 for(const [a,b] of spec.pairs||[]){const left=zones.get(a),right=zones.get(b);if(!left||!right)continue;left.peers.push(right);right.peers.push(left)}
 let contactSource,otherWeight,softHits=0,face=null,frame=0;
 const anchors=new Map();
 // Keep the material point of first contact, not the nearest point each
 // frame. Slide the anchor when the tangential load crosses the slip cap.
 const reusableOffsets=[];
 function relative(h,k,j){return h.w[0]*p[h.a+j]+h.w[1]*p[h.b+j]+h.w[2]*p[h.c+j]-p[k+j]}
 function drag(k,shift,hit){const offset=reusableOffsets[k]??=[0,0,0,0];offset[0]=dx*shift;offset[1]=dy*shift;offset[2]=dz*shift;offset[3]=shift;
  if(!cfg.friction||!hit)return offset;
  let prev=anchors.get(k),tx=0,ty=0,tz=0;
  if(prev&&prev.source===hit.source&&prev.frame===frame-1){
   prev.frame=frame;const x=relative(prev,k,0)-prev.x,y=relative(prev,k,1)-prev.y,z=relative(prev,k,2)-prev.z,proj=x*dx+y*dy+z*dz;
   tx=x-proj*dx;ty=y-proj*dy;tz=z-proj*dz;
   const length=Math.hypot(tx,ty,tz),cap=Math.min(cfg.friction.travel,shift*cfg.friction.coefficient),ratio=Math.min(1,cap/(length||1));
   tx*=ratio;ty*=ratio;tz*=ratio;offset[0]+=tx;offset[1]+=ty;offset[2]+=tz;if(length<=cap)return offset
  }
  if(!prev){prev={};anchors.set(k,prev)}
  prev.source=hit.source;prev.a=hit.a;prev.b=hit.b;prev.c=hit.c;prev.w=hit.w;prev.frame=frame;
  prev.x=relative(hit,k,0)-tx;prev.y=relative(hit,k,1)-ty;prev.z=relative(hit,k,2)-tz;return offset
 }
 function normal(i){const ring=adj.get(i),k=3*i,x=p[k],y=p[k+1],z=p[k+2];dx=dy=dz=0;
  for(let m=0;m<ring.length;m+=2){const a=ring[m],b=ring[m+1],ax=p[a]-x,ay=p[a+1]-y,az=p[a+2]-z,bx=p[b]-x,by=p[b+1]-y,bz=p[b+2]-z;dx+=az*by-ay*bz;dy+=ax*bz-az*bx;dz+=ay*bx-ax*by}
  const len=Math.hypot(dx,dy,dz);if(len<1e-10)return false;dx/=len;dy/=len;dz/=len;return true}
 function rim(){
  // Diffuse the measured indentation onto neighbours inside the same mask.
  // Only raise uncompressed vertices; a second contact always takes priority.
  for(const [zone,seeds] of soft){let field=seeds;
   for(let pass=0;pass<3;pass++){const next=new Map();for(const [i,depth] of field){const ring=adj.get(i);let share=depth/(1+ring.length/2);next.set(i,(next.get(i)||0)+share);
    for(let m=0;m<ring.length;m+=2){const j=ring[m]/3;if(zone.mask.has(j))next.set(j,(next.get(j)||0)+share)}}field=next}
   for(const [i,height] of field){const k=i*3;if(pending.has(k)||height<1e-6||!normal(i))continue;const lift=Math.min(.0025,height)*zone.mask.get(i)*zone.gain*zone.material.redistribute;pending.set(k,[-dx*lift,-dy*lift,-dz*lift,0])}
  }soft.clear()
 }
 let p,adj=null,dx,dy,dz,closest,valid,peak=0,hits=0;
 function bounds(q){let a=Infinity,b=a,c=a,d=-a,e=d,f=d;for(const i of q.ids){const k=i*3,x=p[k],y=p[k+1],z=p[k+2];a=Math.min(a,x);b=Math.min(b,y);c=Math.min(c,z);d=Math.max(d,x);e=Math.max(e,y);f=Math.max(f,z)}q.a=a;q.b=b;q.c=c;q.d=d;q.e=e;q.f=f}
 function tree(tri,faces){const q={a:Infinity,b:Infinity,c:Infinity,d:-Infinity,e:-Infinity,f:-Infinity,l:null,r:null,ids:null};if(faces.length<=12){q.ids=faces.flatMap(j=>[tri[j],tri[j+1],tri[j+2]]);return q}
  const mid=faces.length>>1;let best=-1,axis=0;
  for(let i=0;i<3;i++){let lo=Infinity,hi=-Infinity;for(const j of faces){const v=p[3*tri[j]+i];lo=Math.min(lo,v);hi=Math.max(hi,v)}if(hi-lo>best){best=hi-lo;axis=i}}
  faces.sort((a,b)=>p[3*tri[a]+axis]-p[3*tri[b]+axis]);q.l=tree(tri,faces.slice(0,mid));q.r=tree(tri,faces.slice(mid));return q}
 function trace(q,x,y,z){const u=x+dx*closest,v=y+dy*closest,w=z+dz*closest;
  if(Math.max(x,u)<q.a||Math.min(x,u)>q.d||Math.max(y,v)<q.b||Math.min(y,v)>q.e||Math.max(z,w)<q.c||Math.min(z,w)>q.f)return;
  if(!q.ids){trace(q.l,x,y,z);trace(q.r,x,y,z);return}
  const t=q.ids;for(let j=0;j<t.length;j+=3){const a=t[j]*3,b=t[j+1]*3,c=t[j+2]*3,ex=p[b]-p[a],ey=p[b+1]-p[a+1],ez=p[b+2]-p[a+2],fx=p[c]-p[a],fy=p[c+1]-p[a+1],fz=p[c+2]-p[a+2];
   const nx=ey*fz-ez*fy,ny=ez*fx-ex*fz,nz=ex*fy-ey*fx,den=dx*nx+dy*ny+dz*nz;if(Math.abs(den)<1e-12)continue;
   const ax=x-p[a],ay=y-p[a+1],az=z-p[a+2],depth=-(nx*ax+ny*ay+nz*az)/den;if(depth<0||depth>=closest)continue;
   const hx=ay*dz-az*dy,hy=az*dx-ax*dz,hz=ax*dy-ay*dx;
   const r=-(fx*hx+fy*hy+fz*hz)/den,s=(ex*hx+ey*hy+ez*hz)/den;
   if(r< -1e-6||s< -1e-6||r+s>1.000001)continue;
   closest=depth;valid=den>(contactSource.mask?spec.softAlignment:spec.alignment)*Math.hypot(nx,ny,nz);
   if(valid&&cfg.friction)face={source:contactSource,a,b,c,w:[1-r-s,r,s]};
   if(valid&&contactSource.mask){const w=contactSource.mask;otherWeight=(1-r-s)*w.get(t[j])+r*w.get(t[j+1])+s*w.get(t[j+2])}
  }
 }
 function apply(points,tri,values){p=points;frame++;peak=hits=softHits=0;
  if(!adj){adj=new Map();
   for(const t of targets)if(t.peers.length)for(let j=0;j<tri.length;j+=3)if(t.mask.has(tri[j])&&t.mask.has(tri[j+1])&&t.mask.has(tri[j+2]))t.tri.push(tri[j],tri[j+1],tri[j+2]);for(const t of targets)for(const i of t.ids)adj.set(i,[]);
   for(let j=0;j<tri.length;j+=3)for(let k=0;k<3;k++)adj.get(tri[j+k])?.push(3*tri[j+(k+1)%3],3*tri[j+(k+2)%3])}
  for(const s of sources){bounds(s);s.ready=false}
  for(const t of targets){bounds(t);t.ready=false;t.gain=t.key==='Breast'?pullGain(t.material.pull,values['Размер груди']):t.key==='Abdomen'?1-.9*(values.Pregnant||0):1}
  for(const t of targets){const near=sources.concat(t.peers).filter(s=>s.tri.length&&(!s.leg||t.key==='Breast'||(!spec.pairs&&t.key==='Abdomen'))&&s.a<=t.d+spec.reach&&s.d>=t.a-spec.reach&&s.b<=t.e+spec.reach&&s.e>=t.b-spec.reach&&s.c<=t.f+spec.reach&&s.f>=t.c-spec.reach);if(!near.length)continue;
   const mat=t.material,gain=t.gain;
   for(let j=0;j<t.ids.length;j++){const i=t.ids[j],k=3*i,x=p[k],y=p[k+1],z=p[k+2];let amount=0,ready=false,paired=0,hardFace=null,softFace=null;
    for(const s of near){const pad=s.mask?spec.reach:0;if(x<s.a-pad||x>s.d+pad||y<s.b-pad||y>s.e+pad||z<s.c-pad||z>s.f+pad)continue;
     if(!ready){if(!normal(i))break;ready=true}
     if(!s.ready){s.root??=tree(s.tri,Array.from({length:s.tri.length/3},(_,j)=>3*j));s.fit??=compileRefit(s.root);s.fit(p);s.ready=true}
     closest=spec.reach;valid=false;contactSource=s;trace(s.root,x,y,z);
     if(valid&&s.mask){const own=t.weights[j]*gain*mat.compliance,other=otherWeight*s.gain*s.material.compliance;
      const candidate=Math.min(t.weights[j]*gain*mat.limit,closest*own/Math.max(.00001,own+other));if(candidate>paired){paired=candidate;softFace=face}}
     else if(valid&&closest>amount){amount=closest;hardFace=face}
    }
    if(amount>1e-6&&t.key==='Breast'&&spec.spread){if(!bulk.has(t))bulk.set(t,new Set());bulk.get(t).add(i)}
    if(paired>1e-6){if(!soft.has(t))soft.set(t,new Map());soft.get(t).set(i,paired);softHits++}
    if(amount>1e-6||paired>1e-6){const shift=Math.max(paired,t.weights[j]*gain*Math.min(mat.limit,amount*mat.compliance));if((pending.get(k)?.[3]||0)<shift)pending.set(k,drag(k,shift,shift===paired?softFace:hardFace));peak=Math.max(peak,shift)}
   }
  }
  // Spread the contact displacement (including skin drag) to the mobile
  // neighbours. Never add a second load to the central contact vertices.
  for(const [t,ids] of bulk){
   // Compile the mask adjacency once and reuse the two diffusion buffers.
   if(!t.flow){const map=new Map(t.ids.map((id,j)=>[id,j])),links=[],n=t.ids.length;
    for(let j=0;j<n;j++){const ring=adj.get(t.ids[j]),dst=[3*j];for(let k=0;k<ring.length;k+=2){const other=map.get(ring[k]/3);if(other!==undefined)dst.push(3*other)}links.push({dst,w:1/(1+ring.length/2)})}
    t.flow={map,links,a:new Float64Array(3*n),b:new Float64Array(3*n)}}
   const {map,links,a,b}=t.flow;a.fill(0);
   for(const i of ids){const k=3*map.get(i),d=pending.get(3*i);a[k]=d[0];a[k+1]=d[1];a[k+2]=d[2]}
   for(let pass=0;pass<6;pass++){const from=pass%2?b:a,to=pass%2?a:b;to.fill(0);
    for(let j=0;j<links.length;j++){const i=3*j;if(!(from[i]||from[i+1]||from[i+2]))continue;
     const {dst,w}=links[j],x=from[i]*w,y=from[i+1]*w,z=from[i+2]*w;
     for(let u=0;u<dst.length;u++){const k=dst[u];to[k]+=x;to[k+1]+=y;to[k+2]+=z}}}
   for(let j=0;j<t.ids.length;j++){const i=3*j,k=3*t.ids[j];if(!(a[i]||a[i+1]||a[i+2])||pending.has(k))continue;const w=spec.spread*t.weights[j]*t.gain;pending.set(k,[w*a[i],w*a[i+1],w*a[i+2],0])}
  }bulk.clear();
  hits=pending.size;if(softHits)rim();for(const [k,d] of pending){p[k]+=d[0];p[k+1]+=d[1];p[k+2]+=d[2]}pending.clear();for(const [k,h] of anchors)if(h.frame!==frame)anchors.delete(k)
 }
 return {apply,get peak(){return peak},get hits(){return hits},get softHits(){return softHits}};
}
// Two rigid links fitted to the morphed arm. Keep the solver in model space;
// only the interaction handle is projected to the screen.
// The arm socket is part of the torso, so the surface BVH has an opening
// there. Close it with a chest-local clearance cone, not a world-space wall.
function socketDirection(v,side,basis){
 const sign=side==='L'?1:-1,proj=e=>v[0]*e[0]+v[1]*e[1]+v[2]*e[2];
 const out=sign*proj(basis[0]),depth=proj(basis[1]),height=proj(basis[2]);
 // An arm reaching across must clear the rib cage in depth first.
 const tangent=Math.hypot(depth,height),minimum=.15*Math.max(0,-height)-.38*Math.abs(depth)-.28*Math.max(0,height);
 if(out>=minimum&&tangent+out>1e-6)return v;
 if(tangent<1e-6)return basis[1].map(x=>-x);
 const scale=1/Math.hypot(minimum,tangent);
 return basis[0].map((e,k)=>(sign*minimum*e+depth*basis[1][k]+height*basis[2][k])*scale)
}
// Follow the arc of the elbow drag, including the hand carried by it.
// A single straight segment would cut across the chest on a large drag.
function safeArmArc(p,n,axis,t,barrier,ids){
 if(!barrier||!ids?.length)return t;
 const [x,y,z]=axis,[a,b,c]=n.a,steps=Math.ceil(t/.12);
 let prev=barrier.from??=new Float32Array(p.length),next=barrier.to??=new Float32Array(p.length);
 for(const i of ids){const k=i*3;prev[k]=p[k];prev[k+1]=p[k+1];prev[k+2]=p[k+2]}
 for(let j=1;j<=steps;j++){
  const angle=t*j/steps,C=Math.cos(angle),S=Math.sin(angle);
  for(const i of ids){const k=i*3,u=p[k]-a,v=p[k+1]-b,w=p[k+2]-c,h=(x*u+y*v+z*w)*(1-C);
   next[k]=a+C*u+S*(y*w-z*v)+x*h;next[k+1]=b+C*v+S*(z*u-x*w)+y*h;next[k+2]=c+C*w+S*(x*v-y*u)+z*h}
  const hit=barrier.sweep(prev,next,ids);if(hit)return Math.max(0,(j-1+hit.t)*t/steps-.009);
  const tmp=prev;prev=next;next=tmp
 }return t
}
const keyMaps=new WeakMap();
function shapeIndex(shape){let map=keyMaps.get(shape);if(!map){map=new Map();for(let j=0;j<shape.data.length;j+=4)map.set(shape.data[j],j);keyMaps.set(shape,map)}return map}
export function armChain(p,arm,target,angles=[0,0],reference=p){
 const plus=(a,b,s=1)=>a.map((x,i)=>x+s*b[i]),diff=(a,b)=>plus(a,b,-1),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),len=a=>Math.hypot(...a),unit=a=>mul(a,1/(len(a)||1)),cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u];
 const [A,B,C,D]=arm.anchors.map(row=>[0,1,2].map(j=>row.reduce((s,i)=>s+reference[3*i+j],0)/row.length));
 const rad=Math.PI/180,limits=arm.limits||{elbow:145,shoulder:135,bend:65,roll:80};
 const clamp=(a,max)=>Math.max(-max,Math.min(max,a))*rad;
 const tilt=clamp(angles[0],angles[0]<0?(limits.extend??limits.bend):limits.bend),twist=clamp(angles[1],limits.roll);
 if(!target&&!tilt&&!twist)return {wrist:C,elbow:B,shoulder:A,tip:D};
 const u=diff(B,A),v=diff(C,B),l=len(u),r=len(v),to=diff(target||C,A),axis=unit(len(to)<1e-6?u:to);
 const minReach=Math.sqrt(l*l+r*r+2*l*r*Math.cos(limits.elbow*rad));
 const reach=Math.min(l+r-.00001,Math.max(minReach,len(to)));
 // Parallel-transport a relaxed elbow plane from the forward reach.
 // Unlike projecting a fixed pole, this stays defined through a low reach.
 const bend=rotation([0,-1,0],axis)(unit([arm.side==='L'?1.12:-1.12,0,-1]));
 const run=(l*l-r*r+reach*reach)/(2*reach);let E=target?plus(plus(A,axis,run),bend,Math.sqrt(Math.max(0,l*l-run*run))):B,W=target?plus(A,axis,reach):C;
 // If the shoulder leaves its cone, rotate both links together. A wrist
 // clamp alone would shorten the forearm or overflex the elbow.
 const rest=unit(u),swing=unit(diff(E,A)),cos=dot(rest,swing),limit=limits.shoulder*rad;
 if(cos<Math.cos(limit)){
  const side=plus(swing,rest,-cos),tangent=unit(len(side)>.0001?side:cross(rest,[0,0,1]));
  const corrected=plus(mul(rest,Math.cos(limit)),tangent,Math.sin(limit));
  W=plus(A,rotation(swing,corrected)(diff(W,A)));E=plus(A,corrected,l);
 }
 if(target&&arm.chestFrame){const dir=unit(diff(E,A)),safe=socketDirection(dir,arm.side,arm.chestFrame);
  if(safe!==dir){W=plus(A,rotation(dir,safe)(diff(W,A)));E=plus(A,safe,l)}
 }
 function rotation(from,to){const a=unit(from),b=unit(to),d=dot(a,b),k=cross(a,b);if(d<-.99999){const axis=unit(cross(a,Math.abs(a[2])<.8?[0,0,1]:[1,0,0]));return x=>plus(mul(axis,2*dot(axis,x)),x,-1)}return x=>{const c=cross(k,x);return plus(plus(x,c),cross(k,c),1/(1+d))}}
 // Transport one anatomical frame through the elbow. Two independent
 // shortest rotations can differ by a half turn near a folded arm.
 const elbow=unit(diff(E,A)),fore=unit(diff(W,E)),carry=rotation(u,elbow),s=arm.skin;
 const hinge=cross(elbow,fore),side=arm.side==='L'?-1:1,base=carry([0,0,side]);
 const spin=Math.atan2(dot(cross(base,hinge),elbow),dot(base,hinge)+.00001);
 const rollLimit=(limits.shoulderTwist??50)*rad;
 const roll=Math.max(-rollLimit,Math.min(rollLimit,spin))*Math.min(1,len(hinge)*3)*Math.min(1,Math.acos(Math.max(-1,Math.min(1,dot(elbow,fore))))*2);
 function turn(x,n,t){const c=Math.cos(t);return plus(plus(mul(x,c),cross(n,x),Math.sin(t)),n,dot(x,n)*(1-c))}
 const upper=x=>turn(carry(x),elbow,roll),prev=unit(upper(v)),h=cross(prev,fore),joint=unit(h),angle=Math.atan2(len(h),dot(prev,fore));
 const lower=x=>turn(upper(x),joint,angle);
 // The same rest-space keys are used for full skinning and sparse collision probes.
 const fixes=arm.correctives;
 if(fixes){
  function applyKey(name,value,rotateDelta){const shape=fixes[name+arm.side];if(!shape||value<=shape.start)return;
   const u=Math.min(1,(value-shape.start)/(shape.peak-shape.start)),gain=u*u*(3-2*u),d=shape.data;
   function addAt(j){const k=d[j]*3,v=rotateDelta([d[j+1],d[j+2],d[j+3]]);for(let i=0;i<3;i++)p[k+i]+=gain*v[i]}
   if(arm.partial){const byId=shapeIndex(shape);for(let j=0;j<s.length;j+=3){const i=byId.get(s[j]);if(i!==undefined)addAt(i)}}else for(let j=0;j<d.length;j+=4)addAt(j)
  }
  const local=arm.localFrame||[[1,0,0],[0,1,0],[0,0,1]],world=x=>[0,1,2].map(i=>x[0]*local[0][i]+x[1]*local[1][i]+x[2]*local[2][i]);
  const lift=Math.asin(Math.max(-1,Math.min(1,dot(elbow,local[2]))))*Math.min(1,Math.max(0,1+dot(elbow,rest)*2));
  if(target&&!arm.directShoulder)applyKey('Upper_arm_',lift,world);
  const localHinge=unit([dot(joint,upper([1,0,0])),dot(joint,upper([0,1,0])),dot(joint,upper([0,0,1]))]);
  const rollHinge=rotation(world([0,0,side]),localHinge);
  applyKey('Lower_arm_',angle*Math.sqrt(Math.max(0,dot(world([0,0,side]),localHinge))),x=>rollHinge(world(x)));
  applyKey('Hand_',tilt*Math.max(0,1-(twist/(80*rad))**2),world)
 }
 // Interpolate rotation about the joint centre, not two vertex positions.
 // This keeps the elbow radius even when the arm folds tightly.
 // Evaluate the rigid bases once. Only blended elbow vertices need sin/cos.
 const U=upper([1,0,0]),V=upper([0,1,0]),Z=upper([0,0,1]),ax=joint[0],ay=joint[1],az=joint[2],ca=Math.cos(angle),sa=Math.sin(angle);
 for(let j=0;j<s.length;j+=3){const k=3*s[j],w=s[j+1]+s[j+2];if(w<1e-7)continue;
  const x=p[k]-B[0],y=p[k+1]-B[1],z=p[k+2]-B[2],u=U[0]*x+V[0]*y+Z[0]*z,v=U[1]*x+V[1]*y+Z[1]*z,h=U[2]*x+V[2]*y+Z[2]*z;
  const f=s[j+2]/w,c=f===1?ca:Math.cos(angle*f),sn=f===1?sa:Math.sin(angle*f),q=(1-c)*(ax*u+ay*v+az*h),g=Math.min(1,w);
  p[k]+=g*(E[0]+u*c+(ay*h-az*v)*sn+ax*q-p[k]);p[k+1]+=g*(E[1]+v*c+(az*u-ax*h)*sn+ay*q-p[k+1]);p[k+2]+=g*(E[2]+h*c+(ax*v-ay*u)*sn+az*q-p[k+2])}
 if((tilt||twist)&&arm.palm){
  const along=unit(diff(W,E)),lateral=unit(cross(along,lower([0,0,1]))),rotate=x=>turn(turn(x,lateral,tilt),along,twist),a=rotate([1,0,0]),b=rotate([0,1,0]),d=rotate([0,0,1]);
  for(let j=0;j<arm.palm.length;j+=2){const k=arm.palm[j]*3,w=arm.palm[j+1],x=p[k]-W[0],y=p[k+1]-W[1],z=p[k+2]-W[2];
   p[k]+=w*(a[0]*x+b[0]*y+d[0]*z-x);p[k+1]+=w*(a[1]*x+b[1]*y+d[1]*z-y);p[k+2]+=w*(a[2]*x+b[2]*y+d[2]*z-z)}
 }
 let tip;if(D){const along=unit(diff(W,E)),lateral=unit(cross(along,lower([0,0,1])));tip=plus(W,turn(turn(lower(diff(D,C)),lateral,tilt),along,twist))}
 return {wrist:W,elbow:E,shoulder:A,tip};
}
// Local endpoints follow ancestor rotations. Hips is never a solver DOF.
export function springPose(p,rig,offsets,contact=null){
 let blocked=false;
 const add=(a,b,f=1)=>a.map((x,i)=>x+f*b[i]),sub=(a,b)=>add(a,b,-1),len=a=>Math.hypot(...a),unit=a=>a.map(x=>x/(len(a)||1)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=([a,b,c],[x,y,z])=>[b*z-c*y,c*x-a*z,a*y-b*x];
 const sample=([ids,d])=>d.map((x,k)=>x+ids.reduce((s,i)=>s+p[3*i+k],0)/ids.length);
 const nodes={},points={Hips:sample(rig.hip)},lines=[];
 for(const row of rig.rows){const n=nodes[row.name]={...row,a:sample(row.a),b:sample(row.b),parents:[],frame:[[1,0,0],[0,1,0],[0,0,1]]};for(let k=row.parent;k;k=nodes[k].parent)n.parents.push(k)}
 function aim(n,target,limit){const u=unit(sub(n.b,n.a)),v=unit(sub(target,n.a)),arm=n.joint==='shoulder'&&contact,side=n.name.slice(-1);
  const dir=arm?socketDirection(v,side,nodes.Chest.frame):v,h=cross(u,dir),axis=unit(h),t=Math.min(limit*Math.PI/180,Math.atan2(len(h),dot(u,dir)));if(t<1e-6||len(h)<1e-7)return;
  const safe=arm?safeArmArc(p,n,axis,t,contact.barrier,contact.arms.find(a=>a.side===side)?.probes):t;
  if(safe<t||dir!==v)blocked=true;
  spin(n,axis,safe)
 }
 function spin(n,axis,t){if(Math.abs(t)<1e-7)return;
  const c=Math.cos(t),s=Math.sin(t),pivot=n.a;
  function rot(q){const x=sub(q,pivot);return add(add(add(pivot,x,c),cross(axis,x),s),axis,(1-c)*dot(x,axis))}
  // Rotate rest-space shape deltas by the parent frame before skinning.
  const shape=rig.correctives?.[n.name];
  if(shape){const basis=n.frame,dir=basis[shape.axis[0]?0:1],sign=shape.axis[0]||shape.axis[1];
   const a=sign*dot(dir,axis)*t,u=clamp((a-shape.start)/(shape.peak-shape.start),0,1),gain=u*u*(3-2*u);
   if(gain>0){const d=shape.data;for(let j=0;j<d.length;j+=4){const k=d[j]*3;for(let i=0;i<3;i++)p[k+i]+=gain*(basis[0][i]*d[j+1]+basis[1][i]*d[j+2]+basis[2][i]*d[j+3])}}
  }
  for(const m of Object.values(nodes))if(m===n||m.parents.includes(n.name)){m.a=rot(m.a);m.b=rot(m.b);m.frame=m.frame.map(x=>sub(rot(add(x,pivot)),pivot))}
  // Interpolate angle rather than the chord, preserving the neck radius.
  function vertex(i,w){const k=3*i,x=p[k]-pivot[0],y=p[k+1]-pivot[1],z=p[k+2]-pivot[2],a=axis[0],b=axis[1],d=axis[2];
   const C=w===1?c:Math.cos(t*w),S=w===1?s:Math.sin(t*w),h=(1-C)*(a*x+b*y+d*z);
   p[k]=pivot[0]+C*x+S*(b*z-d*y)+a*h;p[k+1]=pivot[1]+C*y+S*(d*x-a*z)+b*h;p[k+2]=pivot[2]+C*z+S*(a*y-b*x)+d*h
  }
  for(let i=0;i<n.skin.length;i+=2)vertex(n.skin[i],n.skin[i+1]);
 }
 // Rephlexia: solve in the parent's frame. The knee has ONE signed DOF.
 // Factor abduction out first; the hinge axis travels with the thigh.
 const rad=Math.PI/180,clamp=(x,a,b)=>Math.max(a,Math.min(x,b)),L=rig.limits;
 function leg(side){
  const hip=nodes['Upper_leg_'+side],shin=nodes['lower_leg_'+side],foot=nodes['Foot_'+side],sign=side==='L'?1:-1;
  const thigh=sub(hip.b,hip.a),calf=sub(shin.b,shin.a),l=len(thigh),r=len(calf),knee=offsets[hip.name],ankle=offsets[shin.name],toe=offsets[foot.name];
  const pitch=q=>Math.atan2(q[1],-q[2]),rest=pitch(thigh),neutral=pitch(calf)-rest;
  const goal=ankle?sub(add(shin.b,ankle),hip.a):add(thigh,knee||[0,0,0]);
  let spread=0,bend=neutral,angle=rest;
  if(ankle||knee){
   // No plane flip when the ankle crosses the hip or goes behind the body.
   spread=sign*clamp(Math.atan2(sign*goal[0],Math.max(.085,-goal[2])),-22*rad,65*rad);
   if(ankle&&knee)spread=sign*clamp(sign*(spread+Math.atan2(knee[0],l)),-22*rad,65*rad);
   const z=goal[2]*Math.cos(spread)-goal[0]*Math.sin(spread),y=goal[1];
   if(ankle){
    bend=clamp(Math.acos(clamp((z*z+y*y-l*l-r*r)/(2*l*r),-1,1)),-L.knee.ext*rad,L.knee.flex*rad);
    angle=Math.atan2(y,-z)-Math.atan2(r*Math.sin(bend),l+r*Math.cos(bend));
    if(angle>Math.PI/2&&z>0&&y<.05)angle-=2*Math.PI;
    if(knee)angle+=clamp(Math.atan2(knee[1],Math.max(.08,l-knee[2])),-.7,.7);
   }else angle=Math.atan2(y,-z);
   const maxFlex=Math.acos(clamp(Math.cos(L.hip.cone*rad)/Math.cos(spread),-1,1));
   angle=clamp(angle,rest-Math.min(maxFlex,L.hip.cone*rad),rest+30*rad);
  }
  const axis=[Math.cos(spread),0,Math.sin(spread)];
  spin(hip,[0,1,0],-spread);spin(hip,axis,angle-rest);spin(shin,axis,bend-neutral);
  if(toe){
   // The ankle limits are offsets from the actual (possibly raised) heel.
   const forward=unit(sub(foot.b,foot.a)),up=unit(cross(axis,forward)),desired=unit(add(sub(foot.b,foot.a),toe)),lim=L.ankle;
   const tilt=clamp(Math.atan2(dot(desired,up),dot(desired,forward)),-lim.relative.dorsi*rad,lim.relative.plantar*rad);
   const bank=clamp(Math.asin(clamp(dot(desired,axis),-1,1)),-lim.lateral*rad,lim.lateral*rad);
   spin(foot,up,bank);spin(foot,axis,tilt)
  }
  for(const n of [hip,shin,foot])points[n.name]=n.b;
  lines.push([points.Hips,hip.a],[hip.a,hip.b],[hip.b,shin.b],[shin.b,foot.b]);
 }
 for(const n of Object.values(nodes)){
  if(['hip','knee','ankle'].includes(n.joint))continue;
  if(contact?.barrier&&n.joint==='clavicle'&&n.name.endsWith('_L'))contact.barrier.update(p,contact.values);
  const d=offsets[n.name];
  // Share the head gesture with the cervical chain instead of folding the
  // whole angle into the short ring below the jaw. Explicit neck poses win.
  if(n.joint==='neck'&&offsets.Head&&!d){
   const h=nodes.Head,u=unit(sub(h.b,h.a)),v=unit(add(sub(h.b,h.a),offsets.Head)),axis=cross(u,v),mag=len(axis);
   if(mag>1e-7){const t=Math.min(L.head.cone*rad,Math.atan2(mag,dot(u,v)));spin(n,unit(axis),.42*t);spin(h,unit(axis),.58*t)}
  }else if(d&&!(n.joint==='head'&&!offsets.Neck))aim(n,add(n.b,d),n.joint==='neck'?Math.min(38,L.neck.cone):L[n.joint].cone);
  points[n.name]=n.b;
  // No rest-arm line: the arm solver publishes both segments after contact.
  if(n.joint!=='shoulder'&&n.joint!=='clavicle')lines.push([points[n.parent]||points.Hips,n.b]);
 }
 leg('L');leg('R');
 return {points,lines,nodes,blocked}
}
// Squared distance of two finite segments. Also handles parallel and point capsules.
export function capsuleDistance(a,b,c,d){
 const ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2],vx=d[0]-c[0],vy=d[1]-c[1],vz=d[2]-c[2],x=a[0]-c[0],y=a[1]-c[1],z=a[2]-c[2];
 const A=ux*ux+uy*uy+uz*uz,B=ux*vx+uy*vy+uz*vz,C=vx*vx+vy*vy+vz*vz,D=x*ux+y*uy+z*uz,F=x*vx+y*vy+z*vz,den=A*C-B*B;
 let s=den>1e-14?Math.max(0,Math.min(1,(B*F-C*D)/den)):0,t=C>1e-12?(B*s+F)/C:0;
 if(t<=0||t>=1||C<=1e-12){t=t<=0?0:1;s=A>1e-12?Math.max(0,Math.min(1,(B*t-D)/A)):0}
 const X=x+ux*s-vx*t,Y=y+uy*s-vy*t,Z=z+uz*s-vz*t;return X*X+Y*Y+Z*Z
}
const mixPoint=(a,b,t)=>[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),a[2]+t*(b[2]-a[2])];
export function limbShells(rig,frame,poses){
 const out=[],nodes=frame.nodes,profile=rig.capsules;
 function add(name,a,b,lo=0,hi=1,gain=1){const spec=profile[name],scale=Math.hypot(...b.map((x,i)=>x-a[i]))/spec.length;
  out.push({name,a:mixPoint(a,b,lo),b:mixPoint(a,b,hi),r:spec.radius*gain*Math.max(.65,Math.min(1.55,scale))})}
 for(const [j,s] of ['L','R'].entries()){
  const n=nodes['Upper_arm_'+s],p=poses[j],a=p?.shoulder||n.a,b=p?.elbow||n.b,c=p?.wrist||mixPoint(a,b,1+profile['Lower_arm_'+s].length/profile['Upper_arm_'+s].length);
  add('Upper_arm_'+s,a,b,0,.70);add('Lower_arm_'+s,b,c,.33,1);add('Hand_'+s,c,p?.tip||mixPoint(b,c,1+profile['Hand_'+s].length/profile['Lower_arm_'+s].length),0,1.45);
  for(const k of ['Upper_leg_','lower_leg_','Foot_']){const m=nodes[k+s];add(k+s,m.a,m.b,k==='Upper_leg_'?.18:0,1,k==='Upper_leg_'?.91:1)}
 }
 const waist=nodes.Spine,top=nodes.Chest,span=nodes.Shoulder_L.b.map((x,i)=>x-nodes.Shoulder_R.b[i]);
 out.push({name:'Abdomen',a:waist.a,b:mixPoint(waist.b,top.b,.24),r:.39*Math.hypot(...span)});
 return out
}
// Preserve normal adjacency at the hinge. Check the distal upper arm against
// the forearm, but never reject a movement away from existing contact.
export function sweptLimbs(from,to,only=-1){
 if(!from||!to)return false;
 for(let i=0;i<to.length;i++)for(let j=i+1;j<to.length;j++){
  if(only>=0&&!(i>=only&&i<only+3||j>=only&&j<only+3))continue;
  const u=to[i],v=to[j],a=from[i],b=from[j];
  if((i/3|0)===(j/3|0)&&i%3!==0)continue;
  if((i/3|0)===(j/3|0)&&i%6>=3&&j===i+1)continue;
  const r=(u.r+v.r)*(v.name==='Abdomen'&&u.name.startsWith('Upper_leg')?.82:(i/3|0)===(j/3|0)?.75:1),r2=r*r;
  let outside=false,motion=0;
  for(let k=0;k<3;k++){
   if(Math.max(a.a[k],a.b[k],u.a[k],u.b[k])+r<Math.min(b.a[k],b.b[k],v.a[k],v.b[k])||Math.max(b.a[k],b.b[k],v.a[k],v.b[k])+r<Math.min(a.a[k],a.b[k],u.a[k],u.b[k])){outside=true;break}
   motion=Math.max(motion,Math.abs(a.a[k]-u.a[k]),Math.abs(a.b[k]-u.b[k]),Math.abs(b.a[k]-v.a[k]),Math.abs(b.b[k]-v.b[k]))
  }
  if(outside||motion<1e-7)continue;
  const limit=Math.min(r2,capsuleDistance(a.a,a.b,b.a,b.b))-1e-8,steps=Math.min(48,Math.ceil(3*motion/r));
  for(let h=1;h<=steps;h++){const t=h/steps;if(capsuleDistance(mixPoint(a.a,u.a,t),mixPoint(a.b,u.b,t),mixPoint(b.a,v.a,t),mixPoint(b.b,v.b,t))<limit)return u.name+' / '+v.name}
 }
 return false
}
// Resolve the edited chain on a bones-only copy before touching skin weights.
export function constrainPose(p,rig,prior,desired,poses,cache){
 if(!rig.capsules||prior===desired)return {offsets:desired};
 const light=cache.light??={...rig,correctives:null,rows:rig.rows.map(n=>({...n,skin:[]}))};
 const shells=o=>limbShells(rig,springPose(p,light,o,{arms:[]}),poses);
 const base=shells(prior),hit=sweptLimbs(base,shells(desired));if(!hit)return {offsets:desired};
 let lo=0,hi=1,best=prior;const names=new Set([...Object.keys(prior),...Object.keys(desired)]),zero=[0,0,0];
 for(let j=0;j<6;j++){const t=(lo+hi)/2,o={};for(const k of names)o[k]=mixPoint(prior[k]||zero,desired[k]||zero,t);
  if(sweptLimbs(base,shells(o)))hi=t;else{lo=t;best=o}}
 return {offsets:best,hit}
}
export function armEditor(canvas,cam,rotate,unroll,refresh,overModel){
 const box=document.createElement('div');box.style.cssText='display:none;position:absolute;bottom:4%;left:50%;transform:translateX(-50%);z-index:9;width:min(315px,90%);background:#251d2bf5;color:#ffe9f2;border-radius:16px;padding:10px 13px;font:12px system-ui;text-align:center';
 box.innerHTML=`<div style="display:flex;gap:6px;justify-content:center"><button type="button">Левая</button><button type="button">Правая</button><button type="button">Сбросить</button></div><label style="display:flex;align-items:center;gap:7px;margin:8px 0">Глубина<input type="range" aria-label="Глубина кисти" min="-50" max="50" value="0" style="width:56%;accent-color:#f8adcc"><span>0 см</span></label><div>По модели — цель · По фону — камера</div>`;
 const angles=[[0,0],[0,0]],wristInputs=['Сгиб','Поворот'].map((name,j)=>{
  const line=document.createElement('label'),max=80;line.style.cssText='display:grid;grid-template-columns:65px 1fr 42px;align-items:center;gap:6px;margin:6px 0;text-align:left';line.innerHTML=`${name}<input type="range" aria-label="${name} кисти" min="${j?-80:-70}" max="${max}" value="0" style="width:100%;accent-color:#f8adcc"><span style="text-align:right">0°</span>`;box.insertBefore(line,box.lastElementChild);
  const input=line.querySelector('input');input.oninput=()=>{angles[selected][j]=+input.value;input.nextElementSibling.textContent=input.value+'°';refresh()};return input});
 const buttons=[...box.querySelectorAll('button')],depth=box.querySelector('input'),value=box.querySelector('span'),tip=box.lastElementChild;
 const dots=['Л','П'].map(t=>{const el=document.createElement('div');el.textContent=t;el.style.cssText='display:none;pointer-events:none;position:absolute;z-index:6;transform:translate(-50%,-50%);width:25px;height:25px;border:2px solid #ffcdde;border-radius:50%;background:#452739cc;text-align:center;color:white;font:600 12px/25px system-ui';canvas.parentElement.append(el);return el});canvas.parentElement.append(box);
 let accepted={},contactName=null;const shellCache={};
 let guard,topology,states=[{},{}];
 let enabled=false,selected=0,pose=[],targets=[null,null],slide=[0,0],drag=null;
 const labels={W0:'Левая кисть',W1:'Правая кисть',Spine:'Поясница',Chest:'Грудной отдел',Neck:'Шея',Head:'Голова'};
 for(const s of ['L','R'])for(const [k,v] of Object.entries({Shoulder:'Плечо',Upper_arm:'Локоть',Upper_leg:'Колено',lower_leg:'Голеностоп',Foot:'Стопа'}))labels[k+'_'+s]=v+' · '+(s==='L'?'Л':'П');
 const controls=document.createElement('div');controls.innerHTML=`<div style="display:flex;gap:8px;align-items:center"><select aria-label="Сустав" style="flex:1">${Object.entries(labels).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select></div><div style="display:flex;gap:8px;align-items:center;margin-top:6px"><label><input type="checkbox"> Автовозврат</label><select aria-label="Пружина"><option>Мягкая</option><option selected>Пружина</option><option>Спокойная</option></select></div>`;
 const picker=controls.querySelector('select'),auto=controls.querySelector('input'),preset=controls.lastChild.querySelector('select');
 for(const el of [picker,preset])el.style.cssText+=';background:#523e53;color:white;padding:4px;border:0;border-radius:6px';
 buttons[0].replaceWith(controls.firstChild);buttons[1].remove();box.insertBefore(controls,tip);Object.assign(box.style,{bottom:'1%',left:'1%',width:'min(235px,40%)',transform:'none'});
 for(const el of [picker,preset,depth,...wristInputs])el.style.minWidth='0';controls.lastChild.style.flexWrap='wrap';picker.parentElement.style.minWidth='0';depth.parentElement.style.flexWrap='wrap';depth.style.flex='1';
 const fold=document.createElement('button');fold.textContent='−';fold.type='button';fold.title='Свернуть / развернуть';fold.style.cssText='color:white;background:#61435a;border:0;border-radius:9px;padding:4px 8px';buttons[2].after(fold);fold.onclick=()=>{const hide=fold.textContent==='−';fold.textContent=hide?'+':'−';for(const el of [...box.children].slice(1))el.style.visibility=hide?'hidden':'';box.style.height=hide?'30px':'';box.style.overflow=hide?'hidden':'auto'};
 box.style.maxHeight='40%';box.style.overflow='auto';
 // Count completed editor draws, not timer ticks. Keep the current pose live
 // while the user drags joints. Discard warm-up; stop on tab changes.
 const meter=document.createElement('button'),readout=document.createElement('div');meter.type='button';meter.textContent='Тест FPS';meter.title='120 кадров · двигайте суставы во время теста';meter.style.cssText='background:#604058;color:white;border:0;border-radius:9px;padding:5px 10px;cursor:pointer';controls.lastChild.append(meter);readout.style.cssText='color:#ffdfef;line-height:1.45;font-size:12px;font-variant-numeric:tabular-nums';controls.append(readout);
 let sample=null;
 function cancelTest(){sample=null;meter.textContent='Тест FPS';readout.textContent=''}
 meter.onclick=()=>{if(sample){cancelTest();return}sample={warm:10,ms:[],last:0};readout.textContent='Разогрев · двигайте суставы';meter.textContent='Стоп';refresh()};
 function recordFrame(){if(!sample)return;if(document.hidden){cancelTest();return}
  const now=performance.now(),s=sample;if(s.warm-->0){s.last=now;refresh();return}
  const dt=now-s.last;if(dt>0)s.ms.push(dt);s.last=now;
  if(s.ms.length<120){if(s.ms.length%15===0)readout.textContent=`${s.ms.length}/120 · двигайте суставы`;refresh();return}
  const a=s.ms.sort((x,y)=>x-y),avg=120000/a.reduce((x,y)=>x+y,0),worst=a[119],late=a.filter(x=>x>1000/60).length;
  cancelTest();readout.textContent=`${avg.toFixed(1)} FPS · мин. ${(1000/worst).toFixed(1)} · p95 ${a[113].toFixed(1)} мс · >16,67 мс: ${late}/120`
 }
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&sample)cancelTest()});
 const overlay=document.createElementNS('http://www.w3.org/2000/svg','svg');overlay.style.cssText='position:absolute;pointer-events:none;z-index:5;overflow:hidden';canvas.parentElement.append(overlay);
 let key='W0',offsets={},frame={points:{},lines:[]},epoch=0;
 const wrist=()=>key==='W0'||key==='W1';
 function select(k){key=picker.value=k;selected=k==='W1'?1:0;wristInputs.forEach((el,j)=>{el.parentElement.style.display=wrist()?'grid':'none';el.value=angles[selected][j];el.nextElementSibling.textContent=el.value+'°'});depth.value=slide[k]||0;value.textContent=depth.value+' см';paint()}
 picker.onchange=()=>select(picker.value);
 function reset(){epoch++;accepted=offsets={};contactName=null;pose=[];frame={points:{},lines:[]};states=[{},{}];for(const row of angles)row.fill(0);targets=[null,null];slide=[];drag=null;select(key)}
 buttons[2].onclick=()=>{reset();refresh()};
 function delta(dx,dy,dz){const {c,s,a,b,f}=cam();return unroll([(c*dx-s*b*dy)/f+s*a*dz,(s*dx+c*b*dy)/f-c*a*dz,a*dy/f+b*dz])}
 function screen(point){const {c,s,a,b,f,X,Y}=cam(),p=point.slice();rotate(p);return [X+f*(c*p[0]+s*p[1]),Y-f*(a*(p[2]-.686)-b*(s*p[0]-c*p[1]))]}
 const zero=[0,0,0],current=()=>wrist()?frame.points[key]:offsets[key]||zero;
 function write(k,v){contactName=null;if(k==='W0'||k==='W1')targets[+k[1]]=v;else{offsets={...offsets};if(v)offsets[k]=v;else delete offsets[k];if(k.startsWith('Upper_arm')){const i=k.endsWith('L')?0:1;targets[i]=null;states[i]={}}}refresh()}
 depth.oninput=()=>{epoch++;const dz=(+depth.value-(slide[key]||0))*.01,step=delta(0,0,dz);slide[key]=+depth.value;value.textContent=depth.value+' см';write(key,current().map((v,i)=>v+step[i]))};
 function paint(){overlay.style.display=enabled?'block':'none';const {points,lines}=frame;
  dots.forEach((el,i)=>{if(!enabled||!points['W'+i]){el.style.display='none';return}const [x,y]=screen(points['W'+i]);el.style.display='block';el.style.left=canvas.offsetLeft+x+'px';el.style.top=canvas.offsetTop+y+'px';el.style.background=key==='W'+i?'#aa396fee':'#452739cc'});
  if(!enabled)return;Object.assign(overlay.style,{left:canvas.offsetLeft+'px',top:canvas.offsetTop+'px',width:canvas.clientWidth+'px',height:canvas.clientHeight+'px'});
  overlay.innerHTML=lines.map(([a,b])=>`<path d="M${screen(a)} L${screen(b)}" stroke="#ffaacd" stroke-opacity=".72" stroke-width="2"/>`).join('')+Object.entries(points).filter(([k])=>!k.startsWith('W')).map(([k,p])=>{const [x,y]=screen(p);return `<circle data-joint="${k}" cx="${x}" cy="${y}" r="${key===k?8:5}" stroke="#fff0fa" stroke-width="1.6" fill="${k==='Hips'?'#636471':k===key?'#ed438a':'#713b60'}"/>`}).join('')}
 function start(e){if(!enabled||!frame.points[key])return false;const r=canvas.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;let near=null,best=16;
  for(const [k,p] of Object.entries(frame.points)){const [u,v]=screen(p),dist=Math.hypot(x-u,y-v);if(dist<best){best=dist;near=k}}
  if(near==='Hips'){tip.textContent='Таз · корень зафиксирован';e.stopImmediatePropagation();return true}
  if(near)select(near);else if(!wrist()||!overModel(x,y))return false;
  epoch++;const [u,v]=screen(frame.points[key]);drag={key,id:e.pointerId,x:near?e.clientX:r.left+u,y:near?e.clientY:r.top+v,base:current(),saved:wrist()?targets[selected]:offsets[key],arm:key.startsWith('Upper_arm')?targets[key.endsWith('L')?0:1]:null};e.stopImmediatePropagation();e.preventDefault();canvas.setPointerCapture(e.pointerId);if(!near)move(e);return true}
 function move(e){if(drag?.id!==e.pointerId)return false;e.stopImmediatePropagation();e.preventDefault();const d=delta(e.clientX-drag.x,drag.y-e.clientY,0);write(drag.key,drag.base.map((v,i)=>v+d[i]));return true}
 function end(e){if(!drag||e.pointerId!=null&&drag.id!==e.pointerId)return;const g=drag;drag=null;if(!auto.checked)return;
  const id=++epoch,[k,c]=[[30,4.2],[46,6.8],[65,12.5]][preset.selectedIndex],from=current();let x=1,v=0,last=performance.now();
  function tick(now){if(id!==epoch)return;let dt=Math.min(.12,(now-last)/1000);last=now;while(dt>0){const t=Math.min(dt,.008);v-=(k*x+c*v)*t;x+=v*t;dt-=t}
   if(Math.abs(x)+Math.abs(v)*.12<.008){if(g.key.startsWith('W'))states[+g.key[1]]={};write(g.key,g.saved);if(g.arm)write(g.key.endsWith('L')?'W0':'W1',g.arm);return}
   write(g.key,from.map((a,i)=>g.base[i]+(a-g.base[i])*x));requestAnimationFrame(tick)}requestAnimationFrame(tick)}
 return {start,move,paint(){paint();recordFrame()},get enabled(){return enabled},end,show(v){if(enabled===v)return;cancelTest();enabled=v;box.style.display=v?'block':'none';reset();refresh()},apply(p,data,tri,values){if(!enabled)return;
  const rig=data.physics.contact.springRig;
  if(rig?.capsules&&offsets!==accepted){const result=constrainPose(p,rig,accepted,offsets,pose.map((q,i)=>targets[i]?q:null),shellCache);contactName=result.hit;accepted=offsets=result.offsets}
  const direct=offsets.Upper_arm_L||offsets.Upper_arm_R;
  if(direct&&topology!==tri){guard=armBarrier(data,tri);topology=tri}
  frame=rig?springPose(p,foldRig(p,rig,offsets),offsets,direct?{barrier:guard,values,arms:data.physics.contact.handIK}:null):{points:{},lines:[]};
  const arms=data.physics.contact.handIK.map(arm=>({...arm,chestFrame:frame.nodes?.Chest?.frame,correctives:rig?.correctives,localFrame:frame.nodes?.['Shoulder_'+arm.side]?.frame,directShoulder:!!offsets['Upper_arm_'+arm.side]}));
  const parentStamp=JSON.stringify([offsets.Spine,offsets.Chest,offsets.Shoulder_L,offsets.Shoulder_R,offsets.Upper_arm_L,offsets.Upper_arm_R]);
  const changed=arms.map((arm,i)=>{if(states[i].parentStamp!==parentStamp)states[i]={parentStamp};return states[i].requested!==targets[i]||states[i].bend!==angles[i][0]||states[i].roll!==angles[i][1]});
  if(changed.some(Boolean)&&(targets.some(Boolean)||angles.some(a=>a.some(Boolean)))){
   if(topology!==tri){guard=armBarrier(data,tri);topology=tri}guard.update(p,values)
  }
  const active=pose.slice();
  pose=arms.map((arm,i)=>{const st=states[i];if(!changed[i])return armChain(p,arm,st.target,st.angles);
   st.requested=targets[i];[st.bend,st.roll]=angles[i];const check=rig?.capsules?(prev,next)=>{
    active[i]=prev;const a=limbShells(rig,frame,active);active[i]=next;const hit=sweptLimbs(a,limbShells(rig,frame,active),i*6);if(hit)contactName=hit;return hit}:null;
   return active[i]=guardedArm(p,arm,targets[i],angles[i],st,guard,check)})
  pose.forEach(({wrist,elbow,shoulder},i)=>{frame.points['W'+i]=wrist;frame.points['Upper_arm_'+(i?'R':'L')]=elbow;frame.points['Shoulder_'+(i?'R':'L')]=shoulder;frame.lines.push([frame.points.Chest,shoulder],[shoulder,elbow],[elbow,wrist])})
 },report(solver){if(enabled)tip.textContent=contactName?'Контакт сегментов · Измените направление':!wrist()?(frame.blocked?'Контакт руки · Измените глубину':'Тяните сустав · Таз зафиксирован'):states[selected].blocked?(states[selected].slid?'Скольжение · '+(solver.peak*1000).toFixed(1)+' мм':'Упор · Ведите вдоль поверхности'):solver.hits?`Контакт · ${solver.hits} вершин · ${(solver.peak*1000).toFixed(1)} мм`:'По модели — цель · По фону — камера'}}
}
// Collision shell follows the posed mesh, inset only where a material allows
// compression. A swept segment tests the entire move, including a large click.
export function armBarrier(data,tri){
 const cfg=data.physics.contact,guard=cfg.guard,allowed=new Set(guard.vertices),faces=[];
 for(let j=0;j<tri.length;j+=3)if(allowed.has(tri[j])&&allowed.has(tri[j+1])&&allowed.has(tri[j+2]))faces.push(j);
 const zones=[...(cfg.head||[]),...data.physics.regions,...data.grab76.slice(0,2)].filter(g=>g.grip);
 // An inward normal offset can invert small triangles on a convex patch.
 // Use a continuous inner envelope, with its pinned contour unchanged.
 const ring=new Map();for(const g of zones)if(g.chest54)for(const [a,b] of g.grip.edges||[]){if(!ring.has(a))ring.set(a,[]);if(!ring.has(b))ring.set(b,[]);ring.get(a).push(b);ring.get(b).push(a)}
 const mobile=[...ring],buf=new Float32Array(mobile.length*3);
 let shell,norm,allow,root;
 function build(ids){const node={a:Infinity,b:Infinity,c:Infinity,d:-Infinity,e:-Infinity,f:-Infinity,l:null,r:null,ids:null};if(ids.length<=16){node.ids=ids;return node}
  let axis=0,width=0;for(let k=0;k<3;k++){let lo=Infinity,hi=-Infinity;for(const j of ids){const x=shell[3*tri[j]+k];lo=Math.min(lo,x);hi=Math.max(hi,x)}if(hi-lo>width){width=hi-lo;axis=k}}
  ids.sort((a,b)=>shell[3*tri[a]+axis]-shell[3*tri[b]+axis]);let mid=ids.length>>1;node.l=build(ids.slice(0,mid));node.r=build(ids.slice(mid));return node
 }
 let fit;
 // Topology is fixed. Only faces touching compressible vertices outside
 // the chest need area normals; the chest uses its own offset surface.
 const movable=new Set();for(const g of zones)for(let j=0;j<g.w.length;j+=2)if(!ring.has(g.w[j]))movable.add(g.w[j]);
 const normalFaces=Uint32Array.from(faces.filter(j=>movable.has(tri[j])||movable.has(tri[j+1])||movable.has(tri[j+2])));
 const mobileIds=Uint32Array.from(guard.vertices.filter(i=>movable.has(i)||ring.has(i)));
 let snapshot,oldBreast,oldPregnant;const cachedSurface=new Float32Array(3*mobile.length);
 function update(p,values){
  // Skip BVH refit for a wrist-only edit; invalidate on any collider change.
  const size=values['Размер груди'],pregnant=values.Pregnant;
  if(snapshot?.length===p.length&&oldBreast===size&&oldPregnant===pregnant){let clean=true;
   for(const i of guard.vertices){const k=3*i;if(snapshot[k]!==p[k]||snapshot[k+1]!==p[k+1]||snapshot[k+2]!==p[k+2]){clean=false;break}}if(clean)return}
  let reuse=snapshot?.length===p.length&&oldBreast===size&&oldPregnant===pregnant;
  if(reuse)for(const [i] of mobile){const k=i*3;if(snapshot[k]!==p[k]||snapshot[k+1]!==p[k+1]||snapshot[k+2]!==p[k+2]){reuse=false;break}}
  const reweight=snapshot?.length!==p.length||oldBreast!==size||oldPregnant!==pregnant;
  if(snapshot?.length!==p.length)snapshot=new Float64Array(p.length);snapshot.set(p);oldBreast=size;oldPregnant=pregnant;
  if(!shell||shell.length!==p.length){shell=new Float32Array(p.length);norm=new Float32Array(p.length);allow=new Float32Array(p.length/3)}shell.set(p);norm.fill(0);if(reweight){allow.fill(0);
  for(const g of zones){const key=g.chest54?'Breast':g.name.split('.')[0],mat=cfg.materials[key];if(!mat)continue;
   const gain=key==='Breast'?pullGain(mat.pull,values['Размер груди']):key==='Abdomen'?1-.9*(values.Pregnant||0):1;
   for(let i=0;i<g.w.length;i+=2){const k=g.w[i];allow[k]=Math.max(allow[k],gain*g.w[i+1]*Math.min(key==='Breast'?(guard.breastDepth??guard.maxDepth):guard.maxDepth,mat.limit)*mat.compliance)}
  }
  }
  for(const j of normalFaces){const a=3*tri[j],b=3*tri[j+1],c=3*tri[j+2];if(!allow[tri[j]]&&!allow[tri[j+1]]&&!allow[tri[j+2]])continue;
   const x=p[b]-p[a],y=p[b+1]-p[a+1],z=p[b+2]-p[a+2],u=p[c]-p[a],v=p[c+1]-p[a+1],w=p[c+2]-p[a+2];
   for(let i=0;i<3;i++){const k=3*tri[j+i];norm[k]+=y*w-z*v;norm[k+1]+=z*u-x*w;norm[k+2]+=x*v-y*u}
  }
  for(const i of mobileIds){if(!allow[i])continue;const k=i*3,t=allow[i]/(Math.hypot(norm[k],norm[k+1],norm[k+2])||1);if(ring.has(i)){shell[k+1]+=allow[i];continue}for(let j=0;j<3;j++)shell[k+j]-=norm[k+j]*t}
  if(!reuse)for(let pass=0;pass<12;pass++){
   let i=0;for(const [v,neighbours] of mobile){const k=3*v;
    for(let a=0;a<3;a++){let sum=0;for(const u of neighbours)sum+=shell[u*3+a];buf[i++]=sum/neighbours.length}}
   i=0;for(const [v] of mobile){const k=3*v,t=Math.min(.62,allow[v]*150);for(let a=0;a<3;a++)shell[k+a]+=t*(buf[i++]-shell[k+a])}
  }
  for(let i=0;i<mobile.length;i++){const k=3*mobile[i][0];for(let j=0;j<3;j++){if(reuse)shell[k+j]=cachedSurface[i*3+j];else cachedSurface[i*3+j]=shell[k+j]}}
  if(!root){root=build(faces);fit=compileRefit(root,tri)}fit(shell)
 }
 let x,y,z,u,v,w,t,nx,ny,nz,loss;
 function visit(q){if(Math.max(x,x+u*t)<q.a||Math.min(x,x+u*t)>q.d||Math.max(y,y+v*t)<q.b||Math.min(y,y+v*t)>q.e||Math.max(z,z+w*t)<q.c||Math.min(z,z+w*t)>q.f)return;
  if(!q.ids){visit(q.l);visit(q.r);return}
  for(const j of q.ids){const a=3*tri[j],b=3*tri[j+1],c=3*tri[j+2],ex=shell[b]-shell[a],ey=shell[b+1]-shell[a+1],ez=shell[b+2]-shell[a+2],fx=shell[c]-shell[a],fy=shell[c+1]-shell[a+1],fz=shell[c+2]-shell[a+2];
   const i=ey*fz-ez*fy,k=ez*fx-ex*fz,l=ex*fy-ey*fx,den=i*u+k*v+l*w;if(den>=-1e-13)continue;
   const ax=x-shell[a],ay=y-shell[a+1],az=z-shell[a+2],d=-(i*ax+k*ay+l*az)/den;if(d<0||d>=t)continue;
   const hx=ay*w-az*v,hy=az*u-ax*w,hz=ax*v-ay*u,r=-(fx*hx+fy*hy+fz*hz)/den,s=(ex*hx+ey*hy+ez*hz)/den;if(r<0||s<0||r+s>1)continue;
   const inv=1/Math.hypot(i,k,l);t=d;globalThis.fi=[tri[j],tri[j+1],tri[j+2],allow[tri[j]]];nx=i*inv;ny=k*inv;nz=l*inv;loss=-(1-d)*den*inv
  }
 }
 function sweep(a,b,ids){t=1;let index;for(const i of ids){const before=t,k=3*i;x=a[k];y=a[k+1];z=a[k+2];u=b[k]-x;v=b[k+1]-y;w=b[k+2]-z;if(u*u+v*v+w*w>1e-12)visit(root);if(t<before)index=i}return t<1?{t,index,n:[nx,ny,nz],loss}:null}
 return {update,sweep,passes:guard.passes,clearance:guard.slideClearance}
}
// Limit the IK target, not the skin. Re-solve the two links after each
// correction; if the new sweep still crosses the body, keep the last safe pose.
export function guardedArm(p,arm,target,angles,state,barrier,check=null){
 if(!target&&!angles.some(Boolean)){state.target=null;state.angles=[0,0];state.blocked=false;return armChain(p,arm,null)}
 if(!state.light){const ids=new Set(arm.probes),subset=(src,n)=>{let out=[];for(let j=0;j<src.length;j+=n)if(ids.has(src[j]))for(let k=0;k<n;k++)out.push(src[j+k]);return out};state.light={...arm,partial:true,skin:subset(arm.skin,3),palm:subset(arm.palm,2)};
  state.proxies=new Map();const {skin,palm}=state.light;
  for(let j=0;j<skin.length;j+=3)state.proxies.set(skin[j],{...arm,partial:true,skin:skin.slice(j,j+3),palm:[]});
  for(let j=0;j<palm.length;j+=2)state.proxies.get(palm[j]).palm=palm.slice(j,j+2)
 }
 // Resolve contacts in target space. Project the rejected component onto
 // the actual motion of the fingertip/forearm, not the wrist's normal.
 const light=state.light,previous=state.target||null,prior=state.angles||[0,0];
 const scratch=()=>new Float32Array(p.length);
 if(state.start?.length!==p.length){state.start=scratch();state.trial=scratch()}
 const {start,trial}=state,ids=arm.probes;
 function copy(out){for(const i of ids){const k=i*3;out[k]=p[k];out[k+1]=p[k+1];out[k+2]=p[k+2]}}
 // The anchor rings must be sampled from the unmodified pose on each trial.
 function solve(out,goal,turn){copy(out);return armChain(out,light,goal,turn,p)}
 const initial=solve(start,previous,prior);let safe=previous,safeTurn=prior,base=initial.wrist,acceptedPose=initial;
 const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
 const requested=target||base,steps=Math.min(10,Math.max(1,Math.ceil(Math.hypot(...sub(requested,base))/.05)));
 const delta=sub(requested,base).map(v=>v/steps);state.blocked=false;state.slid=false;
 for(let step=1;step<=steps;step++){
  let goal=base.map((v,i)=>v+delta[i]),turn=prior.map((v,i)=>v+(angles[i]-v)*step/steps),accepted=false;
  const original=goal.slice();
  for(let pass=0;pass<(barrier.passes||8);pass++){
   const q=solve(trial,goal,turn),hit=barrier.sweep(start,trial,ids);
   if(!hit&&check?.(acceptedPose,q)){state.blocked=true;break}
   if(!hit){acceptedPose=q;safe=goal;safeTurn=turn;base=q.wrist;accepted=true;copyFromTrial();break}
   state.blocked=true;
   const k=hit.index*3,n=hit.n,eps=.00035;
   // Numerical derivative at the tested pose includes elbow rotation.
   const plane=n[0]*trial[k]+n[1]*trial[k+1]+n[2]*trial[k+2];
   const grad=[];
   for(let i=0;i<3;i++){
    const test=goal.slice();test[i]+=eps;
    const one=state.proxies.get(hit.index);trial[k]=p[k];trial[k+1]=p[k+1];trial[k+2]=p[k+2];armChain(trial,one,test,turn,p);
    grad[i]=(n[0]*trial[k]+n[1]*trial[k+1]+n[2]*trial[k+2]-plane)/eps
   }
   const g2=dot(grad,grad);if(!Number.isFinite(g2)||g2<.002)break;
   const correction=Math.min(.045/Math.sqrt(g2),(hit.loss+(barrier.clearance||.00035))/g2);
   goal=goal.map((v,i)=>v+correction*grad[i]);
   if(pass>=4)goal=goal.map((v,i)=>base[i]+.78*(v-base[i]));
  }
  if(!accepted){
   // Keep the longest safe prefix rather than cancelling an entire drag.
   let lo=0,hi=1;const from=base,old=safeTurn,origin=acceptedPose;
   for(let pass=0;pass<7;pass++){
    const f=(lo+hi)*.5,g=from.map((v,i)=>v+(goal[i]-v)*f),a=old.map((v,i)=>v+(turn[i]-v)*f);
    const q=solve(trial,g,a);if(barrier.sweep(start,trial,ids)||check?.(origin,q))hi=f;else{acceptedPose=q;lo=f;safe=g;safeTurn=a;base=q.wrist}
   }
   if(!lo)break;solve(start,safe,safeTurn)
  }
  if(state.blocked&&Math.hypot(...sub(base,original))>.0002&&dot(sub(base,initial.wrist),delta)>1e-6)state.slid=true;
 }
 function copyFromTrial(){for(const i of ids){const k=3*i;start[k]=trial[k];start[k+1]=trial[k+1];start[k+2]=trial[k+2]}}
 state.target=safe;state.angles=safeTurn.slice();return armChain(p,arm,safe,state.angles)
}

// Seat reaction in world metres. The caller supplies freshly skinned vertices,
// not last frame's deformed points. Hard unilateral exclusion is a separate pass.
export function seatResponse(regions,contact){
 const spec=contact?.seat;if(!spec)return null;
 const zones=spec.groups.map(name=>{
  const w=regions.find(r=>r.name===name).w,mat=contact.materials[name.split('.')[0]];
  return {name,w,mat,sign:name.endsWith('.L')?1:-1,peak:0,pressure:0,spread:0,band:new Float32Array(w.length/2)}
 });
 const smooth=x=>x<=0?0:x>=1?1:x*x*(3-2*x);
 function reset(){for(const z of zones){z.pressure=z.peak=z.spread=0;z.band.fill(0)}}
 function apply(a,e,seat,dt){
  const inv=1/(e[0]*e[0]+e[2]*e[2]);
  for(const z of zones){const {w,mat,band}=z;let peak=0;if(!seat&&!z.pressure)continue;const decay=Math.exp(-mat.recovery*dt);
   if(seat)for(let k=0;k<w.length;k+=2){
    const i=w[k]*3,u=a[i],v=a[i+1],x=e[0]*u+e[4]*v+e[12],f=e[2]*u+e[6]*v+e[14];
    const d=seat.h-e[9]*a[i+2]-e[13],rim=Math.min(x-seat.x0,seat.x1-x,f-seat.z0,seat.z1-f);
    const footprint=smooth(1+rim/.012)*smooth((.095-d)/.04);
    if(d>0)peak=Math.max(peak,footprint*w[k+1]*Math.min(mat.limit,d*mat.compliance));
    const near=smooth(1+d/spec.band)*smooth(1+rim/.035)*footprint;
    band[k/2]=Math.max(near,band[k/2]*decay);
   }
   z.peak=peak;z.pressure+=(peak-z.pressure)*(1-Math.exp(-(peak>z.pressure?spec.loadRate:mat.recovery)*dt));
   if(z.pressure<1e-6){z.pressure=0;band.fill(0)}
   z.spread=z.pressure*mat.redistribute*spec.spread;
   if(!z.spread)continue;
   for(let k=0;k<w.length;k+=2){const i=w[k]*3,dx=z.sign*z.spread*w[k+1]*band[k/2];
    a[i]+=dx*e[0]*inv;a[i+1]+=dx*e[4]*inv;
   }
  }
 }
 return {zones,apply,reset}
}

const poseProfiles=new WeakMap();
const rampFold=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
// Angular skinning at the inner hip pulls the lower abdomen into the
// rotation arc. Separate the two skin banks before resolving contact.
// Do not edit source weights or any skeletal transforms.
export function foldRig(p,rig,offsets){
 const cfg=rig.anatomy?.fold;if(!cfg)return rig;
 const ramp=(x,p)=>rampFold((x-p[0])/p[1]);
 if(!offsets.Upper_leg_L&&!offsets.Upper_leg_R&&!offsets.lower_leg_L&&!offsets.lower_leg_R)return rig;
 let light=poseProfiles.get(rig);
 if(!light){light={...rig,correctives:null,rows:rig.rows.map(r=>({...r,skin:[]}))};poseProfiles.set(rig,light)}
 const {nodes}=springPose(p,light,offsets);
 let changed=false;
 const rows=rig.rows.map(row=>{
  if(!row.name.startsWith('Upper_leg_'))return row;
  const {a,b}=nodes[row.name],len=Math.hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2]);
  const bend=ramp((b[2]-a[2])/len,cfg.bend)*ramp((a[1]-b[1])/len,cfg.forward);
  const spread=ramp(Math.abs(b[0]-a[0])/len,cfg.spread);
  if(!bend||!spread)return row;
  const skin=row.skin.slice(),[max,atten,start,width]=cfg.strength;changed=true;
  for(let k=0;k<skin.length;k+=2){
   const i=3*skin[k],w=skin[k+1];if(w<=0||w>=1)continue;
   const front=ramp((a[1]-p[i+1])/len,cfg.front),local=1-ramp(Math.abs(p[i+2]-a[2])/len,cfg.local);
   const gain=bend*front*local*(max-atten*rampFold((w-start)/width))*spread;
   skin[k+1]=w+gain*(ramp(w,cfg.curve)-w);
  }
  return {...row,skin};
 });
 return changed?{...rig,rows}:rig;
}
