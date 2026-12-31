// Clouds over Utrecht that drift with the wind.
//
// Their grain, shape and light are adapted from AllWeatherJS (https://github.com/maxliebscher/AllWeatherJS). Its licence:
//
// MIT License. Copyright (c) 2026 Max Liebscher and AllWeatherJS contributors
// Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files
// (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge,
// publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do
// so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or
// substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING
// BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
// OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
//
// What is different here: the visitor sits still, so the clouds are drawn into one picture of the sky, a strip in each frame. Two
// finished pictures are shown, one fading into the next, and both are carried along by the wind. So the clouds glide in every frame
// and cost little.

const WIND = [20, -4.3] // metres a second, to the right and ahead as the visitor sits; the smoke of the chimneys leans the same way
const BASE = 1300, DEEP = 478, ROUND = 42000 // metres: the foot of the clouds, their height, and the bend of the sky
const BEHIND = -0.65, SEEN = -0.3 // how far the picture reaches behind the visitor, to where the sun stands, and how far it can be seen; 1 is the horizon ahead
const LOW = 0.22 // the light never comes in flatter than this
const GRAIN = 64
const START = 18 // seconds after which the visit begins: the first shadow crosses the town soon after

const f = number => Number.isInteger(number) ? number + '.' : String(number)
const SKY_SHELL = `const vec2 WIND=vec2(${WIND.map(f)});const float BASE=${f(BASE)},DEEP=${f(DEEP)},ROUND=${f(ROUND)},BEHIND=${f(BEHIND)},SEEN=${f(SEEN)},LOW=${f(LOW)};
// how far away a height is, along a look that rises by up
float reach(float up,float height){return sqrt(up*up*ROUND*ROUND+height*(2.*ROUND+height))-up*ROUND;}
`

// For the scene: how much sun, how much light of the sky, and how much cloud in a direction
export const CLOUDS = `uniform sampler2D tCloudA,tCloudB;uniform vec3 uCloud;
${SKY_SHELL}vec4 cloudIn(sampler2D picture,vec3 at,float age){vec3 d=normalize(at-vec3(WIND*age,0.));return textureLod(picture,(d.xy/(1.+d.z)-vec2(-1.,BEHIND))/vec2(2.,1.-BEHIND),0.);}
vec4 cloudOver(vec3 at){return mix(cloudIn(tCloudA,at,uCloud.x),cloudIn(tCloudB,at,uCloud.y),uCloud.z);}
vec4 cloudsAt(vec3 d){return cloudOver(d*reach(d.z,BASE+.33*DEEP));}
// how much sun comes through the clouds to a place, in metres from the visitor
float sunAt(vec3 place,vec3 sun){vec3 d=normalize(vec3(normalize(sun.xy)*sqrt(1.-LOW*LOW),LOW));if(sun.z>LOW)d=sun;return cloudOver(place+d*reach(d.z,BASE+.33*DEEP)).b;}
`

