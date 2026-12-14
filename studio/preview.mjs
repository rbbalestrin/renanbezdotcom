// Bundle a transportable copy of the homepage using its real components.
// Static Waku panel markup is addressed via location.hash on file://.
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'

const require = createRequire(import.meta.url)
const { build } = await import(
  createRequire(require.resolve('@vitejs/plugin-react')).resolve('vite')
)
const read = (p) => readFileSync(p, 'utf8')
const asset = (p, type) =>
  'data:' + type + ';base64,' + readFileSync('public/' + p).toString('base64')

function extractMeta(html, file) {
  const title = html.match(/<title>(.*?)<\/title>/s)?.[1]
  const description = html.match(/<meta name="description" content="([^"]*)"/)?.[1]
  if (!title || !description) throw Error('Missing title/description in ' + file)
  return { title, description }
}

const homeHtml = read('dist/public/index.html')
const meta = { '/': extractMeta(homeHtml, 'dist/public/index.html') }
const socialTags = [
  ...homeHtml.matchAll(/<(?:meta (?:property="og:|name="twitter:)[^>]+|link rel="canonical"[^>]+)>/g),
]
  .map((m) => m[0])
  .join('')

const pages = {}
for (const path of ['about', 'works', 'books', 'uses', '404']) {
  const file = path === '404' ? 'dist/public/404.html' : 'dist/public/' + path + '/index.html'
  const html = read(file)
  meta['/' + path] = extractMeta(html, file)
  const match = html.match(/<div class="panel-body">(.*?)<\/div><\/article>/s)
  if (!match) throw Error('Missing panel-body in ' + file)
  pages['/' + path] = match[1].replaceAll('href="/', 'href="#/')
}

const assetsModule = resolve('src/components/assets.ts')
const entry = resolve('studio/entry.tsx')
const router = resolve('studio/preview-router.tsx')
const inlinedAssets = {
  glb: asset('library.glb', 'model/gltf-binary'),
  dracoJs: asset('draco/draco_wasm_wrapper.js', 'text/javascript'),
  dracoWasm: asset('draco/draco_decoder.wasm', 'application/wasm'),
  poster: asset('library.webp', 'image/webp'),
  tree: asset('tree.svg', 'image/svg+xml'),
}

const input = {
  [assetsModule]: `export const ASSETS = ${JSON.stringify(inlinedAssets)} as const\n`,
  [entry]: `
import {useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {Home} from '../src/components/Home'
import {useRouter} from 'waku/router/client'
const pages=${JSON.stringify(pages)}
const meta=${JSON.stringify(meta)}
function App(){
 const {path}=useRouter()
 useEffect(()=>{
  const info=meta[path]??meta['/404']
  document.title=info.title
  document.querySelector('meta[name="description"]')?.setAttribute('content',info.description)
 },[path])
 const html=path==='/'?null:(pages[path]??pages['/404'])
 return <Home>{html&&<div dangerouslySetInnerHTML={{__html:html}}/>}</Home>
}
createRoot(document.getElementById('app')).render(<App/>)
`,
  [router]: `
import {useSyncExternalStore} from 'react'
const listeners=new Set()
function notify(){listeners.forEach(fn=>fn())}
window.addEventListener('hashchange',notify)
function subscribe(fn){listeners.add(fn);return ()=>listeners.delete(fn)}
function readPath(){
 const raw=location.hash.slice(1)
 if(!raw||raw==='/') return '/'
 return raw.startsWith('/')?raw:('/'+raw)
}
const push=url=>{location.hash=url==='/'?'':url}
const replace=url=>{
 const next=url==='/'?'':('#'+url)
 const base=location.href.split('#')[0]
 try{
  history.replaceState(null,'',base+next)
 }catch{
  location.replace(base+(next||'#'))
 }
 notify()
}
export function useRouter(){return {path:useSyncExternalStore(subscribe,readPath),push,replace}}
export function Link({to,...props}){return <a href={to==='/'?'#':'#'+to} {...props}/>}
`,
}

const bundle = await build({
  configFile: false,
  publicDir: false,
  logLevel: 'error',
  define: { 'process.env.NODE_ENV': '"production"' },
  plugins: [
    {
      name: 'standalone',
      enforce: 'pre',
      resolveId(id, importer) {
        if (id === 'waku/router/client') return router
        if (id in input) return id
        if (importer && (id === './assets' || id === './assets.ts')) return assetsModule
      },
      load(id) {
        if (id in input) return input[id]
      },
      transform(code, id) {
        if (!id.endsWith('DRACOLoader.js')) return null
        const next = code.replaceAll(
          /new URL\(\s*'\.\.\/libs\/draco\/[^']+',\s*import\.meta\.url\s*\)\.toString\(\)/g,
          "''",
        )
        return next === code ? null : { code: next, map: null }
      },
    },
  ],
  build: {
    write: false,
    minify: true,
    lib: { entry, name: 'Library', formats: ['es'] },
    rolldownOptions: { output: { codeSplitting: false } },
  },
})

const chunks = [bundle].flat().flatMap((item) => item.output.filter((o) => o.type === 'chunk'))
if (chunks.length !== 1) throw Error('Expected a single script')
const js = chunks[0].code
const css = read(
  'dist/public/assets/' + readdirSync('dist/public/assets').find((n) => n.endsWith('.css')),
)
writeFileSync(
  'renan-bez.html',
  '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#263461"><meta name="description" content="' +
    meta['/'].description.replaceAll('"', '&quot;') +
    '">' +
    socialTags +
    '<link rel="icon" href="' +
    asset('favicon.svg', 'image/svg+xml') +
    '"><title>' +
    meta['/'].title +
    '</title><style>' +
    css +
    '</style></head><body><div id="app"></div><script type="module">' +
    js.replace(/<\/script/gi, '<\\/script') +
    '</script></body></html>',
)
