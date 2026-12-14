import { defineConfig } from 'waku/config'
import mdx from '@mdx-js/rollup'

// Strip unused default Draco decoder URLs from Three.js so Vite does not emit ~1.3 MB of dead assets.
const stripUnusedDracoDefaults = {
  name: 'strip-unused-draco-defaults',
  transform(code: string, id: string) {
    if (!id.endsWith('DRACOLoader.js')) return null
    const next = code.replaceAll(
      /new URL\(\s*'\.\.\/libs\/draco\/[^']+',\s*import\.meta\.url\s*\)\.toString\(\)/g,
      "''",
    )
    return next === code ? null : { code: next, map: null }
  },
}

export default defineConfig({
  vite: { plugins: [stripUnusedDracoDefaults, { ...mdx(), enforce: 'pre' }] },
})
