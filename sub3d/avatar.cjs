#!/usr/bin/env node
// Оформление канала:
//   node sub3d/avatar.cjs                 -> output/avatar_builder.png, output/avatar_duo.png (1024×1024)
//   node sub3d/avatar.cjs --banner        -> output/banner.png (2560×1440, шапка YouTube) + banner_guides.png
//   node sub3d/avatar.cjs --banner --title "ВАНЯ СТРОИТ" --tagline "ТЫ СТРОИШЬ — ВАНЯ ЛОМАЕТ"
const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const HERE = __dirname, OUTDIR = path.join(path.dirname(HERE), 'output');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
(async () => {
  const srv = http.createServer((req, rsp) => {
    const p = path.join(HERE, decodeURIComponent(req.url.split('?')[0]));
    if (!p.startsWith(HERE) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { rsp.writeHead(404); return rsp.end(); }
    rsp.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
    fs.createReadStream(p).pipe(rsp);
  });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage();
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  const argv = process.argv.slice(2), opt = k => { const i = argv.indexOf('--' + k); return i >= 0 ? argv[i + 1] : undefined; };
  const banner = argv.includes('--banner');
  await page.goto(`http://127.0.0.1:${srv.address().port}/${banner ? 'banner' : 'avatar'}.html`);
  await page.waitForFunction('window.READY === true', null, { timeout: 120000 });
  fs.mkdirSync(OUTDIR, { recursive: true });
  if (banner) {
    const title = opt('title') || 'ВАНЯ СТРОИТ', tagline = opt('tagline') ?? 'ТЫ СТРОИШЬ — ВАНЯ ЛОМАЕТ';
    for (const [f, g] of [['banner.png', false], ['banner_guides.png', true]]) {
      const url = await page.evaluate(([a, b, c]) => window.renderBanner(a, b, c), [title, tagline, g]);
      fs.writeFileSync(path.join(OUTDIR, f), Buffer.from(url.split(',')[1], 'base64'));
      console.log(path.join(OUTDIR, f));
    }
    await browser.close();
    srv.close();
    return;
  }
  for (const kind of ['builder', 'duo']) {
    const url = await page.evaluate(k => window.renderAvatar(k), kind);
    const f = path.join(OUTDIR, `avatar_${kind}.png`);
    fs.writeFileSync(f, Buffer.from(url.split(',')[1], 'base64'));
    console.log(f);
  }
  await browser.close();
  srv.close();
})().catch(e => { console.error(e); process.exit(1); });
