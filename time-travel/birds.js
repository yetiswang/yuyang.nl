// Birds over both rivers: white egrets at Jingde, jackdaws over the canal and round the tower at Utrecht.
// A bird looks along y, its wings reach along x. Every wing bends at the wrist, and each bird keeps its own beat; both happen in the shader.

const BODY = 0, BILL = 1, LEGS = 2, NAPE = 3
// half: from the middle to the tip of a wing, in metres. trunk: [ahead, up, thick] from tail to bill. lead and chord: front edge and depth of the wing, by the way along it.
// rest and stroke: how far shoulder and wrist bend in a glide and in a beat, in radians. beats: a second (an estimate)
const EGRET = {
  half: 0.76, beats: 2.7, rest: [0.1, -0.16], stroke: [0.62, 0.5],
  trunk: [[-0.27, 0.01, 0.012], [-0.17, 0.005, 0.055], [0, 0, 0.085], [0.14, -0.005, 0.075], [0.23, -0.035, 0.05], [0.29, -0.03, 0.034], [0.335, 0.005, 0.033], [0.375, 0.008, 0.02]],
  bill: [[0.37, 0.008, 0.013], [0.49, 0, 0.002]], legs: [[-0.2, -0.02, 0.012], [-0.42, -0.025, 0.007], [-0.64, -0.03, 0.009]],
  lead: k => 0.12 + 0.06 * Math.sin(k * 2.6) - 0.17 * k ** 3, chord: k => 0.31 * (1 - 0.12 * k) * Math.sqrt(1 - k ** 5),
  colours: { [BODY]: [0.86, 0.86, 0.83], [BILL]: [0.72, 0.46, 0.06], [LEGS]: [0.03, 0.03, 0.03], [NAPE]: [0.86, 0.86, 0.83] }, thin: 0.7,
}
const JACKDAW = {
  half: 0.35, beats: 5.2, rest: [0.14, -0.2], stroke: [0.72, 0.45],
  trunk: [[-0.185, 0, 0.03], [-0.12, 0, 0.024], [-0.07, 0, 0.036], [0, 0, 0.045], [0.07, 0.002, 0.04]], nape: [[0.07, 0.002, 0.04], [0.11, 0.008, 0.03], [0.14, 0.008, 0.024]],
  bill: [[0.138, 0.008, 0.014], [0.172, 0.004, 0.002]],
  lead: k => 0.055 + 0.032 * Math.sin(k * 2.8) - 0.09 * k ** 2.5, chord: k => 0.14 * (1 - 0.3 * k) * Math.sqrt(1 - k ** 5),
  colours: { [BODY]: [0.024, 0.026, 0.033], [BILL]: [0.02, 0.02, 0.02], [LEGS]: [0.02, 0.02, 0.02], [NAPE]: [0.15, 0.155, 0.165] }, thin: 0.05,
}

const VERTEX = `attribute vec2 aPart;attribute vec3 aBeat;uniform float uHalf,uMirror;uniform vec2 uRest,uStroke;varying vec3 vP,vN;varying float vPart,vSeen;
void main(){vec3 p=position,n=normal;float side=aPart.x,beat=aBeat.x,power=aBeat.y;
 if(side!=0.){float out_=abs(p.x),wrist=uHalf*.42,k=out_/uHalf;
  float shoulder=mix(uRest.x,uStroke.x*sin(beat)+.10,power),hand=shoulder+mix(uRest.y,uStroke.y*sin(beat-1.15)-.10,power);
  float arm=min(out_,wrist),fingers=max(out_-wrist,0.)*(1.-.24*power*max(cos(beat),0.)); // on the way up the wing is drawn in
  vec2 at=vec2(cos(shoulder),sin(shoulder))*arm+vec2(cos(hand),sin(hand))*fingers;
  p=vec3(side*at.x,p.y-.10*power*k*uHalf*max(cos(beat),0.),at.y+p.z+p.y*.55*power*k*cos(beat)); // and its hind edge trails behind the beat
  float lean=mix(shoulder,hand,smoothstep(.34,.5,k));n=normalize(vec3(-side*sin(lean),-.5*power*k*cos(beat)-.12,cos(lean)));}
 p.z-=.10*power*uHalf*sin(beat); // the body rises as the wings go down
 vec4 at=instanceMatrix*vec4(p,1.);vP=at.xyz;vN=mat3(instanceMatrix)*n;vPart=aPart.y;vSeen=aBeat.z;
 if(uMirror>.5){vP.z=-1.2-vP.z;vN.z=-vN.z;} // upside down under the river of Jingde, .6 metres below the table
 gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);gl_Position.z=0.;}` // no bird is too far to be drawn