const DRAW = `precision highp float;precision highp sampler3D;
uniform sampler3D tGrain;uniform vec3 uSun;uniform float uClock,uCover;varying vec2 vAt;
${SKY_SHELL}
vec2 grain(vec3 at,float level){return textureLod(tGrain,at,level).rg;}
float density(vec3 p,float h,float level,bool fine){
 if(h<0.||h>1.)return 0.;
 float front=smoothstep(.42,.95,uCover);
 vec3 flow=-vec3(WIND.x,0.,WIND.y)*uClock,moved=p+flow+vec3(-152.,-271.,44.);
 vec3 column=moved-vec3(0.,h*DEEP*.918,0.)+vec3(-51.,6.,32.)*h*h;
 vec2 broad=grain(column/9700.+vec3(.11,.42,.65),0.),lift=grain(column/4480.+vec3(.23,.36,.83),0.);
 float weather=clamp(.5+1.1*(broad.r-.48)+.9*(broad.g-.5),0.,1.);
 vec2 cell=grain(column.zxy*vec3(.000147,.000096,.000168)+vec3(.14,.81,.24),0.);
 float rise=smoothstep(.29,.72,cell.g+.31*(cell.r-.43));
 float up=(lift.g-.5)*.792+(weather-.5)*.779+.132*(lift.r-.46)+.358*(cell.g-.493)+.125*(cell.r-.473);
 float head=.156+1.424*max(0.,up)+.145*rise;
 vec3 q=moved+vec3(-153.,12.,72.)*h*h*(.6+.76*rise)+91.*vec3(lift.g-.45,.4*(lift.r-.53),.52-lift.g);q.y+=32.*(cell.g-.48);
 vec2 billow=grain(q/1320.+vec3(.74,.132,.57),level);
 float belly=(1.-.72*front)*(.13*(billow.r-.47)+.042*(billow.g-.48));
 float base=h-.109+belly+.135*(lift.r-.45)+(.115+.14*front)*(billow.g-.5)+.077*(billow.r-.468)+.092*(weather-.48)+.089*(rise-.45);
 float shelf=1.-smoothstep(-.058,.113,base),tall=(.216-.187*rise)*h*h+(.357-.114*rise)*h*h*h;
 float mass=up+(billow.r-.46)*(.261+.451*h)+.192*(billow.g-.5)-.151-tall+head*h*.37-(.30-.12*front)*shelf;
 mass+=smoothstep(.023,.24,h)*(1.-smoothstep(.247,.599,h))*(.024+.077*(billow.r-.49))*(1.-front)+.433*(uCover-.32);
 mass+=clamp(2.44*h-.51,0.,1.)*(.178*(rise-.46)+.107*(lift.g-.41)+.082*(billow.g-.5));
 mass-=(1.-smoothstep(.318,.587,uCover))*.058;
 mass=max(mass,.097-.57*abs(h-.27)+.28*(billow.r-.465)+.31*(weather-.5)+.25*(lift.g-.5)-.296*(1.-front));
 mass-=.98*(1.-smoothstep(0.,.31,uCover));
 if(mass<-.17)return 0.;
 if(fine){
  vec3 fold=q+(billow.g-.45)*92.*vec3(1.,-.7,.45);
  vec2 grit=grain((fold.yzx+flow.yzx*.09)/345.+vec3(.26,.205,.05),level*.55);
  vec2 fray=grain((fold.zxy+flow.zxy*.19+28.*(grit.g-.48))/94.+vec3(.03,.61,.205),level*.96);
  float curls=((grit.r-.49)*.202+.095*(grit.g-.5))*(.64+.79*h)+.09*(fray.r-.503+.64*(fray.g-.5));
  base+=.49*curls;mass+=1.01*curls;}
 return smoothstep(-.02,.177,mass)*smoothstep(-.033,.088,base)*(1.-smoothstep(.9,1.,h));}

float shade(vec3 p,float h,float rise,float here){ // how much cloud lies between a point and the sun
 float sum=1.27*here,far=6.4;
 for(int i=0;i<5;i++){float y=h+far*rise/DEEP;if(y>=1.||y<0.)break;
  sum+=density(p+uSun*far,y,float(i)*.53,i<2)*(far*.935+5.6);if(sum>126.)break;far=2.2*far+4.4;}
 return .060*sum;}
void main(){
 float r=dot(vAt,vAt);vec3 look=vec3(2.*vAt.x,1.-r,2.*vAt.y)/(1.+r);gl_FragColor=vec4(.7,.7,1.,0.);if(look.y<.004)return; // here y is up
 // the sun that comes through here, on its way down to the town
 vec3 here=look*reach(look.y,BASE+.33*DEEP);float pass=0.,thick=DEEP/6./uSun.y;for(int i=0;i<6;i++){float h=(float(i)+.5)/6.;pass+=density(here+uSun*((h-.33)*DEEP/uSun.y),h,1.2,false);}
 float open=exp(-pass*thick*.012);gl_FragColor.b=open;if(vAt.y<SEEN)return;
 float from=reach(look.y,BASE),span=reach(look.y,BASE+DEEP)-from,part=span/float(STEPS),front=smoothstep(.43,.93,uCover),mu=dot(uSun,look),facing=max(mu,0.);
 float along=from+part*(.054+.892*fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))));
 float level=clamp(log2(max(part/14.,(from+span*.245)*.0012))*.55,0.,2.77),absorb=.045*(1.+.21*front),left=1.,sun=0.,air=0.,far=0.;
 float rim=pow(facing,11.)*.455+pow(facing,132.)*1.52,lobe=.74+.135*mu*mu+rim;
 for(int i=0;i<STEPS;i++){
  if(left<.01)break;
  float h=(look.y*along+along*along/(2.*ROUND)-BASE)/DEEP;vec3 p=look*along;float full=density(p,h,level,true);
  if(full>.002){
   float mass=1.-exp(-full*part*absorb),depth=shade(p,h,uSun.y+along*(mu-look.y*uSun.y)/ROUND,full),roof=density(p+vec3(0.,33.,0.),h+33./DEEP,.83,false);
   float scatter=dot(exp(-depth*vec3(1.06,.376,.098)),vec3(2.1*lobe,.59+.224*rim,.095))*(.78+.22*smoothstep(0.,.48,full));
   sun+=left*mass*scatter;air+=left*mass*(.35+.65*smoothstep(.026,.68,h)+.25*(1.-roof)*(.24+.76*full))*(1.-.392*smoothstep(.15,.83,roof));
   far+=left*mass*along;left*=1.-mass;}
  along+=part;}
 float cover=1.-left;if(cover<.004)return;
 gl_FragColor=vec4(sun/cover/3.,air/cover/1.4,open,cover*exp(-far/cover*(.000115+.000086*front)));}`

