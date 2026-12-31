// The reeds and the short grass on the bank at Jingde: stems, leaves, plumes and blades that stand in the scene, and a wind that travels through them.

const WATER = -0.6 // height of the river, in metres from the table top
// where they stand: middle and spread across and away, how many, and between which heights. Reeds root in mud, so the picture of the bank has mud at
// these places and stones elsewhere: it was made in Blender with the same list
const CLUMPS = [
  [-2.35, 2.05, 0.3, 0.2, 78, 1.05, 1.75], [-1.62, 2.3, 0.15, 0.1, 30, 0.62, 1.15], [-3.3, 1.8, 0.28, 0.28, 50, 1.2, 1.9], [-4.3, 1, 0.4, 0.5, 54, 1.2, 1.9],
  [2.55, 2.1, 0.28, 0.18, 66, 1, 1.65], [1.92, 2.35, 0.12, 0.08, 20, 0.55, 0.95], [3.4, 1.9, 0.28, 0.28, 46, 1.2, 1.9], [4.4, 1, 0.4, 0.5, 54, 1.2, 1.9],
  [-0.72, 2.42, 0.055, 0.03, 7, 0.25, 0.42], [1.22, 2.42, 0.05, 0.03, 6, 0.22, 0.38],
]

const VERTEX = `attribute vec4 aLeaf;attribute vec2 aTone;uniform float uT,uWd,uTall;uniform sampler2D tWav;varying vec3 vP,vN;varying vec4 vLeaf;varying vec2 vTone;varying float vDry;
const vec3 WIND=vec3(.96,.28,0.);
void main(){vec3 foot=instanceMatrix[3].xyz,p=mat3(instanceMatrix)*position;float size=length(instanceMatrix[2].xyz),tall=uTall*size,q=aLeaf.x,t=aLeaf.y;
 // a gust is a slow wave of air that runs over the bank with the river; each plant answers in its own time
 float gust=smoothstep(.40,.64,textureLod(tWav,foot.xy*vec2(.034,.020)-uT*vec2(.0115,.0020),2.5).b),own=foot.x*1.7+foot.y*2.3;
 float lean=.035+.15*gust+.22*uWd+(.016+.030*gust+.03*uWd)*sin(uT*(1.55+.35*sin(foot.x*9.))+own),b=lean*q*q*tall;
 p+=WIND*b;p.z-=.5*b*b/max(q*tall,.05);
 float beat=sin(uT*(3.2+2.4*aLeaf.z)+aLeaf.z*41.+t*2.4)*(.006+.028*gust+.030*uWd);
 p+=(WIND*(.070*gust+.090*uWd)+vec3(0.,0.,1.)*beat+WIND.yxz*beat*.6)*t*t*size;
 vP=foot+p;vN=mat3(instanceMatrix)*normal+vec3(0.,0.,beat*9.*t);vLeaf=aLeaf;vTone=aTone;vDry=fract(own*7.31);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`

const FRAGMENT = `varying vec3 vP,vN;varying vec4 vLeaf;varying vec2 vTone;varying float vDry;
void main(){vec3 g=normalize(vN),V=normalize(uCam-vP);if(dot(g,V)<0.)g=-g;float side=abs(vLeaf.w),t=vLeaf.y;bool plume=vTone.y>.5,grass=vTone.y<-.5;
 float dry=clamp(vTone.x*.75+vDry*.45-.15+.8*smoothstep(.72,1.,t),0.,1.);
 vec3 al=plume?mix(vec3(.24,.185,.125),vec3(.46,.38,.28),vTone.x):mix(vec3(.050,.092,.026),vec3(.235,.200,.070),dry);
 if(!plume&&t>0.)al*=(1.+.55*smoothstep(.16,.03,side))*(.93+.10*sin(vLeaf.w*26.)); // the rib and the veins
 float deep=grass?mix(.16,.62,t):smoothstep(-.62,.35,vP.z),thin=plume?.8:grass?.42:t>0.?.75:.08;
 vec3 day=amb(g)*mix(.30,1.,deep)+amb(-g)*thin*(plume?vec3(1.):vec3(.90,1.05,.42))*mix(.22,1.,deep);
 day+=amb(reflect(-V,g))*(.04+.35*pow(1.-abs(dot(g,V)),4.))*deep*(plume?0.:1.)/max(al,.05);
 vec3 L=uL-vP;float d2=dot(L,L),nl=dot(g,L)/sqrt(d2);
 vec3 c=al*(day*uDn*uSk*1.05+LI/3.1416/d2*(max(nl,0.)+.6*thin*max(-nl,0.)+.08)*FLM);
 gl_FragColor=vec4(veil(c,.93),1.);}`

function chance(seed) {
  const uniform = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296
  return { uniform, between: (a, b) => a + (b - a) * uniform(), around: (middle, spread) => middle + spread * Math.sqrt(-2 * Math.log(1 - uniform())) * Math.cos(2 * Math.PI * uniform()) }
}

