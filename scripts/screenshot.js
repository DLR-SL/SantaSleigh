// Render a view of the viewer to PNG with headless Chromium.
//   cd web && npm run build && npx vite preview --port 3000 &
//   node scripts/screenshot.js <view> <out.png> [width height scale]
// Views: front (team), hero (sleigh), face (Santa), rudolph, side, top.
// CHROMIUM may point to a Chromium/Chrome binary (default /usr/bin/chromium).
const { chromium } = require('../web/node_modules/playwright-core');
(async () => {
  const [view = 'front', out = 'shot.png', w = '1400', h = '800', s = '1'] = process.argv.slice(2);
  const url = process.env.VIEWER_URL || 'http://localhost:3000/SantaSleigh-CPACS/';
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || '/usr/bin/chromium',
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  const page = await browser.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +s });
  page.on('console', m => { if (m.type() === 'error') console.log('console:', m.text()); });
  await page.goto(`${url}?view=${view}&clean`);
  await page.waitForFunction(() => window.ready === true, null, { timeout: 240000 });
  await page.waitForTimeout(2500);
  await page.screenshot({ path: out });
  await browser.close();
})();
