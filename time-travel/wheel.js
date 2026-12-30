import{unpak}from'./pak.js';
// The turning type table. Loaded at the start, except with ?v=bench.
export default async function({T,S,U,mat,move,geo,tex,get,X,PRE,phone,BIG,rel,V3,Eu,play,still,WC,WF}){
 const C=WC,FLOOR=-.026,S5=Math.PI*2/5,SZ=.0262,DEEP=.0245,HR=.667,names='同器知濟求';
 const jobs=[['Wa','W_alb',{srgb:1,max:phone?2048:BIG}],['Wo','W_orm',{max:2048}],['Wn','W_nrm',{max:phone?1024:2048}],['Ha','H_alb',{srgb:1,max:phone?2048:BIG}],['Ho','H_orm',{max:2048}],['Hn','H_nrm',{max:phone?2048:BIG}]].map(async([k,f,o])=>{X[k]=await tex((phone?PRE.replace('-','s-'):PRE)+f+'.avif',o)});
 jobs.push(tex(phone?'gs-glyphs.avif':'glyphs.avif',{an:8,max:phone?2048:3072}).then(t=>X.gl=t));for(let i=0;i<5;i++)jobs.push(tex(`print${i}.webp`).then(t=>X['pr'+i]=t));
 const bin=await unpak(await get(PRE+'wheel.pak'));await Promise.all(jobs);
 const hn=new DataView(bin).getUint32(0,true),HD=JSON.parse(new TextDecoder().decode(new Uint8Array(bin,4,hn))),G=k=>geo(HD[k],bin,4+hn);
 const root=new T.Group();root.position.copy(C);S.add(root);
 // frame: one fifth, five times, and the hub
 const sg=G('W_sec'),parts=[];for(let i=0;i<5;i++){const m=rel(new T.Mesh(sg,move('W',{uLb:{value:3.6}})));m.rotation.z=-Math.PI/2+i*S5;root.add(m);parts.push(m)}
 {const m=rel(new T.Mesh(G('W_hub'),move('W',{uLb:{value:3.6}})));root.add(m);parts.push(m)}
 // small type: a box with a worn edge, set about fourteen hundred times
 const g=new T.InstancedBufferGeometry(),P=[],N=[],I=[],h=SZ/2,b=.0009,quad=(a,n)=>{const k=P.length/3;for(const v of a){P.push(...v);N.push(...n)}I.push(k,k+1,k+2,k,k+2,k+3)};
 quad([[-h+b,-h+b,0],[h-b,-h+b,0],[h-b,h-b,0],[-h+b,h-b,0]],[0,0,1]);
 for(let k=0;k<4;k++){const c=[1,0,-1,0][k],s=[0,1,0,-1][k],r=(x,y,z)=>[x*c-y*s,x*s+y*c,z],q=Math.SQRT1_2;quad([r(h-b,-h+b,0),r(h,-h,-b),r(h,h,-b),r(h-b,h-b,0)],[c*q,s*q,q]);quad([r(h,-h,-b),r(h,-h,-DEEP),r(h,h,-DEEP),r(h,h,-b)],[c,s,0])}
 g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));g.setIndex(I);
 let seed=11;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647},M=[],A=[],m4=new T.Matrix4(),q4=new T.Quaternion(),one=V3(1,1,1);let n=0;
 for(const ro of[.712,.618,.5265,.435,.3435])for(let j=0;j<3;j++){const r=ro-.0016-.0285*(j+.5);for(let s=4;s>=0;s--){const pad=.0095/r+SZ/2/r,a0=-S5/2+pad,a1=S5/2-pad,k=Math.floor((a1-a0)*r/.0271)+1;for(let i=k-1;i>=0;i--){const a=a0+(a1-a0)*i/(k-1);if(ro>.7&&Math.abs(r*Math.sin(a))<.0445+.0025+SZ/2+.001)continue;const cell=n<1000?n:Math.floor(rnd()*1000);n++;if(rnd()<.014)continue;const th=-Math.PI/2+s*S5+a;m4.compose(V3(r*Math.cos(th),r*Math.sin(th),(rnd()-.5)*.0021-.0007),q4.setFromEuler(new T.Euler((rnd()-.5)*.03,(rnd()-.5)*.03,th+Math.PI/2+(rnd()-.5)*.035)),one);M.push(...m4.elements);A.push(cell,rnd(),rnd(),rnd())}}}
 g.instanceCount=A.length/4;const mb=new T.InstancedInterleavedBuffer(new Float32Array(M),16,1);for(let i=0;i<4;i++)g.setAttribute('m'+i,new T.InterleavedBufferAttribute(mb,4,i*4));g.setAttribute('aC',new T.InstancedBufferAttribute(new Float32Array(A),4));
 const small=new T.Mesh(g,mat(`attribute vec4 m0,m1,m2,m3,aC;varying vec3 vN,vP,vO,vT,vB;varying vec4 vC;varying float vZ;void main(){mat4 I=mat4(m0,m1,m2,m3);vO=position;vC=aC;vZ=normal.z;mat3 r=mat3(modelMatrix)*mat3(I);vN=r*normal;vT=r[0];vB=r[1];vec4 w=modelMatrix*I*vec4(position,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
`varying vec3 vN,vP,vO,vT,vB;varying vec4 vC;varying float vZ;uniform sampler2D tG;vec3 gt(vec2 p){p=clamp(p,.02,.98);float c=vC.x,x=mod(c,32.),y=floor(c/32.);return texture(tG,vec2((x+p.x)/32.,1.-(y+1.-p.y)/32.)).rgb;}
void main(){vec3 n=normalize(vN),g=n,V=normalize(uCam-vP);vec2 q=vO.xy/${SZ};float s1=texture(tWav,vec2(q.x*.42+vC.w*7.1,(q.y+vO.z*30.)*.045+vC.z*3.3)).b,s2=texture(tWav,q*.13+vC.zw*5.).b,tone=clamp(.5+(s1-.5)*1.5+(s2-.5)*.8,0.,1.);
 float used=smoothstep(.22,.42,vC.z);vec3 al=mix(vec3(.115,.056,.025),vec3(.47,.275,.150),tone)*mix(.60,1.12,vC.y)*mix(1.12,.74,used);float ro=.56,ao=smoothstep(-.017,-.0008,vO.z);ao=mix(.03,1.,ao);
 if(vZ>.9){vec2 u=vec2(.5-q.x,.5+q.y);vec3 c=gt(u);const float e=.016;float du=gt(u+vec2(e,0.)).g-gt(u-vec2(e,0.)).g,dv=gt(u+vec2(0.,e)).g-gt(u-vec2(0.,e)).g;n=normalize(n+(normalize(vT)*du-normalize(vB)*dv)*1.25);float m=smoothstep(.25,.7,c.r),wear=smoothstep(.30,.62,s2+.25*s1);
  al*=mix(1.,.42,c.b*used*(1.-m));al=mix(al,vec3(.0125,.0115,.0115),m*used*mix(1.,.72,wear));al=mix(al,al*1.18,m*(1.-used));ro=mix(ro,.33+.2*s1,m*used);ao*=1.-.62*c.b*(1.-m);}
 vec3 L=uL-vP;float d2=dot(L,L);L/=sqrt(d2);float nl=max(dot(n,L),0.),sh=min(shade(tSS,vP+g*.0012,.0030),shade(tSM,vP+g*.0014,.0046));vec3 F0=vec3(.04),c=al*(LI/3.1416/d2*nl*sh*ao*FLM*3.6+amb(n)*ao*uDn*uSk);vec2 ab=kar(ro,max(dot(n,V),.02));c+=envr(reflect(-V,n),ro)*(F0*ab.x+ab.y)*ao*.8;c+=lampSpec(n,V,L,d2,ro,F0)*sh*ao*FLM;gl_FragColor=vec4(veil(c,.93),1.);}`,{tG:{value:X.gl}}));small.frustumCulled=false;root.add(small);
 // the dark under the type
 const fl=new T.Mesh(new T.CircleGeometry(.735,60),new T.MeshBasicMaterial({color:0x020101}));fl.position.z=FLOOR-.002;root.add(fl);
 // five large pieces
 const heroes=[...names].map((c,i)=>{const grp=new T.Group(),m=rel(new T.Mesh(G('H'+i),move('H',{uLb:{value:3.6}})));m.frustumCulled=false;grp.add(m);S.add(grp);const box=m.geometry.boundingBox;m.material.uniforms.uTop.value=box.max.z;return{c,i,g:grp,m,box,p:V3(),q:new T.Quaternion(),hp:V3(),hq:new T.Quaternion(),up:0,out:false}});
 const W={root,heroes,C,a:0,v:0,drag:false,on:true,n:A.length/4};let Z=C.z,trav=0,tick2=0,rub=null;
 const place=()=>{root.rotation.z=W.a+WF+Math.PI/2;root.updateMatrixWorld(true);for(const m of parts)m.material.uniforms.uR.value.setFromMatrix4(m.matrixWorld);for(const h of heroes){const t=WF+h.i*S5+W.a;h.hp.set(C.x+HR*Math.cos(t),C.y+HR*Math.sin(t),Z+FLOOR-h.box.min.z+.0012);h.hq.copy(Eu(0,0,t+Math.PI/2));if(!h.out){h.p.copy(h.hp);h.q.copy(h.hq)}}};place();
 W.show=v=>{W.on=v;root.visible=v;for(const h of heroes)h.g.visible=v};
 W.near=()=>Math.round(W.a/S5)*S5;
 W.front=()=>((-Math.round(W.a/S5))%5+5)%5;
 W.to=i=>{const t=-i*S5;return t+Math.round((W.a-t)/(Math.PI*2))*Math.PI*2};
 W.tick=(dt,free,snd,sink=0)=>{root.position.z=Z=C.z-sink*1.5;const a0=W.last??W.a;if(free&&!W.drag){const s=Math.min(1,Math.max(0,(1.1-Math.abs(W.v))/.8)),k=s*s*(3-2*s);W.v+=-(W.a-W.near())*9*k*dt;W.v*=Math.exp(-dt*(.95+4.2*k));W.a+=W.v*dt}
  const d=Math.abs(W.a-a0);W.last=W.a;trav+=d;tick2+=d;const sp=d/Math.max(dt,.001);W.sp=(W.sp||0)+(sp-(W.sp||0))*.2;
  if(trav>.50+.25*Math.sin(W.a*7)){trav=0;play(Math.sin(W.a*5)>0?'creak':'creak2',Math.min(.55,.16+W.sp*.16),{r:.72+Math.min(.5,W.sp*.16)})}if(tick2>.145){tick2=0;play('tap3',Math.min(.16,.03+W.sp*.05),{r:.55})}snd(Math.min(.55,W.sp*.24));place()};
 // where on the table a ray lands: the angle round the hub, or null
 W.hit=ray=>{const o=ray.origin,d=ray.direction;if(d.z>=0)return null;const t=(C.z-o.z)/d.z,x=o.x+d.x*t-C.x,y=o.y+d.y*t-C.y,k=(.262-o.y)/d.y,e=o.z+d.z*k,r=Math.hypot(x,y);return(e>0||Math.abs(o.x+d.x*k)>.86)&&r<.765&&r>.05?{a:Math.atan2(y,x),r,x,y}:null};
 return W}
