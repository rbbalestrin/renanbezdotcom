'use client'

import {
  Component,
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
  type RefObject,
} from 'react'
import { preload } from 'react-dom'
import { Link, useRouter } from 'waku/router/client'
import { ASSETS } from './assets'
import { places, keys, type Place } from './places'
import { Sound } from './Sound'

const Stage = lazy(() => import('./Stage'))

class SafeStage extends Component<{ children: ReactNode; fail: () => void }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  componentDidCatch() {
    this.props.fail()
  }
  render() {
    return this.state.failed ? null : this.props.children
  }
}

function hasWebGL2() {
  if (!window.WebGL2RenderingContext || !window.WebAssembly) return false
  try {
    const canvas = document.createElement('canvas')
    const gl = canvas.getContext('webgl2')
    if (!gl) return false
    gl.getExtension('WEBGL_lose_context')?.loseContext()
    return true
  } catch {
    return false
  }
}

function Panel({
  children,
  close,
  path,
  returnFocus,
  stageFocus,
  preferHeaderFocus,
}: {
  children: ReactNode
  close: () => void
  path: string
  returnFocus: RefObject<HTMLButtonElement | null>
  stageFocus: RefObject<HTMLDivElement | null>
  preferHeaderFocus: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const articleRef = useRef<HTMLElement>(null)
  const backdropPress = useRef(false)

  useLayoutEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    const active = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const fromHeader = preferHeaderFocus || !!active?.closest('header')
    const previous = active && active !== document.body && !active.closest('#directory') ? active : null
    if (!dialog.open) dialog.showModal()
    articleRef.current?.focus({ preventScroll: true })
    return () => {
      if (dialog.open) dialog.close()
      if (previous && previous.isConnected) {
        previous.focus()
      } else if (fromHeader) {
        returnFocus.current?.focus()
      } else {
        stageFocus.current?.focus({ preventScroll: true })
      }
    }
  }, [returnFocus, stageFocus, preferHeaderFocus])

  useEffect(() => {
    if (ref.current) ref.current.scrollTop = 0
    articleRef.current?.focus({ preventScroll: true })
  }, [path])

  return (
    <dialog
      className="panel"
      aria-labelledby="panel-title"
      ref={ref}
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onPointerDown={(e) => {
        backdropPress.current = e.target === ref.current
      }}
      onClick={(e) => {
        if (backdropPress.current && e.target === ref.current) close()
        backdropPress.current = false
      }}
    >
      <article ref={articleRef} tabIndex={-1}>
        <div className="panel-bar">
          <Link
            to="/"
            className="control close"
            aria-label="Close"
            title="Close (Esc)"
            onClick={(e) => {
              e.preventDefault()
              close()
            }}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="m6 6 12 12M6 18 18 6" />
            </svg>
          </Link>
        </div>
        <div className="panel-body">{children}</div>
      </article>
    </dialog>
  )
}

type Destination = (typeof places)[Place]['path']
function internal(url: Destination): url is Extract<Destination, `/${string}`> {
  return url.startsWith('/')
}

