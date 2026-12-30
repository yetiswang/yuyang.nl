// The flame of both banks: the oil lamp in Jingde, the candle in Utrecht, the light in the cellar.
// A real flame of this size glows from a third of the way up. Below that you look through it to the wick,
// and its foot has a thin blue edge. In still air it stands almost still, and now and then it flutters.

const HIGH = 0.040 // metres from foot to tip; the foot is 3 mm under the end of the wick
export const PLANE = { width: 0.060, height: 0.064, foot: 0.014 } // room for the lean and the glow; `foot`: how far it reaches under the wick

// How hard the flame flutters at this moment: 0 at rest, 1 in the middle of a flutter of a second or two.
export function flutter(t) {
  const air = Math.sin(t * 0.83 + 0.4) + 0.6 * Math.sin(t * 1.37 + 2.1) + 0.4 * Math.sin(t * 2.9 + 1.2)
  const k = Math.min(1, Math.max(0, (air - 0.85) / 0.6))
  return k * k * (3 - 2 * k)
}

// The strength of the light, about 1. The drawn flame takes the same number, so both rise and fall together.
export const brightness = (t, shake) => 1 + 0.012 * Math.sin(t * 2.3) + 0.008 * Math.sin(t * 5.1 + 1) +
  shake * (0.11 * Math.sin(t * 13 + 2 * Math.sin(t * 3.1)) + 0.07 * Math.sin(t * 21 + Math.sin(t * 5.3)) - 0.06)

// How far the light moves with the flame, in metres.
export const tremble = (t, shake) => [Math.sin(t * 7.1), Math.sin(t * 5.3) * 0.7, Math.sin(t * 9.7) * 0.7]
  .map(way => way * (0.0002 + 0.0014 * shake))

// One moment of a candle: its light and the drawn flame get the same strength.
export function burn(t, {still, lit, gust, drawn, light, home}) {
  const shake = still ? 0 : flutter(t)
  const look = drawn.material.uniforms
  look.uFl.value = light.uK.value = lit * (still ? 1 : brightness(t, shake)) * (1 - 0.6 * gust)
  look.uSh.value = shake
  look.uWd.value = gust * 1.3 + (still ? 0 : 0.05 * Math.sin(t * 0.7) + 0.25 * shake * Math.sin(t * 1.3))
  drawn.visible = lit > 0.01
  if (still) return
  const [x, y, z] = tremble(t, shake)
  light.uL.value.set(home.x + x, home.y + y, home.z + z)
}

// vec3 flame(...): light at a point of the plane. `uv` of the plane, seconds, strength (0 to 1.2), flutter (0 to 1), wind.
export const FLAME = `
vec3 flame(vec2 uv,float t,float burn,float shake,float wind){
 vec2 p=vec2((uv.x-.5)*${PLANE.width.toFixed(4)},uv.y*${PLANE.height.toFixed(4)}-${PLANE.foot.toFixed(4)}); // metres from the end of the wick
 float blow=min(abs(wind),1.),high=${HIGH.toFixed(4)}*mix(.30,1.,min(burn,1.25))*(1.-.24*blow),y=(p.y+.003)/high,u=clamp(y,0.,1.);
 float x=p.x-.010*wind*pow(u,1.4)-shake*u*u*(.0022*sin(t*9.+1.-u*3.)+.0012*sin(t*17.-u*6.)); // the wind bends it, a flutter snakes upwards
 float w=.0102*pow(u,.46)*pow(1.-u,.74)*(1.+shake*.16*sin(u*8.-t*24.)*smoothstep(.15,.6,u))+1e-5,r=abs(x)/w; // half as wide as this at the edge
 float body=smoothstep(1.,.42,r)*step(0.,y)*step(y,1.);
 float soot=smoothstep(.10,.56,u+.10*min(r,1.)*min(r,1.)),hot=soot*smoothstep(.85,.0,r)*smoothstep(1.02,.55,u); // the dark cone around the wick
 vec3 c=mix(vec3(1.,.33,.045),vec3(1.,.68,.27),hot)*(.8+4.6*hot)*soot*body;
 c+=vec3(.95,.30,.06)*.14*smoothstep(.75,.1,r)*step(0.,y)*step(y,1.)*smoothstep(.0,.2,u)*(1.-soot); // the cone is a thin brown veil
 c+=vec3(.05,.17,1.)*.36*smoothstep(.34,.0,u)*(smoothstep(.30,.72,r)*smoothstep(1.06,.80,r)+.35*body)*step(0.,y); // the blue edge
 vec2 e=(p-vec2(0.,-.0004))/vec2(.0007,.0010);c+=vec3(1.,.20,.03)*1.6*exp(-dot(e,e)); // the glowing end of the wick
 return c;}`
