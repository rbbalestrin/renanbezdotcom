// Exercise the shipped Draco binary and view, independent of WebGL support.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import * as THREE from 'three'
import { orbit, projectLabel } from '../src/components/view.ts'
import { targets, places } from '../src/components/places.ts'

const data = readFileSync('public/library.glb')
const limit = 20 + data.readUInt32LE(12)
const json = JSON.parse(data.subarray(20, limit))
assert(json.extensionsRequired.includes('KHR_draco_mesh_compression'))
const load = new Function(
  'require',
  '__dirname',
  readFileSync('public/draco/draco_wasm_wrapper.js', 'utf8') + ';return DracoDecoderModule',
)
const d = await load(
  createRequire(import.meta.url),
  import.meta.dirname,
)({ wasmBinary: readFileSync('public/draco/draco_decoder.wasm') })
const decoder = new d.Decoder()
const material = new THREE.MeshBasicMaterial({ side: THREE.FrontSide })
let tris = 0
const objects = json.nodes.map((n) => {
  const prim = json.meshes[n.mesh].primitives[0]
  const ext = prim.extensions.KHR_draco_mesh_compression
  const { byteOffset = 0, byteLength } = json.bufferViews[ext.bufferView]
  const bytes = new Int8Array(data.buffer, data.byteOffset + limit + 8 + byteOffset, byteLength)
  const buf = new d.DecoderBuffer(),
    mesh = new d.Mesh()
  buf.Init(bytes, bytes.length)
  assert(decoder.DecodeBufferToMesh(buf, mesh).ok())
  const g = new THREE.BufferGeometry()
  for (const [name, id] of Object.entries(ext.attributes)) {
    const attr = decoder.GetAttributeByUniqueId(mesh, id)
    const a = new d.DracoFloat32Array()
    decoder.GetAttributeFloatForAllPoints(mesh, attr, a)
    const values = Float32Array.from({ length: a.size() }, (_, i) => a.GetValue(i))
    g.setAttribute(
      name === 'POSITION' ? 'position' : 'uv',
      new THREE.BufferAttribute(values, attr.num_components()),
    )
    d.destroy(a)
  }
  const face = new d.DracoInt32Array()
  const indices = []
  for (let i = 0; i < mesh.num_faces(); i++) {
    decoder.GetFaceFromMesh(mesh, i, face)
    for (let j = 0; j < 3; j++) indices.push(face.GetValue(j))
  }
  g.setIndex(indices)
  tris += mesh.num_faces()
  ;[face, mesh, buf].forEach((x) => d.destroy(x))
  const o = new THREE.Mesh(g, material)
  o.name = n.name
  return o
})
console.log(tris, 'triangles in', objects.length, 'meshes,', data.length, 'bytes')