export function Home({ children }: { children: ReactNode }) {
  const { path, push, replace } = useRouter()
  const panel = path !== '/'
  const [enteredRoom, setEnteredRoom] = useState(!panel)
  const [mounted, mount] = useState(false)
  const [mode, setMode] = useState<'loading' | 'live' | 'static'>('loading')
  const [posterVisible, setPosterVisible] = useState(true)
  const [pointing, setPointing] = useState(false)
  const [hover, preview] = useState<Place | null>(null)
  const [touch, setTouch] = useState(false)
  const [menu, setMenu] = useState(false)

  const header = useRef<HTMLElement>(null)
  const stage = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const tip = useRef<HTMLDivElement>(null)
  const modeRef = useRef(mode)
  modeRef.current = mode
  const prevPath = useRef(path)
  const lastClearedPath = useRef(path)
  const fromHome = useRef(false)
  const openedFromHeader = useRef(false)

  useEffect(() => {
    if (!panel) {
      setEnteredRoom(true)
      fromHome.current = false
    } else if (prevPath.current === '/') {
      fromHome.current = true
    } else if (prevPath.current !== path) {
      fromHome.current = false
    }
    prevPath.current = path
  }, [path, panel])

  const fail = useCallback(() => {
    setMode('static')
    setPosterVisible(true)
    setMenu(true)
  }, [])

  const ready = useCallback(() => {
    setMode('live')
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setPosterVisible(false)
    }
  }, [])

  const clear = useCallback(() => {
    if (document.activeElement instanceof HTMLElement && document.activeElement.closest('#directory')) {
      document.activeElement.blur()
    }
    setMenu(false)
    setTouch(false)
    preview(null)
    setPointing(false)
  }, [])

  const closePanel = useCallback(() => {
    if (fromHome.current) {
      fromHome.current = false
      window.history.back()
    } else {
      void replace('/')
    }
  }, [replace])

  const visit = useCallback(
    (key: Place) => {
      openedFromHeader.current = false
      clear()
      const url = places[key].path
      if (internal(url)) void push(url)
      else window.open(url, '_blank', 'noopener,noreferrer')
    },
    [push, clear],
  )

  useEffect(() => {
    if (!enteredRoom) return
    if (!hasWebGL2()) {
      fail()
      return
    }
    if (!ASSETS.glb.startsWith('data:')) {
      for (const asset of [ASSETS.glb, ASSETS.dracoJs, ASSETS.dracoWasm]) {
        preload(asset, { as: 'fetch', crossOrigin: 'anonymous' })
      }
    }
    mount(true)
    const timeout = setTimeout(() => {
      if (modeRef.current === 'loading') fail()
    }, 30000)
    return () => clearTimeout(timeout)
  }, [enteredRoom, fail])

  useEffect(() => {
    if (lastClearedPath.current !== path) {
      lastClearedPath.current = path
      clear()
    }
  }, [path, clear])

  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (header.current?.contains(document.activeElement)) trigger.current?.focus()
        clear()
      }
    }
    function outside(e: PointerEvent) {
      const target = e.target as Node | null
      if (!header.current?.contains(target)) setMenu(false)
      if (!stage.current?.contains(target)) {
        setTouch(false)
        preview(null)
        setPointing(false)
      }
    }
    window.addEventListener('pointerdown', outside)
    window.addEventListener('keydown', key)
    return () => {
      window.removeEventListener('pointerdown', outside)
      window.removeEventListener('keydown', key)
    }
  }, [clear])

  const inspect = useCallback(
    (key: Place | null, tap: boolean) => {
      if (panel) return
      setPointing(!!key)
      if (tap && key && key === hover && touch) {
        visit(key)
        return
      }
      setTouch(tap)
      preview(key)
    },
    [panel, hover, touch, visit],
  )

  const link = (key: Place) => {
    const item = places[key]
    const props = {
      className: 'option',
      'data-active': hover === key,
      onFocus: () => {
        setPointing(false)
        preview(key)
      },
      onMouseEnter: () => {
        setPointing(false)
        preview(key)
      },
      onBlur: () => preview(null),
      onMouseLeave: () => preview(null),
      onClick: () => {
        openedFromHeader.current = internal(item.path)
        clear()
      },
      children: item.name,
    }
    return internal(item.path) ? (
      <Link key={key} to={item.path} {...props} />
    ) : (
      <a key={key} href={item.path} target="_blank" rel="noopener noreferrer" {...props} />
    )
  }

  const brandButton = (
    <button
      type="button"
      ref={trigger}
      className="identity"
      aria-expanded={menu}
      aria-controls="directory"
      onClick={() => setMenu((v) => !v)}
      title="Explore the library"
    >
      <img src={ASSETS.tree} width="20" height="19" alt="" />
      <span>Renan Bez</span>
      <span className="sr-only"> menu</span>
      <svg className="chevron" viewBox="0 0 16 16" aria-hidden="true">
        <path d="m4 6 4 4 4-4" />
      </svg>
    </button>
  )

  return (
    <div className="viewport">
      <header
        ref={header}
        onBlur={(e) => {
          if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setMenu(false)
        }}
      >
        <div className="brand">{brandButton}</div>
        <div id="directory" onFocus={() => setMenu(true)} data-open={menu}>
          <nav aria-label="Explore the library">{keys.map(link)}</nav>
          <Sound />
        </div>
      </header>
      <main>
        {!panel && <h1 className="sr-only">Renan Bez</h1>}
        <div aria-hidden="true" className="floor-grid" />
        <div className="stage" ref={stage} tabIndex={-1} data-mode={mode}>
          <div
            className="scene-frame"
            role="img"
            aria-label="Renan reading beside the fire with his white and golden Shih Tzu"
          >
            {mode !== 'static' && mounted && (
              <SafeStage fail={fail}>
                <Suspense fallback={null}>
                  <Stage
                    ready={ready}
                    fail={fail}
                    inspect={inspect}
                    label={tip}
                    hover={hover}
                    visit={visit}
                    paused={panel}
                  />
                </Suspense>
              </SafeStage>
            )}
            {posterVisible && (
              <img
                className="poster"
                data-fade={mode === 'live'}
                fetchPriority="high"
                src={ASSETS.poster}
                alt=""
                onTransitionEnd={() => {
                  if (mode === 'live') setPosterVisible(false)
                }}
              />
            )}
          </div>
          <div className="tip" ref={tip} hidden={!hover || !pointing || mode !== 'live'}>
            {hover && places[hover].name}
            {touch && ' · Tap again'}
          </div>
        </div>
      </main>
      <footer>
        © <span suppressHydrationWarning>{new Date().getFullYear()}</span> Renan Bez
      </footer>
      {panel ? (
        <Panel
          close={closePanel}
          path={path}
          returnFocus={trigger}
          stageFocus={stage}
          preferHeaderFocus={openedFromHeader.current}
        >
          {children}
        </Panel>
      ) : (
        children
      )}
    </div>
  )
}
