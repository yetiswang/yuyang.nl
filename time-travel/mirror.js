// What moves above the water also has to be seen in it. It stands upside down in a picture of its own; the river follows each
// ray of the eye through its ripples, off the water, and looks up there what the ray meets: the way of Water.js of three.js.

// GLSL. spot: a direction (x,y,z,0) or a place (x,y,z,1) below the water, in the upside-down world
// One picture can have more than one storey, each a whole view: what is near in the lowest, what is far above it, so that something can lie between the two.
export const MIRROR = `uniform mat4 projectionMatrix;
#ifndef STOREYS
#define STOREYS 1.
#endif
vec4 met(sampler2D picture,vec4 spot,float storey){vec4 q=projectionMatrix*viewMatrix*spot;vec2 at=q.xy/q.w*.5+.5;return q.w>0.&&at==clamp(at,0.,1.)?texture(picture,vec2(at.x,(at.y+storey)/STOREYS)):vec4(0.);}
vec4 met(sampler2D picture,vec4 spot){return met(picture,spot,0.);}
// a ray that leaves the water at one place meets the upright plane at ship.xy that faces the eye; ship.z is the half width of the hull
vec4 aboard(sampler2D picture,vec3 ship,vec3 water,vec3 ray,float storey){vec2 to=normalize(ship.xy-cameraPosition.xy);float far=max(0.,dot(ship.xy-water.xy,to)-ship.z)/max(dot(ray.xy,to),.05);return met(picture,vec4(water+vec3(ray.xy,-ray.z)*far,1.),storey);}
vec4 aboard(sampler2D picture,vec3 ship,vec3 water,vec3 ray){return aboard(picture,ship,water,ray,0.);}
`

export function mirrorPicture(T, { depth = false, storeys = 1 } = {}) {
  const scenes = Array.from({ length: storeys }, () => new T.Scene()), size = new T.Vector2(), clear = new T.Color()
  const picture = new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, depthBuffer: depth })
  const into = (renderer, work) => {
    const [target, alpha] = [renderer.getRenderTarget(), renderer.getClearAlpha()]
    renderer.getClearColor(clear)
    renderer.setRenderTarget(picture)
    const done = work()
    renderer.setRenderTarget(target)
    renderer.setClearColor(clear, alpha)
    return done
  }
  return {
    scene: scenes[0], far: scenes[1], texture: picture.texture,
    draw(renderer, camera) { // half as fine as the screen: the ripples blur more than that
      renderer.getDrawingBufferSize(size).multiplyScalar(0.5).ceil()
      if (picture.width !== size.x || picture.height !== size.y * storeys) picture.setSize(size.x, size.y * storeys)
      into(renderer, () => {
        renderer.setClearColor(0, 0)
        renderer.clear()
        scenes.forEach((scene, storey) => {
          picture.viewport.set(0, storey * size.y, size.x, size.y)
          renderer.setRenderTarget(picture)
          renderer.render(scene, camera)
        })
      })
    },
    warm: (renderer, camera) => into(renderer, () => Promise.all(scenes.map(scene => renderer.compileAsync(scene, camera)))), // before it is needed, or the first picture stutters
  }
}
