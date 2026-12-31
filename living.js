// The two pictures on the home pages move: the water ripples, the flame sways, and what it lights flickers with it.
// The picture is drawn again on a canvas over itself. assets/time/<year>-map.webp says where: above the share of
// water in every spot, below it the share of light that comes from the flame (scripts/make-entrance.py).
(function () {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || (navigator.connection || {}).saveData) return

  // horizon, how fast the water runs to the right, tip and foot of the flame, all as shares of the picture
  const BANKS = {
    1298: { water: [0.278, 0.10], flame: [0.3475, 0.7286, 0.772] },
    1473: { water: [0.345, -0.05], flame: [0.3063, 0.6118, 0.6463] }
  }
  const LIT = { 1298: { dawn: 0.8, day: 0, dusk: 0.8, night: 1 }, 1473: { dawn: 0.5, day: 0.25, dusk: 0.6, night: 1 } }

  const CORNERS = 'attribute vec2 at; varying vec2 u; void main() { u = vec2(at.x, 1. - at.y); gl_Position = vec4(at * 2. - 1., 0., 1.); }'
  const PICTURE = `precision highp float;
    varying vec2 u; uniform sampler2D picture, map; uniform float time, lit, wide; uniform vec2 water; uniform vec3 flame;
    float share(vec2 q) { return texture2D(map, vec2(q.x, clamp(q.y, .002, .998) * .5)).r; }
    float dice(vec2 p) { p = fract(p * vec2(.1031, .1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
    // height of a soft random surface and how much it leans to each side
    vec3 swell(vec2 p) {
      vec2 i = floor(p), f = p - i, k = f * f * f * (f * (f * 6. - 15.) + 10.), dk = 30. * f * f * (f * (f - 2.) + 1.);
      float a = dice(i), b = dice(i + vec2(1., 0.)), c = dice(i + vec2(0., 1.)), d = dice(i + 1.);
      return vec3(a + (b - a) * k.x + (c - a) * k.y + (a - b - c + d) * k.x * k.y,
                  dk * (vec2(b - a, c - a) + (a - b - c + d) * k.yx));
    }
    float gust(float t) { return swell(vec2(t, 7.3)).x - .5; }
    void main() {
      vec2 q = u, lean = vec2(0.);
      float w = share(u);
      if (w > .01) {
        // the spot on the water, seen from a seat just above it
        float down = max(u.y - water.x, .0035);
        vec2 p = vec2((u.x - .5) * wide, 1.) * .34 / down, run = vec2(water.y, .035) * time;
        float pixel = .34 / (down * down) / 900.;  // how much water one line of the picture covers there
        lean = swell(p * vec2(1.1, .8) - run * 1.5).yz * .5
             + swell(p.yx * vec2(2.9, 2.3) + run.yx * vec2(-4., 3.1) + 9.).zy * .34 * smoothstep(.5, .1, pixel)
             + swell(p * vec2(7.1, 6.3) - run * 7.7 + 31.).yz * .2 * smoothstep(.22, .04, pixel);
        vec2 to = u + lean * vec2(.35, 1.) * mix(.0018, .0165, smoothstep(0., .34, down));
        q = mix(u, to, min(w, share(to)));
      }
      // the flame sways from its foot, the tip most
      float up = (flame.z - u.y) / (flame.z - flame.y), beside = (u.x - flame.x) * wide / (flame.z - flame.y);
      float near = lit * smoothstep(.0, .5, up) * smoothstep(1.9, 1.1, up) * smoothstep(.6, .25, abs(beside));
      q.x += near * up * (gust(time * 2.1 - up * .9) * .5 + gust(time * 5.3 - up * 2.2) * .3) * (flame.z - flame.y) / wide;
      q.y += near * up * gust(time * 3.1 + 40.) * .16 * (flame.z - flame.y);
      vec3 c = texture2D(picture, q).rgb;
      c *= 1. + w * lean.y * .28;
      float light = texture2D(map, vec2(u.x, .5 + clamp(u.y, .002, .998) * .5)).r * lit;
      c *= 1. + light * (gust(time * 1.7) * .26 + gust(time * 6.1 + 20.) * .16);
      gl_FragColor = vec4(c, 1.);
    }`

  function load(address) {
    return new Promise((done, failed) => {
      const image = new Image()
      image.onload = () => done(image)
      image.onerror = failed
      image.src = address
    })
  }

  function program(gl) {
    const made = gl.createProgram()
    ;[[gl.VERTEX_SHADER, CORNERS], [gl.FRAGMENT_SHADER, PICTURE]].forEach(([kind, text]) => {
      const shader = gl.createShader(kind)
      gl.shaderSource(shader, text)
      gl.compileShader(shader)
      gl.attachShader(made, shader)
    })
    gl.linkProgram(made)
    if (!gl.getProgramParameter(made, gl.LINK_STATUS)) throw new Error('living.js: ' + gl.getProgramInfoLog(made))
    gl.useProgram(made)
    return made
  }

  async function wake(still) {
    const year = still.dataset.bank
    const hour = still.src.match(/-([a-z]+)\.webp/)[1]
    const [picture, map] = await Promise.all([load(still.currentSrc || still.src), load(`/assets/time/${year}-map.webp`)])
    const canvas = document.createElement('canvas')
    canvas.width = picture.naturalWidth
    canvas.height = picture.naturalHeight
    const gl = canvas.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'low-power' })
    if (!gl) return
    const made = program(gl)
    const at = name => gl.getUniformLocation(made, name)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 2, 0, 0, 2]), gl.STATIC_DRAW)
    gl.enableVertexAttribArray(0)
    gl.vertexAttribPointer(gl.getAttribLocation(made, 'at'), 2, gl.FLOAT, false, 0, 0)
    ;[picture, map].forEach((image, i) => {
      gl.activeTexture(gl.TEXTURE0 + i)
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture())
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, image)
      ;[gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(side => gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE))
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    })
    gl.uniform1i(at('picture'), 0)
    gl.uniform1i(at('map'), 1)
    gl.uniform1f(at('wide'), canvas.width / canvas.height)
    gl.uniform1f(at('lit'), LIT[year][hour])
    gl.uniform2fv(at('water'), BANKS[year].water)
    gl.uniform3fv(at('flame'), BANKS[year].flame)
    const time = at('time')
    gl.viewport(0, 0, canvas.width, canvas.height)

    let asked = 0
    function paint(now) {
      gl.uniform1f(time, now / 1000)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    }
    function draw(now) {
      paint(now)
      asked = requestAnimationFrame(draw)
    }
    canvas.addEventListener('webglcontextlost', () => { cancelAnimationFrame(asked); canvas.remove() })
    paint(performance.now())  // so that it never shows black
    still.after(canvas)
    new IntersectionObserver(seen => {
      cancelAnimationFrame(asked)
      if (seen[seen.length - 1].isIntersecting) asked = requestAnimationFrame(draw)
    }).observe(canvas)
  }

  document.querySelectorAll('.travel-spread img[data-bank]').forEach(still => {
    const start = () => wake(still).catch(error => console.warn(error))
    if (still.complete && still.naturalWidth) start()
    else still.addEventListener('load', start, { once: true })
  })
})()
