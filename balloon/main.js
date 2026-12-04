// Покадровый драйвер: window.renderFrame(t) → JPEG (data URL) кадра 1080x1920.
import { THREE, W, H, LW, LH, resetAll, caption, clamp, hash } from '../sub3d/engine.js';
import { scene, camera, E, resetEnv, POOLS, endStrings } from './world.js';
import { OV, FX, CAPS, FLASHES, shake, runScene, camShake, TOTAL, SFX, SCENES } from './scenes.js';

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.localClippingEnabled = true;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
const out = document.createElement('canvas');
out.width = W;
out.height = H;
const ctx = out.getContext('2d');

function film(ctx, t) {
  const fr = Math.floor(t * 24);
  ctx.fillStyle = `rgba(60,40,20,${0.06 + 0.05 * hash(fr)})`;
  ctx.fillRect(0, 0, LW, LH);
  ctx.strokeStyle = 'rgba(40,25,10,0.5)';
  ctx.lineWidth = 1.5;
  for (let i = 0; i < 3; i++) {
    if (hash(fr * 3 + i) < 0.5) continue;
    const x = hash(fr * 7 + i) * LW;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x + (hash(fr + i) - 0.5) * 20, LH); ctx.stroke();
  }
  ctx.fillStyle = 'rgba(30,20,10,0.6)';
  for (let i = 0; i < 14; i++) {
    const x = hash(fr * 11 + i) * LW, y = hash(fr * 13 + i) * LH;
    ctx.beginPath(); ctx.arc(x, y, 1 + hash(fr + i * 5) * 2.5, 0, Math.PI * 2); ctx.fill();
  }
}
// иней по краям кадра
function frost(ctx, k) {
  const g = ctx.createRadialGradient(LW / 2, LH / 2, LH * 0.3, LW / 2, LH / 2, LH * 0.72);
  g.addColorStop(0, 'rgba(200,240,255,0)');
  g.addColorStop(1, `rgba(200,240,255,${0.55 * k})`);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, LW, LH);
  ctx.strokeStyle = `rgba(255,255,255,${0.5 * k})`;
  ctx.lineWidth = 1.6;
  for (let i = 0; i < 46; i++) {
    const side = i % 4, f = hash(i * 3);
    const x = side === 0 ? 0 : side === 1 ? LW : f * LW, y = side < 2 ? f * LH : side === 2 ? 0 : LH;
    const len = (30 + hash(i * 5) * 70) * k;
    const a = Math.atan2(LH / 2 - y, LW / 2 - x) + (hash(i * 7) - 0.5) * 0.8;
    ctx.beginPath(); ctx.moveTo(x, y); const ex = x + Math.cos(a) * len, ey = y + Math.sin(a) * len; ctx.lineTo(ex, ey);
    for (const s of [-0.6, 0.6]) { const mx = x + Math.cos(a) * len * 0.55, my = y + Math.sin(a) * len * 0.55; ctx.moveTo(mx, my); ctx.lineTo(mx + Math.cos(a + s) * len * 0.3, my + Math.sin(a + s) * len * 0.3); }
    ctx.stroke();
  }
}
// мягкий солнечный блик в верхнем левом углу
function glare(ctx, a) {
  const g = ctx.createRadialGradient(40, 40, 0, 40, 40, 520);
  g.addColorStop(0, `rgba(255,244,214,${0.32 * a})`);
  g.addColorStop(0.4, `rgba(255,236,200,${0.1 * a})`);
  g.addColorStop(1, 'rgba(255,236,200,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, LW, LH);
}

function frame(t) {
  resetAll();
  resetEnv();
  E.env.userData.mat.clippingPlanes = null;
  OV.length = 0;
  for (const k of Object.keys(FX)) delete FX[k];
  for (const P of [E.vaP, E.yaP]) { P.head.scale.set(1, 1, 1); P.hat.rotation.set(0, 0, 0); P.pose({}); }
  for (const p of POOLS) p.begin();
  runScene(t);
  for (const p of POOLS) p.end();
  endStrings();
  for (const L of [E.fire, E.fire2]) L.visible = L.intensity > 0;
  const [dx, dy] = shake(t);
  camShake(dx, dy);
  E.sky.position.copy(camera.position);
  if (window.__hook) window.__hook(t);
  renderer.render(scene, camera);

  ctx.save();
  ctx.filter = FX.sepia ? 'sepia(0.85) contrast(1.08) brightness(1.04) saturate(0.85)' : 'none';
  ctx.drawImage(renderer.domElement, 0, 0);
  ctx.restore();
  ctx.save();
  ctx.scale(W / LW, H / LH);
  if (!FX.sepia) glare(ctx, 1);
  if (FX.cold) frost(ctx, FX.cold);
  if (FX.film) film(ctx, t);
  for (const fn of OV) { ctx.save(); fn(ctx); ctx.restore(); ctx.globalAlpha = 1; }
  for (const [t0, col, dur] of FLASHES) {
    const k = t - t0;
    if (k >= 0 && k < dur) {
      ctx.globalAlpha = (1 - k / dur) ** 2 * 0.8;
      ctx.fillStyle = col;
      ctx.fillRect(0, 0, LW, LH);
      ctx.globalAlpha = 1;
    }
  }
  const vg = ctx.createRadialGradient(LW / 2, LH / 2, LH * 0.38, LW / 2, LH / 2, LH * 0.78);
  vg.addColorStop(0, 'rgba(0,0,0,0)');
  vg.addColorStop(1, 'rgba(0,0,0,0.28)');
  ctx.fillStyle = vg;
  ctx.fillRect(0, 0, LW, LH);
  for (const [st, en, s, yel] of CAPS) {
    if (st <= t && t < en) { caption(ctx, s, t - st, yel); break; }
  }
  ctx.restore();
}

window.renderFrame = (t, q = 0.93) => { frame(t); return out.toDataURL('image/jpeg', q); };
window.META = { TOTAL, SFX, CAPS, SCENES: SCENES.map(s => [s[0], s[1], s[2].name]) };
window.READY = true;
window.E = E; window.camera = camera; window.scene = scene;
