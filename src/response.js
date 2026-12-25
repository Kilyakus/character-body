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
 return {deform,shape,supportFace,patch:support108.patch,contactWeight,spring:cfg.spring,createMotion:()=>pelvicResponse(cfg.spring,data.physics.grab.module.linkRig.names.length)};
}
