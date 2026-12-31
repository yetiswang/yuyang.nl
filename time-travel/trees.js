// The trees that move: the willow on our own wharf, the limes beyond the bridge, the elder and the vine in the yard across the water. Trunk and twigs are a grown shape; every shoot is a curve of four points with its leaves set along it here,
// so a whole crown fits in a small file. How each twig gives way and how much light each shoot gets were worked out beforehand.
// The wind is a few slow waves blowing across the canal. Twigs and shoots answer it the way a damped pendulum does: long ones late and wide, short ones quick.

// leaves: on one shoot. long, half: size of a leaf in metres. along, out, down: where a leaf points, from the shoot, away from it, to the ground.
// wood, tip: how far the outer twigs move and how far a shoot leans, by its length, in a steady wind. sway, pace: how quick the wood and a shoot are, radians a second
// foot: of the trunk, in a group of the middle one, seen from the seat; its mirror image is laid at that distance. tone: the middle of the ramp, and how much the shoots differ; tones: the part of it each plant of a group takes
const KINDS = {
  willow: { foot: [-10.049, 14.4055, -1.3], leaves: 30, long: 0.098, half: 0.0076, along: 0.8, out: 0.62, down: 0.22, wood: 0.10, sway: 3.1, tip: 0.13, pace: L => 6.2 / Math.sqrt(L), damp: 0.16,
    ramp: [[0.034, 0.046, 0.018], [0.080, 0.104, 0.036], [0.155, 0.172, 0.056], [0.33, 0.26, 0.050]], under: [0.165, 0.195, 0.125] },
  lime: { foot: [-32.857, 66.707, -1.3], leaves: 18, long: 0.17, half: 0.062, along: 0.3, out: 0.8, down: 0.35, wood: 0.17, sway: 1.7, tip: 0.12, pace: L => 4.6 / Math.sqrt(L), damp: 0.18,
    ramp: [[0.13, 0.055, 0.010], [0.34, 0.165, 0.018], [0.58, 0.36, 0.034], [0.30, 0.27, 0.040]], under: [0.55, 0.38, 0.075] },
  yard: { foot: [-0.6450, 36.1156, -1.3], leaves: 16, long: 0.135, half: 0.042, along: 0.35, out: 0.8, down: 0.3, wood: 0.075, sway: 3.4, tip: 0.13, pace: L => 6 / Math.sqrt(L), damp: 0.2, tone: [0.5, 1], tones: [[0.6, 1], [0, 0.42]],
    ramp: [[0.17, 0.024, 0.012], [0.40, 0.18, 0.028], [0.085, 0.105, 0.026], [0.42, 0.30, 0.04]], under: [0.17, 0.18, 0.085] },
}
const ACROSS = [0.6393, 0.7689, 0] // the wind over the ground (Blender worked with the same)
const HOURS = ['dawn', 'day', 'dusk', 'night', 'lamp']

const WAVES = `const float PACE[5]=float[5](.42,.93,1.72,2.9,4.7),GUST[5]=float[5](.62,.48,.34,.20,.11),SHIFT[5]=float[5](.3,2.1,4.4,1.2,5.5);
// how far a thing leans at time t; own and damp: its pace and how soon it comes to rest. 1: what a steady wind does
float lean(float t,float own,float damp){float x=1.;for(int i=0;i<5;i++){float r=PACE[i]/own,a=1.-r*r,b=2.*damp*r;x+=GUST[i]*sin(PACE[i]*t+SHIFT[i]-atan(b,a))/sqrt(a*a+b*b);}return x;}
const vec3 BLOW=vec3(${ACROSS.join(',')});uniform float uWood,uSway,uTip,uDamp,uDown;
float late(vec3 p){return uT-dot(p,BLOW)/2.6;} // a gust crosses the crown at 2.6 metres a second
vec3 wood(vec3 p,vec3 give){float t=late(p);return p+give*uWood*lean(t,uSway,.13)+cross(BLOW,vec3(0.,0.,1.))*length(give)*uWood*.35*(lean(t*.8+17.,uSway*.84,.13)-1.);}`
const TONE = `vec3 shown(vec3 c,float gain){vec3 q=clamp(mix(c*12.92,1.055*pow(max(c,vec3(.0031)),vec3(1./2.4))-.055,step(.0031308,c)),0.,1.)*gain;q=pow(max(q*1.36,0.),vec3(.94));q=clamp(q/(1.+.17*pow(q,vec3(2.6))),0.,1.);q+=.40*(q-.42)*(1.-q)*q;return lin(clamp(q*vec3(1.03,.995,.965),0.,1.));} // the same print as the pictures
const float GAIN[5]=float[5](1.05,1.,1.12,1.5,1.5);uniform float uAmb[5],uBark[5];uniform vec3 uSunC[5],uSunD[5];
float part(int h){return h<4?uW[h]:uL;}
vec3 passing(vec3 c,float share,vec3 at){float gone=uW.w<1.?(1.-sunAt(at,uSu))*share:0.;c*=(1.-.76*gone)*mix(vec3(1.),vec3(.95,1.,1.08),gone);return mix(c,c*vec3(.50,.66,1.05)*1.05,uX);}`
const PAINT = `vec3 paint(vec3 c){vec2 v=(gl_FragCoord.xy*uPx-uV)*1.2;c*=1.-.20*smoothstep(.25,1.35,length(v));return pow(max(c,0.),vec3(1./2.2));}`

