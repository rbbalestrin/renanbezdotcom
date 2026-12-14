// Serve the production output only on loopback. No external requests are needed.
import { chromium } from 'playwright'
import { createServer } from 'node:http'
import { readFile, mkdir } from 'node:fs/promises'
import { extname, resolve } from 'node:path'
import assert from 'node:assert/strict'
import { places } from '../src/components/places.ts'

const root = resolve('dist/public')
const mime = {
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.svg': 'image/svg+xml',
  '.glb': 'model/gltf-binary',
  '.wasm': 'application/wasm',
  '.html': 'text/html',
  '.txt': 'text/x-component',
  '.webp': 'image/webp',
  '.png': 'image/png',
}
const server = createServer(async (req, res) => {
  const pathname = new URL(req.url, 'http://localhost').pathname
  const resource = extname(pathname)
    ? pathname
    : pathname === '/404'
      ? '/404.html'
      : pathname.replace(/\/$/, '') + '/index.html'
  try {
    const filename = resolve(root, '.' + resource)
    assert(filename.startsWith(root + '/'))
    const data = await readFile(filename)
    res.writeHead(200, {
      'Content-Type': mime[extname(resource)] ?? 'application/octet-stream',
      'Content-Length': data.length,
    })
    res.end(data)
  } catch {
    res.writeHead(404, { 'Content-Type': 'text/html' })
    res.end(await readFile(root + '/404.html'))
  }
})

async function settle(page) {
  await page.evaluate(
    () =>
      new Promise((done) =>
        requestAnimationFrame(() =>
          Promise.allSettled(document.getAnimations().map((a) => a.finished)).then(() =>
            requestAnimationFrame(() => done()),
          ),
        ),
      ),
  )
}