// The points and faces of one shape. Each point knows how high on the stem it hangs, how far along its leaf it is, whose leaf, and on which side of the rib;
// its tone says how dry it is and what it belongs to: a leaf (0), a plume (1) or short grass (-1).
function outline(T, R) {
  const place = [], normal = [], leaf = [], tone = [], faces = []
  const point = (p, n, l, c) => (place.push(p.x, p.y, p.z), normal.push(n.x, n.y, n.z), leaf.push(...l), tone.push(...c), place.length / 3 - 1)
  // a band across the path of its rib, thin at the end; two points across, or three with a raised rib
  const band = (path, { width, over, hang, shade, kind = 0, bend = 1 }) => {
    const row = [], id = R.uniform(), last = path.length - 1
    path.forEach((p, i) => {
      const t = i / last, along = path[Math.min(i + 1, last)].clone().sub(path[Math.max(i - 1, 0)]).normalize(), across = along.clone().cross(over)
      if (across.lengthSq() < 1e-6) across.set(1, 0, 0)
      across.normalize()
      const face = along.clone().cross(across), w = width * Math.min(1, t * 7 + 0.35) * (1 - t) ** 0.7, c = [Math.min(1, Math.max(0, shade * (0.55 + 0.6 * t))), kind]
      row.push((kind ? [-1, 1] : [-1, 0, 1]).map(s => point(p.clone().addScaledVector(across, s * w).addScaledVector(face, s ? 0 : w * 0.35), face.clone().addScaledVector(across, -s * 0.35).normalize(), [hang, Math.max(t * bend, 0.001), id, s], c)))
    })
    for (let i = 0; i < last; i++) for (let k = 0; k + 1 < row[i].length; k++) faces.push(row[i][k], row[i][k + 1], row[i + 1][k + 1], row[i][k], row[i + 1][k + 1], row[i + 1][k])
  }
  const shape = () => {
    const made = new T.BufferGeometry()
    made.setIndex(faces)
    for (const [name, values, size] of [['position', place, 3], ['normal', normal, 3], ['aLeaf', leaf, 4], ['aTone', tone, 2]]) made.setAttribute(name, new T.Float32BufferAttribute(values, size))
    return made
  }
  return { point, band, faces, shape }
}

// One reed, tall metres high, foot at zero.
function plant(T, R, tall, { plume, coarse }) {
  const V = (x, y, z) => new T.Vector3(x, y, z), up = V(0, 0, 1), { point, band, faces, shape } = outline(T, R)
  const joints = 12, tilt = V(R.around(0.1, 0.1), R.around(-0.02, 0.08), 0), own = R.between(0.1, 1), stem = []
  for (let i = 0; i <= joints; i++) { const q = i / joints; stem.push(tilt.clone().multiplyScalar(tall * q * q).add(V(0, 0, tall * q * (1 - 0.06 * q * q)))) }
  const sides = coarse ? 3 : 5, rings = stem.map((p, i) => Array.from({ length: sides }, (_, k) => {
    const a = k / sides * 2 * Math.PI, out = V(Math.cos(a), Math.sin(a), 0)
    return point(p.clone().addScaledVector(out, 0.0034 * (1 - 0.6 * i / joints)), out, [i / joints, 0, 0, 0], [own, 0])
  }))
  for (let i = 0; i < joints; i++) for (let k = 0; k < sides; k++) { const [a, b] = [rings[i], rings[i + 1]], n = (k + 1) % sides; faces.push(a[k], a[n], b[n], a[k], b[n], b[k]) }
  for (let i = 2; i < joints; i++) {
    if (R.uniform() > 0.93) continue
    const a = i % 2 * Math.PI + R.around(0, 0.75), long = tall * R.between(0.24, 0.44) * (1.12 - 0.03 * i), out = V(Math.cos(a), Math.sin(a) * 0.8, 0), drop = R.between(0.35, 1.25), steps = coarse ? 5 : 9
    const path = Array.from({ length: steps + 1 }, (_, j) => { const t = j / steps; return stem[i].clone().addScaledVector(out, long * t * (1 - 0.12 * t)).add(V(0, 0, long * (0.78 * t - drop * t * t))) })
    band(path, { width: R.between(0.005, 0.01) * Math.min(1, 0.45 + tall * 0.5), over: R.uniform() < 0.8 ? up : out, hang: i / joints, shade: own + R.between(-0.2, 0.3) })
  }
  if (plume) {
    const top = stem[joints], way = top.clone().sub(stem[joints - 1]).normalize(), long = tall * 0.21, lean = V(R.around(0.6, 0.3), R.around(0, 0.2), 0)
    for (let i = 0; i < (coarse ? 34 : 80); i++) {
      const q = R.uniform(), a = R.between(0, 6.3), l = long * 0.33 * (1 - 0.72 * q) * R.between(0.6, 1.1), from = top.clone().addScaledVector(way, long * q).addScaledVector(lean, long * 0.55 * q * q)
      const out = V(Math.cos(a), Math.sin(a), R.between(0.5, 1.6)).normalize().addScaledVector(lean, 0.5)
      band(Array.from({ length: 4 }, (_, j) => from.clone().addScaledVector(out, l * j / 3).add(V(0, 0, -l * 0.5 * (j / 3) ** 2))), { width: coarse ? 0.0021 : 0.0013, over: V(0, 1, 0), hang: 1, shade: R.uniform(), kind: 1, bend: 0.35 })
    }
  }
  return shape()
}