const LEAF = `attribute vec3 aA,aB,aC,aD,aGive;attribute vec4 aShoot;uniform sampler2D tGrown;uniform vec4 uLeaf;uniform vec3 uSet,uRamp[4],uUnder;uniform vec2 uTone;varying vec3 vC,vAt;
void main(){float k=position.x,seed=aShoot.y,h=h1(vec2(k*1.37+3.,seed*91.)),h2=h1(vec2(k*2.11+9.,seed*57.)),s=.06+.94*(k+.5+.5*(h-.5))/uLeaf.x,t=1.-s,reach=aShoot.x;
 vec3 move=wood(aA,aGive)-aA,a=aA+move,b=aB+move,c=aC+move,d=aD+move;float when=late(aA),x2=uTip*reach*lean(when-.25,aShoot.w,uDamp),x3=uTip*reach*lean(when-.55,aShoot.w,uDamp),side=uTip*reach*.4*(lean(when*.9+31.+seed*3.,aShoot.w,uDamp)-1.);
 vec3 over=cross(BLOW,vec3(0.,0.,1.));b+=BLOW*x2*.12;c+=(BLOW*x2+over*side)*.55;d+=BLOW*x3+over*side;c.z+=.25*x2*x2/reach;d.z+=.5*x3*x3/reach; // a shoot keeps its length: leaning, it rises
 vec3 p=t*t*t*a+3.*s*t*t*b+3.*s*s*t*c+s*s*s*d,T=normalize(3.*t*t*(b-a)+6.*s*t*(c-b)+3.*s*s*(d-c)),u=normalize(cross(T,vec3(.31,.83,.2))),w=cross(T,u);
 float gust=clamp(.5*lean(when,5.,.3),.1,1.6),flap=uT*(5.5+3.5*h2)+h*40.,q=2.39996*k+seed*6.283+.42*gust*sin(flap);vec3 o=cos(q)*u+sin(q)*w,dir=normalize(T*uSet.x+o*uSet.y-vec3(0.,0.,uSet.z*(1.+.35*gust*sin(flap*.83+2.))));
 float L=uLeaf.y*(.65+.5*h2)*(1.-.45*s*s*s),D=distance(p,cameraPosition),thin=uLeaf.z,wide=max(thin,.55*D*uPx);vec3 e=normalize(cross(dir,o)),n=normalize(cross(e,dir));wide*=clamp((thin/wide-h1(vec2(k*3.7+1.,seed*33.)))*6.+1.,0.,1.);
 p+=position.y==1.?dir*L:position.y==0.?vec3(0.):dir*L*.42+e*wide*position.z; // thinner than a dot of the screen: drawn wider, and as many left out as makes up for it
 vec3 eye=normalize(cameraPosition-p);float tone=clamp(uTone.x+uTone.y*(seed-.5)+.34*(h-.5),0.,1.);vec3 leaf=tone<.45?mix(uRamp[0],uRamp[1],tone/.45):mix(uRamp[1],uRamp[2],(tone-.45)/.55);if(h2>.94)leaf=uRamp[3];else if(dot(n,eye)<0.)leaf=mix(leaf,uUnder,.6);
 float f=max(0.,(s-.1)/.3),i=min(floor(f),2.),g=f-i;vec3 sum=vec3(0.),lit=vec3(0.);for(int m=0;m<5;m++){float pm=part(m);if(pm<=.002)continue;ivec2 at=ivec2(m*4+int(i),int(aShoot.z));vec4 l=mix(texelFetch(tGrown,at,0),texelFetch(tGrown,at+ivec2(1,0),0),clamp(g,0.,1.));
  float ns=dot(n,uSunD[m]),same=ns*dot(n,eye)>0.?.55:.45;vec3 sun=uSunC[m]*l.a*(abs(ns)*same+.05*pow(max(dot(reflect(-uSunD[m],n*sign(ns)),eye),0.),18.)),sky=l.rgb*l.rgb*uAmb[m]*(.82+.36*h2);vec3 now=shown(leaf*(sky+sun),GAIN[m])*pm;if(m<4){sum+=now;lit+=pm*sun/(sky+sun+1e-4);}else sum+=now*.9;}
 vC=passing(sum,lit.g,aA);vAt=p;if(uDown>0.)p.z=-3.2-p.z;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`