const out = 'tests/screens'
await mkdir(out, { recursive: true })
const browser = await chromium.launch()
try {
  await new Promise((ok, fail) => server.on('error', fail).listen(0, '127.0.0.1', ok))
  const url = 'http://127.0.0.1:' + server.address().port
  const routes = {
    works: [543, 660],
    about: [698, 469],
    books: [392, 321],
    uses: [560, 347],
    writing: [380, 463],
    cinema: [278, 372],
  }
  const errors = []
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
    reducedMotion: 'reduce',
  })
  page.on('pageerror', (e) => errors.push('desktop: ' + e.message))
  page.setDefaultTimeout(10000)
  await page
    .context()
    .route('https://**', (route) => route.fulfill({ body: 'External link check' }))

  // 1. No-JS direct deep link readability & back-to-library link
  const noJsCtx = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    javaScriptEnabled: false,
  })
  const noJsPage = await noJsCtx.newPage()
  await noJsPage.goto(url + '/works')
  assert(await noJsPage.locator('dialog.panel').isVisible())
  assert(await noJsPage.getByRole('heading', { name: 'Selected works' }).isVisible())
  await noJsPage.locator('dialog.panel a.close').click()
  await noJsPage.waitForURL(url + '/')
  assert(await noJsPage.locator('#directory nav a').first().isVisible())
  await noJsCtx.close()

  // 2. Direct deep link with JS: defers GLB download until returning to the library
  let deepLinkGlbRequested = false
  const deepCtx = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    reducedMotion: 'reduce',
  })
  await deepCtx.route('https://**', (route) => route.fulfill({ body: 'External link check' }))
  await deepCtx.route('**/library.glb', (route) => {
    deepLinkGlbRequested = true
    return route.continue()
  })
  const deepPage = await deepCtx.newPage()
  deepPage.on('pageerror', (e) => errors.push('deeplink: ' + e.message))
  await deepPage.goto(url + '/works')
  await deepPage.locator('dialog[open]').waitFor()
  await settle(deepPage)
  assert.equal(deepLinkGlbRequested, false, 'GLB should not load on direct text route')
  await deepPage.keyboard.press('Escape')
  await deepPage.waitForURL(url + '/')
  await deepPage.waitForSelector('.stage[data-mode="live"] canvas')
  assert.equal(deepLinkGlbRequested, true, 'GLB should load after entering the library')
  await deepCtx.close()

  // 3. Main desktop flow
  await page.goto(url)
  const live = '.stage[data-mode="live"] canvas'
  await page.waitForSelector(live)
  const canvas = await page.locator(live).elementHandle()
  const { x, y, width: w } = await canvas.boundingBox()
  const point = ([u, v]) => [x + (w * u) / 900, y + (w * v) / 900]
  const screen = () => page.screenshot({ clip: { x, y, width: w, height: w } })
  const capture = (key) => page.screenshot({ path: out + '/' + key + '.png' })
  await settle(page)
  await capture('home')
  const previews = [await screen()]

  for (const [key, xy] of Object.entries(routes)) {
    const [px, py] = point(xy)
    const target = places[key]
    await page.mouse.move(px, py)
    await page.getByText(target.name, { exact: false }).and(page.locator('.tip')).waitFor()
    await settle(page)
    const pill = page.locator('.tip')
    const first = await pill.boundingBox()
    assert(first.y + first.height < py)
    await page.mouse.move(px + 4, py + 3)
    await settle(page)
    const second = await pill.boundingBox()
    assert(Math.abs(first.x - second.x) < 1 && Math.abs(first.y - second.y) < 1)
    await capture('hover-' + key)
    const frame = await screen()
    assert(!previews.some((p) => p.equals(frame)), 'Screen did not change for ' + key)
    previews.push(frame)
    if (target.path.startsWith('/')) {
      await page.mouse.click(px, py)
      await page.waitForURL(url + target.path)
      await page.locator('dialog[open]').waitFor()
      await settle(page)
      // Verify accessible dialog title via aria-labelledby -> #panel-title
      const labelledBy = await page.locator('dialog[open]').getAttribute('aria-labelledby')
      assert.equal(labelledBy, 'panel-title')
      assert((await page.locator('#panel-title').textContent()).trim().length > 0)
      await capture(key)
      if (key === 'books' || key === 'uses') await page.mouse.click(20, 22)
      else await page.keyboard.press('Escape')
      await page.waitForURL(url + '/')
      assert(await canvas.evaluate((el) => el === document.querySelector('canvas')))
    } else {
      const [tab] = await Promise.all([page.waitForEvent('popup'), page.mouse.click(px, py)])
      await tab.waitForURL(target.path)
      await tab.close()
    }
    await page.mouse.move(20, 350)
    await settle(page)
    assert(!(await page.locator('.tip').isVisible()))
  }

  // 4. Verify permanent accessible scene label remains after poster fades out
  assert.equal(
    await page.locator('.scene-frame[role="img"]').getAttribute('aria-label'),
    'Renan reading beside the fire with his white and golden Shih Tzu',
  )
  // Clicking canvas target + Escape focuses .stage, NOT button.identity (no stray focus ring)
  assert(await page.evaluate(() => !document.activeElement?.matches('button.identity')))

  // 5. SPA internal navigation inside About -> Bookshelf preserves canvas & keyboard focus returns on Escape
  await page.locator('button.identity').focus()
  await page.keyboard.press('Enter')
  assert.equal(await page.locator('button.identity').getAttribute('aria-expanded'), 'true')
  await page.locator('#directory nav a', { hasText: 'About' }).click()
  await page.waitForURL(url + '/about')
  await page.locator('dialog[open]').waitFor()
  await page.locator('dialog[open] a', { hasText: 'Bookshelf' }).click()
  await page.waitForURL(url + '/books')
  assert(await canvas.evaluate((el) => el === document.querySelector('canvas')))
  await page.keyboard.press('Escape')
  await page.waitForURL(url + '/')
  assert(await page.evaluate(() => document.activeElement?.matches('button.identity') || false))

  // 6. Clicking an external link inside #directory closes the dropdown visually and updates ARIA
  await page.locator('button.identity').click()
  const [extTab] = await Promise.all([
    page.waitForEvent('popup'),
    page.locator('#directory nav a', { hasText: 'Substack' }).click(),
  ])
  await extTab.close()
  await settle(page)
  assert.equal(await page.locator('button.identity').getAttribute('aria-expanded'), 'false')
  assert.equal(
    await page.locator('#directory').evaluate((el) => getComputedStyle(el).opacity),
    '0',
  )

  // 7. Sound toggle updates aria-pressed cleanly
  await page.locator('button.identity').click()
  const soundBtn = page.locator('#directory button.sound')
  assert.equal(await soundBtn.getAttribute('aria-pressed'), 'false')
  await soundBtn.click()
  assert.equal(await soundBtn.getAttribute('aria-pressed'), 'true')
  await soundBtn.click()
  assert.equal(await soundBtn.getAttribute('aria-pressed'), 'false')
  await page.keyboard.press('Escape')

  // 6. Non-navigating interactive targets (dog, fireplace, empty rug)
  for (const xy of [
    [292, 663],
    [226, 522],
    [470, 670],
  ]) {
    await page.mouse.click(...point(xy))
    assert(!(await page.locator('.tip').isVisible()))
    assert.equal(page.url(), url + '/')
  }

  // 7. 404 route
  await page.goto(url + '/404')
  await page.waitForSelector('dialog[open]')
  await settle(page)
  await capture('404')
  await page.keyboard.press('Escape')
  await page.waitForURL(url + '/')

  // 8. Mobile portrait with touch + settled screenshots + error & network isolation
  const phoneCtx = await browser.newContext({
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
    deviceScaleFactor: 2,
  })
  await phoneCtx.route('https://**', (route) => route.fulfill({ body: 'External link check' }))
  const phone = await phoneCtx.newPage()
  phone.on('pageerror', (e) => errors.push('phone: ' + e.message))
  await phone.goto(url)
  await phone.waitForSelector(live)
  await settle(phone)
  const bounds = await phone.locator(live).boundingBox()
  assert(
    bounds.x >= -1 &&
      bounds.x + bounds.width <= 391 &&
      bounds.y >= 0 &&
      bounds.y + bounds.height <= 844,
  )
  await phone.screenshot({ path: out + '/portrait.png' })
  // First tap reveals tooltip, outside tap dismisses it cleanly
  await phone.touchscreen.tap(
    bounds.x + (bounds.width * 543) / 900,
    bounds.y + (bounds.height * 660) / 900,
  )
  await phone.locator('.tip').waitFor()
  await phone.touchscreen.tap(20, 780)
  await settle(phone)
  assert(!(await phone.locator('.tip').isVisible()))
  // Double tap opens Work
  for (let i = 0; i < 2; i++)
    await phone.touchscreen.tap(
      bounds.x + (bounds.width * 543) / 900,
      bounds.y + (bounds.height * 660) / 900,
    )
  await phone.waitForURL(url + '/works')
  await phone.locator('dialog[open]').waitFor()
  await settle(phone)
  await phone.screenshot({ path: out + '/portrait-works.png' })
  // Landscape scroll: verify sticky close button is never clipped by top of dialog
  await phone.setViewportSize({ width: 844, height: 390 })
  await phone.locator('dialog[open]').evaluate((d) => {
    d.scrollTop = 150
  })
  const dialogBox = await phone.locator('dialog[open]').boundingBox()
  const closeBox = await phone.locator('dialog[open] .close').boundingBox()
  assert(closeBox.y >= dialogBox.y, 'Sticky close button clipped when dialog scrolls')
  await phoneCtx.close()

  // 10. No-WebGL2 initial mount: enters static mode immediately with directory open & toggleable
  const noGlCtx = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    reducedMotion: 'reduce',
  })
  await noGlCtx.addInitScript(() => {
    const orig = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      if (type === 'webgl2') return null
      return orig.call(this, type, ...args)
    }
  })
  const noGlPage = await noGlCtx.newPage()
  noGlPage.on('pageerror', (e) => errors.push('no-webgl2: ' + e.message))
  await noGlPage.goto(url)
  await noGlPage.waitForSelector('[data-mode="static"]')
  assert.equal(await noGlPage.locator('button.identity').getAttribute('aria-expanded'), 'true')
  assert.equal(await noGlPage.locator('#directory nav a').count(), 5)
  assert(await noGlPage.locator('#directory nav a').first().isVisible())
  await noGlPage.locator('button.identity').click()
  assert.equal(await noGlPage.locator('button.identity').getAttribute('aria-expanded'), 'false')
  await noGlCtx.close()

  // 11. Static fallback on GLB abort: zero pageerror, closable menu, working navigation
  await page.route('**/library.glb', (route) => route.abort())
  await page.goto(url)
  await page.waitForSelector('[data-mode="static"]')
  assert.equal(await page.locator('nav a').count(), 5)
  assert.equal(await page.locator('button.identity').getAttribute('aria-expanded'), 'true')
  await settle(page)
  await capture('fallback')
  // Menu toggle works in static mode (can collapse and reopen)
  await page.locator('button.identity').click()
  assert.equal(await page.locator('button.identity').getAttribute('aria-expanded'), 'false')
  await page.locator('button.identity').click()
  assert.equal(await page.locator('button.identity').getAttribute('aria-expanded'), 'true')
  await page.locator('#directory nav a', { hasText: 'Work' }).click()
  await page.waitForURL(url + '/works')
  await page.locator('dialog[open]').waitFor()

  assert.deepEqual(errors, [])
  console.log('Browser checks passed. Screenshots in ' + out)
} finally {
  server.close()
  await browser.close()
}
