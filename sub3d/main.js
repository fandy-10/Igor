// Покадровый драйвер: window.renderFrame(t) → JPEG (data URL) кадра 1080x1920.
import { THREE, W, H, LW, LH, CUT, resetAll, caption, clamp, hash, rrect, text, COL } from './engine.js';
import { scene, camera, E, resetEnv } from './world.js';
import { OV, FX, CAPS, FLASHES, shake, runScene, camShake, TOTAL, SFX, SCENES } from './scenes.js';

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.localClippingEnabled = true;
const out = document.createElement('canvas');
out.width = W;
out.height = H;
const ctx = out.getContext('2d');
const POOLS = [E.bubbles, E.drops, E.confetti, E.puffs, E.o2, E.smoke, E.sparks, E.arrows, E.sweat, E.fishSchool, E.kbs];
const LIGHTS = [E.lampL, E.spot, E.lureL, E.alarm, E.fx];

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
function scope(ctx, t) {
  const cx = LW / 2, cy = 520, r = 300;
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 0, LW, LH);
  ctx.arc(cx, cy, r, 0, Math.PI * 2, true);
  ctx.fillStyle = '#05070B';
  ctx.fill('evenodd');
  ctx.strokeStyle = 'rgba(0,0,0,0.75)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(cx - r, cy); ctx.lineTo(cx + r, cy);
  ctx.moveTo(cx, cy - r); ctx.lineTo(cx, cy + r);
  ctx.stroke();
  for (let i = -4; i <= 4; i++) {
    if (!i) continue;
    ctx.beginPath(); ctx.moveTo(cx + i * 50, cy - 8); ctx.lineTo(cx + i * 50, cy + 8); ctx.stroke();
  }
  const g = ctx.createRadialGradient(cx, cy, r * 0.75, cx, cy, r);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,0.7)');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#3A3F48'; ctx.lineWidth = 14;
  ctx.beginPath(); ctx.arc(cx, cy, r + 6, 0, Math.PI * 2); ctx.stroke();
  ctx.restore();
}
function phone(ctx, t) {
  const x = 40, y = 70, w = LW - 80, h = 1060, r = 60;
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 0, LW, LH);
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
  ctx.fillStyle = '#111318';
  ctx.fill('evenodd');
  rrect(ctx, x, y, w, h, r);
  ctx.strokeStyle = '#2B2F36'; ctx.lineWidth = 6; ctx.stroke();
  // «челка» и кнопка
  rrect(ctx, LW / 2 - 70, y + 14, 140, 30, 15);
  ctx.fillStyle = '#111318'; ctx.fill();
  ctx.beginPath(); ctx.arc(LW / 2, y + h - 85, 42, 0, Math.PI * 2);
  ctx.fillStyle = 'rgba(255,255,255,0.9)'; ctx.fill();
  ctx.strokeStyle = 'rgba(0,0,0,0.4)'; ctx.lineWidth = 5; ctx.stroke();
  text(ctx, 'СЕЛФИ', LW / 2, y + h - 160, 20, COL.YEL, { weight: 800, outline: 4 });
  ctx.restore();
}

function frame(t) {
  resetAll();
  resetEnv();
  OV.length = 0;
  for (const k of Object.keys(FX)) delete FX[k];
  CUT.constant = 1e6;
  E.fx.color.set('#FFFFFF');
  for (const P of [E.vaP, E.yaP]) { P.head.scale.set(1, 1, 1); P.pose({}); }
  for (const p of POOLS) p.begin();
  runScene(t);
  for (const p of POOLS) p.end();
  for (const L of LIGHTS) L.visible = L.intensity > 0;
  const [dx, dy] = shake(t);
  camShake(dx, dy);
  renderer.render(scene, camera);

  ctx.save();
  ctx.filter = FX.sepia ? 'sepia(0.85) contrast(1.08) brightness(1.04) saturate(0.85)' : 'none';
  ctx.drawImage(renderer.domElement, 0, 0);
  ctx.restore();
  ctx.save();
  ctx.scale(W / LW, H / LH);
  if (FX.dim) { ctx.fillStyle = `rgba(4,10,22,${FX.dim})`; ctx.fillRect(0, 0, LW, LH); }
  if (FX.film) film(ctx, t);
  if (FX.scope) scope(ctx, t);
  if (FX.phone) phone(ctx, t);
  for (const fn of OV) { ctx.save(); fn(ctx); ctx.restore(); ctx.globalAlpha = 1; }
  if (FX.flash) { ctx.fillStyle = `rgba(255,255,255,${FX.flash})`; ctx.fillRect(0, 0, LW, LH); }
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
  vg.addColorStop(1, 'rgba(0,0,0,0.3)');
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