const BARK = `attribute vec3 aGive,aL0,aL1,aL2,aL3,aL4;varying vec3 vAt,vP,vL[5];void main(){vec3 p=wood(position,aGive);vP=position;vAt=p;vL[0]=aL0;vL[1]=aL1;vL[2]=aL2;vL[3]=aL3;vL[4]=aL4;if(uDown>0.)p.z=-3.2-p.z;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`

export default function growTree(T, scene, { kind, file, COM, HID, uniforms, phone, order, mirrored, upturned }) {
  const K = KINDS[kind], foot = K.foot, from = 4 + new DataView(file).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 4, from - 4)))
  const TYPES = { int16: Int16Array, uint8: Uint8Array, uint16: Uint16Array }, get = n => { const [at, size, type] = head.at[n]; return new TYPES[type](file, from + at, size) }
  const world = (list, one, moved) => { const a = new Float32Array(list.length); for (let i = 0; i < a.length; i += 3) { const x = list[i] / one, y = list[i + 1] / one; a[i] = -0.5 * x - 0.866 * y; a[i + 1] = 0.866 * x - 0.5 * y; a[i + 2] = list[i + 2] / one; if (moved) for (const j of [0, 1, 2]) a[i + j] += foot[j] } return a }
  const n = head.shoots, leaves = phone ? Math.round(K.leaves * 0.6) : K.leaves
  const own = { uWood: { value: K.wood }, uSway: { value: K.sway }, uTip: { value: K.tip }, uDamp: { value: K.damp }, uDown: { value: 0 }, uLeaf: { value: new T.Vector4(leaves, K.long, K.half * (phone ? 1.5 : 1), 0) }, uSet: { value: new T.Vector3(K.along, K.out, K.down) }, uRamp: { value: K.ramp.map(c => new T.Vector3(...c)) }, uUnder: { value: new T.Vector3(...K.under) }, uTone: { value: new T.Vector2(...(K.tone || [0.42, 0.32])) }, tGrown: { value: null },
    uAmb: { value: HOURS.map(h => head.hours[h].amb) }, uBark: { value: HOURS.map(h => head.hours[h].wood) }, uSunC: { value: HOURS.map(h => new T.Vector3(...head.hours[h].sun)) }, uSunD: { value: HOURS.map(h => new T.Vector3(...head.hours[h].dir)) } }
  const grown = own.tGrown.value = new T.DataTexture(new Uint8Array(get('L')), 20, n); grown.needsUpdate = true
  const material = (vertexShader, fragmentShader, o) => new T.ShaderMaterial({ uniforms: { ...uniforms, ...own }, vertexShader: COM + WAVES + TONE + vertexShader, fragmentShader: COM + HID + fragmentShader, side: T.DoubleSide, ...o })

  const crown = new T.InstancedBufferGeometry(), corners = [], index = []
  for (let k = 0; k < leaves; k++) { corners.push(k, 0, 0, k, 0.42, 1, k, 1, 0, k, 0.42, -1); const b = k * 4; index.push(b, b + 1, b + 2, b, b + 2, b + 3) }
  crown.setAttribute('position', new T.Float32BufferAttribute(corners, 3)); crown.setIndex(index); crown.instanceCount = n
  const A = world(get('A'), head.scale, true), curve = new T.InstancedInterleavedBuffer(A, 12); ['aA', 'aB', 'aC', 'aD'].forEach((name, i) => crown.setAttribute(name, new T.InterleavedBufferAttribute(curve, 3, i * 3)))
  crown.setAttribute('aGive', new T.InstancedBufferAttribute(world(get('M'), 6000), 3))
  const shoot = new Float32Array(n * 4); for (let i = 0; i < n; i++) { let L = 0; for (let j = 0; j < 9; j += 3) L += Math.hypot(A[i * 12 + j + 3] - A[i * 12 + j], A[i * 12 + j + 4] - A[i * 12 + j + 1], A[i * 12 + j + 5] - A[i * 12 + j + 2]); const f = (i * 0.61803) % 1, [low, high] = K.tones ? K.tones[head.first.filter(from => from <= i).length - 1] : [0, 1]; shoot.set([L, low + (high - low) * f, i, K.pace(L)], i * 4) }
  crown.setAttribute('aShoot', new T.InstancedBufferAttribute(shoot, 4))
  const foliage = new T.Mesh(crown, material(LEAF, PAINT + 'varying vec3 vC,vAt;uniform float uDown;void main(){if(uDown<.5&&hid(vAt))discard;gl_FragColor=vec4(uDown>0.?pow(vC,vec3(1./2.2)):paint(vC),1.);}'))

  const wood = new T.BufferGeometry(), light = get('W')
  wood.setAttribute('position', new T.BufferAttribute(world(get('V'), head.scale, true), 3)); wood.setAttribute('aGive', new T.BufferAttribute(world(get('B'), 6000), 3)); wood.setIndex(new T.BufferAttribute(new Uint16Array(get('F')), 1))
  const shine = new T.InterleavedBuffer(new Uint8Array(light), 20); HOURS.forEach((_, i) => wood.setAttribute('aL' + i, new T.InterleavedBufferAttribute(shine, 3, i * 4, true)))
  const trunk = new T.Mesh(wood, material(BARK, PAINT + TONE + `uniform float uDown;varying vec3 vAt,vP,vL[5];void main(){if(uDown<.5&&hid(vAt))discard;float a=atan(vP.y-(${foot[1].toFixed(4)}),vP.x-(${foot[0].toFixed(4)})),g=textureLod(tW,vec2(a*1.1,vP.z*.16),1.5).b*.62+textureLod(tW,vec2(a*2.7+.3,vP.z*.55),1.).g*.38;vec3 bark=mix(mix(vec3(.018,.014,.011),vec3(.060,.049,.038),smoothstep(.30,.52,g)),vec3(.13,.108,.085),smoothstep(.52,.72,g)),c=vec3(0.);
for(int m=0;m<5;m++){float pm=part(m);if(pm>.002)c+=shown(bark*vL[m]*vL[m]*uBark[m],GAIN[m])*pm;}c=passing(c,.35,vAt);gl_FragColor=vec4(uDown>0.?pow(c,vec3(1./2.2)):paint(c),1.);}`))
  for (const m of [trunk, foliage]) { m.frustumCulled = false; m.renderOrder = order; scene.add(m) }
  // the same tree upside down, for the canal
  mirrored?.value.set(foot[0], foot[1], 0, 1)
  const meshes = [trunk, foliage], twins = !upturned ? [] : meshes.map(m => { const { vertexShader, fragmentShader, uniforms: own_ } = m.material, twin = new T.Mesh(m.geometry, new T.ShaderMaterial({ vertexShader, fragmentShader, side: T.DoubleSide, uniforms: { ...own_, uDown: { value: 1 } } })); twin.frustumCulled = false; upturned.add(twin); return twin })
  return { meshes, twins }
}