const FRAGMENT = `uniform vec3 uColours[4];uniform float uThin;varying vec3 vP,vN;varying float vPart,vSeen;
void main(){if(vSeen<.01||hidden(vP))discard;vec3 n=normalize(vN);if(dot(n,cameraPosition-vP)<0.)n=-n;
 gl_FragColor=vec4(lit(uColours[int(vPart+.5)],n,uThin,vP),vSeen);}`

function shape(T, bird) {
  const place = [], normal = [], part = [], faces = []
  const point = (p, n, side, kind) => (place.push(...p), normal.push(...n), part.push(side, kind), place.length / 3 - 1)
  const tube = (path, kind, x = 0) => {
    const rings = path.map(([y, z, r]) => Array.from({ length: 7 }, (_, i) => { const a = i / 7 * 2 * Math.PI; return point([x + r * Math.cos(a), y, z + r * Math.sin(a)], [Math.cos(a), 0, Math.sin(a)], 0, kind) }))
    for (let i = 0; i + 1 < rings.length; i++) for (let k = 0; k < 7; k++) { const [a, b] = [rings[i], rings[i + 1]], m = (k + 1) % 7; faces.push(a[k], a[m], b[m], a[k], b[m], b[k]) }
  }
  tube(bird.trunk, BODY)
  if (bird.nape) tube(bird.nape, NAPE)
  tube(bird.bill, BILL)
  if (bird.legs) for (const x of [-0.018, 0.018]) tube(bird.legs, LEGS, x)
  for (const side of [-1, 1]) {
    const steps = 14, rows = Array.from({ length: steps + 1 }, (_, i) => {
      const k = i / steps, front = bird.lead(k), deep = Math.max(bird.chord(k), 0.004), feathers = k > 0.45 && i % 2 ? 0.1 : 0
      return [0, 0.35, 1 - feathers].map(q => point([side * k * bird.half, front - q * deep, 0.09 * deep * Math.sin(q * Math.PI)], [0, 0, 1], side, BODY))
    })
    for (let i = 0; i < steps; i++) for (let q = 0; q < 2; q++) faces.push(rows[i][q], rows[i][q + 1], rows[i + 1][q + 1], rows[i][q], rows[i + 1][q + 1], rows[i + 1][q])
  }
  const made = new T.InstancedBufferGeometry()
  made.setIndex(faces)
  for (const [name, values, size] of [['position', place, 3], ['normal', normal, 3], ['aPart', part, 2]]) made.setAttribute(name, new T.Float32BufferAttribute(values, size))
  return made
}

// The same visit brings the same birds: a number between 0 and 1 for a bird, a party or a round
const lot = (...of) => { const x = Math.sin(of.reduce((sum, n, i) => sum + n * [127.1, 311.7, 74.7][i], 19.7)) * 43758.5453; return x - Math.floor(x) }
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t) }

// A flight tells where bird i is at second t, in metres from the visitor, and how hard it beats its wings; nothing when it is not there.
// Egrets pass along the river, 9.2 metres a second: a few not far away, and now and then a line of seven before the mountains.
const PARTIES = [{ first: 0, birds: 4, least: 2, every: 24, start: 1, near: 30, deep: 22, low: 3, high: 7, gap: 4.2, reach: 60 }, { first: 4, birds: 7, least: 7, every: 49, start: 12, near: 85, deep: 30, low: 9, high: 15, gap: 4.6, reach: 125 }]
function egrets(i, t) {
  const party = PARTIES.findLast(p => i >= p.first), own = i - party.first, clock = t + party.start, round = Math.floor(clock / party.every), chance = n => lot(round, party.first, n)
  if (own >= party.least + Math.floor(chance(1) * (party.birds - party.least + 1))) return
  const run = (clock % party.every) * 9.2 - party.reach - own * party.gap * (0.85 + 0.3 * lot(i, round, 5)), way = chance(2) < 0.5 ? -1 : 1
  if (Math.abs(run) > party.reach) return
  const away = party.near + party.deep * chance(3), climb = (chance(4) - 0.35) * 0.05
  return {
    at: [way * run, away + 7 * Math.sin(run * 0.021 + chance(5) * 6) + own * (chance(6) < 0.5 ? 1.1 : -0.7), party.low + (party.high - party.low) * chance(7) + run * climb + 0.5 * Math.sin(run * 0.09 + own * 1.7)],
    power: 1 - 0.95 * smooth(0.72, 0.9, Math.sin(run * 0.06 + own * 0.5 + chance(8) * 6)),
  }
}
// Jackdaws wheel over the canal, and more of them round the tower. Those by the tower are drawn larger than life, or nobody would see them.
const TOWER = [-90.9, 262], AHEAD = [-0.5, 0.866], ACROSS = [0.866, 0.5] // along the canal, and over it to the other side
const jackdaws = over => (i, t) => {
  const own = n => lot(i, n), wander = (n, pace, wide) => wide * Math.sin(t * pace * (0.8 + 0.4 * own(n)) + own(n + 1) * 6.28)
  const power = 0.12 + 0.88 * smooth(-0.35, 0.25, Math.sin(t * (0.7 + 0.5 * own(1)) + own(2) * 6.28))
  if (i < over) {
    const a = t * 0.3 + own(3) * 0.9, along = 42 + 25 * Math.cos(a) + wander(4, 0.6, 4), aside = 6 + 7 * Math.sin(a) + wander(6, 0.5, 3)
    return { at: [AHEAD[0] * along + ACROSS[0] * aside, AHEAD[1] * along + ACROSS[1] * aside, 2 + 0.22 * along + wander(8, 0.8, 1.5) + 1.8 * own(10)], power }
  }
  const way = own(3) < 0.75 ? 1 : -1, a = own(4) * 6.28 + way * t * (0.13 + 0.09 * own(5)), wide = 14 + 26 * own(6)
  return { at: [TOWER[0] + wide * 1.25 * Math.cos(a), TOWER[1] + wide * 0.8 * Math.sin(a), 72 + 34 * own(7) + wander(8, 0.4, 3)], power, size: 2.2 }
}

