import { MathUtils, Vector3, type OrthographicCamera, type Vector2 } from 'three'
import type { Place } from './places.ts'

// Match the resting Blender view. Move on a sphere around the same pivot,
// so the focal point and apparent scale stay fixed during the orbit.
const focus = new Vector3(2, 1.31, 2)
const distance = Math.hypot(8, 7.62, 8)
const elevation = Math.asin(7.62 / distance)
const limit = MathUtils.degToRad(4)
export function orbit(
  camera: OrthographicCamera,
  angles: Vector2,
  pointer: Vector2,
  dt: number,
  reduced: boolean,
) {
  if (reduced) angles.set(0, 0)
  else angles.lerp(pointer, -Math.expm1(-3 * dt))
  const yaw = Math.PI / 4 + limit * angles.x
  const pitch = elevation + limit * angles.y
  camera.position.setFromSphericalCoords(distance, Math.PI / 2 - pitch, yaw).add(focus)
  camera.lookAt(focus)
  camera.updateMatrixWorld()
}

// Local landmarks above the six destinations, in the GLB's world units.
const landmarks: Record<Place, [number, number, number]> = {
  about: [3.31, 2.1, 0.77],
  works: [3.209, 0.654, 2.161],
  writing: [1.1, 1.0, 1.61],
  cinema: [0.65, 1.93, 2.34],
  uses: [1.615, 1.66, 0.532],
  books: [0.41, 2.83, 1.12],
}
export function projectLabel(out: Vector3, key: Place, camera: OrthographicCamera) {
  return out.set(...landmarks[key]).project(camera)
}