const cam = new THREE.OrthographicCamera(-3.075, 3.075, 3.075, -3.075, 0.1, 30)
const ray = new THREE.Raycaster()
const samples = {
  works: [543, 660],
  about: [698, 469],
  books: [392, 321],
  uses: [560, 347],
  writing: [380, 463],
  cinema: [278, 372],
  dog: [292, 663],
  fire: [226, 522],
}
assert(!objects.some((o) => o.name.startsWith('Cat') || o.name.startsWith('Gato')))
assert(objects.filter((o) => o.name.startsWith('Dog')).length === 8)
assert.equal(json.images.length, 1)
const angles = new THREE.Vector2()
const extreme = new THREE.Vector2(1, 1)
orbit(cam, angles, extreme, 1 / 60, false)
assert(angles.x > 0 && angles.x < 0.06)
orbit(cam, angles, extreme, 1, true)
assert(angles.length() === 0)
const origin = new THREE.Vector3(2, 1.31, 2)
const distances = new Set()
const label = new THREE.Vector3()
const viewOffsets = [0, -1, 1]
for (const dx of viewOffsets)
  for (const dy of viewOffsets) {
    orbit(cam, angles, new THREE.Vector2(dx, dy), 20, false)
    distances.add(cam.position.distanceTo(origin).toFixed(6))
    for (const key of Object.keys(places)) {
      projectLabel(label, key, cam)
      assert(Math.abs(label.x) < 0.83 && Math.abs(label.y) < 0.87, key + ' label outside view')
      assert((1 - label.y) * 450 < samples[key][1] - 18, key + ' label too low')
    }
    for (const [key, [x, y]] of Object.entries(samples)) {
      const refCam = cam.clone()
      orbit(refCam, new THREE.Vector2(), new THREE.Vector2(), 0, true)
      ray.setFromCamera(new THREE.Vector2(x / 450 - 1, 1 - y / 450), refCam)
      const point = ray.intersectObjects(objects, false)[0].point.clone().project(cam)
      ray.setFromCamera(new THREE.Vector2(point.x, point.y), cam)
      const name = ray.intersectObjects(objects, false)[0]?.object.name
      assert.equal(targets[name], key, key + ' hit ' + name)
    }
    for (const o of objects) {
      const key = targets[o.name]
      if (key in places) projectLabel(label, key, cam)
      const pos = o.geometry.attributes.position
      const v = new THREE.Vector3()
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).project(cam)
        assert(Math.abs(v.x) < 1 && Math.abs(v.y) < 1)
        if (key in places)
          assert(label.y > v.y, key + ' overlaps ' + o.name + ' ' + (v.y - label.y) * 450)
      }
    }
  }
assert.equal(distances.size, 1)
console.log('9 camera views, 6 label anchors and reduced motion OK')
// Run the same rig as Fiber without opening a GPU context.
import { prepare } from '../src/components/library.ts'
globalThis.document = {
  createElement() {
    return {
      getContext() {
        return {
          createRadialGradient() {
            return { addColorStop() {} }
          },
          fillRect() {},
        }
      },
    }
  },
}
const rig = prepare(new THREE.Group().add(...objects))
delete globalThis.document
const part = (name) => rig.model.getObjectByName(name)
rig.model.updateMatrixWorld()
const fixedParts = ['Robot', 'Feet', 'Coffee'].map((name) => [
  part(name),
  part(name).matrixWorld.clone(),
])
function advance(seconds, hover = null, rain = false) {
  for (let frame = 0; frame < seconds * 30; frame++) rig.update(1 / 30, hover, false, rain, 1)
  rig.model.updateMatrixWorld()
  for (const [piece, rest] of fixedParts)
    assert(piece.matrixWorld.equals(rest), piece.name + ' moved')
  rig.model.traverse((o) => assert(o.matrixWorld.elements.every(Number.isFinite), o.name))
}
const steam = part('Steam')
assert(
  Math.abs(steam.position.x - 1.235) < 0.06 && Math.abs(steam.position.z - 0.644) < 0.06,
  steam.position.toArray().join(','),
)
const sheet = part('TurningPage')
advance(5.4)
assert(sheet.visible)
const vertices = sheet.geometry.getAttribute('position')
const a = new THREE.Vector3(),
  b = new THREE.Vector3()