// The grain of the clouds: in every point how near it is to the heart of a cell, and a slow wave. It repeats without a seam.
function makeGrain(size) {
  let seed = 1982
  const chance = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296
  const lattice = n => {
    const wide = n + 2, cell = new Float32Array(wide ** 3 * 6), at = (x, y, z) => ((z * wide + y) * wide + x) * 6 // with a rim that repeats
    for (let z = 1; z <= n; z++) for (let y = 1; y <= n; y++) for (let x = 1; x <= n; x++) {
      const turn = chance() * 2 * Math.PI, up = chance() * 2 - 1, flat = Math.sqrt(1 - up * up)
      cell.set([0.08 + 0.84 * chance(), 0.08 + 0.84 * chance(), 0.08 + 0.84 * chance(), Math.cos(turn) * flat, Math.sin(turn) * flat, up], at(x, y, z))
    }
    const other = i => (i + n - 1) % n + 1
    for (let z = 0; z < wide; z++) for (let y = 0; y < wide; y++) for (let x = 0; x < wide; x++) {
      const from = at(other(x), other(y), other(z))
      cell.copyWithin(at(x, y, z), from, from + 6)
    }
    const soft = t => t * t * t * (t * (t * 6 - 15) + 10)
    return (u, v, w, into, slot) => {
      const i = Math.floor(u *= n), j = Math.floor(v *= n), k = Math.floor(w *= n)
      u -= i, v -= j, w -= k
      const su = soft(u), sv = soft(v), sw = soft(w)
      let near = 2, wave = 0
      for (let z = -1; z < 2; z++) for (let y = -1; y < 2; y++) for (let x = -1; x < 2; x++) {
        const c = at(i + x + 1, j + y + 1, k + z + 1), a = x + cell[c] - u, b = y + cell[c + 1] - v, d = z + cell[c + 2] - w
        near = Math.min(near, a * a + b * b + d * d)
        if (x >= 0 && y >= 0 && z >= 0) wave += (x ? su : 1 - su) * (y ? sv : 1 - sv) * (z ? sw : 1 - sw) * ((u - x) * cell[c + 3] + (v - y) * cell[c + 4] + (w - z) * cell[c + 5])
      }
      into[slot] = 1 - Math.sqrt(near)
      into[slot + 1] = wave
    }
  }
  const layers = [5, 11, 21].map(lattice), bytes = new Uint8Array(size ** 3 * 2), pack = value => Math.max(0, Math.min(255, Math.round(value * 255)))
  const found = new Float32Array(6) // of each layer: the cells, and the wave
  let next = 0
  for (let z = 0; z < size; z++) for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    layers.forEach((layer, i) => layer((x + 0.5) / size, (y + 0.5) / size, (z + 0.5) / size, found, 2 * i))
    bytes[next++] = pack(0.48 + 1.3 * (0.59 * found[0] + 0.29 * found[2] + 0.12 * found[4] - 0.5) + 0.19 * found[3])
    bytes[next++] = pack(0.5 + 0.83 * found[1] + 0.3 * found[3] + 0.15 * found[5])
  }
  return bytes
}

