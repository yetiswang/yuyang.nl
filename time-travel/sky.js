// The night sky as it stood over each bank in its own year: the stars that the eye can see, and the Milky Way.
// Both are made from NASA's Deep Star Maps 2020. The moon and the planets are not in it.

const RAD = Math.PI / 180

// Latitude, and where the visitor looks: degrees from north by east. In Utrecht the photograph settles it, the Dom stands
// just west of north there. In Jingde it is a choice: south, as a house there faces.
export const JINGDE = { year: 1298, latitude: 30.3, facing: 180 }
export const UTRECHT = { year: 1473, latitude: 52.09, facing: 15 }

// From one hour to the next time that it is another: the sky turns on, and back only for less than half an hour.
export const onward = (from, to) => from + ((to - from + 24.5) % 24 + 24) % 24 - 0.5

// The part of the sky that stands due south on the visitor's own day of the year, at an hour of the sun: its right ascension in
// degrees. The sky turns once in a day, and in a year once more.
export function southAt(hour) {
  const now = new Date()
  const days = (now.getTime() / 6e4 - now.getTimezoneOffset()) / 1440 - 10957.5 // since noon on 1 January 2000
  return 100.46 + 0.9856474 * days + 15 * hour
}

// Under way the raft sails below one sky, the same on both banks: Jingde on 21 August 1298 in today's calendar, half past seven. That was the
// seventh evening of the seventh month, when the Weaver Girl, whom the rider of the raft meets in the story, crosses the
// Silver River. The Milky Way then comes down to the horizon in the south.
export const SILVER_RIVER = 262.93

// Turns the sky over a bank. `matrix` takes a direction in the scene (right, ahead, up) to its place among the stars of the year 2000.
export function turnSky(matrix, { year, latitude, facing }, dueSouth) {
  const south = dueSouth * RAD
  const lat = latitude * RAD, face = facing * RAD
  const up = [Math.cos(lat) * Math.cos(south), Math.cos(lat) * Math.sin(south), Math.sin(lat)]
  const north = [-Math.sin(lat) * Math.cos(south), -Math.sin(lat) * Math.sin(south), Math.cos(lat)]
  const east = [-Math.sin(south), Math.cos(south), 0]
  const right = east.map((part, i) => part * Math.cos(face) - north[i] * Math.sin(face))
  const ahead = east.map((part, i) => part * Math.sin(face) + north[i] * Math.cos(face))
  const [r, a, u] = [right, ahead, up].map(fromYear(year))
  matrix.set(r[0], a[0], u[0], r[1], a[1], u[1], r[2], a[2], u[2])
}

// The axis of the earth turns slowly, a full round in 26,000 years: places of that year to those of 2000 (Lieske 1979).
function fromYear(year) {
  const t = (year - 2000) / 100, second = RAD / 3600
  const first = (2306.2181 * t + 0.30188 * t * t + 0.017998 * t ** 3) * second
  const last = (2306.2181 * t + 1.09468 * t * t + 0.018203 * t ** 3) * second
  const tilt = (2004.3109 * t - 0.42665 * t * t - 0.041833 * t ** 3) * second
  return ([x, y, z]) => {
    const a = x * Math.cos(last) + y * Math.sin(last), b = y * Math.cos(last) - x * Math.sin(last)
    const c = a * Math.cos(tilt) + z * Math.sin(tilt)
    return [c * Math.cos(first) + b * Math.sin(first), b * Math.cos(first) - c * Math.sin(first), z * Math.cos(tilt) - a * Math.sin(tilt)]
  }
}

// The stars lie in the cells of a cube around us, so that each point of the picture asks eight cells and not nine thousand stars.
// Bright ones shine wider and have larger cells. A star also lies in the next cell when it is near the edge, and one layer deeper
// when a brighter one has its cell. Left out: 45 faint stars that stand close to several brighter ones.
const LARGE = { size: 32, edge: 0.4 }, SMALL = { size: 96, edge: 0.25 }, BRIGHT = 3.6
const LAYERS = [SMALL, SMALL, SMALL, SMALL, LARGE, LARGE, LARGE, LARGE].reduce(
  (all, cell) => [...all, { ...cell, first: all.length ? all.at(-1).first + all.at(-1).size : 0 }], [])
const SIDES = [[0, 1, 2, 1], [0, 1, 2, -1], [1, 0, 2, 1], [1, 0, 2, -1], [2, 0, 1, 1], [2, 0, 1, -1]]