assert.equal(sheet.geometry.parameters.width, 0.26)
for (let i = 1; i <= 12; i++) {
  a.fromBufferAttribute(vertices, i - 1)
  b.fromBufferAttribute(vertices, i)
  assert(Math.abs(a.distanceTo(b) - 0.26 / 12) < 1e-6)
}
advance(4.6, 'dog')
assert(!sheet.visible)
assert.equal(part('DogHead').material.color.r, 1)
assert(part('DogEyes').scale.y < 0.12)
const sleeping = part('DogHead').getWorldPosition(new THREE.Vector3())
rig.interact('dog')
advance(0.8, 'dog')
assert(part('DogEyes').scale.y > 0.95)
assert(part('DogHead').getWorldPosition(new THREE.Vector3()).y > sleeping.y + 0.07)
rig.interact('fire')
advance(0.3, 'fire')
assert(part('Fire').scale.y > 1)
const book = part('Book').position.y
advance(0.6, 'about')
// Looking up tilts the book without lowering the grip into the chair.
assert(Math.abs(part('Book').position.y - book) < 0.011)
assert(Math.abs(part('Book').rotation.x - 0.055) < 0.005)
assert.equal(part('Hand').parent, part('Book'))
const elbow = part('Arm').matrixWorld.clone()
const grip = part('Hand').position.clone()
advance(0.27, 'works')
assert(part('Leds').material.color.r > 1.5)
advance(0.6, 'cinema')
assert(Math.abs(part('ReelA').quaternion.z) > 0.4)
advance(0.8, 'writing', true)
assert(part('Envelope').parent.position.y > 0.5)
advance(4, 'uses')
assert(elbow.equals(part('Arm').matrixWorld))
assert(grip.equals(part('Hand').position))
assert(Math.abs(part('Book').position.y - book) < 0.012)
advance(17, 'uses')
rig.interact('books')
advance(0.5, 'books')
assert(part('Shelf').position.z > 1.36)
// Cast down through the shirt/sleeve overlap at both shoulders for a full breath.
const down = new THREE.Vector3(0, -1, 0)
const shoulderRays = [-1, 1].map((sign) => {
  const point = new THREE.Vector3(sign * 0.28, 2, 0.054)
    .applyAxisAngle(new THREE.Vector3(0, 1, 0), THREE.MathUtils.degToRad(14))
    .add(new THREE.Vector3(3.305, 0, 0.737))
  return new THREE.Raycaster(point, down)
})
for (let frame = 0; frame < 36; frame++) {
  advance(1 / 12)
  for (const probe of shoulderRays) {
    const sleeve = probe.intersectObject(part('Arm'), false)[0]
    const shirt = probe.intersectObject(part('Reader'), false)[0]
    assert(sleeve && shirt && sleeve.distance < shirt.distance, 'shirt crossed sleeve')
  }
}
console.log('Both shoulder seams stable over a full breath')
rig.dispose()
rig.dispose()
console.log('Dog, hearth, reader, robot, reels, letter, rain, shelf and hit targets OK')
for (const [key, { path }] of Object.entries(places)) {
  assert(Object.values(targets).includes(key))
  if (path.startsWith('/'))
    assert(readFileSync('dist/public' + path + '/index.html', 'utf8').includes('<dialog'))
}
console.log('All destinations reachable at center and camera limits.')
const { INTERNAL_runFetch } = await import('../dist/server/index.js')
for (const [path, title] of Object.entries({
  '/': 'Renan Bez',
  '/works': 'Selected works',
  '/about': 'Hi, I’m Renan.',
  '/books': 'Bookshelf',
  '/uses': 'What I use',
  '/404': '404',
  '/unlisted-route': '404',
})) {
  const response = await INTERNAL_runFetch({}, new Request('https://renanbez.com' + path))
  const text = await response.text()
  assert.equal(response.status, path === '/unlisted-route' ? 404 : 200)
  assert(text.includes(title))
  if (path === '/uses') {
    assert(text.includes('http-equiv="refresh" content="0;url=' + places.uses.path + '"'))
    const { redirects } = JSON.parse(readFileSync('vercel.json', 'utf8'))
    for (const source of ['/uses', '/uses/']) {
      assert(redirects.some((r) => r.source === source && r.destination === places.uses.path && r.permanent))
    }
  }
  if (path === '/') {
    assert(text.includes('/favicon.svg'))
    assert(!text.includes('Erechim'))
  }
  assert.equal(text.includes('<dialog'), path !== '/')
  assert.equal((text.match(/class="stage"/g) ?? []).length, 1)
  console.log(response.status, path, title)
}
