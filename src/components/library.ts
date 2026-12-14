import {
  AdditiveBlending,
  AlwaysStencilFunc,
  BoxGeometry,
  DoubleSide,
  KeepStencilOp,
  NotEqualStencilFunc,
  PlaneGeometry,
  CanvasTexture,
  Color,
  Group,
  InstancedMesh,
  LinearFilter,
  Mesh,
  MeshBasicMaterial,
  Object3D,
  ReplaceStencilOp,
  Sprite,
  SpriteMaterial,
  Vector3,
} from 'three'
import { targets, type Target } from './places.ts'

const { sin, cos, PI } = Math
const clamp = (n: number) => Math.max(0, Math.min(1, n))
function pulse(t: number, start: number, end: number, edge: number) {
  const u = clamp(Math.min(t - start, end - t) / edge)
  return u * u * (3 - 2 * u)
}
type Piece = Mesh<import('three').BufferGeometry, MeshBasicMaterial>
type Point = [number, number, number]

// The GLB stores all vertices in world space to share one baked lightmap.
// Keep the cached loader result immutable when recentering the joints.
export function prepare(source: Group) {
  const model = new Group()
  const parts: Record<string, Piece> = {}
  const pick: Piece[] = []
  const room: Piece[] = []
  const rest = new Map<Object3D, Vector3>()
  const geometries: import('three').BufferGeometry[] = []
  const materials: import('three').Material[] = []
  for (const obj of source.children) {
    if (!(obj instanceof Mesh)) continue
    const map = obj.material.map
    if (map) {
      map.generateMipmaps = false
      map.minFilter = LinearFilter
    }
    const geometry = obj.geometry.clone()
    const material = new MeshBasicMaterial({ map, toneMapped: false })
    geometries.push(geometry)
    materials.push(material)
    const piece = new Mesh(geometry, material)
    piece.name = obj.name
    piece.geometry.computeBoundingBox()
    piece.geometry.boundingBox!.getCenter(piece.position)
    const { x, y, z } = piece.position
    piece.geometry.translate(-x, -y, -z)
    model.add(piece)
    parts[obj.name] = piece
    ;(targets[obj.name] ? pick : room).push(piece)
  }
  function joint(anchor: Point, ...items: Object3D[]) {
    const group = new Group()
    group.position.set(...anchor)
    model.add(group)
    for (const item of items) group.attach(item)
    return group
  }
  const p = parts
  const ears = [joint([1.8, 0.44, 3.56], p.DogEarL), joint([2.16, 0.44, 3.35], p.DogEarR)]
  const dog = joint([1.94, 0.21, 3.41], p.DogHead, p.DogEyes, ...ears)
  const tail = joint([2.32, 0.18, 2.97], p.DogTail)
  const head = joint([3.31, 1.06, 0.78], p.Head, p.Eyes)
  const lamp = joint([0.512, 2.46, 0.72], p.Lantern)
  const letter = joint([1, 0.46, 1.64], p.Envelope, p.Flap)
  p.Book.attach(p.Hand)
  model.traverse((o) => rest.set(o, o.position.clone()))
  const base = (o: Object3D) => rest.get(o)!
  const box = new BoxGeometry()
  geometries.push(box)
  const blockMaterials = new Map<string, MeshBasicMaterial>()
  function block(parent: Object3D, color: string, point: Point, size: Point) {
    let mat = blockMaterials.get(color)
    if (!mat) {
      mat = new MeshBasicMaterial({ color })
      blockMaterials.set(color, mat)
      materials.push(mat)
    }
    const m = new Mesh(box, mat)
    m.position.set(...point)
    m.scale.set(...size)
    parent.add(m)
    return m
  }
  // Match the spine and both 24° leaves in Blender. The paper is attached
  // to the book so it follows the reader's breathing and head-up pose.
  // Keep the turning edge clear of the thumbs on the outer margins.
  const sheet = new PlaneGeometry(0.26, 0.35, 12, 4)
  geometries.push(sheet)
  const stripWidth = sheet.parameters.width / sheet.parameters.widthSegments
  const pageMaterial = new MeshBasicMaterial({ color: '#ffe6b8', side: DoubleSide, vertexColors: true })
  materials.push(pageMaterial)
  const page = new Mesh(sheet, pageMaterial)
  page.name = 'TurningPage'
  p.Book.add(page)
  page.position.set(3.443, 0.944, 1.291).sub(p.Book.position)
  page.rotation.set((34 * PI) / 180, (14 * PI) / 180, 0, 'YXZ')
  page.frustumCulled = false
  const vertices = sheet.getAttribute('position')
  const tones = vertices.clone()
  sheet.setAttribute('color', tones)
  function turnPage(u: number) {
    page.visible = u > 0 && u < 1
    if (!page.visible) return
    // The upper edge lifts first. Integrate equal-length segments so the
    // paper curls around the spine without cutting through the covers.
    for (let row = 0; row <= 4; row++) {
      const v = 1 - row / 4
      const progress = u + 0.1 * (v - 0.6) * sin(PI * u)
      const ease = progress * progress * (3 - 2 * progress)
      let x = 0,
        z = -0.034
      for (let i = 0; i <= 12; i++) {
        const angle =
          ((24 + 132 * ease) * PI) / 180 + 0.74 * sin(PI * progress) * ((i - 0.5) / 12 - 0.5)
        if (i) {
          x += stripWidth * cos(angle)
          z -= stripWidth * sin(angle)
        }
        const shade = 0.79 + (0.16 * i) / 12 + 0.05 * cos(angle)
        tones.setXYZ(row * 13 + i, shade, shade, shade)
        vertices.setXYZ(row * 13 + i, x, (v - 0.5) * 0.35, z)
      }
    }
    vertices.needsUpdate = true
    tones.needsUpdate = true
  }
  const note = block(letter, '#ffe7af', [-0.004, 0.13, -0.016], [0.254, 0.25, 0.018])
  note.rotation.y = 0.576
  for (let i = 0; i < 3; i++)
    block(note, '#b37643', [0, 0.33 - i * 0.142, 0.52], [0.7, 0.037, 0.14])
  const secret = block(model, '#301938', [0.24, 1.02, 0.64], [0.06, 1.86, 0.72])
  for (let i = 0; i < 11; i++)
    block(
      secret,
      '#ffcb65',
      [0.56, ((i * 0.38) % 0.88) - 0.44, ((i * 0.71) % 0.86) - 0.43],
      [0.3, 0.016, 0.038],
    )
  const halo = document.createElement('canvas')
  halo.width = halo.height = 96
  const ctx = halo.getContext('2d')!
  const gradient = ctx.createRadialGradient(48, 48, 0, 48, 48, 48)
  gradient.addColorStop(0, '#fff')
  gradient.addColorStop(0.35, '#ffffff59')
  gradient.addColorStop(1, '#ffffff00')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, 96, 96)
  const texture = new CanvasTexture(halo)
  function light(point: Point, size: number, color: string, opacity: number) {
    const mat = new SpriteMaterial({
      map: texture,
      color,
      transparent: true,
      opacity,
      depthWrite: false,
      blending: AdditiveBlending,
    })
    materials.push(mat)
    const glow = new Sprite(mat)
    glow.position.set(...point)
    glow.scale.set(size, size, 1)
    model.add(glow)
    return glow
  }
  const fire = light([0.858, 0.52, 2.96], 1.82, '#ff8029', 0.42)
  const candle = light([0.81, 1.64, 3.52], 0.54, '#ffc255', 0.45)
  light([0.62, 2.33, 0.84], 0.86, '#ffac42', 0.32)
  const beam = light([0.973, 1.52, 2.29], 0.79, '#ffe39e', 0)
  const focus = light([0, 0, 0], 0.98, '#ffc347', 0)
  const anchors: Record<Exclude<Target, 'dog'>, Point> = {
    about: [3.56, 1.25, 1.13],
    works: [3.28, 0.35, 2.44],
    uses: [1.64, 1.32, 0.69],
    writing: [1.12, 0.67, 1.8],
    cinema: [0.81, 1.7, 2.51],
    books: [0.55, 1.35, 0.67],
    fire: [0.79, 0.56, 2.94],
  }
  // Outer-only gold silhouette: selected meshes write stencil=1 in the opaque pass,
  // and laterally offset outline clones draw only where stencil!==1, eliminating internal seams.
  const edges = new Map<Piece, Mesh[]>()
  const edgeMaterial = new MeshBasicMaterial({
    color: '#ffc55c',
    transparent: true,
    depthTest: true,
    depthWrite: false,
    opacity: 0.85,
    toneMapped: false,
    stencilWrite: true,
    stencilRef: 1,
    stencilFunc: NotEqualStencilFunc,
    stencilFail: KeepStencilOp,
    stencilZFail: KeepStencilOp,
    stencilZPass: KeepStencilOp,
  })
  materials.push(edgeMaterial)
  const skipOutline = new Set(['Eyes', 'Steam'])
  for (const part of pick) {
    if (targets[part.name] === 'dog') continue
    const border = skipOutline.has(part.name)
      ? []
      : [
          [-1, 0],
          [1, 0],
          [0, -1],
          [0, 1],
        ].map(([x, y]) => {
          const edge = new Mesh(part.geometry, edgeMaterial)
          edge.position.set(
            0.013 * x - 0.007 * y,
            0.015 * y,
            -0.013 * x - 0.007 * y,
          )
          edge.renderOrder = 2
          edge.visible = false
          part.add(edge)
          return edge
        })
    edges.set(part, border)
  }
  // One instanced draw for sparks, motes, leaves, steam and rain.
  const motesMaterial = new MeshBasicMaterial()
  materials.push(motesMaterial)
  const motes = new InstancedMesh(box, motesMaterial, 96)
  motes.frustumCulled = false
  model.add(motes)
  const particle = new Object3D()
  const tint = new Color()
  function speck(color: number, x: number, y: number, z: number, w: number, h = w, d = w, r = 0) {
    particle.position.set(x, y, z)
    particle.scale.set(w, h, d)
    particle.rotation.set(0, r, r * 0.75)
    particle.updateMatrix()
    motes.setMatrixAt(motes.count, particle.matrix)
    motes.setColorAt(motes.count++, tint.setHex(color))
  }
  let wake = -20,
    flare = -20,
    opening = -20
  let current: Target | null = null
  let elapsed = 0,
    warmth = 1
  function interact(target: Target) {
    if (target === 'dog') wake = elapsed
    if (target === 'fire') flare = elapsed
    if (target === 'books') opening = elapsed
  }
  function update(dt: number, target: Target | null, reduced: boolean, rain: boolean, day: number) {
    if (target === 'dog') target = null
    if (!reduced) elapsed += Math.min(dt, 0.1)
    const t = elapsed
    const f = Math.floor(t * 12) / 12
    const speed = reduced ? 1 : 1 - Math.exp(-dt * 9)
    const hot = (k: Target) => Number(k === target)
    if (target !== current) {
      current = target
      if (target) focus.position.set(...anchors[target])
      for (const [part, border] of edges) {
        const active = targets[part.name] === target
        border.forEach((m) => (m.visible = active))
        part.renderOrder = active ? 1 : 0
        part.material.stencilWrite = active
        if (active) {
          part.material.stencilRef = 1
          part.material.stencilFunc = AlwaysStencilFunc
          part.material.stencilFail = KeepStencilOp
          part.material.stencilZFail = KeepStencilOp
          part.material.stencilZPass = ReplaceStencilOp
        }
        part.material.color.setRGB(...((active ? [1.38, 1.22, 1.04] : [1, 1, 1]) as Point))
      }
    }
    focus.material.opacity = target ? 0.29 : 0
    warmth += (day - warmth) * speed
    p.Window.material.color.setRGB(0.25 + 0.75 * warmth, 0.49 + 0.51 * warmth, 1.95 - 0.95 * warmth)
    const blaze = pulse(t - flare, 0, 1.7, 0.21)
    const flicker = 0.1 * sin(f * 8) + 0.06 * cos(f * 16)
    fire.material.opacity = 0.36 + flicker + 0.4 * blaze
    candle.material.opacity = 0.44 + 0.11 * sin(f * 8.4)
    lamp.rotation.z = 0.064 * sin(t * 1.59)
    p.Wicks.scale.y = 1 + flicker
    ;[p.Fire, p.FlameA, p.FlameB].forEach((o, i) => {
      o.scale.y = 1 + 0.07 * sin(f * 8 + i * 3) + 0.052 * cos(f * 13 + i) + 0.21 * blaze
      o.position.y = base(o).y + (o.scale.y - 1) * (base(o).y - 0.22)
    })
    p.Steam.visible = reduced
    motes.count = 0
    if (!reduced)
      for (let i = 0; i < 7; i++) {
        const u = (i / 7 + t * 0.49) % 1
        const size = 0.045 * (1 - u * 0.75)
        speck(
          0xffebcf,
          1.235 + u * 0.051 * sin(8 * u - t * 2),
          1.022 + 0.357 * u,
          0.644 + 0.018 * u * cos(t * 1.6 + u * 4),
          size,
          size * 1.15,
          size,
        )
      }
    for (let i = 0; i < 11; i++) {
      const u = (i / 11 + f * (0.7 + i * 0.018)) % 1
      speck(
        i % 2 ? 0xffce52 : 0xff8331,
        0.684 + 0.095 * u,
        0.38 + u * (0.62 + 0.26 * blaze),
        2.93 + 0.318 * sin(i * 5 + u),
        0.025 * (1 - u),
        0.034 * (1 - u),
      )
    }
    for (let i = 0; i < 22; i++) {
      const u = (i * 0.382 + t * 0.065) % 1
      speck(
        0xffdd95,
        0.79 + ((i * 0.79) % 2) + 0.071 * sin(i + t),
        0.64 + u * 1.79,
        0.56 + ((i * 0.45) % 1.68),
        0.012 * sin(PI * u),
      )
    }
    for (let i = 0; i < 5; i++) {
      const u = (i * 0.21 + f * 0.19) % 1
      speck(
        i % 2 ? 0xff8818 : 0xd34315,
        0.85 + 0.248 * i + 0.17 * sin(8 * u + i),
        2.45 - u * 1.53,
        0.073,
        0.081,
        0.057,
        0.016,
        u * 9,
      )
    }
    if (rain)
      for (let i = 0; i < 34; i++) {
        const u = (i * 0.48 + t * 1.4) % 1
        speck(
          0xc4e3f6,
          0.72 + ((i * 0.731) % 1.32) + 0.11 * u,
          2.45 - u * 1.55,
          0.085,
          0.009,
          0.096,
          0.01,
          -0.15,
        )
      }

    const stretch = pulse(f - wake, 0.24, 1.44, 0.47)
    p.DogPaws.position.z = base(p.DogPaws).z + 0.046 * stretch
    p.DogPaws.position.x = base(p.DogPaws).x + 0.023 * stretch
    const awake = reduced
      ? 1
      : Math.max(
          pulse(f - wake, -0.08, 6, 0.38),
          pulse(f % 28, 0, 7, 0.9),
          pulse(f % 28, 18, 20, 0.65),
        )
    const blink = pulse(f % 3.84, 1.11, 1.36, 0.094)
    dog.position.y = base(dog).y - 0.061 + 0.094 * awake + 0.006 * sin(f * 2.45) + 0.028 * stretch
    dog.rotation.set(0.16 - 0.33 * awake, 0.22 * awake, 0.132 * awake * sin(f * 1.51))
    p.DogEyes.scale.y = 0.095 + 0.905 * awake * (1 - blink)
    p.DogBody.scale.y = 1 + 0.042 * sin(f * 2.45)
    ears.forEach(
      (ear, i) =>
        (ear.rotation.z =
          (i ? -1 : 1) * (0.25 * pulse(f % 9, 1, 1.43, 0.21) + 0.05 * awake * sin(5 * f))),
    )
    tail.rotation.y = (0.043 + 0.48 * awake) * sin(f * 9)
    tail.rotation.x = 0.16 * awake * cos(f * 9)
    const greet = hot('about')
    const look = pulse(f % 29, 8, 11, 1) * (1 - greet)
    const breath = 0.008 * sin(f * 2.12)
    head.position.y = base(head).y + breath
    head.rotation.x += speed * (0.038 * sin(f * 1.08) - 0.24 * greet - head.rotation.x)
    head.rotation.y += speed * (0.415 * greet - 0.37 * look - head.rotation.y)
    p.Eyes.scale.y =
      1 - 0.91 * Math.max(pulse(f % 7.84, 1.2, 1.43, 0.09), pulse(f % 7.84, 5.91, 6.12, 0.09))
    // The shirt sits 3.5 mm below the sleeve tops. Keep that overlap
    // throughout the breath so the top faces never swap depth.
    p.Reader.position.y = base(p.Reader).y + breath * 0.30
    // Grip and cover share a pivot. The sleeves rest on the armrests.
    p.Book.position.y +=
      speed * (base(p.Book).y + breath * 0.38 + 0.004 * greet - p.Book.position.y)
    p.Book.rotation.x += speed * (0.055 * greet - p.Book.rotation.x)
    turnPage(clamp(((t % 21) - 4.6) / 1.68))
    dt = Math.min(dt, 0.1)
    p.Key.rotateOnAxis(keyAxis, dt * (reduced ? 0 : 1.42 + hot('works') * 4))
    p.Leds.scale.y = 1 - 0.88 * pulse(f % 6, 3.5, 3.78, 0.12)
    p.Leds.material.color.setScalar(1 + hot('works') * 1.2 + 0.28 * sin(f * 4))
    letter.position.y += speed * (base(letter).y + 0.08 * hot('writing') - letter.position.y)
    p.Flap.rotation.x += speed * (-0.98 * hot('writing') - p.Flap.rotation.x)
    note.position.y += speed * (0.113 + 0.237 * hot('writing') - note.position.y)
    note.visible = note.position.y > 0.126
    if (!reduced && hot('cinema')) {
      p.ReelA.rotateOnAxis(reelAxis, dt * 3.4)
      p.ReelB.rotateOnAxis(reelAxis, dt * 3.4)
    }
    beam.material.opacity = hot('cinema') * (0.34 + 0.04 * sin(f * 14))
    const open = pulse(t - opening, 0, 1.13, 0.42)
    p.Shelf.position.z = base(p.Shelf).z + 0.48 * open
    secret.visible = open > 0.1
    motes.instanceMatrix.needsUpdate = true
    motes.instanceColor!.needsUpdate = true
  }
  const keyAxis = new Vector3(0.951, 0, -0.309).normalize()
  const reelAxis = new Vector3(0.259, 0, 0.966).normalize()
  let disposed = false
  function dispose() {
    if (disposed) return
    disposed = true
    for (const geometry of geometries) geometry.dispose()
    for (const material of materials) material.dispose()
    texture.dispose()
    motes.dispose()
  }
  return { model, pick, room, interact, update, dispose }
}
