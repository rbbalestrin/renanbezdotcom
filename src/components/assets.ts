// Single source of truth for static asset paths so standalone builds inline each blob once.
export const ASSETS = {
  glb: '/library.glb',
  dracoJs: '/draco/draco_wasm_wrapper.js',
  dracoWasm: '/draco/draco_decoder.wasm',
  poster: '/library.webp',
  tree: '/tree.svg',
} as const