export function makeClouds(T, R, { phone, still }) {
  const [width, height] = phone ? [832, 686] : [1280, 1056]
  const grain = new T.Data3DTexture(makeGrain(GRAIN), GRAIN, GRAIN, GRAIN)
  Object.assign(grain, { format: T.RGFormat, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, generateMipmaps: true, wrapS: T.RepeatWrapping, wrapT: T.RepeatWrapping, wrapR: T.RepeatWrapping, unpackAlignment: 1, needsUpdate: true })
  let [shown, next, drawing] = [0, 1, 2].map(() => ({ target: new T.WebGLRenderTarget(width, height, { depthBuffer: false }), clock: 0 }))
  const brush = new T.ShaderMaterial({
    uniforms: { tGrain: { value: grain }, uSun: { value: new T.Vector3() }, uClock: { value: 0 }, uCover: { value: -1 } },
    defines: { STEPS: phone ? 32 : 44 }, depthTest: false, depthWrite: false, fragmentShader: DRAW,
    vertexShader: `varying vec2 vAt;void main(){vAt=vec2(position.x,mix(${f(BEHIND)},1.,position.y*.5+.5));gl_Position=vec4(position.xy,0.,1.);}`,
  })
  const sheet = new T.Mesh(new T.PlaneGeometry(2, 2), brush), scene = new T.Scene(), camera = new T.Camera()
  sheet.frustumCulled = false
  scene.add(sheet)
  const uniforms = { tCloudA: { value: null }, tCloudB: { value: null }, uCloud: { value: new T.Vector3() } }
  const sky = { sun: null, cover: 0 } // for which the present picture is drawn
  let clock = START, row = 0, first = true

  const begin = (sun, cover) => {
    const low = Math.max(sun.z, LOW), flat = Math.sqrt((1 - low * low) / (sun.x ** 2 + sun.y ** 2)) // light also comes at night
    brush.uniforms.uSun.value.set(sun.x * flat, low, sun.y * flat)
    brush.uniforms.uCover.value = 0.1 + 0.135 * cover // the scale of AllWeatherJS: a third is half a sky full, and nine tenths a grey day
    drawing.clock = brush.uniforms.uClock.value = clock
    Object.assign(sky, { sun: sun.clone(), cover })
  }
  const draw = rows => {
    const before = R.getRenderTarget(), { target } = drawing
    target.scissorTest = true
    target.scissor.set(0, row, width, rows)
    R.setRenderTarget(target)
    R.render(scene, camera)
    R.setRenderTarget(before)
    row += rows
    if (row < height) return
    ;[shown, next, drawing] = [next, drawing, shown]
    row = 0
  }
  const show = () => {
    uniforms.tCloudA.value = shown.target.texture
    uniforms.tCloudB.value = next.target.texture
    uniforms.uCloud.value.set(clock - shown.clock, clock - next.clock, first ? 1 : row / height)
  }
  return {
    uniforms,
    // once in each frame: where the sun stands, and how cloudy it is from 0 to 1
    frame(seconds, sun, cover) {
      const other = !sky.sun || sky.sun.angleTo(sun) > 0.01 || Math.abs(sky.cover - cover) > 0.01
      if (!sky.sun || still && other) {
        begin(sun, cover)
        draw(height)
      } else if (!still) {
        clock += seconds
        if (!row) begin(sun, cover)
        const drawn = drawing
        draw(Math.min(height - row, Math.ceil(height / (other ? 12 : 96)))) // another hour: sooner
        if (drawn !== drawing) first = false
      }
      show()
    },
  }
}
