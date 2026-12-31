import{unpak}from'./pak.js';
// The raft on the Dutch bank: it stands on the bench, and carries the reader back to 1298.
import cross,{RAFT,sail}from'./cross.js';
import{tell,inTime,patiently}from'./care.js';import{mirrorPicture}from'./mirror.js';
export default async function({T,S,R,cam,U,COM,Q,V3,phone,still,canvas,tex,BE,view,TOD,blend,need,state,step}){
const C=cross({here:1473,still,phone,Q}),{LIB,OUT,B}=BE.kit,io=x=>x*x*(3-2*x),outc=x=>1-(1-x)**3,mix=(a,b,k)=>a+(b-a)*k,ss=(a,b,x)=>{x=Math.max(0,Math.min(1,(x-a)/(b-a)));return x*x*(3-2*x)},qz=a=>new T.Quaternion().setFromAxisAngle(V3(0,0,1),a),WZ=-1.6;
// ---------- the raft: the same one, taken from the Chinese bench
const RP=phone||Q.has('small')?'gs-R_':'g-R_',[buf,tA,tO,tN]=await Promise.all([fetch('raft.pak').then(r=>{if(!r.ok)throw Error('raft');return r.arrayBuffer()}).then(unpak),tex(RP+'alb.avif',{an:8}),tex(RP+'orm.avif',{an:4}),tex(RP+'nrm.avif',{an:4})]);
const hl=new Uint32Array(buf,0,1)[0],h=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,hl))),D=4+hl,geo=new T.BufferGeometry();{const q=new Uint16Array(buf,D+h.pos[0],h.pos[1]),p=new Float32Array(h.n*3);for(let i=0;i<h.n;i++)for(let k=0;k<3;k++)p[i*3+k]=h.lo[k]+q[i*4+k]/65535*h.s;geo.setAttribute('position',new T.BufferAttribute(p,3));geo.setAttribute('normal',new T.BufferAttribute(new Int8Array(buf,D+h.nor[0],h.nor[1]),4,true));geo.setIndex(new T.BufferAttribute(new Uint32Array(buf,D+h.idx[0],h.idx[1]),1));geo.setAttribute('uv',new T.BufferAttribute(new Uint16Array(buf,D+h.uv[0],h.uv[1]),2,true));geo.computeBoundingBox()}
const UR={...B,tA:{value:tA},tO:{value:tO},tN:{value:tN},uR:{value:new T.Matrix3()},uX:U.uX,uNi:{value:0},uWl:{value:-9},uRf:{value:0},uMc:U.uM},FR=`precision highp float;uniform sampler2D tA,tO,tN;uniform mat3 uR;uniform float uX,uWl,uRf,uNi;varying vec2 vU;varying vec3 vP;
${COM.match(/vec3 agx[^\n]*/)[0]}
void main(){if(uRf>0.?vP.z>uWl:vP.z<uWl)discard;vec3 al=pow(texture(tA,vU).rgb,vec3(2.2));al=mix(al,vec3(1.,.965,.90)*clamp(pow(lum(al),.55)*1.12,.10,.93),.82);vec3 o=texture(tO,vU).rgb,n=normalize(uR*(texture(tN,vU).xyz*2.-1.)),V=normalize(uCam-vP);if(uRf>0.)V.z=-V.z;
 vec3 F0=mix(vec3(.04),al,o.g);float ao=mix(.25,1.,o.b);vec3 c=shine(n,V,vP,max(o.r,.16),F0,ao,.75,.8)*1.12*(1.-.55*uX)+al*(1.-o.g)*lum(envr(n,.95))*ao*.8;
 if(uX+uNi>0.){vec3 H=normalize(V+normalize(vec3(-.55,.45,.70)));float nh=max(dot(n,H),0.),rim=pow(1.-max(dot(n,V),0.),3.)*o.b*.40;float up=.5+.5*n.z;vec3 m=(uRf>0.?.25:1.)*F0*(vec3(.50,.58,.78)*(pow(nh,18.)*1.5+pow(nh,3.)*.16)+vec3(.20,.25,.38)*rim)+F0*ao*mix(vec3(.004,.006,.014),vec3(.014,.020,.042),up);m=pow(max(agx(m*4.7),0.),vec3(2.2));c=mix(c+m*uNi*.55,c*.35+m,uX);}
 if(uRf>0.)c*=mix(.30,1.,smoothstep(.0,.10,uWl-vP.z)); // dark where the hull meets the water
 ${OUT}}`;