// stars.bin: six bytes for each star, brightest first: right ascension, declination, magnitude, colour
function cells(list) {
  const view = new DataView(list), width = 6 * SMALL.size, height = LAYERS.at(-1).first + LARGE.size
  const data = new Uint8Array(width * height * 4)
  for (let i = 0; i < view.byteLength; i += 6) {
    const ra = view.getUint16(i, true) / 65535 * 360 * RAD, dec = (view.getUint16(i + 2, true) / 65535 * 180 - 90) * RAD
    const faint = view.getUint8(i + 4), colour = view.getUint8(i + 5)
    const layers = LAYERS.filter(layer => (layer.size === LARGE.size) === (faint / 255 * 8.1 - 1.5 < BRIGHT))
    const { size, edge } = layers[0]
    const star = [Math.cos(dec) * Math.cos(ra), Math.cos(dec) * Math.sin(ra), Math.sin(dec)]
    SIDES.forEach(([out, across, along, sign], side) => {
      const far = star[out] * sign
      if (far < 0.4) return
      const x = (star[across] / far * 0.5 + 0.5) * size, y = (star[along] / far * 0.5 + 0.5) * size, own = []
      for (let cx = Math.max(0, Math.floor(x - edge)); cx <= Math.min(size - 1, x + edge); cx++)
        for (let cy = Math.max(0, Math.floor(y - edge)); cy <= Math.min(size - 1, y + edge); cy++) own.push([cx, cy])
      const place = ({ first }, [cx, cy]) => ((cy + first) * width + side * size + cx) * 4
      const layer = layers.find(one => own.every(cell => !data[place(one, cell) + 2]))
      if (layer) for (const cell of own) data.set([
        Math.round((x - cell[0] + edge) / (1 + 2 * edge) * 255), Math.round((y - cell[1] + edge) / (1 + 2 * edge) * 255),
        Math.max(1, 255 - faint), colour], place(layer, cell))
    })
  }
  return { data, width, height }
}

// milky-way.webp is laid out along the Milky Way itself, 45 degrees to either side: longitude 0 in the middle, growing to the left.
// The two points where the columns of such a map meet then lie in the darkest sky, and draw no rays.
export const FILES = { list: 'stars.bin', milk: 'milky-way.webp' }

// What the shader needs. `uSky` is the sky over the bank, `uSilver` the one under way, `uSpot` the size of a faint star, about one point of the page, in radians.
export function skyUniforms(T, list, milk) {
  const { data, width, height } = cells(list), stars = new T.DataTexture(data, width, height, T.RGBAFormat)
  stars.minFilter = stars.magFilter = T.NearestFilter
  stars.needsUpdate = true
  return { tStar: { value: stars }, tMilk: { value: milk }, uSky: { value: new T.Matrix3() }, uSilver: { value: new T.Matrix3() }, uSpot: { value: 0.0011 } }
}

// realSky(turned, d): the light from direction d in the scene, under a sky turned by turnSky. The shader has `uT`, its clock.
export const SKY = `uniform sampler2D tStar,tMilk;uniform mat3 uSky,uSilver;uniform float uSpot;
// from the places of 2000 to places along the Milky Way: its middle, a quarter turn further, its pole
const mat3 ALONG=mat3(-.0548756,-.8734371,-.4838350,.4941094,-.4448296,.7469822,-.8676661,-.1980764,.4559838);
vec3 starIn(vec3 v,int side,vec2 p,float size,float edge,int first){
 vec2 cell=min(floor((p*.5+.5)*size),size-1.);
 vec4 s=texelFetch(tStar,ivec2(int(cell.x)+side*int(size),int(cell.y)+first),0);
 if(s.b==0.)return vec3(0.);
 vec2 q=(cell+s.rg*(1.+2.*edge)-edge)/size*2.-1.;float sign=side%2==0?1.:-1.;
 vec3 off=normalize(side<2?vec3(sign,q):side<4?vec3(q.x,sign,q.y):vec3(q,sign))-v;
 float r=dot(off,off),faint=(1.-s.b)*8.1-1.5,big=clamp((3.4-faint)/4.4,0.,1.),z=uSpot*(.54+1.05*big);
 float light=exp(-r/(2.*z*z))+.035*big*exp(-sqrt(r)/(z*3.4))*smoothstep(.0120,.0050,sqrt(r));
 light*=4.6*exp2(-.78*faint)*(.80+.20*sin(uT*(1.3+3.*s.r)+s.g*40.));
 return light*mix(vec3(.74,.88,1.22),vec3(1.28,.86,.52),s.a);}
vec3 stars(vec3 v){
 vec3 a=abs(v);int side;vec2 p;
 if(a.x>=a.y&&a.x>=a.z){side=v.x>0.?0:1;p=v.yz/a.x;}else if(a.y>=a.z){side=v.y>0.?2:3;p=v.xz/a.y;}else{side=v.z>0.?4:5;p=v.xy/a.z;}
 return ${LAYERS.map(({ size, edge, first }) => `starIn(v,side,p,${size}.,${edge},${first})`).join('+')};}
vec3 milkyWay(vec3 v){
 vec3 g=v*ALONG;vec3 m=textureLod(tMilk,vec2(.5-atan(g.y,g.x)/6.2831853,clamp(.5+asin(clamp(g.z,-1.,1.))/1.5707963,0.,1.)),0.).rgb;m*=m;
 return mix(dot(m,vec3(.3,.5,.2))*vec3(.86,.95,1.16),m,.40)*.20;}
vec3 realSky(mat3 turned,vec3 d){
 vec3 v=normalize(turned*d);float air=exp(-.16*(1./(max(d.z,0.)+.06)-1.)); // low stars shine through more air
 return(milkyWay(v)+stars(v))*air;}
`
