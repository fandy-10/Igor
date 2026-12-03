#!/usr/bin/env node
// Аватарка канала: node sub3d/avatar.cjs  ->  output/avatar_builder.png, output/avatar_duo.png (1024×1024)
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
  await page.goto(`http://127.0.0.1:${srv.address().port}/avatar.html`);
  await page.waitForFunction('window.READY === true', null, { timeout: 120000 });
  fs.mkdirSync(OUTDIR, { recursive: true });
  for (const kind of ['builder', 'duo']) {
    const url = await page.evaluate(k => window.renderAvatar(k), kind);
    const f = path.join(OUTDIR, `avatar_${kind}.png`);
    fs.writeFileSync(f, Buffer.from(url.split(',')[1], 'base64'));
    console.log(f);
  }
  await browser.close();
  srv.close();
})().catch(e => { console.error(e); process.exit(1); });