const VR=`varying vec2 vU;varying vec3 vP;void main(){vU=uv;vec4 w=modelMatrix*vec4(position,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
const raft=new T.Mesh(geo,new T.ShaderMaterial({uniforms:UR,vertexShader:VR,fragmentShader:LIB+FR,side:T.DoubleSide})),twin=new T.Mesh(geo,new T.ShaderMaterial({uniforms:{...UR,uRf:{value:1},uWl:{value:WZ}},vertexShader:VR,fragmentShader:LIB+FR,side:T.DoubleSide})),under=mirrorPicture(T,{depth:true});raft.frustumCulled=twin.frustumCulled=false;twin.matrixAutoUpdate=false;raft.renderOrder=3;S.add(raft);under.scene.add(twin);await under.warm(R,cam);U.tRaft.value=under.texture;
// ---------- where it stands on the bench, and where it floats: the same place on the screen as on the other bank
const HX=phone?.155:.215,HY=.150,HA=phone?-.10:-.16,home={p:BE.W(HX,HY,.0008),q:qz(.16+HA),s:1},EY=V3(-.10,.62,WZ+RAFT.eye),Y0=-.16,P0=.045,F0=()=>phone?52:42,afloat=()=>{const p=V3(RAFT.aside,RAFT.far,0).applyQuaternion(qz(-Y0)).add(EY);p.z=WZ-RAFT.draught*RAFT.size;return{p,q:qz(RAFT.turn-Y0),s:RAFT.size}};
const at={p:home.p.clone(),q:home.q.clone(),s:1};let x=0,bob=0,on=false,anims=[],over=null,out=0,trip=0;
const shade=new T.Mesh(new T.PlaneGeometry(.34,.22),new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{uA:{value:0}},vertexShader:'varying vec2 v;void main(){v=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 v;uniform float uA;void main(){vec2 q=v*vec2(.17,.11);float a=exp(-pow(length(q/vec2(.088,.036)),3.)*.9)*.75+exp(-pow(length(q/vec2(.125,.070)),2.)*1.5)*.40;gl_FragColor=vec4(0.,0.,0.,uA*a*smoothstep(1.,.75,max(abs(v.x),abs(v.y))));}'}));shade.renderOrder=2;shade.position.copy(BE.W(HX,HY,.0010));shade.quaternion.copy(qz(.16+HA));S.add(shade);
const tw=(d,f,e=io)=>new Promise(r=>anims.push({t:0,d:still?.01:d,f,e,r})),pause=d=>tw(d,()=>{}),fly=(to,d,arc,e=io)=>{const a={p:at.p.clone(),q:at.q.clone(),s:at.s};return tw(d,k=>{const j=e(k),m=io(k);at.p.lerpVectors(a.p,to.p,j);at.p.z+=Math.sin(j*Math.PI)*arc;at.q.slerpQuaternions(a.q,to.q,j);at.s=mix(a.s,to.s,m)},k=>k)},
// out: how far it has sailed. A new trip starts there, and the one before it stops
sailing=(from,d,way)=>{const to=afloat(),me=++trip,k0=out;return tw(d,k=>{if(me===trip)settleAt(sail(from,to,WZ,out=mix(k0,way,k)))})};
// the light of the river between the years: night, with the stars that also stand over the other bank
const N={...TOD.night,cv:0,n:0,mk:.05,l:.85,b:[.0014,.0040,.0110]};const flip=new T.Matrix4().set(1,0,0,0,0,1,0,0,0,0,-1,2*WZ,0,0,0,1),e=new T.Euler,q=new T.Quaternion;
function frame(t,dt){for(const a of[...anims]){a.t+=dt;const k=Math.min(1,a.t/a.d);a.f(a.e(k));if(k>=1){anims.splice(anims.indexOf(a),1);a.r()}}
 const b=still?0:bob,up=BE.hot===over&&over&&!on?1:0;frame.u=(frame.u||0)+(up-(frame.u||0))*Math.min(1,dt*9);raft.position.copy(at.p);raft.position.z+=Math.sin(t*.9)*.0054*at.s*b+frame.u*.010;raft.quaternion.copy(at.q).premultiply(q.setFromEuler(e.set(Math.sin(t*.7)*.05*b,Math.sin(t*.53)*.06*b,0)));raft.scale.setScalar(at.s);raft.updateMatrixWorld();UR.uR.value.setFromMatrix4(raft.matrixWorld);U.uX.value=x;UR.uNi.value=U.uW.value.w*mix(.16,1,ss(.03,.6,at.p.distanceTo(home.p)));
 const wet=on?ss(1.6,2.6,at.p.x*.866+at.p.y*.5):0;UR.uWl.value=wet>0?WZ:-9;twin.visible=wet>0; // over the canal, past the edge of the wharf
 if(twin.visible){twin.matrix.multiplyMatrices(flip,raft.matrixWorld);twin.matrixWorld.copy(twin.matrix);U.uRaft.value.set(raft.position.x,raft.position.y,RAFT.half*at.s,wet);under.draw(R,cam)}else U.uRaft.value.w=0
 shade.material.uniforms.uA.value=Math.max(0,1-(raft.position.z-home.p.z)/.05)*(at.s<1.05?1:0)*.8}
const mixv=v=>x>0?blend(v,N,x):v;
function set(v){on=v;document.body.classList.toggle('cross',v);BE.hold(v)}
// ---------- away from here
const settleAt=o=>{at.p.copy(o.p);at.q.copy(o.q);at.s=o.s};
async function leave(){if(!on)BE.canal(false);if(on||BE.mode!=='idle')return;BE.wake();set(true);C.ahead(state().hour);BE.more(['river','creak','creak2']);const night=inTime(need({...TOD.night}));BE.play('creak2',.6);out=0;view.go(V3(-.03,.16,.10),Y0,-.10,phone?60:50);const mid={p:BE.W(.02,.95,.30),q:qz(.16+.05),s:1.5};await fly(mid,2.5,.07);const here=await patiently(night);if(!on)return;if(!here){view.home();await fly(home,2,.05,outc);set(false);return tell('The other bank did not load. Check your connection and try again.')}
 BE.play('creak',.45);BE.loop('river',.5,3);BE.hush(.05,3);
 view.go(EY,Y0,P0,F0());tw(3.2,k=>x=k);tw(3,k=>bob=k);const go=sailing({p:at.p.clone(),q:at.q.clone(),s:at.s},4.4,1);await pause(1.9);C.open();await go;if(!await C.years(i=>BE.play(i%2?'creak':'creak2',.35)))return;
 if(!await C.ready(state().hour))return;await tw(.5,k=>bob=1-k);BE.fade(.45);await pause(.5);const u=U.uT.value,s=[];for(let i=0;i<(still?1:3);i++){U.uT.value=u+i*1.3;BE.look();R.clear();R.render(S,cam);s.push(C.shrink(canvas))}U.uT.value=u;C.hand(s,{own:state().own,mute:BE.mute,snd:BE.sound()[0]==='running'})}
async function back(){C.close();BE.fade(0);BE.hush(.26,2);BE.loop('river',0,1.5);view.home();tw(2.8,k=>x=1-k);tw(1.5,k=>bob=1-k);await sailing({p:BE.W(.02,.95,.24),q:qz(.16+.05),s:1.5},2.6,0);await fly(home,1.6,.05,outc);BE.play('set1',.4,{r:1.3});set(false)}
C.back.onclick=back;
// ---------- here from the other side: first the river of stars, with the raft where it was; then the bank, then the bench
function begin(){x=1;bob=0;out=1;on=true;settleAt(afloat());document.body.classList.add('cross');BE.hold(true);view.jump(EY,Y0,P0,F0())}
async function arrive(){await C.arrive();tw(1.2,k=>bob=k);BE.play('creak',.4);await pause(.7);await C.gone();const y=tw(3.6,k=>x=1-k);BE.play('toll',.42,{x:1,pan:-.2,at:.6});const g=sailing({p:BE.W(.02,.95,.24),q:qz(.16+.05),s:1.5},3.6,0);await pause(1.4);view.home();await g;tw(1,k=>bob=1-k);await fly(home,2,.05,outc);await y;BE.play('set1',.4,{r:1.3});set(false)}
over=BE.add('Cross to 1298',leave,[HX-.105,HY-.055,0,HX+.105,HY+.055,.165]);
addEventListener('pageshow',ev=>{if(ev.persisted&&on){x=0;bob=0;anims=[];settleAt(home);C.close();BE.fade(0);view.home();set(false)}});
return{C,frame,mix:mixv,leave,back,begin,arrive,at,home,afloat,raft,get x(){return x},set x(v){x=v},get on(){return on},set bob(v){bob=v},settleAt,test(){on=true;x=1;bob=0;out=1;settleAt(afloat());view.jump(EY,Y0,P0,F0())}}
}