// One tuft of short grass, one high, foot at zero.
function tuft(T, R, { coarse }) {
  const V = (x, y, z) => new T.Vector3(x, y, z), { band, shape } = outline(T, R), steps = coarse ? 3 : 5, own = R.between(0, 0.8)
  for (let i = 0; i < (coarse ? 11 : 17); i++) {
    const a = R.between(0, 6.3), out = V(Math.cos(a), Math.sin(a), 0), from = out.clone().multiplyScalar(R.between(0, 0.22)), long = R.between(0.45, 1.1), fall = R.between(0.1, 0.75)
    band(Array.from({ length: steps + 1 }, (_, j) => { const t = j / steps; return from.clone().addScaledVector(out, long * fall * t * t).add(V(0, 0, long * (t - 0.32 * fall * t * t))) }), { width: R.between(0.011, 0.02), over: out, hang: 0, shade: own + R.between(-0.2, 0.3), kind: -1 })
  }
  return shape()
}

// The bank falls to the water; away is how far beyond the water's edge a spot lies, in metres.
const height = (away, y) => Math.min(-0.42, WATER - 0.075 * away + 0.05 * Math.max(0, 1.7 - y))
// above 0 the ground is grown over; the picture of the ground (made in Blender) was drawn with the same line
const green = (away, u) => -1.22 + 0.3 * Math.sin(u * 1.3 + 0.8) + 0.2 * Math.sin(u * 3.1 + 2.1) + 0.1 * Math.sin(u * 7.3 + 0.4) - away

function stand(T, scene, shape, places, material) {
  const mesh = new T.InstancedMesh(shape, material, places.length)
  places.forEach((m, i) => mesh.setMatrixAt(i, m))
  mesh.frustumCulled = false
  mesh.renderOrder = -4.5 // after the picture of the bank, which has no depth of its own
  scene.add(mesh)
}

export function growGrass(T, scene, mat, { phone }) {
  const R = chance(23), kinds = Array.from({ length: 6 }, () => [])
  for (let left = phone ? 900 : 2000; left > 0;) {
    // the bank runs straight ahead and turns round the seat at the sides, as in the picture
    const away = R.between(-2.5, -0.7), d = away + 3.32, angle = R.between(-1.3, 1.3), far = d / Math.cos(Math.min(0.902, Math.abs(angle)))
    if (R.uniform() > far / 3.2) continue
    const x = 0.02 + far * Math.sin(angle), y = -0.7 + far * Math.cos(angle), u = Math.abs(angle) < 0.902 ? x : Math.sign(angle) * (d * 1.265 + (Math.abs(angle) - 0.902) * far)
    const lush = green(away, u) + 0.35 * Math.sin(x * 5.1 + 1.3) * Math.sin(y * 4.3 + 0.7)
    left--
    if (R.uniform() > lush / 0.7) continue
    kinds[left % kinds.length].push(new T.Matrix4().makeRotationZ(R.between(0, 6.3)).scale(new T.Vector3().setScalar(R.between(0.05, 0.11) * (1 + Math.min(1, lush)))).setPosition(x, y, height(away, y) - 0.005))
  }
  for (const places of kinds) stand(T, scene, tuft(T, R, { coarse: phone }), places, mat(VERTEX, FRAGMENT, { uTall: { value: 1 } }, { side: T.DoubleSide, transparent: true, blending: T.NoBlending }))
}

// mat makes a material that knows the light of the scene
export function growReeds(T, scene, mat, { phone }) {
  const R = chance(11), kinds = [[1.5, true], [1.5, true], [1.4, false], [1.55, false], [0.9, false], [0.85, false], [0.32, false]].map(([tall, plume]) => ({ tall, plume, places: [] }))
  for (const [x, y, wide, deep, count, low, high] of CLUMPS) for (let i = 0; i < count * (phone ? 0.6 : 1); i++) {
    const tall = R.between(low, high), fit = kinds.filter(kind => tall > 1 ? kind.tall > 1 : tall > 0.5 ? kind.tall < 1 && kind.tall > 0.5 : kind.tall < 0.5)
    const at = [R.around(x, wide), Math.min(2.68, R.around(y, deep))], away = at[1] - 2.62
    const kind = fit[Math.floor(R.uniform() * fit.length)]
    kind.places.push(new T.Matrix4().makeRotationZ(R.around(0, 0.5)).scale(new T.Vector3().setScalar(tall / kind.tall)).setPosition(at[0], at[1], height(away, at[1]) - 0.02))
  }
  for (const { tall, plume, places } of kinds) {
    if (places.length) stand(T, scene, plant(T, R, tall, { plume, coarse: phone }), places, mat(VERTEX, FRAGMENT, { uTall: { value: tall } }, { side: T.DoubleSide, transparent: true, blending: T.NoBlending }))
  }
}
