'use client'
import { type RefObject, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Group, OrthographicCamera, Raycaster, Vector2, Vector3 } from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { ASSETS } from './assets'
import { targets, type Place } from './places'
import { prepare } from './library'
import { orbit, projectLabel } from './view'

type Props = {
  label: RefObject<HTMLDivElement | null>
  inspect: (k: Place | null, tap: boolean) => void
  hover: Place | null
  visit: (k: Place) => void
  ready: () => void
  fail: () => void
  paused: boolean
}

let cachedScene: Promise<Group> | null = null
function loadLibrary(): Promise<Group> {
  if (cachedScene) return cachedScene
  const decoder = new DRACOLoader()
    .setDecoderPath({ js: ASSETS.dracoJs, wasm: ASSETS.dracoWasm })
    .setWorkerLimit(2)
  const loader = new GLTFLoader().setDRACOLoader(decoder)
  cachedScene = loader
    .loadAsync(ASSETS.glb)
    .then((gltf) => gltf.scene)
    .catch((err) => {
      cachedScene = null
      throw err
    })
    .finally(() => {
      decoder.dispose()
    })
  return cachedScene
}

const hour = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'America/Sao_Paulo',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})
function daylight() {
  const [h, m] = hour.format(new Date()).split(':').map(Number)
  return Math.max(0, Math.min(1, (7 - Math.abs(h + m / 60 - 12.5)) / 1.6))
}

function positionTip(
  label: HTMLDivElement | null,
  hover: Place | null,
  anchor: Vector3,
  camera: OrthographicCamera,
  width: number,
  height: number,
) {
  if (!label || !hover || width <= 0 || height <= 0) return
  projectLabel(anchor, hover, camera)
  const rawLeft = (anchor.x + 1) * width * 0.5
  const half = label.offsetWidth * 0.5
  const margin = half > 0 ? Math.min(half + 12, width * 0.5) : 0
  const clampedLeft = margin > 0 ? Math.max(margin, Math.min(width - margin, rawLeft)) : rawLeft
  label.style.left = clampedLeft + 'px'
  label.style.top = (1 - anchor.y) * height * 0.5 + 'px'
}

