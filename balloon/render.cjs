#!/usr/bin/env node
// Рендер серии «Ваня строит воздушный шар»: headless Chromium (SwiftShader WebGL) → JPEG-кадры → ffmpeg.
//   node balloon/render.cjs                       # полный ролик -> output/balloon.mp4 (+ .srt)
//   node balloon/render.cjs --stills 5,60,120     # отдельные кадры -> output/balloon_stills/
//   node balloon/render.cjs --start 40 --end 60   # кусок
//   node balloon/render.cjs --workers 3           # параллельные браузеры
//   node balloon/render.cjs --audio               # только звук -> output/balloon_mix.wav
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');

const HERE = __dirname, ROOT = path.dirname(HERE);
const FPS = 30;
const args = Object.fromEntries(process.argv.slice(2).reduce((a, x, i, arr) => (x.startsWith('--') ? a.concat([[x.slice(2), arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : '1']]) : a), []));
const OUT = path.resolve(args.out || path.join(ROOT, 'output', 'balloon.mp4'));
fs.mkdirSync(path.dirname(OUT), { recursive: true });

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.mjs': 'text/javascript', '.png': 'image/png' };
function serve() {
  return new Promise(res => {
    const srv = http.createServer((req, rsp) => {
      const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { rsp.writeHead(404); return rsp.end(); }
      rsp.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
      fs.createReadStream(p).pipe(rsp);
    });
    srv.listen(0, '127.0.0.1', () => res(srv));
  });
}
async function openPage(port) {
  const browser = await chromium.launch({
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-vsync'],
  });
  const page = await browser.newPage({ viewport: { width: 400, height: 400 } });
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.text()); });
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.goto(`http://127.0.0.1:${port}/balloon/index.html`);
  await page.waitForFunction('window.READY === true', null, { timeout: 120000 });
  return { browser, page };
}
const grab = async (page, t) => Buffer.from((await page.evaluate(tt => window.renderFrame(tt), t)).split(',')[1], 'base64');

async function renderRange(port, n0, n1, file, wid) {
  const { browser, page } = await openPage(port);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', args.preset || 'medium', '-crf', args.crf || '18', '-pix_fmt', 'yuv420p', '-r', String(FPS), file],
  { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let i = n0; i < n1; i++) {
    const buf = await grab(page, i / FPS);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((i - n0) % 150 === 0) console.log(`[w${wid}] кадр ${i - n0}/${n1 - n0}  ${((Date.now() - t0) / 1000).toFixed(0)} c`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
}

(async () => {
  const srv = await serve();
  const port = srv.address().port;
  if (args.stills) {
    const { browser, page } = await openPage(port);
    const dir = path.join(path.dirname(OUT), 'balloon_stills');
    fs.mkdirSync(dir, { recursive: true });
    for (const s of String(args.stills).split(',')) {
      const t = parseFloat(s);
      const t0 = Date.now();
      const buf = await grab(page, t);
      const f = path.join(dir, `still_${t.toFixed(2).padStart(6, '0')}.jpg`);
      fs.writeFileSync(f, buf);
      console.log(f, `${Date.now() - t0} мс`);
    }
    await browser.close();
    srv.close();
    return;
  }
  // метаданные: длительность, звуки, субтитры
  const { browser, page } = await openPage(port);
  const META = await page.evaluate(() => window.META);
  await browser.close();
  fs.writeFileSync(path.join(path.dirname(OUT), 'balloon_meta.json'), JSON.stringify(META));
  const start = parseFloat(args.start || 0), end = parseFloat(args.end || META.TOTAL);
  const wav = path.join(path.dirname(OUT), 'balloon_mix.wav');
  console.log('[balloon] сведение звука ...');
  execFileSync('python3', [path.join(HERE, 'mix.py'), path.join(path.dirname(OUT), 'balloon_meta.json'), wav], { stdio: 'inherit' });
  if (args.audio) { srv.close(); return; }   // --audio: только сведение звука
  const n0 = Math.floor(start * FPS), n1 = Math.floor(end * FPS);
  const nw = Math.max(1, parseInt(args.workers || '2', 10));
  const per = Math.ceil((n1 - n0) / nw);
  const segs = [];
  const jobs = [];
  for (let w = 0; w < nw; w++) {
    const a = n0 + w * per, b = Math.min(n1, a + per);
    if (a >= b) break;
    const f = path.join(path.dirname(OUT), `balloon_seg${w}.mp4`);
    segs.push(f);
    jobs.push(renderRange(port, a, b, f, w));
  }
  const T0 = Date.now();
  await Promise.all(jobs);
  srv.close();
  console.log(`[balloon] кадры готовы за ${((Date.now() - T0) / 60000).toFixed(1)} мин`);
  const list = path.join(path.dirname(OUT), 'balloon_segs.txt');
  fs.writeFileSync(list, segs.map(s => `file '${s}'`).join('\n'));
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-ss', start.toFixed(3), '-t', ((n1 - n0) / FPS).toFixed(3), '-i', wav,
    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.0:LRA=9', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
    '-shortest', '-movflags', '+faststart', OUT], { stdio: 'inherit' });
  for (const s of segs) fs.unlinkSync(s);
  fs.unlinkSync(list);
  // srt
  const ts = x => { const ms = Math.round(x * 1000); const p = (n, l = 2) => String(n).padStart(l, '0'); return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`; };
  fs.writeFileSync(OUT.replace(/\.mp4$/, '.srt'), META.CAPS.map(([st, en, s], i) => `${i + 1}\n${ts(st)} --> ${ts(en)}\n${s}\n`).join('\n'));
  console.log(`[balloon] готово: ${OUT} (${(fs.statSync(OUT).size / 1e6).toFixed(1)} МБ)`);
})().catch(e => { console.error(e); process.exit(1); });