// light is GLSL: bool hidden(vec3 at) and vec3 lit(vec3 colour,vec3 facing,float thin,vec3 at), in the colours of the scene
// under: a second scene for the same birds upside down, as a river without ripples would show them
function flock(T, scene, bird, count, flight, { material, light, order, under }) {
  const made = shape(T, bird), beat = new T.InstancedBufferAttribute(new Float32Array(count * 3), 3), V = () => new T.Vector3()
  const here = V(), next = V(), before = V(), ahead = V(), right = V(), up = V(), pull = V(), matrix = new T.Matrix4(), size = V()
  made.setAttribute('aBeat', beat.setUsage(T.DynamicDrawUsage))
  // blended, and yet not called transparent: three.js draws what is transparent last, over the table
  const meshes = (under ? [1, 0] : [0]).map(uMirror => {
    const look = { uHalf: bird.half, uRest: new T.Vector2(...bird.rest), uStroke: new T.Vector2(...bird.stroke), uThin: bird.thin, uMirror, uColours: [0, 1, 2, 3].map(k => new T.Vector3(...bird.colours[k])) }
    const mesh = new T.InstancedMesh(made, material(VERTEX, light + FRAGMENT, Object.fromEntries(Object.entries(look).map(([name, value]) => [name, { value }])), { side: T.DoubleSide, blending: T.CustomBlending, blendSrcAlpha: T.OneFactor, depthTest: false, depthWrite: false }), count)
    mesh.frustumCulled = false
    mesh.renderOrder = order
    ;(uMirror ? under : scene).add(mesh)
    return mesh
  })
  const to = (v, found) => v.set(...found.at)
  return {
    get flying() { return meshes[0].visible },
    // seen: 1 by day, 0 by night and for who asked for less movement
    frame(t, seen) {
      for (const mesh of meshes) mesh.visible = seen > 0.01
      if (seen <= 0.01) return
      for (let i = 0; i < count; i++) {
        const now = flight(i, t), then = flight(i, t + 0.25), past = flight(i, t - 0.25)
        if (!now || !then || !past) { beat.setXYZ(i, 0, 0, 0); for (const mesh of meshes) mesh.setMatrixAt(i, matrix.makeScale(0, 0, 0)); continue }
        to(here, now); to(next, then); to(before, past)
        ahead.subVectors(next, before).normalize()
        pull.addVectors(next, before).addScaledVector(here, -2).multiplyScalar(16) // metres a second, each second: in a turn a bird leans into it
        up.set(0, 0, 9.8).add(pull).normalize()
        right.crossVectors(ahead, up).normalize()
        up.crossVectors(right, ahead)
        matrix.makeBasis(right, ahead, up).scale(size.setScalar(now.size || 1)).setPosition(here)
        for (const mesh of meshes) mesh.setMatrixAt(i, matrix)
        beat.setXYZ(i, (t * bird.beats * (0.92 + 0.16 * lot(i, 11)) + lot(i, 12)) * 6.2832, now.power, seen)
      }
      beat.needsUpdate = true
      for (const mesh of meshes) mesh.instanceMatrix.needsUpdate = true
    },
  }
}

// under: the scene of the mirror picture the river looks them up in
export const flyEgrets = (T, scene, look) => flock(T, scene, EGRET, 11, egrets, look)
export const flyJackdaws = (T, scene, look) => flock(T, scene, JACKDAW, look.phone ? 15 : 23, jackdaws(look.phone ? 6 : 9), look)