function Library(props: Props & { scene: Group }) {
  const rig = useMemo(() => prepare(props.scene), [props.scene])
  const { gl, camera: cam, invalidate, size } = useThree()
  const camera = cam as OrthographicCamera
  const pointer = useRef(new Vector2())
  const angles = useRef(new Vector2())
  const anchor = useMemo(() => new Vector3(), [])
  const fire = useRef<'fire' | null>(null)
  const motion = useMemo(() => matchMedia('(prefers-reduced-motion: reduce)'), [])
  const state = useRef(props)
  const rain = useRef(false)
  const day = useRef(useMemo(daylight, []))
  const opening = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)

  useEffect(() => () => rig.dispose(), [rig])

  useLayoutEffect(() => {
    state.current = props
    if (props.paused || props.hover) fire.current = null
    if (props.paused) {
      clearTimeout(opening.current)
      opening.current = undefined
    }
    positionTip(props.label.current, props.hover, anchor, camera, size.width, size.height)
    invalidate()
  }, [props, anchor, camera, size.width, size.height, invalidate])

  useLayoutEffect(() => {
    camera.zoom = Math.min(size.width, size.height) / 6.15
    camera.updateProjectionMatrix()
    camera.lookAt(2, 1.31, 2)
    camera.updateMatrixWorld()
    rig.model.updateMatrixWorld()
    positionTip(state.current.label.current, state.current.hover, anchor, camera, size.width, size.height)
    invalidate()
  }, [size, camera, rig, anchor, invalidate])

  useEffect(() => {
    const el = gl.domElement
    let frame1 = 0
    let frame2 = 0
    const onLost = (e: Event) => {
      e.preventDefault()
      props.fail()
    }
    frame1 = requestAnimationFrame(() => {
      frame2 = requestAnimationFrame(props.ready)
    })
    el.addEventListener('webglcontextlost', onLost)
    return () => {
      cancelAnimationFrame(frame1)
      cancelAnimationFrame(frame2)
      el.removeEventListener('webglcontextlost', onLost)
      clearTimeout(opening.current)
      opening.current = undefined
    }
  }, [gl, props.ready, props.fail])

  useEffect(() => {
    if (props.paused) return
    let id: ReturnType<typeof setInterval> | undefined
    function schedule() {
      clearInterval(id)
      invalidate()
      if (!motion.matches && !document.hidden) id = setInterval(invalidate, 1000 / 30)
    }
    schedule()
    motion.addEventListener('change', schedule)
    document.addEventListener('visibilitychange', schedule)
    return () => {
      clearInterval(id)
      motion.removeEventListener('change', schedule)
      document.removeEventListener('visibilitychange', schedule)
    }
  }, [props.paused, invalidate, motion])

  useEffect(() => {
    // Fixed coordinates in southern Brazil. No geolocation permission.
    const ctrl = new AbortController()
    const WEATHER_TTL_MS = 900000
    let lastWeatherOk = 0
    async function weather() {
      if (document.hidden) return
      try {
        const response = await fetch(
          'https://api.open-meteo.com/v1/forecast?latitude=-27.63&longitude=-52.27&current=precipitation',
          { signal: ctrl.signal, referrerPolicy: 'no-referrer' },
        )
        if (!response.ok) {
          if (rain.current) {
            rain.current = false
            invalidate()
          }
          return
        }
        const data = await response.json()
        lastWeatherOk = Date.now()
        const next = (data?.current?.precipitation ?? 0) > 0
        if (next !== rain.current) {
          rain.current = next
          invalidate()
        }
      } catch {
        if (rain.current) {
          rain.current = false
          invalidate()
        }
      }
    }
    function onVisible() {
      if (!document.hidden && Date.now() - lastWeatherOk >= WEATHER_TTL_MS) void weather()
    }
    void weather()
    document.addEventListener('visibilitychange', onVisible)
    const timer = setInterval(weather, WEATHER_TTL_MS)
    const clock = setInterval(() => {
      day.current = daylight()
      invalidate()
    }, 60000)
    return () => {
      ctrl.abort()
      document.removeEventListener('visibilitychange', onVisible)
      clearInterval(timer)
      clearInterval(clock)
    }
  }, [invalidate])

  useEffect(() => {
    const el = gl.domElement
    const ray = new Raycaster(),
      p = new Vector2()
    function orbitTarget(e: PointerEvent) {
      if (state.current.paused || motion.matches || e.pointerType === 'touch') return
      pointer.current.set(
        (e.clientX * 2) / window.innerWidth - 1,
        1 - (e.clientY * 2) / window.innerHeight,
      )
    }
    function center() {
      pointer.current.set(0, 0)
    }
    function hit(e: PointerEvent) {
      const r = el.getBoundingClientRect()
      p.set(((e.clientX - r.left) * 2) / r.width - 1, 1 - ((e.clientY - r.top) * 2) / r.height)
      ray.setFromCamera(p, camera)
      ray.far = Infinity
      const first = ray.intersectObjects(rig.pick, false)[0]
      if (!first) return null
      ray.far = first.distance
      if (ray.intersectObjects(rig.room, false).length) return null
      return targets[first.object.name] ?? null
    }
    function move(e: PointerEvent) {
      if (state.current.paused || e.pointerType === 'touch') return
      const key = hit(e)
      el.style.cursor = key && key !== 'dog' ? 'pointer' : ''
      fire.current = key === 'fire' ? key : null
      state.current.inspect(key === 'dog' || key === 'fire' ? null : key, false)
      invalidate()
    }
    function leave(e: PointerEvent) {
      if (e.pointerType === 'touch') return
      fire.current = null
      el.style.cursor = ''
      state.current.inspect(null, false)
      invalidate()
    }
    let start: Vector2 | undefined
    function down(e: PointerEvent) {
      start = new Vector2(e.clientX, e.clientY)
    }
    function cancel() {
      start = undefined
    }
    function up(e: PointerEvent) {
      const origin = start
      start = undefined
      if (
        !origin ||
        state.current.paused ||
        e.button !== 0 ||
        origin.distanceTo(new Vector2(e.clientX, e.clientY)) > 10
      )
        return
      const k = hit(e)
      const tap = e.pointerType === 'touch'
      if (k === 'dog' || k === 'fire') {
        clearTimeout(opening.current)
        opening.current = undefined
        state.current.inspect(null, false)
        rig.interact(k)
        if (k === 'dog') window.dispatchEvent(new Event('pet-shih-tzu'))
        invalidate()
      } else if (k === 'books' && (!tap || state.current.hover === 'books') && !motion.matches) {
        if (opening.current) return
        state.current.inspect(null, false)
        rig.interact(k)
        invalidate()
        opening.current = setTimeout(() => {
          opening.current = undefined
          state.current.visit('books')
        }, 555)
      } else if (tap) {
        clearTimeout(opening.current)
        opening.current = undefined
        state.current.inspect(k, true)
      } else if (k) {
        clearTimeout(opening.current)
        opening.current = undefined
        state.current.visit(k)
      }
    }
    window.addEventListener('pointermove', orbitTarget)
    window.addEventListener('blur', center)
    document.documentElement.addEventListener('pointerleave', center)
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerleave', leave)
    el.addEventListener('pointerdown', down)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointercancel', cancel)
    return () => {
      window.removeEventListener('pointermove', orbitTarget)
      window.removeEventListener('blur', center)
      document.documentElement.removeEventListener('pointerleave', center)
      el.removeEventListener('pointermove', move)
      el.removeEventListener('pointerleave', leave)
      el.removeEventListener('pointerdown', down)
      el.removeEventListener('pointerup', up)
      el.removeEventListener('pointercancel', cancel)
    }
  }, [gl, camera, rig, motion, invalidate])

  useFrame((_, dt) => {
    if (props.paused) return
    const step = Math.min(dt, 0.1)
    orbit(camera, angles.current, pointer.current, step, motion.matches)
    // Ask for display-rate updates only while the orbit is settling.
    if (
      !motion.matches &&
      !document.hidden &&
      angles.current.distanceToSquared(pointer.current) > 1e-6
    )
      invalidate()
    rig.update(step, props.hover ?? fire.current, motion.matches, rain.current, day.current)
    positionTip(props.label.current, props.hover, anchor, camera, size.width, size.height)
  })
  return <primitive object={rig.model} dispose={null} />
}

const view = { position: [10, 8.93, 10] as [number, number, number], near: 0.1, far: 30 }

export default function Stage(props: Props) {
  const [scene, setScene] = useState<Group | null>(null)
  const failRef = useRef(props.fail)
  failRef.current = props.fail

  useEffect(() => {
    let active = true
    loadLibrary().then(
      (loaded) => {
        if (active) setScene(loaded)
      },
      () => {
        if (active) failRef.current()
      },
    )
    return () => {
      active = false
    }
  }, [])

  if (!scene) return null

  return (
    <Canvas
      orthographic
      camera={view}
      frameloop="demand"
      dpr={[1, 1.8]}
      flat
      gl={{ antialias: true, alpha: true, stencil: true, powerPreference: 'low-power' }}
    >
      <Library {...props} scene={scene} />
    </Canvas>
  )
}
