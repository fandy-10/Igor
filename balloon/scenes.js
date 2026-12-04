// Таймлайн серии «Ваня строит воздушный шар»: сцены привязаны к словам озвучки через at("фраза").
import {
  THREE, LW, LH, V, clamp, lerp, ease, easeOut, easeIn, backOut, elastic, hash, win, hump,
  show, moveTo, blink, walk,
  text, popWord, callout, label, arrow, crossMark, rrect, font, COL,
} from '../sub3d/engine.js';
import { scene, camera, E, envDay, sunAt, hgt, LAKE, WL, HAY, addString, BASKET } from './world.js';
import { inflate, waveFlag, flap, WIND, FLAME_T, ENV } from './props.js';

// --------------------------------------------------------------------------- //
// Слова и тайминги
// --------------------------------------------------------------------------- //
export const WORDS = await (await fetch('./words.json')).json();
const norm = w => w.toLowerCase().replace(/[^0-9a-zа-яё]/g, '');
const NORM = WORDS.map(w => norm(w.w));
const IDX = NORM.map((n, i) => (n ? i : -1)).filter(i => i >= 0);
const _at = new Map();
export function at(phrase, after = 0) {
  const key = phrase + '|' + after;
  if (_at.has(key)) return _at.get(key);
  const toks = phrase.split(/\s+/).map(norm);
  for (let j = 0; j < IDX.length; j++) {
    const i = IDX[j];
    if (WORDS[i].s < after - 0.02) continue;
    let ok = true;
    for (let k = 0; k < toks.length; k++) if (j + k >= IDX.length || NORM[IDX[j + k]] !== toks[k]) { ok = false; break; }
    if (ok) { _at.set(key, WORDS[i].s); return WORDS[i].s; }
  }
  throw new Error('phrase not found: ' + phrase);
}
export const TOTAL = WORDS[WORDS.length - 1].e + 1.6;

// --------------------------------------------------------------------------- //
// Субтитры
// --------------------------------------------------------------------------- //
const MERGE = [['тысяча семьсот восемьдесят третьем', '1783-м'], ['шесть с половиной', '6,5']];
const NUM = { 'сто': '100', 'ста': '100', 'трёх': '3' };
const KEY = new Set(`100 шариков воздушный шар корзину лопаются зубами стог сена ткани купол огонь тёплый легче 1783м монгольфье баран утка петух
костёр дрова поджигает газовую горелку пропане пламя градусов небо бровей холоднее километр 6,5 3 сосульку тёплую одежду термос чаем
рулить ветер веслом высоту восток запад гусей вожак клапан макушке озеро мягко наземная команда канат ваня поймал рацию высотомер газа
настоящий дирижабль шариков`.split(/\s+/).map(s => s.replace(/-/g, '')));
function buildCaptions() {
  const toks = [];
  for (let j = 0; j < IDX.length; j++) {
    let merged = false;
    for (const [ph, rep] of MERGE) {
      const p = ph.split(' ');
      if (p.every((x, k) => j + k < IDX.length && NORM[IDX[j + k]] === norm(x))) {
        const last = WORDS[IDX[j + p.length - 1]];
        toks.push({ txt: rep, n: norm(rep) || rep.toLowerCase(), s: WORDS[IDX[j]].s, e: last.e, end: /[.!?]$/.test(last.w), num: true });
        j += p.length - 1;
        merged = true;
        break;
      }
    }
    if (merged) continue;
    const w = WORDS[IDX[j]], n = NORM[IDX[j]];
    toks.push({ txt: NUM[n] || w.w.replace(/[«»,.:;!?—]/g, ''), n, s: w.s, e: w.e, end: /[.!?:]$/.test(w.w), num: n in NUM });
  }
  const groups = [];
  let cur = [];
  toks.forEach((tk, i) => {
    cur.push(tk);
    const short = tk.n.length <= 2 || tk.num;
    if (short && !tk.end && i + 1 < toks.length) return;
    groups.push(cur);
    cur = [];
  });
  return groups.map((g, gi) => {
    let s = g.map(x => x.txt).join(' ');
    s = s[0].toUpperCase() + s.slice(1);
    const st = g[0].s;
    const nx = gi + 1 < groups.length ? groups[gi + 1][0].s : g[g.length - 1].e + 0.6;
    const en = Math.min(nx, g[g.length - 1].e + 0.45);
    const yel = g.some(x => KEY.has(x.n) || KEY.has(x.txt.toLowerCase()));
    return [st, en, s, yel];
  });
}
export const CAPS = buildCaptions();

// --------------------------------------------------------------------------- //
// Камера, оверлеи
// --------------------------------------------------------------------------- //
export const OV = [];
export const FX = {};
const ov = fn => OV.push(fn);
let CAM_LOOK = V();
export function cam(p, l, fov = 40) {
  camera.position.set(p[0], p[1], p[2]);
  CAM_LOOK = V(l[0], l[1], l[2]);
  camera.fov = fov;
  camera.up.set(0, 1, 0);
  camera.lookAt(CAM_LOOK);
  camera.updateProjectionMatrix();
}
const camV = (p, l, fov) => cam([p.x, p.y, p.z], [l.x, l.y, l.z], fov);
export function camShake(dx, dy) {
  if (!dx && !dy) return;
  const r = V().subVectors(CAM_LOOK, camera.position).normalize();
  const right = V().crossVectors(r, V(0, 1, 0)).normalize();
  const up = V().crossVectors(right, r).normalize();
  const k = 0.012 * camera.position.distanceTo(CAM_LOOK) / 6;
  camera.position.addScaledVector(right, dx * k).addScaledVector(up, dy * k);
  camera.lookAt(V().copy(CAM_LOOK).addScaledVector(right, dx * k * 0.5).addScaledVector(up, dy * k * 0.5));
}
export function scr(v) {
  camera.updateMatrixWorld();
  const p = v.clone().project(camera);
  return [(p.x + 1) / 2 * LW, (1 - p.y) / 2 * LH];
}
export function wpos(obj, l = [0, 0, 0]) {
  obj.updateWorldMatrix(true, false);
  return obj.localToWorld(V(l[0], l[1], l[2]));
}
class F {
  constructor(t, t0, t1) {
    this.t = t; this.t0 = t0; this.t1 = t1;
    this.lt = t - t0; this.dur = t1 - t0;
    this.k = clamp(this.lt / Math.max(this.dur, 1e-3));
  }
}

// --------------------------------------------------------------------------- //
// Помощники
// --------------------------------------------------------------------------- //
const FLOOR = 0.06;
function place(ch, x, y, z, ry = 0, parent = E.balloon) {
  moveTo(ch, parent);
  ch.position.set(x, y, z);
  ch.rotation.set(0, ry, 0);
  ch.visible = true;
}
function attach(obj, parent, p, r = [0, 0, 0], s = 1) {
  moveTo(obj, parent);
  obj.position.set(p[0], p[1], p[2]);
  obj.rotation.set(r[0], r[1], r[2]);
  obj.scale.setScalar(s);
  obj.visible = true;
}
// шар: корзина, рама, купол (k — надутость), пламя горелки
function balloon(x, y, z, o = {}) {
  show(E.balloon, E.basket);
  E.balloon.position.set(x, y, z);
  E.balloon.rotation.set(o.rx ?? 0, o.ry ?? 0, o.rz ?? 0);
  if (o.rig) { show(E.rig, E.rig.userData.burner, E.rig.userData.lever, E.rig.userData.frame, ...E.tanks); E.rig.scale.setScalar(o.rigS ?? 1); }
  if (o.env !== undefined) {
    show(E.env, E.env.userData.valve);
    inflate(E.env, o.env);
    if (o.valve) {
      const v = E.env.userData.valve;
      v.position.y += 0.9 * o.valve;
      v.rotation.x = 0.5 * o.valve;
      v.position.z += 0.4 * o.valve;
    }
  }
  if (o.line) { show(E.rig.userData.valveLine); E.rig.userData.valveLine.scale.y = o.lineL ?? 3.2; }
  E.balloon.updateMatrixWorld(true);
  if (o.flame) {
    show(E.burnerFlame);
    const p = wpos(E.rig.userData.burner, [0, 0.25, 0]);
    E.burnerFlame.position.copy(p);
    E.burnerFlame.scale.set(o.flameW ?? 1, o.flame, o.flameW ?? 1);
    E.burnerFlame.rotation.set(o.rx ?? 0, 0, o.rz ?? 0);
    E.fire.position.copy(p).add(V(0, 1.2, 0));
    E.fire.intensity = 14 * Math.min(1, o.flame);
    E.fire.distance = 14;
  }
  if (o.flag !== false && o.rig) waveFlag(E.rig, o.t ?? 0);
}
// персонажи в корзине
function crew(t, o = {}) {
  if (o.ya !== false) { place(E.ya, -0.3, FLOOR, 0.08, 0.15 + (o.yaR ?? 0)); E.yaP.pose({ eyes: blink(t), ...(o.ya || {}) }); }
  if (o.va !== false) { place(E.va, 0.3, FLOOR, 0.08, -0.15 + (o.vaR ?? 0)); E.vaP.pose({ eyes: blink(t, 2), ...(o.va || {}) }); }
}
// гроздь из 100 шариков
const PBC = ['#FF3B3B', '#FFD23F', '#3AA8FF', '#5FD35A', '#FF6FB5', '#FF8A1F', '#A774FF', '#3FE0D0'];
const PBL = [];
for (let i = 0; i < 100; i++) {
  const y = 1 - 2 * (i + 0.5) / 100, r = Math.sqrt(1 - y * y), th = i * 2.39996;
  PBL.push({ p: V(Math.cos(th) * r * 1.3, y * 1.15, Math.sin(th) * r * 1.3).multiplyScalar(0.95 + hash(i) * 0.12), col: PBC[i % PBC.length], ph: hash(i + 7) * 6 });
}
function cluster(t, o = {}) {
  const C = V(0, o.cy ?? 3.7, 0);
  const alive = o.alive || (() => 1);
  for (let i = 0; i < PBL.length; i++) {
    const s = alive(i);
    if (s <= 0) continue;
    const b = PBL[i];
    const lp = V().copy(C).add(b.p).add(V(Math.sin(t * 1.3 + b.ph) * 0.05, Math.sin(t * 1.7 + b.ph) * 0.05, Math.cos(t * 1.1 + b.ph) * 0.05));
    if (o.off && o.off[i]) lp.add(o.off[i]);
    const wp = E.balloon.localToWorld(lp.clone());
    E.pb.add(wp.x, wp.y, wp.z, s, Math.sin(t + b.ph) * 0.1, 0, Math.cos(t * 0.8 + b.ph) * 0.1, b.col);
    if (o.strings !== false) {
      const an = E.balloon.localToWorld(V(Math.sign(b.p.x || 1) * 0.5, 0.92, Math.sign(b.p.z || 1) * 0.5));
      addString(an, V(wp.x, wp.y - 0.34 * s, wp.z));
    }
  }
}
function popBits(t, t0, p, col, n = 10, sp = 1) {
  const age = t - t0;
  if (age < 0 || age > 1.2) return;
  for (let i = 0; i < n; i++) {
    const a = hash(i * 3 + t0) * Math.PI * 2, b = hash(i * 5 + t0) * Math.PI - Math.PI / 2;
    const v = (2 + hash(i * 7 + t0) * 2.5) * sp;
    E.rubber.add(p.x + Math.cos(a) * Math.cos(b) * v * age, p.y + Math.sin(b) * v * age - 4 * age * age, p.z + Math.sin(a) * Math.cos(b) * v * age, 1, age * 9 + i, age * 5, age * 7, col);
  }
}
const CONF = ['#FF4A3A', '#FFD23F', '#3AC8FF', '#7CE05A', '#FF7AD9', '#FFFFFF', '#FF9A1F'];
function confetti(t, t0, p, o = {}) {
  const age = t - t0;
  if (age < 0 || age > (o.life ?? 3.2)) return;
  const n = o.n ?? 160, g = o.g ?? 4.0, sp = o.sp ?? 1;
  for (let i = 0; i < n; i++) {
    const h1 = hash(i * 3 + 1), h2 = hash(i * 5 + 2), h3 = hash(i * 7 + 3), h4 = hash(i * 11 + 4);
    const vx = (h1 - 0.5) * 5 * sp, vy = 2.5 + h2 * 3.5, vz = (h3 - 0.5) * 4 * sp;
    const dr = 1.6, f = (1 - Math.exp(-dr * age)) / dr;
    E.confetti.add(p.x + vx * f + Math.sin(age * 3 + i) * 0.1, p.y + vy * f - g * 0.175 * age * age - 0.6 * age, p.z + vz * f, 1.3 * (o.s ?? 1), age * (3 + h4 * 6), age * 4 + i, age * (2 + h1 * 5), CONF[i % CONF.length]);
  }
}
function splash(t, t0, x, z, s = 1, y0 = WL) {
  const age = t - t0;
  if (age < 0 || age > 2.2) return;
  for (let i = 0; i < 90; i++) {
    const a = hash(i * 3 + 9) * Math.PI * 2, sp = (0.8 + hash(i * 5 + 1) * 2.6) * s, vy = (3 + hash(i * 7) * 5) * s;
    const y = y0 + vy * age - 6 * age * age;
    if (y < y0 - 0.15) continue;
    E.drops.add(x + Math.cos(a) * sp * age, y, z + Math.sin(a) * sp * age, s * (0.7 + hash(i) * 1.1));
  }
  E.ripples.forEach((r, j) => {
    const k = age - j * 0.15;
    if (k < 0) return;
    r.visible = true;
    r.position.set(x, y0 + 0.04, z);
    r.scale.setScalar((0.8 + k * 3) * s);
    r.material.opacity = 0.75 * clamp(1 - k / 1.8);
  });
}
function smoke(t, t0, t1, p, o = {}) {
  const rate = o.rate ?? 8, life = o.life ?? 2.5;
  const n0 = Math.max(0, Math.ceil((t - life - t0) * rate)), n1 = Math.floor((Math.min(t, t1) - t0) * rate);
  for (let i = n0; i <= n1; i++) {
    const tb = t0 + i / rate, age = t - tb;
    if (age < 0 || age > life) continue;
    const pp = typeof p === 'function' ? p(tb) : p;
    const k = age / life;
    E.smoke.add(pp.x + (hash(i) - 0.5) * 0.3 + (o.vx ?? 0.3) * age, pp.y + (o.rise ?? 1.0) * age, pp.z + (hash(i + 5) - 0.5) * 0.3, (o.s ?? 1) * (0.4 + k * 1.4) * Math.min(1, age * 5));
  }
}
function steam(t, p, o = {}) {
  for (let i = 0; i < (o.n ?? 10); i++) {
    const ph = (t * 0.7 + i / (o.n ?? 10)) % 1;
    E.steam.add(p.x + Math.sin(ph * 6 + i) * 0.06 * (1 + ph * 2), p.y + ph * (o.h ?? 0.6), p.z + Math.cos(ph * 5 + i) * 0.05, (o.s ?? 1) * (0.4 + ph * 1.1) * (1 - ph * 0.5));
  }
}
function embers(t, p, n = 30, h = 2) {
  for (let i = 0; i < n; i++) {
    const ph = (t * (0.5 + hash(i) * 0.6) + hash(i + 3)) % 1;
    E.embers.add(p.x + Math.sin(i * 2.3 + t * 2) * 0.3 * (0.3 + ph), p.y + ph * h, p.z + Math.cos(i * 1.7 + t * 2.3) * 0.3 * (0.3 + ph), 1 - ph);
  }
}
function sweat(t, p, seed = 0) {
  for (let i = 0; i < 8; i++) {
    const ph = ((t * 5 / 8 + i / 8 + seed) % 1);
    const side = i % 2 ? 1 : -1;
    E.sweat.add(p.x + side * (0.3 + ph * 0.5), p.y + 0.2 + ph * 0.5 - ph * ph * 1.4, p.z + 0.1, 1.3 * (1 - ph * 0.5));
  }
}
function fireAt(i, p, s = 1) {
  const f = E.fires[i];
  f.visible = true;
  f.position.copy(p);
  f.scale.setScalar(s);
}
// канат из звеньев по кривой a → b с провисом
function rope(a, b, sag = 0.5, n = 18, ctrl = null) {
  const c = ctrl || V((a.x + b.x) / 2, (a.y + b.y) / 2 - sag, (a.z + b.z) / 2);
  const q = new THREE.Quaternion(), up = V(0, 1, 0);
  let prev = a.clone();
  for (let i = 1; i <= n; i++) {
    const k = i / n;
    const p = V().copy(a).multiplyScalar((1 - k) ** 2).addScaledVector(c, 2 * k * (1 - k)).addScaledVector(b, k * k);
    const d = V().subVectors(p, prev);
    q.setFromUnitVectors(up, d.clone().normalize());
    E.rope.addPQ(prev, q, 1, d.length());
    prev = p;
  }
}
// ветровые штрихи
function streaks(t, c, o = {}) {
  const n = o.n ?? 30, w = o.w ?? 30, h = o.h ?? 30, dir = o.dir ?? 1, sp = o.sp ?? 12, len = o.len ?? 2.2;
  for (let i = 0; i < n; i++) {
    const ph = ((t * sp / w + hash(i)) % 1);
    const x = c.x + (ph - 0.5) * w * dir, y = c.y + (hash(i + 3) - 0.5) * h, z = c.z + (hash(i + 7) - 0.5) * (o.d ?? 6);
    E.streaks.add(x, y, z, 1, 0, 0, 0, null, 1);
    E.streaks.m.setMatrixAt(E.streaks.i - 1, new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, o.rz ?? 0)), V(len * Math.sin(Math.PI * ph), 1, 1)));
  }
}
const FW = new THREE.Vector3();

// --------------------------------------------------------------------------- //
// Звуки
// --------------------------------------------------------------------------- //
export const SFX = [];
const sfx = (t, name, gain = 0.7) => SFX.push([+t.toFixed(3), name, gain]);

// --------------------------------------------------------------------------- //
// Опорные моменты
// --------------------------------------------------------------------------- //
const T = {
  lift: at('оторвался'), congr: at('поздравляю'), grab: at('схватиться'), pops: at('лопаются'), bite: at('зубами'),
  fall: at('падаете'), stog: at('стог'), sew: at('шьёшь'), razv: at('разводишь'), fire: at('огонь'), pull: at('тянет'),
  y1783: at('тысяча'), mong: at('монгольфье'), ram: at('баран'), duck: at('утка'), roost: at('петух'),
  feed: at('кормить'), toss: at('подкидывает'), logs: at('дрова'), ignite: at('поджигает'),
  burner: at('горелку'), propane: at('пропане'), flame: at('пламя'), hundred: at('ста'), sky: at('уходит'),
  press: at('жмёт'), brows: at('и остаётся'), minus: at('минус'), three: at('трёх'), icicle: at('превращается'),
  clothes: at('тёплую'), thermos: at('термос'), tea: at('чаем'), steer: at('рулить'), row: at('грести'),
  up: at('поднялся'), east: at('восток'), down: at('опустился'), west: at('запад'),
  geese: at('клин'), wave: at('машет'), leader: at('вожак'),
  valve: at('клапан'), out: at('выходит'), vopen: at('открыл'), forgot: at('забыл'), lake: at('озеро'),
  crew: at('наземная'), throw: at('бросаешь'), catch: at('ловят'), vcrew: at('ваня', 97), caught: at('поймал'),
  radio: at('рацию'), alti: at('высотомер'), gas: at('запас'), final: at('поздравляю', 100), airship: at('дирижабль'), same: at('тех самых'),
};
T.splash = T.lake - 0.12;
T.land = T.stog + 0.18;
T.chomp = T.bite + 0.05;

// --------------------------------------------------------------------------- //
// 1. 100 шариков, оторвался от земли
// --------------------------------------------------------------------------- //
const liftY = t => (t < T.lift ? 0 : 1.7 * easeOut((t - T.lift) / 2.6) + 0.12 * Math.sin((t - T.lift) * 2.2) * clamp(t - T.lift - 0.8));
function scLift(f) {
  const t = f.t;
  const y = liftY(t);
  balloon(0, y, 0, { rz: Math.sin(t * 1.4) * 0.02 * clamp(t - T.lift) });
  crew(t, { va: false, ya: t < T.lift ? { aL: [0.3, 2.5], aR: [0.3, 2.5], mouth: 0.3, smile: true } : { aL: [0.2, 2.6 + Math.sin(t * 8) * 0.2], aR: [0.2, 2.6 - Math.sin(t * 8) * 0.2], mouth: 0.85, smile: true, eyes: 1.2, brow: 0.6 } });
  E.ya.position.x = 0; E.ya.rotation.y = 0;
  cluster(t);
  envDay(t);
  sunAt(0, y + 2, 0, 7);
  const k = ease(win(t, 0, 6.8));
  cam([lerp(-1.6, 1.2, k), lerp(1.3, 1.9, k) + y * 0.5, lerp(8.2, 7.4, k)], [0, lerp(2.6, 2.4, k) + y * 0.8, 0], 44);
  confetti(t, T.congr + 0.05, wpos(E.balloon, [0, 1.6, 0]));
  ov(ctx => {
    if (t > T.lift) { const p = scr(wpos(E.balloon, [0, 0, 0])); popWord(ctx, 'ОТРЫВ!', p[0] + 120, p[1] + 60, t - T.lift, 54, COL.WHITE, COL.OUT, -0.08, clamp((T.congr - t) * 3 + 1)); }
    const a = scr(wpos(E.balloon, [1.2, 3.9, 0.4]));
    callout(ctx, 'ВОЗДУШНЫЙ ШАР 1.0', a[0], a[1], 470, 215, t - (T.congr + 1.2), 'orange', 26);
  });
}
// 2. Ваня успел схватиться
function scGrab(f) {
  const t = f.t;
  const y = liftY(t) + 0.32 * clamp(t - T.grab) ** 1.4;
  balloon(0, y, 0, { rz: Math.sin(t * 1.4) * 0.02 + (t > T.grab ? 0.08 * Math.exp(-(t - T.grab) * 1.5) * Math.sin((t - T.grab) * 7) : 0) });
  cluster(t);
  crew(t, { va: false, ya: { aL: [0.3, 0.8], aR: [0.5, 0.6], eyes: 1.3, mouth: 0.6, brow: 0.9, look: [-0.8, -0.6], lean: [0.25, 0.1], tilt: [0.3, 0.2] } });
  E.ya.position.x = -0.25;
  const tj = T.grab - 0.55;
  if (t < tj) {
    const k = win(t, f.t0, tj);
    place(E.va, lerp(-7.5, -2.0, k), 0, 0.3, Math.PI / 2, scene);
    E.vaP.pose({ ...walk(t, 15, 0.85), mouth: 0.8, eyes: 1.2, brow: 0.6, lean: [0.25, 0] });
  } else if (t < T.grab) {
    const k = win(t, tj, T.grab);
    const hp = wpos(E.balloon, [-0.95, -0.45, 0.25]);
    place(E.va, lerp(-2.0, hp.x, k), Math.sin(k * Math.PI) * 0.9 + lerp(0, hp.y, k * k), lerp(0.3, hp.z, k), Math.PI / 2 * (1 - k * 0.6), scene);
    E.vaP.pose({ aL: [2.6, 0.3], aR: [2.6, 0.3], lL: 0.8, lR: -0.4, mouth: 1.0, eyes: 1.3, brow: 0.9 });
  } else {
    place(E.va, -0.95, -0.45, 0.25, Math.PI / 2 * 0.4);
    const sw = Math.sin((t - T.grab) * 6);
    E.va.rotation.z = sw * 0.1;
    E.vaP.pose({ aL: [2.9, 0.15], aR: [2.9, 0.15], lL: sw * 0.7, lR: -sw * 0.7, mouth: 0.9, eyes: 1.25, brow: 0.8, look: [0.4, 0.5] });
  }
  envDay(t);
  sunAt(-0.5, y + 1, 0, 7);
  cam([-2.6, 1.7 + y * 0.6, 7.6], [-0.8, 1.5 + y * 0.75, 0], 44);
  ov(ctx => {
    if (t > T.grab) { const p = scr(wpos(E.va, [0, 1.5, 0])); popWord(ctx, 'ХВАТЬ!', p[0] - 40, p[1] - 90, t - T.grab, 58, COL.YEL, COL.OUT, -0.12); }
  });
}
// 3. Шарики лопаются один за другим
const POP1 = Array.from({ length: 16 }, (_, i) => ({ i: (i * 37 + 11) % 100, t: 9.75 + i * 0.12 + hash(i) * 0.06 }));
const popScale = (i, t) => {
  for (const p of POP1) if (p.i === i) return t < p.t ? 1 : t < p.t + 0.05 ? 1.15 : 0;
  return 1;
};
function scPop(f) {
  const t = f.t;
  const y = 3.6 + 0.25 * (t - f.t0);
  balloon(0, y, 0, { rz: Math.sin(t * 1.4) * 0.03 });
  cluster(t, { alive: i => popScale(i, t) });
  crew(t, {
    ya: { aL: [0.3, 1.0], aR: [0.3, 1.0], eyes: 1.35, mouth: 0.7, brow: 0.9, look: [0.2, 1], tilt: [-0.45, 0] },
    va: { aL: [0.3, 2.7], aR: [0.3, 2.7], eyes: 1.35, mouth: 0.9, brow: 1.0, look: [-0.2, 1], tilt: [-0.4, 0], bob: Math.abs(Math.sin(t * 10)) * 0.02 },
  });
  for (const p of POP1) popBits(t, p.t + 0.05, wpos(E.balloon, [PBL[p.i].p.x, 3.7 + PBL[p.i].p.y, PBL[p.i].p.z]), PBL[p.i].col);
  envDay(t);
  sunAt(0, y + 2, 0, 7);
  cam([3.0, y + 1.2, 6.4], [0, y + 2.3, 0], 48);
  ov(ctx => {
    POP1.forEach((p, k) => {
      if (k % 3) return;
      const s = scr(wpos(E.balloon, [PBL[p.i].p.x, 3.7 + PBL[p.i].p.y, PBL[p.i].p.z]));
      const a = clamp((p.t + 0.7 - t) * 3);
      popWord(ctx, 'ПОП!', s[0], s[1], t - p.t, 46, COL.WHITE, COL.OUT, (hash(k) - 0.5) * 0.5, a);
    });
  });
}
// 4. Ваня проверяет шарики зубами
const BITE_I = 4;
const BITES = Array.from({ length: 26 }, (_, i) => ({ i: (i * 23 + 3) % 100, t: T.chomp + 0.18 + i * 0.03 }));
function scBite(f) {
  const t = f.t;
  const y = 4.2 + 0.2 * (t - f.t0) - Math.max(0, t - T.chomp - 0.2) * 0.3;
  balloon(0, y, 0, { rz: Math.sin(t * 1.4) * 0.03 });
  const gone = new Set(POP1.map(p => p.i));
  const pulled = clamp((t - (f.t0 + 0.6)) / 1.2);
  const off = {};
  // шарик, который Ваня тянет ко рту
  const bp = PBL[BITE_I].p;
  const mouth = V(0.33, 1.32, 0.38);
  off[BITE_I] = V().subVectors(mouth.clone().add(V(0, 0.3, 0.1)), V(0, 3.7, 0).add(bp)).multiplyScalar(ease(pulled));
  cluster(t, {
    off,
    alive: i => {
      if (gone.has(i)) return 0;
      if (i === BITE_I) return t < T.chomp ? 1 + 0.05 * Math.sin(t * 20) * clamp(t - T.chomp + 0.6) : 0;
      for (const b of BITES) if (b.i === i) return t < b.t ? 1 : 0;
      return 1;
    },
  });
  const chew = t > T.chomp ? Math.abs(Math.sin((t - T.chomp) * 22)) : 0;
  crew(t, {
    ya: { aL: [0.3, 0.6], aR: [0.4, 1.0], eyes: 1.3, mouth: t > T.chomp ? 1.0 : 0.3, brow: t > T.chomp ? 1 : -0.4, look: [0.9, 0.3], turn: 0.3 },
    va: { aL: [0.2, 0.4], aR: [2.4 * ease(pulled) + 0.3, 0.3], eyes: t < T.chomp - 0.4 ? 1.1 : 0.9, mouth: t < T.chomp - 0.3 ? 0.4 + 0.4 * clamp((t - T.chomp + 0.9) * 2) : 0.2 + chew * 0.9, smile: t > T.chomp + 0.6, brow: 0.3, look: [0, 0.6], tilt: [-0.2, 0] },
  });
  if (t > T.chomp) popBits(t, T.chomp, wpos(E.balloon, [mouth.x, mouth.y + 0.3, mouth.z + 0.1]), PBL[BITE_I].col, 14, 1.2);
  for (const b of BITES) popBits(t, b.t, wpos(E.balloon, [PBL[b.i].p.x, 3.7 + PBL[b.i].p.y, PBL[b.i].p.z]), PBL[b.i].col, 6);
  envDay(t);
  sunAt(0, y + 1.5, 0, 7);
  const k = ease(win(t, T.chomp + 0.1, T.chomp + 0.6));
  cam([lerp(1.3, 2.4, k), y + lerp(1.55, 1.6, k), lerp(2.6, 5.0, k)], [lerp(0.3, 0.1, k), y + lerp(1.55, 2.6, k), 0], lerp(42, 48, k));
  ov(ctx => {
    if (t < T.chomp) {
      const p = scr(wpos(E.va, [0, 1.6, 0]));
      if (t > at('крепкие') - 0.1) popWord(ctx, '?', p[0] + 40, p[1] - 90, t - at('крепкие') + 0.1, 70, COL.YEL);
    }
    if (t > T.chomp) { popWord(ctx, 'ХРУМ!', 360, 380, t - T.chomp, 84, COL.YEL, COL.OUT, -0.1); }
    if (t > T.chomp + 0.3) popWord(ctx, 'ПОП! ПОП! ПОП!', 360, 500, t - T.chomp - 0.3, 46, COL.WHITE, COL.OUT, 0.06);
  });
}
// 5. Падаете в стог сена
function scFall(f) {
  const t = f.t;
  const t0 = T.fall - 0.25;
  const top = V(HAY.x, 2.4, HAY.z);
  let p;
  if (t < t0) p = V(0, 4.8, 0);
  else if (t < T.land) {
    const k = win(t, t0, T.land);
    p = V(lerp(0, top.x, k), lerp(4.8, top.y, easeIn(k)) + Math.sin(k * Math.PI) * 1.2, lerp(0, top.z, k));
  } else {
    const k = t - T.land;
    p = V(top.x, top.y - 1.35 * easeOut(k / 0.25) + 0.12 * Math.exp(-k * 4) * Math.sin(k * 12), top.z);
  }
  const fl = t > t0 && t < T.land;
  balloon(p.x, p.y, p.z, { rz: fl ? Math.sin(t * 9) * 0.15 : t > T.land ? 0.18 : 0, rx: t > T.land ? -0.12 : 0 });
  // оставшиеся шарики улетают
  const gone = new Set([...POP1.map(q => q.i), ...BITES.map(q => q.i), BITE_I]);
  if (t < T.land) cluster(t, { alive: i => (gone.has(i) ? 0 : i % 3 === 0 ? 1 : 0) });
  else {
    for (let i = 0; i < 100; i++) {
      if (gone.has(i) || i % 3) continue;
      const k = t - T.land, b = PBL[i];
      E.pb.add(top.x + b.p.x * (1 + k * 0.3) + k * 0.6, top.y + 3.7 + b.p.y + k * 2.2, top.z + b.p.z, 1, 0, 0, Math.sin(k * 3 + i) * 0.2, b.col);
    }
  }
  const scared = { aL: [0.3, 2.8], aR: [0.3, 2.8], eyes: 1.4, mouth: 1.1, brow: 1.0, hat: fl ? 0.15 : 0 };
  if (t < T.land) crew(t, { ya: scared, va: { ...scared, look: [0.3, 0.5] } });
  else {
    const k = t - T.land;
    crew(t, { ya: { aL: [0.2, 0.3], aR: [0.2, 0.3], eyes: k < 0.6 ? 0.1 : 1.2, mouth: 0.4, brow: -0.3 }, va: { aL: [0.3, 2.4], aR: [0.3, 0.3], eyes: 1.2, mouth: 0.8, smile: true } });
    E.ya.position.y = FLOOR - 0.1 + 0.25 * easeOut((k - 0.5) / 0.4);
    E.va.position.y = FLOOR - 0.1 + 0.3 * easeOut((k - 0.7) / 0.4);
    // сено на головах
    for (const ch of [E.ya, E.va]) for (let i = 0; i < 6; i++) {
      const hp = wpos(ch, [(hash(i) - 0.5) * 0.4, 1.55 + hash(i + 3) * 0.1, (hash(i + 5) - 0.5) * 0.3]);
      E.hayBits.add(hp.x, hp.y, hp.z, 1, hash(i) * 2, hash(i + 1) * 3, hash(i + 2) * 2);
    }
  }
  // взрыв сена
  const age = t - T.land;
  if (age > 0 && age < 2.4) for (let i = 0; i < 160; i++) {
    const a = hash(i * 3) * Math.PI * 2, v = 1.5 + hash(i * 5) * 4, vy = 3 + hash(i * 7) * 5;
    const dr = 1.4, ff = (1 - Math.exp(-dr * age)) / dr;
    const y = top.y + vy * ff - 1.6 * age * age;
    if (y < 0) continue;
    E.hayBits.add(top.x + Math.cos(a) * v * ff, y, top.z + Math.sin(a) * v * ff, 1, age * 5 + i, i, age * 3);
  }
  envDay(t);
  sunAt(HAY.x, 2, HAY.z, 8);
  const k = ease(win(t, f.t0, T.land));
  const trk = clamp((t - t0) * 2.5);
  const tg = V(1.6, 4.4, 0).lerp(V(p.x + 0.4, Math.max(p.y + 1.1, 2.2), p.z), trk);
  cam([tg.x + lerp(1.4, 4.2, k), tg.y + lerp(0.2, 0.8, k), tg.z + lerp(9.5, 9.6, k)], [tg.x, tg.y, tg.z], 46);
  ov(ctx => {
    if (fl) { const s = scr(p.clone().add(V(0, 1.6, 0))); popWord(ctx, 'А-А-А!', s[0] + 60, s[1] - 110, t - t0, 56, COL.WHITE, COL.OUT, 0.1); }
    if (t > T.land) { popWord(ctx, 'БУХ!', 360, 360, t - T.land, 92, COL.YEL, COL.OUT, -0.08); }
  });
}
// 6. Шьёшь купол, разводишь огонь
const ENVCUT = new THREE.Plane(V(-1, 0, 0), 1e6);
function lyingEnv(t, k, reveal = 1) {
  moveTo(E.env, scene);
  show(E.env, E.env.userData.valve);
  inflate(E.env, k);
  E.env.position.set(-2.2, 0.55 + k * 0.5, 0);
  E.env.rotation.set(0, 0, -Math.PI / 2);
  E.env.scale.set(lerp(0.32, 0.85, k), 1, lerp(2.6, 1.6, k));
  E.env.userData.mat.clippingPlanes = reveal < 1 ? [ENVCUT] : null;
  ENVCUT.constant = -2.2 + reveal * 6.2;
}
function scSew(f) {
  const t = f.t;
  const rev = ease(win(t, T.sew - 0.4, T.razv - 0.2));
  const k = 0.08 + 0.12 * ease(win(t, T.fire, f.t1));
  lyingEnv(t, k, rev);
  // «ты» с иглой идёт вдоль купола
  const sx = lerp(-2.2, 3.8, rev);
  if (t < T.razv) {
    place(E.ya, sx, 0, 1.55, Math.PI / 2 * 0.7, scene);
    E.yaP.pose({ ...walk(t, 10, 0.4), aR: [1.2 + Math.sin(t * 14) * 0.5, 0.2], aL: [0.3, 0.3], mouth: 0.25, smile: true, eyes: blink(t), look: [0.3, -0.6], tilt: [0.25, 0] });
    attach(E.needle, E.yaP.armR, [0, -0.42, 0.05], [1.2 + Math.sin(t * 14) * 0.4, 0, 0], 1.5);
  } else {
    place(E.ya, -4.2, 0, 0.8, 1.0, scene);
    E.yaP.pose({ aR: [0.9, 0.3], aL: [0.4, 0.3], mouth: 0.3, smile: true, eyes: blink(t), look: [-0.6, -0.5], lean: [0.3, 0] });
  }
  // костёр у горла
  const fk = ease(win(t, T.fire - 0.4, T.fire + 0.4));
  show(E.campfire);
  E.campfire.position.set(-3.1, 0, 0);
  E.campfire.scale.setScalar(1.4);
  if (fk > 0) {
    fireAt(0, V(-3.1, 0.12, 0), 0.9 * fk);
    E.fire.position.set(-3.1, 0.9, 0); E.fire.intensity = 10 * fk; E.fire.distance = 10;
    embers(t, V(-3.1, 0.3, 0), 20, 2);
    smoke(t, T.fire, f.t1, V(-3.1, 1.2, 0), { rate: 6, rise: 1.2, vx: 0.5 });
  }
  envDay(t);
  sunAt(0, 0, 0, 8);
  const ck = ease(win(t, T.razv - 0.3, T.razv + 0.7));
  const tx = lerp(sx + 0.2, -2.2, ck);
  cam([tx + 0.6, lerp(5.0, 4.4, ck), lerp(9.6, 9.4, ck)], [tx, 0.3, 0.3], 44);
  ov(ctx => {
    if (t < T.razv) {
      const p = scr(V(sx, 0.9, 0.4));
      if (t > T.sew) popWord(ctx, 'ВЖИК-ВЖИК', p[0], p[1] - 160, t - T.sew, 40, COL.WHITE, COL.OUT, -0.06, clamp((T.razv - t) * 3));
      const a = scr(V(1.2, 1.1, 0.5));
      callout(ctx, 'КУПОЛ ИЗ ТКАНИ', a[0], a[1], 450, 300, t - at('огромный'), 'white', 26);
    }
    if (fk > 0) { const p = scr(V(-3.1, 1.2, 0)); popWord(ctx, 'ОГОНЬ', p[0] - 20, p[1] - 120, t - T.fire, 54, COL.ORANGE, COL.OUT, 0.08); }
  });
}
// 7. Тёплый воздух легче холодного
function scWarm(f) {
  const t = f.t;
  const up = ease(win(t, f.t0, f.t0 + 1.1));
  const k = lerp(0.2, 1, ease(win(t, f.t0, f.t0 + 1.6)));
  const lift = 1.6 * easeOut(win(t, T.pull, T.pull + 1.0)) + 0.06 * Math.sin(t * 2);
  moveTo(E.env, scene);
  show(E.env, E.env.userData.valve);
  inflate(E.env, k);
  E.env.position.set(lerp(-2.2, 0, up), lerp(0.75, 1.25 + lift, up), 0);
  E.env.rotation.set(0, 0, lerp(-Math.PI / 2, 0, up));
  E.env.scale.set(lerp(0.85, 1, up), 1, lerp(2.0, 1, up));
  const m = E.env.userData.mat;
  const cut = ease(win(t, f.t0 + 1.2, f.t0 + 1.8));
  if (cut > 0) { m.transparent = true; m.opacity = 1 - 0.6 * cut; m.depthWrite = false; }
  show(E.campfire);
  E.campfire.position.set(0, 0, 0);
  fireAt(0, V(0, 0.12, 0), 1.1);
  fireAt(1, V(0.15, 0.1, 0.1), 0.7);
  E.fire.position.set(0, 1.5, 0); E.fire.intensity = 16; E.fire.distance = 12;
  embers(t, V(0, 0.4, 0), 24, 3);
  // верёвки-растяжки к колышкам
  if (up > 0.95) for (const s of [1, -1]) rope(wpos(E.env, [s * 0.6, 0.1, 0]), V(s * 3.2, 0, 1.2), 0.1 + 0.3 * (1 - clamp(lift)), 10);
  // частицы воздуха
  if (cut > 0) {
    const base = E.env.position;
    for (let i = 0; i < 60; i++) {
      const ph = (t * 0.25 + hash(i)) % 1;
      const a = hash(i + 3) * Math.PI * 2, r = 0.3 + hash(i + 5) * 1.8 * Math.sin(Math.PI * clamp(ph * 1.05));
      E.airHot.add(base.x + Math.cos(a) * r, base.y + 0.3 + ph * 5.2, base.z + Math.sin(a) * r, cut * (0.8 + 0.4 * Math.sin(t * 6 + i)));
    }
    for (let i = 0; i < 70; i++) {
      const ph = (t * 0.1 + hash(i + 50)) % 1;
      const a = hash(i + 9) * Math.PI * 2, r = 3.4 + hash(i + 11) * 2.5;
      E.airCold.add(Math.cos(a) * r, 0.4 + hash(i + 13) * 6.5 - ph * 1.2, Math.sin(a) * r * 0.6 - 1, cut);
    }
  }
  place(E.ya, -2.4, 0, 2.2, 0.6, scene);
  E.yaP.pose({ aL: [0.3, 2.4 * clamp((t - T.pull) * 2)], aR: [0.3, 2.4 * clamp((t - T.pull) * 2)], mouth: 0.6, smile: true, eyes: blink(t), look: [0.6, 0.8], tilt: [-0.3, 0] });
  envDay(t);
  sunAt(0, 2, 0, 9);
  cam([0.8, 3.2, 15.5], [0, 3.9, 0], 42);
  ov(ctx => {
    if (cut > 0) {
      const a = scr(wpos(E.env, [0, 3.1, 0]));
      label(ctx, 'ТЁПЛЫЙ', a[0], a[1], t - (f.t0 + 1.3), 'orange', 28);
      const b = scr(V(3.9, 5.5, -1));
      label(ctx, 'ХОЛОДНЫЙ', Math.min(b[0], 560), b[1], t - at('холодного'), 'cyan', 26);
      const c = scr(wpos(E.env, [0, 6.3, 0]));
      if (t > T.pull) arrow(ctx, c[0], c[1] + 10, c[0], c[1] - 90, COL.YEL, 9, 26, clamp((t - T.pull) * 3));
      if (t > at('легче')) popWord(ctx, 'ЛЕГЧЕ!', 160, 330, t - at('легче'), 50, COL.YEL, COL.OUT, -0.1);
    }
  });
}
// 8. 1783: шар братьев Монгольфье (сепия)
function scHist(f) {
  const t = f.t;
  FX.sepia = 1; FX.film = 1;
  const y = 0.9 + 5.5 * easeIn(win(t, f.t0 + 0.8, f.t1 + 1.5)) + 0.05 * Math.sin(t * 2);
  show(E.mont);
  E.mont.position.set(0, y + 2.4, -2);
  E.mont.rotation.set(0, t * 0.05, Math.sin(t * 0.9) * 0.02);
  const cg = E.mont.userData.cage;
  show(cg);
  for (const [o, p, s, r] of [[E.ram, [-0.15, 0.03, 0.05], 0.62, 0.4], [E.cDuck, [0.28, 0.03, -0.15], 0.6, -2.2], [E.rooster, [0.18, 0.03, 0.3], 0.75, 1.2]]) attach(o, cg, p, [0, r, 0], s);
  fireAt(0, wpos(E.mont.userData.brazier, [0, 0.1, 0]), 0.55);
  smoke(t, f.t0 - 3, f.t1, () => wpos(E.mont.userData.brazier, [0, 0.4, 0]), { rate: 7, rise: 0.9, vx: 0.1, s: 0.8 });
  E.fire.position.copy(wpos(E.mont.userData.brazier, [0, 0.6, 0])); E.fire.intensity = 8; E.fire.distance = 8;
  envDay(t, { bugs: false });
  sunAt(0, y + 3, -2, 9);
  const k = ease(win(t, f.t0, f.t1));
  cam([lerp(5, 3, k), lerp(1.5, 2.6, k), lerp(14, 12.5, k)], [0, y + 3.2, -2], 46);
  ov(ctx => {
    const s = t - T.y1783;
    if (s > 0) {
      const sc = s < 0.25 ? 2.2 - 1.2 * easeOut(s / 0.25) : 1;
      ctx.save(); ctx.translate(360, 250); ctx.rotate(-0.12); ctx.scale(sc, sc);
      ctx.globalAlpha = clamp(s * 5) * 0.92;
      rrect(ctx, -170, -70, 340, 140, 18);
      ctx.lineWidth = 10; ctx.strokeStyle = '#B3261E'; ctx.stroke();
      text(ctx, '1783', 0, 4, 110, '#B3261E', { weight: 900 });
      ctx.restore(); ctx.globalAlpha = 1;
    }
    const a = scr(wpos(E.mont, [1.6, 3.4, 0.8]));
    callout(ctx, 'БРАТЬЯ МОНГОЛЬФЬЕ', a[0], a[1], 430, 470, t - T.mong, 'white', 26);
  });
}
// 9. Пассажиры: баран, утка, петух
function scPass(f) {
  const t = f.t;
  FX.sepia = 1; FX.film = 1;
  const y = 7 + 0.5 * (t - f.t0);
  show(E.mont);
  E.mont.position.set(0, y, -2);
  E.mont.rotation.set(0, 0.4 + t * 0.03, Math.sin(t * 0.9) * 0.03);
  const cg = E.mont.userData.cage;
  show(cg);
  cg.rotation.z = Math.sin(t * 1.3) * 0.05;
  const bleat = t > T.ram && t < T.ram + 0.6, quack = t > T.duck && t < T.duck + 0.5, crow = t > T.roost;
  attach(E.ram, cg, [-0.18, 0.03, 0.1], [0, 0.5, 0], 0.62);
  E.ram.userData.head.rotation.z = bleat ? 0.4 : 0;
  attach(E.cDuck, cg, [0.3, 0.03, -0.14], [0, -2.0 + (quack ? 0.3 : 0), 0], 0.6);
  E.cDuck.userData.head.rotation.z = quack ? 0.4 * Math.sin(t * 30) : 0;
  attach(E.rooster, cg, [0.2, 0.03, 0.32], [0, 1.1, 0], 0.75);
  E.rooster.userData.head.rotation.z = crow ? 0.6 : 0;
  E.rooster.userData.head.position.y = 0.62 + (crow ? 0.08 : 0);
  fireAt(0, wpos(E.mont.userData.brazier, [0, 0.1, 0]), 0.55);
  smoke(t, f.t0 - 3, f.t1, () => wpos(E.mont.userData.brazier, [0, 0.4, 0]), { rate: 7, rise: 0.9, vx: 0.1, s: 0.8 });
  envDay(t, { bugs: false });
  sunAt(0, y - 2.4, -2, 5);
  const cp = wpos(cg, [0, 0.35, 0]);
  cam([cp.x + 0.5, cp.y + 0.05, cp.z + 3.3], [cp.x, cp.y + 0.12, cp.z], 40);
  ov(ctx => {
    const a = scr(wpos(E.ram, [0, 0.9, 0])), b = scr(wpos(E.cDuck, [0, 0.8, 0])), c = scr(wpos(E.rooster, [0, 1.0, 0]));
    callout(ctx, 'БАРАН', a[0], a[1], 150, 330, t - T.ram, 'white', 30);
    callout(ctx, 'УТКА', b[0], b[1], 560, 300, t - T.duck, 'white', 30);
    callout(ctx, 'ПЕТУХ', c[0], c[1], 470, 860, t - T.roost, 'white', 30);
    if (bleat) popWord(ctx, 'БЕ-Е!', a[0] - 30, a[1] - 150, t - T.ram, 42);
    if (quack) popWord(ctx, 'КРЯ!', b[0] + 20, b[1] - 140, t - T.duck, 42);
    if (crow) popWord(ctx, 'КУ-КА-РЕ-КУ!', 360, 1000, t - T.roost, 50, COL.YEL);
  });
}
// 10. Костёр нужно кормить
function scFeed(f) {
  const t = f.t;
  const y = 0.9 - 0.4 * ease(f.k);
  balloon(0, y, 0, { env: 0.92 - 0.12 * f.k, rz: Math.sin(t) * 0.02 });
  // жаровня в корзине
  show(E.campfire);
  moveTo(E.campfire, E.balloon);
  E.campfire.position.set(0, 0.5, -0.25);
  E.campfire.scale.setScalar(0.5);
  fireAt(0, wpos(E.balloon, [0, 0.58, -0.25]), lerp(0.8, 0.35, f.k));
  E.fire.position.copy(wpos(E.balloon, [0, 1.5, -0.25])); E.fire.intensity = lerp(10, 4, f.k); E.fire.distance = 9;
  smoke(t, f.t0 - 2, f.t1, () => wpos(E.balloon, [0, 1.2, -0.25]), { rate: 5, rise: 1.4, vx: 0, s: 0.5 });
  crew(t, { ya: { aL: [0.2, 0.3], aR: [0.2, 0.3], eyes: blink(t), mouth: 0.3, brow: -0.6, look: [0.5, -0.8], tilt: [0.3, 0] }, va: { aL: [0.3, 0.4], aR: [0.3, 0.4], eyes: 1.1, mouth: 0.2, look: [-0.5, -0.8], tilt: [0.3, 0] } });
  envDay(t);
  sunAt(0, y + 2, 0, 8);
  cam([2.0, y + 1.75, 4.9], [0, y + 1.2, 0], 50);
  ov(ctx => {
    const p = scr(wpos(E.balloon, [0, 1.1, -0.25]));
    label(ctx, 'ГАСНЕТ...', p[0] + 120, p[1] - 60, t - T.feed + 0.2, 'dark', 24);
  });
}
// 11. Ваня подкидывает дрова — и поджигает корзину
function scBurn(f) {
  const t = f.t;
  const ig = ease(win(t, T.ignite - 0.2, T.ignite + 0.6));
  const y = 0.5 - 0.5 * ease(win(t, T.ignite + 0.4, T.ignite + 1.2));
  balloon(0, y, 0, { env: 0.8 + 0.1 * ease(win(t, T.logs, T.logs + 0.5)), rz: Math.sin(t * 2) * 0.03 });
  show(E.campfire);
  moveTo(E.campfire, E.balloon);
  E.campfire.position.set(0, 0.5, -0.25);
  E.campfire.scale.setScalar(0.5);
  const big = ease(win(t, T.logs + 0.2, T.logs + 0.7));
  fireAt(0, wpos(E.balloon, [0, 0.58, -0.25]), lerp(0.35, 1.2, big));
  E.basket.userData.wickerM.color.set(new THREE.Color('#FFFFFF').lerp(new THREE.Color('#3A2A20'), ig * 0.85));
  // огонь по бортам
  if (ig > 0) {
    const pts = [[-0.65, 0.4], [-0.65, -0.3], [0.65, 0.35], [0.65, -0.3], [0, 0.65], [-0.4, 0.65], [0.4, 0.65], [0, -0.65], [0.3, -0.65], [-0.3, -0.65]];
    pts.forEach(([x, z], i) => fireAt(i + 1, wpos(E.balloon, [x, 0.5, z]), ig * (0.55 + 0.25 * hash(i))));
    smoke(t, T.ignite, f.t1, () => wpos(E.balloon, [0, 1.5, 0]), { rate: 14, rise: 1.6, vx: 0.4, s: 1.3, life: 2.2 });
  }
  E.fire.position.copy(wpos(E.balloon, [0, 1.4, 0.3])); E.fire.intensity = 8 + 18 * Math.max(big, ig); E.fire.distance = 12;
  embers(t, wpos(E.balloon, [0, 0.8, 0]), 40, 2.5);
  // брёвна летят из рук Вани
  E.logs.forEach((l, i) => {
    const t0 = T.toss + 0.25 + i * 0.3;
    const k = win(t, t0, t0 + 0.45);
    if (t < t0 || k >= 1) return;
    const a = wpos(E.balloon, [0.55, 1.1, 0.3]), b = wpos(E.balloon, [0, 0.62, -0.25]);
    l.visible = true;
    l.position.set(lerp(a.x, b.x, k), lerp(a.y, b.y, k) + Math.sin(k * Math.PI) * 0.5, lerp(a.z, b.z, k));
    l.rotation.set(k * 6, i, k * 3);
    l.scale.setScalar(0.9);
  });
  const panic = t > T.ignite;
  const tossA = Math.sin(t * 9) * 0.6;
  crew(t, {
    ya: panic ? { aL: [0.3, 2.8 + Math.sin(t * 12) * 0.2], aR: [0.3, 2.8 - Math.sin(t * 12) * 0.2], eyes: 1.4, mouth: 1.1, brow: 1.0, hat: 0.1 + Math.abs(Math.sin(t * 10)) * 0.08 } : { aL: [0.3, 0.6], aR: [0.4, 0.8], eyes: 1.2, mouth: 0.5, brow: 0.8, look: [0.8, -0.2] },
    va: panic ? { aL: [0.3, 2.8], aR: [0.3, 2.8], eyes: 1.4, mouth: 1.1, brow: 1.0, bob: Math.abs(Math.sin(t * 14)) * 0.05 } : { aL: [0.3, 0.4], aR: [1.3 + tossA, 0.3], eyes: blink(t, 2), mouth: 0.6, smile: true, look: [-0.5, -0.6] },
  });
  envDay(t);
  sunAt(0, 1, 0, 8);
  const ck = ease(win(t, T.ignite - 0.3, T.ignite + 0.6));
  cam([lerp(1.8, 2.8, ck), lerp(2.3, 2.2, ck), lerp(4.6, 6.6, ck)], [0.1, lerp(1.0, 1.4, ck) + y, 0], 46);
  ov(ctx => {
    if (!panic && t > T.logs - 0.2) { const p = scr(wpos(E.va, [0, 1.6, 0])); popWord(ctx, 'ЕЩЁ ДРОВ!', p[0] + 40, p[1] - 140, t - T.logs + 0.2, 42); }
    if (panic) popWord(ctx, 'ГОРИМ!', 360, 330, t - T.ignite, 88, COL.ORANGE, COL.OUT, -0.1);
  });
}
// 12. Газовая горелка на пропане
function scBurner(f) {
  const t = f.t;
  const fk = backOut(win(t, T.burner - 0.3, T.burner + 0.15));
  balloon(0, 0, 0, { env: 1, rig: true, rigS: 1 });
  E.rig.userData.frame.position.y = 2.05 + (1 - fk) * 3;
  E.rig.userData.burner.scale.setScalar(Math.max(0.01, fk));
  E.tanks.forEach((tk, i) => {
    const tt = T.propane - 0.15 + i * 0.18;
    const k = backOut(win(t, tt, tt + 0.35));
    tk.visible = t > tt;
    tk.position.y = 0.04 + (1 - clamp(k)) * 2.5;
  });
  crew(t, { ya: { aL: [0.3, 0.5], aR: [2.2, 0.3], eyes: blink(t), mouth: 0.3, smile: true, look: [0.3, 0.9], tilt: [-0.3, 0] }, va: { aL: [0.3, 0.3], aR: [0.3, 0.3], eyes: 1.2, mouth: 0.5, look: [-0.4, 0.6] } });
  envDay(t);
  sunAt(0, 1.5, 0, 7);
  cam([2.2, 2.3, 5.4], [0, 1.6, 0], 46);
  ov(ctx => {
    const a = scr(wpos(E.rig.userData.burner, [0.2, 0.1, 0]));
    callout(ctx, 'ГОРЕЛКА', a[0], a[1], 540, 250, t - T.burner - 0.1, 'orange', 28);
    const b = scr(wpos(E.tanks[0], [0.1, 0.6, 0.1]));
    callout(ctx, 'ПРОПАН', b[0], b[1], 540, 780, t - T.propane - 0.1, 'white', 28);
  });
}
// 13. Пламя бьёт в купол, воздух до 100°
function thermo(ctx, x, y, val, k, maxV = 100, minV = 0, cold = false) {
  if (k <= 0) return;
  const a = clamp(k / 0.2), sc = backOut(k / 0.3);
  ctx.save();
  ctx.translate(x, y); ctx.scale(sc, sc); ctx.globalAlpha = a;
  const h = 300, w = 46;
  rrect(ctx, -w / 2 - 10, -h / 2 - 20, w + 20, h + 80, 30);
  ctx.fillStyle = 'rgba(255,255,255,0.92)'; ctx.fill(); ctx.strokeStyle = COL.OUT; ctx.lineWidth = 4; ctx.stroke();
  rrect(ctx, -w / 4, -h / 2, w / 2, h, w / 4);
  ctx.fillStyle = '#E8E8EE'; ctx.fill(); ctx.stroke();
  const f = clamp((val - minV) / (maxV - minV));
  const col = cold ? '#3AA8FF' : '#FF4A3A';
  rrect(ctx, -w / 4 + 4, -h / 2 + (1 - f) * h + 4, w / 2 - 8, f * h - 4, w / 4 - 4);
  ctx.fillStyle = col; ctx.fill();
  ctx.beginPath(); ctx.arc(0, h / 2 + 22, 26, 0, Math.PI * 2); ctx.fillStyle = col; ctx.fill(); ctx.stroke();
  text(ctx, `${val > 0 && cold ? '+' : ''}${val.toFixed(cold ? 1 : 0).replace('.', ',')}°`, 0, -h / 2 - 50, 40, COL.WHITE, { outline: 8, weight: 900 });
  ctx.restore(); ctx.globalAlpha = 1;
}
function scFlame(f) {
  const t = f.t;
  balloon(0, 0.02, 0, { env: 1, rig: true, flame: 1.0 + 0.15 * Math.sin(t * 13), t });
  E.env.userData.mat.emissive.set('#3A1400');
  crew(t, { ya: { aL: [0.3, 0.4], aR: [2.4, 0.3], eyes: 1.2, mouth: 0.5, look: [0, 1], tilt: [-0.5, 0] }, va: { aL: [0.3, 2.6], aR: [0.3, 2.6], eyes: 1.3, mouth: 0.9, smile: true, look: [0, 1], tilt: [-0.5, 0] } });
  E.fire2.position.set(0, 6, 0); E.fire2.intensity = 30; E.fire2.distance = 9;
  envDay(t);
  sunAt(0, 2, 0, 8);
  const k = ease(win(t, f.t0, f.t0 + 1.5));
  const k2 = ease(win(t, f.t0 + 1.2, f.t0 + 2.6));
  cam([lerp(2.4, 0.5, k) - 0.25 * k2, lerp(1.9, 1.35, k) + 2.0 * k2, lerp(5.5, 0.7, k) - 0.35 * k2], [lerp(0, 0.05, k), lerp(2.6, 7, k) + 1.5 * k2, lerp(0, -0.2, k)], lerp(50, 80, k));
  const temp = lerp(20, 98, ease(win(t, at('нагревается') - 0.3, T.hundred + 0.2)));
  ov(ctx => {
    thermo(ctx, 600, 470, temp, t - (at('воздух', 42) - 0.2));
    if (t > T.flame) popWord(ctx, 'ФШШШ!', 220, 300, t - T.flame, 64, COL.YEL, COL.OUT, -0.1, clamp((T.flame + 1.5 - t) * 2));
  });
}
// 14. Шар уходит в небо
function scRise(f) {
  const t = f.t;
  const y = 0.02 + 4.5 * easeIn(win(t, f.t0, f.t1 + 1.2)) * 1.4;
  balloon(0, y, 0, { env: 1, rig: true, flame: 0.8 + 0.2 * Math.sin(t * 13), t });
  crew(t, { ya: { aL: [0.3, 2.5], aR: [0.3, 2.3], eyes: blink(t), mouth: 0.8, smile: true }, va: { aL: [0.3, 2.6 + Math.sin(t * 9) * 0.2], aR: [0.3, 2.6], eyes: 1.2, mouth: 0.9, smile: true } });
  envDay(t);
  sunAt(0, y + 3, 0, 9);
  const k = ease(f.k);
  cam([lerp(6, 7.5, k), lerp(1.8, 4.5, k), lerp(11, 13.5, k)], [0, lerp(3.6, 5, k) + y * 0.85, 0], 46);
  ov(ctx => { if (t > T.sky) popWord(ctx, 'ВВЕРХ!', 360, 270, t - T.sky, 70, COL.YEL, COL.OUT, -0.08); });
}
// 15. Ваня жмёт на горелку — без бровей
function scBrows(f) {
  const t = f.t;
  const y = 10 + 1.2 * (t - f.t0);
  const blast = t > T.press && t < T.press + 0.9;
  const bk = hump(t, T.press, T.press + 0.9);
  balloon(0, y, 0, { env: 1, rig: true, flame: blast ? 1.4 + 0.4 * bk : 0.12, flameW: blast ? 1 + 1.6 * bk : 1, t });
  const burnt = t > T.press + 0.35;
  crew(t, {
    ya: { aL: [0.3, 0.6], aR: [0.3, 0.6], eyes: blast ? 1.4 : 1.2, mouth: 0.6, brow: 0.8, look: [0.8, 0.2], turn: 0.3 },
    va: t < T.press ? { aL: [0.3, 0.4], aR: [2.8, 0.2], eyes: blink(t, 2), mouth: 0.5, smile: true, look: [0, 1], tilt: [-0.4, 0] }
      : burnt ? { aL: [0.3, 0.3], aR: [0.4, 0.3], eyes: t < T.brows ? 0.15 : 1.0 + 0.3 * clamp((t - T.brows) * 2), mouth: 0.25, look: [0, 0], tilt: [0.05, 0] }
        : { aL: [0.3, 1.5], aR: [2.8, 0.2], eyes: 0.1, mouth: 0.9, tilt: [-0.3, 0] },
  });
  if (burnt) { for (const b of E.vaP.brows) b.visible = false; show(E.soot); E.vaP.hat.rotation.z = 0.08; }
  if (blast) {
    // огненный шар у лица
    fireAt(1, wpos(E.balloon, [0.3, 1.55, 0.15]), 1.0 * bk);
    E.fire2.position.copy(wpos(E.balloon, [0.3, 1.6, 0.6])); E.fire2.intensity = 40 * bk; E.fire2.distance = 6;
  }
  if (burnt) smoke(t, T.press + 0.35, f.t1, () => wpos(E.va, [0, 1.75, 0]), { rate: 6, rise: 0.8, vx: 0.15, s: 0.35, life: 1.6 });
  envDay(t);
  sunAt(0, y + 1.5, 0, 6);
  const vp = wpos(E.va, [0, 1.15, 0]);
  const k = ease(win(t, T.press + 0.2, T.press + 0.8));
  cam([vp.x + lerp(1.3, 0.6, k), vp.y + lerp(0.7, 0.25, k), vp.z + lerp(4.8, 4.1, k)], [vp.x, vp.y + lerp(0.5, 0.15, k), vp.z], lerp(46, 40, k));
  ov(ctx => {
    if (blast) popWord(ctx, 'ВУХ!', 360, 330, t - T.press, 96, COL.ORANGE, COL.OUT, -0.12);
    if (t > T.brows) {
      const p = scr(wpos(E.va, [0, 1.62, 0.25]));
      callout(ctx, 'БРОВИ БЫЛИ ТУТ', p[0], p[1], 400, 280, t - T.brows - 0.2, 'white', 26);
    }
  });
}
// 16. Чем выше — тем холоднее
const ALT0 = 30, ALT_KM = 55;   // y шара на 0 км и единиц на километр (условно)
function altScale(ctx, km, k) {
  if (k <= 0) return;
  const a = clamp(k / 0.3);
  ctx.save(); ctx.globalAlpha = a;
  const x = 600, y0 = 980, y1 = 330;
  rrect(ctx, x - 70, y1 - 60, 140, y0 - y1 + 120, 26);
  ctx.fillStyle = 'rgba(20,24,40,0.55)'; ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,0.7)'; ctx.lineWidth = 3; ctx.stroke();
  for (let i = 0; i <= 3; i++) {
    const y = lerp(y0, y1, i / 3);
    ctx.fillStyle = '#FFF'; ctx.fillRect(x - 46, y - 2, 22, 4);
    text(ctx, `${i} км`, x - 4, y - 14, 22, '#FFF', { weight: 800, anchor: 'l' });
    text(ctx, `${(20 - 6.5 * i).toFixed(1).replace('.', ',').replace(',0', '')}°`, x - 4, y + 14, 22, i < 3 ? '#FFD9A0' : COL.CYAN, { weight: 900, anchor: 'l' });
  }
  const yy = lerp(y0, y1, clamp(km / 3));
  ctx.beginPath(); ctx.moveTo(x - 50, yy); ctx.lineTo(x - 80, yy - 16); ctx.lineTo(x - 80, yy + 16); ctx.closePath();
  ctx.fillStyle = COL.YEL; ctx.fill(); ctx.strokeStyle = COL.OUT; ctx.lineWidth = 3; ctx.stroke();
  ctx.restore(); ctx.globalAlpha = 1;
}
function cloudsAround(t, c, rise, n = 12) {
  for (let i = 0; i < n; i++) {
    const a = hash(i) * Math.PI * 2, r = 9 + hash(i + 3) * 16;
    const yy = ((c.y + (hash(i + 5) - 0.5) * 60 - rise) % 60 + 60) % 60 - 30;
    const s = 3 + hash(i + 7) * 4;
    for (let k = 0; k < 4; k++) E.puffCloud.add(c.x + Math.cos(a) * r + (k - 1.5) * s * 0.8, c.y + yy + hash(i + k) * s * 0.3, c.z + Math.sin(a) * r * 0.6 - 4 + hash(k + i * 2) * 2, s * (0.7 + 0.3 * hash(k * 3 + i)), 0, 0, 0, null, s * 0.5);
  }
}
function scCold(f) {
  const t = f.t;
  const km = 3 * easeInOut(win(t, f.t0 + 0.2, T.three + 0.1));
  const y = ALT0 + km * ALT_KM;
  balloon(0, y, 0, { env: 1, rig: true, flame: 0.5 + 0.3 * Math.sin(t * 7), t });
  const shiver = Math.sin(t * 40) * 0.02 * clamp(km - 1);
  crew(t, {
    ya: { aL: [0.6, -0.3], aR: [0.6, -0.3], eyes: blink(t), mouth: 0.2 + Math.abs(Math.sin(t * 30)) * 0.15 * clamp(km - 1), brow: -0.3, lean: [0, shiver] },
    va: { aL: [0.6, -0.3], aR: [0.6, -0.3], eyes: blink(t, 2), mouth: 0.3, brow: 0.5 * clamp(km - 1.5), lean: [0, -shiver], sq: 1 - 0.04 * clamp(km - 1) },
  });
  // иней на корзине
  for (let i = 0; i < 80 * clamp(km / 3); i++) {
    const s = hash(i) > 0.5 ? 1 : -1;
    const p = wpos(E.balloon, [(hash(i + 3) - 0.5) * 1.3, 0.1 + hash(i + 5) * 0.8, 0.67 * s]);
    E.frost.add(p.x, p.y, p.z, 0.8 + hash(i + 7) * 0.8, i, i * 2, 0);
  }
  if (km > 0.8) cloudsAround(t, V(0, y, 0), km * ALT_KM * 1.2, 10);
  envDay(t, { pollen: false });
  E.cloudM.emissiveIntensity = 0.5;
  sunAt(0, y + 2, 0, 8);
  cam([6.5, y + 3.5, 14.5], [0, y + 3.6, 0], 50);
  FX.cold = clamp(km / 3) * 0.5;
  ov(ctx => {
    altScale(ctx, km, t - f.t0 - 0.2);
    if (t > T.minus - 0.1) label(ctx, '−6,5° НА КАЖДЫЙ КМ', 300, 250, t - T.minus + 0.1, 'cyan', 30);
  });
}
const easeInOut = k => ease(k);
// 17. На трёх километрах Ваня — сосулька
function scIce(f) {
  const t = f.t;
  const y = ALT0 + 3 * ALT_KM + 0.3 * (t - f.t0);
  balloon(0, y, 0, { env: 1, rig: true, flame: 0.4, t });
  const ice = ease(win(t, T.icicle, T.icicle + 0.5));
  crew(t, {
    ya: { aL: [0.6, -0.3], aR: [0.6, -0.3], eyes: 1.3, mouth: 0.3 + Math.abs(Math.sin(t * 30)) * 0.25, brow: 0.8, lean: [0, Math.sin(t * 40) * 0.02], look: [0.8, 0], turn: 0.4 },
    va: { aL: [0.6, -0.3], aR: [0.6, -0.3], eyes: ice > 0.5 ? 1.25 : blink(t, 2), mouth: ice > 0.5 ? 0.6 : 0.3, brow: 0.8, lean: [0, ice > 0.5 ? 0 : Math.sin(t * 40) * 0.03] },
  });
  if (ice > 0) {
    moveTo(E.ice, E.balloon);
    show(E.ice);
    E.ice.position.set(0.3, FLOOR, 0.08);
    E.ice.scale.set(ice, ice, ice);
    E.ice.userData.m.opacity = 0.5 * ice;
  }
  // пар изо рта «ты»
  if ((t * 1.2) % 1 < 0.5) steam(t, wpos(E.ya, [0, 1.05, 0.35]), { n: 4, h: 0.3, s: 0.6 });
  for (let i = 0; i < 70; i++) {
    const p = wpos(E.balloon, [(hash(i + 3) - 0.5) * 1.3, 0.1 + hash(i + 5) * 0.8, 0.67 * (hash(i) > 0.5 ? 1 : -1)]);
    E.frost.add(p.x, p.y, p.z, 1, i, i * 2, 0);
  }
  cloudsAround(t, V(0, y, 0), 0, 8);
  envDay(t, { pollen: false });
  sunAt(0, y + 1.5, 0, 6);
  const vp = wpos(E.balloon, [0.1, 1.2, 0]);
  cam([vp.x + 1.2, vp.y + 0.2, vp.z + 4.2], [vp.x + 0.05, vp.y + 0.05, vp.z], 42);
  FX.cold = 0.5 + 0.3 * ice;
  ov(ctx => {
    if (ice > 0) popWord(ctx, 'ДЗЫНЬ!', 360, 300, t - T.icicle, 80, COL.CYAN, COL.OUT, -0.1);
    const p = scr(wpos(E.balloon, [0.3, 1.7, 0.2]));
    callout(ctx, 'ВАНЯ-СОСУЛЬКА', p[0], p[1], 470, 470, t - T.icicle - 0.5, 'cyan', 26);
    label(ctx, '3 КМ · 0°', 360, 170, t - f.t0, 'dark', 26);
  });
}
// 18. Тёплая одежда и термос
function scClothes(f) {
  const t = f.t;
  const y = ALT0 + 3 * ALT_KM;
  balloon(0, y, 0, { env: 1, rig: true, flame: 0.4, t });
  const dress = t > T.clothes;
  const thawK = ease(win(t, T.tea + 0.3, f.t1 - 0.1));
  if (dress) show(E.yaJacket, E.yaScarf);
  if (t > T.clothes + 0.35) show(E.vaScarf);
  const pour = t > T.tea - 0.5;
  crew(t, {
    ya: { aL: [pour ? 1.3 : 0.3, 0.2], aR: [t > T.thermos ? 1.4 : 0.3, 0.2], eyes: blink(t), mouth: 0.4, smile: true, look: [0.7, -0.2], turn: 0.3 },
    va: { aL: [0.6, -0.3 + thawK * 0.6], aR: [0.6 + thawK * 0.6, -0.3], eyes: thawK > 0.5 ? blink(t, 2) * 1.1 : 1.25, mouth: thawK > 0.5 ? 0.6 : 0.6, smile: thawK > 0.5, brow: 0.8 - thawK },
  });
  if (thawK < 1) {
    moveTo(E.ice, E.balloon);
    show(E.ice);
    E.ice.position.set(0.3, FLOOR, 0.08);
    E.ice.scale.set(1, 1 - thawK * 0.9, 1);
    E.ice.userData.m.opacity = 0.5 * (1 - thawK);
  }
  if (thawK > 0 && thawK < 1) for (let i = 0; i < 20; i++) {
    const ph = (t * 1.5 + hash(i)) % 1;
    const p = wpos(E.balloon, [0.3 + (hash(i + 2) - 0.5) * 0.6, 1.2 - ph * 1.0, 0.1 + (hash(i + 4) - 0.5) * 0.4]);
    E.drops.add(p.x, p.y, p.z, 0.5);
  }
  if (t > T.thermos - 0.2) attach(E.thermos, E.yaP.armR, [0, -0.44, 0.05], [Math.PI, 0, 0], 1);
  if (pour) {
    const cp = t < f.t1 - 1.0 ? null : wpos(E.vaP.armR, [0, -0.42, 0.08]);
    if (cp) { show(E.cup); moveTo(E.cup, scene); E.cup.position.copy(cp); E.cup.rotation.set(0, 0, 0); E.cup.scale.setScalar(1.1); steam(t, cp.clone().add(V(0, 0.12, 0)), { n: 8, h: 0.55, s: 0.9 }); }
    else { attach(E.cup, E.yaP.armL, [0, -0.44, 0.08], [-1.3, 0, 0], 1.1); steam(t, wpos(E.cup, [0, 0.12, 0]), { n: 8, h: 0.55, s: 0.9 }); }
  }
  cloudsAround(t, V(0, y, 0), 0, 8);
  envDay(t, { pollen: false });
  sunAt(0, y + 1.5, 0, 6);
  const vp = wpos(E.balloon, [0, 1.2, 0]);
  cam([vp.x + 1.2, vp.y + 0.2, vp.z + 4.2], [vp.x, vp.y + 0.05, vp.z], 42);
  FX.cold = 0.8 - 0.6 * thawK;
  ov(ctx => {
    const a = scr(wpos(E.ya, [-0.15, 0.9, 0.25]));
    callout(ctx, 'ТЁПЛАЯ ОДЕЖДА', a[0], a[1], 200, 330, t - T.clothes - 0.2, 'orange', 26);
    if (t > T.thermos) { const b = scr(wpos(E.thermos, [0, 0.2, 0])); callout(ctx, 'ГОРЯЧИЙ ЧАЙ', b[0], b[1], 520, 820, t - T.thermos - 0.1, 'white', 26); }
    if (thawK > 0.5) popWord(ctx, 'ОТТАЯЛ!', 520, 290, (thawK - 0.5) * 2, 52, COL.YEL, COL.OUT, 0.08);
  });
}
// 19. Шаром нельзя рулить
const DRIFT = t => 3.2 * (t - at('но шаром'));
function scNoSteer(f) {
  const t = f.t;
  const y = 95;
  const x = DRIFT(t);
  balloon(x, y, 0, { env: 1, rig: true, flame: 0.25, t, rz: -0.03 });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  crew(t, { ya: { aL: [0.3, 0.5], aR: [0.3, 0.5], eyes: blink(t), mouth: 0.25, look: [0.8, 0], turn: 0.4 }, va: { aL: [0.6, 0.4], aR: [0.6, 0.4], eyes: blink(t, 2), mouth: 0.4, look: [0.8, 0] } });
  // штурвал крутится впустую
  if (t > T.steer - 0.4) {
    show(E.wheel);
    E.wheel.position.copy(wpos(E.balloon, [-0.05, 1.15, 0.85]));
    E.wheel.rotation.set(0, 0, t * 3);
    E.wheel.scale.setScalar(backOut(win(t, T.steer - 0.4, T.steer)) * 1.2);
  }
  streaks(t, V(x, y + 4, -2), { n: 40, w: 36, h: 18, sp: 14, len: 3, d: 10 });
  envDay(t, { pollen: false });
  sunAt(x, y + 2, 0, 9);
  cam([x - 3, y + 3.2, 12.5], [x + 0.8, y + 3.3, 0], 46);
  ov(ctx => {
    if (t > T.steer) { const p = scr(wpos(E.wheel)); crossMark(ctx, p[0], p[1], t - T.steer, 50); }
    if (t > at('ветер', 63) - 0.3) {
      const k = clamp((t - at('ветер', 63) + 0.3) * 2);
      arrow(ctx, 120, 300, 120 + 300 * k, 300, COL.WHITE, 10, 30, k);
      label(ctx, 'ВЕТЕР', 270, 250, t - at('ветер', 63) + 0.3, 'white', 28);
    }
  });
}
// 20. Ваня гребёт веслом
function scOar(f) {
  const t = f.t;
  const y = 95, x = DRIFT(t);
  balloon(x, y, 0, { env: 1, rig: true, flame: 0.25, t, rz: -0.03 });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  const st = Math.sin((t - T.row) * 9);
  crew(t, {
    ya: { aL: [0.3, 0.4], aR: [0.3, 0.4], eyes: blink(t), mouth: 0.15, brow: -0.5, look: [0.8, 0], turn: 0.4 },
    va: { aL: [1.4 + st * 0.5, 0.2], aR: [1.1 + st * 0.5, 0.2], eyes: 1.1, mouth: 0.7, brow: 0.6, lean: [0.12 + st * 0.06, 0], turn: 0.45, look: [0.5, 0] },
  });
  attach(E.oar, E.vaP.armR, [0, -0.4, 0.05], [0, 0, 0.3], 1.1);
  E.vaP.armR.updateWorldMatrix(true, false);
  const q = new THREE.Quaternion(), qb = new THREE.Quaternion();
  E.vaP.armR.getWorldQuaternion(q).invert();
  E.va.getWorldQuaternion(qb).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.4 + st * 0.6, 0, 0.35)));
  E.oar.quaternion.copy(q.multiply(qb));
  E.oar.position.set(0, -0.36, 0.05);
  sweat(t, wpos(E.va, [0, 1.35, 0]));
  streaks(t, V(x, y + 2, -2), { n: 30, w: 30, h: 14, sp: 14, len: 3, d: 8 });
  envDay(t, { pollen: false });
  sunAt(x, y + 1, 0, 7);
  const vp = wpos(E.balloon, [0.3, 0.9, 0]);
  cam([vp.x + 1.6, vp.y + 0.45, vp.z + 4.6], [vp.x + 0.25, vp.y + 0.3, vp.z], 44);
  ov(ctx => {
    if (t > T.row) popWord(ctx, 'ГРЕБИ-ГРЕБИ!', 360, 310, t - T.row, 56, COL.YEL, COL.OUT, -0.08);
    if (t > T.row + 0.6) label(ctx, 'НЕ ПОМОГАЕТ', 360, 420, t - T.row - 0.6, 'red', 28);
  });
}
// 21–22. Ветер на разных высотах: восток и запад
const LY = 100, LD = 15;   // нижний слой у y=LY, верхний — на LD выше
function windLayers(t, ctx3d = true) {
  for (const [yc, dir, hot] of [[LY + 5, -1, false], [LY + LD + 5, 1, true]]) {
    for (let i = 0; i < 30; i++) {
      const ph = ((t * 0.35 + hash(i + (hot ? 50 : 0))) % 1);
      const x = (ph - 0.5) * 50 * dir, y = yc + (hash(i + 3 + (hot ? 9 : 0)) - 0.5) * 8, z = -4 - hash(i + 7) * 6;
      E.arrows.add(x, y, z, 1.8 * Math.sin(Math.PI * ph), 0, dir > 0 ? 0 : Math.PI, 0, hot ? '#FF9A3A' : '#46C2FF');
    }
  }
}
function scLayers(f) {
  const t = f.t;
  balloon(0, LY, 0, { env: 1, rig: true, flame: 0.3, t, flag: true });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  crew(t, { ya: { aL: [0.3, 0.5], aR: [2.3, 0.3], eyes: blink(t), mouth: 0.3, smile: true }, va: { aL: [0.3, 0.5], aR: [0.3, 0.5], eyes: blink(t, 2), mouth: 0.3, smile: true } });
  windLayers(t);
  envDay(t, { pollen: false });
  sunAt(0, LY + 3, 0, 8);
  const k = ease(win(t, f.t0, f.t0 + 1.5));
  cam([0, LY + lerp(5, 9, k), lerp(16, 40, k)], [0, LY + lerp(4.5, 8, k), 0], lerp(40, 50, k));
  ov(ctx => {
    const sh = at('высотах');
    if (t > sh - 0.2) {
      const a = scr(V(0, LY + LD + 5, -6)), b = scr(V(0, LY + 5, -6));
      label(ctx, 'ВЕТЕР → ВОСТОК', 360, a[1] - 90, t - sh + 0.2, 'orange', 28);
      label(ctx, 'ЗАПАД ← ВЕТЕР', 360, b[1] + 70, t - at('дует', 70), 'cyan', 28);
    }
  });
}
function scEastWest(f) {
  const t = f.t;
  const upK = ease(win(t, T.up, T.up + 1.0)), dnK = ease(win(t, T.down, T.down + 1.0));
  const hgtK = upK - dnK;
  let x = 0;
  // смещение по ветру, интеграл по слою
  const xu = 4.5 * clamp((t - (T.up + 0.6)) / 1.6), xd = -9.5 * clamp((t - (T.down + 0.6)) / 1.6);
  x = xu + xd;
  const y = LY + LD * hgtK;
  balloon(x, y, 0, { env: 1, rig: true, flame: upK > 0 && upK < 1 ? 1 : 0.2, t, valve: dnK > 0 && dnK < 1 ? 0.6 : 0, rz: (hgtK > 0.5 ? -0.05 : 0.05) * clamp(Math.abs(xu + xd)) });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  crew(t, { ya: { aL: [0.3, 0.5], aR: [2.3, 0.3], eyes: blink(t), mouth: 0.3, smile: true }, va: { aL: [0.3, 2.5], aR: [0.3, 0.5], eyes: blink(t, 2), mouth: 0.6, smile: true } });
  windLayers(t);
  envDay(t, { pollen: false });
  sunAt(x, y + 3, 0, 8);
  cam([0, LY + 9, 40], [0, LY + 8, 0], 50);
  ov(ctx => {
    const a = scr(V(0, LY + LD + 5, -6)), b = scr(V(0, LY + 5, -6));
    label(ctx, 'ВЕТЕР → ВОСТОК', 360, a[1] - 90, 1, 'orange', 28);
    label(ctx, 'ЗАПАД ← ВЕТЕР', 360, b[1] + 70, 1, 'cyan', 28);
    if (t > T.east) popWord(ctx, 'НА ВОСТОК!', 250, a[1] + 210, t - T.east, 46, COL.YEL, COL.OUT, -0.06, clamp((T.down - t) * 3));
    if (t > T.west) popWord(ctx, 'НА ЗАПАД!', 210, b[1] - 90, t - T.west, 46, COL.CYAN, COL.OUT, 0.06);
  });
}
// 23. Навстречу клин гусей
function geeseV(t, c, heading, o = {}) {
  E.geese.forEach((g, i) => {
    const side = i === 0 ? 0 : i % 2 ? 1 : -1, rank = Math.ceil(i / 2);
    const back = rank * 1.25, lat = side * rank * 1.05;
    const ch = Math.cos(heading), sh = Math.sin(heading);
    g.visible = true;
    g.position.set(c.x - ch * back - sh * lat, c.y + Math.sin(t * 3 + i) * 0.08 - rank * 0.05, c.z + sh * back - ch * lat);
    g.rotation.set(0, heading, Math.sin(t * 2 + i) * 0.05);
    g.scale.setScalar(o.s ?? 1);
    flap(g, t, 7, 1.0, i * 0.7);
  });
}
function scGeese(f) {
  const t = f.t;
  const y = 70;
  const x = 0;
  balloon(x, y, 0, { env: 1, rig: true, flame: 0.25, t });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  crew(t, { ya: { aL: [0.3, 0.5], aR: [0.3, 0.5], eyes: 1.2, mouth: 0.5, look: [0.6, 0.2], turn: -0.6 }, va: { aL: [0.3, 0.4], aR: [0.3, 0.4], eyes: 1.25, mouth: 0.7, look: [0.6, 0.2], turn: -0.6 } });
  // клин летит к шару со стороны -x … +z
  const k = win(t, f.t0, f.t1 + 0.6);
  const c = V(lerp(-30, -5, k), y + lerp(3, 1.8, k), lerp(-26, -2, k));
  geeseV(t, c, Math.atan2(-24, 25));
  envDay(t, { pollen: false });
  sunAt(x, y + 1.5, 0, 9);
  cam([3.5, y + 2.2, 6.5], [-6, y + 2.2, -7], 48);
  ov(ctx => { if (t > T.geese) { const p = scr(c); label(ctx, 'КЛИН ГУСЕЙ', p[0] + 20, p[1] - 90, t - T.geese, 'white', 28); popWord(ctx, 'ГА-ГА-ГА!', 360, 280, t - T.geese - 0.3, 52, COL.WHITE, COL.OUT, 0.08); } });
}
// 24. Гуси решают, что Ваня — вожак
function scLeader(f) {
  const t = f.t;
  const y = 70, x = 4.0 * (t - f.t0);
  balloon(x, y, 0, { env: 1, rig: true, flame: 0.25, t });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  const wv = Math.sin(t * 12) * 0.35;
  const proud = t > T.leader;
  crew(t, {
    ya: { aL: [0.3, 0.5], aR: [0.3, 0.5], eyes: 1.25, mouth: 0.6, brow: 0.6, look: [-0.8, 0], turn: -0.5 },
    va: proud ? { aL: [0.3, 2.6], aR: [0.3, 2.6], eyes: blink(t, 2), mouth: 0.8, smile: true, tilt: [-0.1, 0], lean: [-0.08, 0] } : { aL: [0.3, 0.4], aR: [0.3, 2.6 + wv], eyes: blink(t, 2), mouth: 0.7, smile: true, look: [-0.6, 0], turn: -0.5 },
  });
  // разворот: гуси пристраиваются клином за шаром
  const k = ease(win(t, T.wave + 0.5, T.wave + 2.0));
  const lead = wpos(E.balloon, [-1.8, 1.0, 0]);
  const c0 = V(-3 + x * 0.3, y + 1.6, 1.5);
  const c = V().copy(c0).lerp(lead, k);
  geeseV(t, c, lerp(0.45, 0, k), { s: 1 });
  envDay(t, { pollen: false });
  sunAt(x, y + 1.5, 0, 9);
  cam([x - 1.6, y + 2.8, 14.5], [x - 2.6, y + 1.6, 0], 46);
  ov(ctx => {
    if (t > T.wave) { const p = scr(wpos(E.va, [0, 1.6, 0])); popWord(ctx, 'ПРИВЕТ!', p[0] + 30, p[1] - 120, t - T.wave, 44, COL.WHITE, COL.OUT, 0.08, clamp((T.leader - t) * 2)); }
    const p = scr(wpos(E.va, [0, 1.55, 0]));
    callout(ctx, 'ВОЖАК', p[0], p[1], 520, 330, t - T.leader, 'orange', 34);
  });
}
// 25. Клапан на макушке, горячий воздух выходит
function scValve(f) {
  const t = f.t;
  const y = 60 - 0.8 * (t - f.t0) * clamp(t - T.valve);
  const vk = ease(win(t, T.valve, T.valve + 0.7));
  balloon(0, y, 0, { env: 1, rig: true, flame: 0.1, t, valve: vk, line: true, lineL: 3.4 });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  crew(t, { ya: { aL: [0.3, 0.4], aR: [2.6 - vk * 0.5, 0.2], eyes: blink(t), mouth: 0.3, smile: true, look: [0, 1], tilt: [-0.3, 0] }, va: { aL: [0.3, 0.4], aR: [0.3, 0.4], eyes: blink(t, 2), mouth: 0.3, look: [0, 1], tilt: [-0.3, 0] } });
  // горячий воздух уходит через макушку
  if (vk > 0) {
    const top = wpos(E.env, [0, ENV.top, 0]);
    for (let i = 0; i < 150; i++) {
      const ph = (t * 0.6 + hash(i)) % 1;
      const a = hash(i + 3) * Math.PI * 2, r = 0.15 + ph * 1.4 * hash(i + 5);
      E.airHot.add(top.x + Math.cos(a) * r, top.y + ph * 5, top.z + Math.sin(a) * r, vk * (1 - ph) * 0.55);
    }
  }
  envDay(t, { pollen: false });
  sunAt(0, y + 7, 0, 9);
  const k = ease(win(t, f.t0, f.t0 + 1.6));
  const top = V(0, y + 2.8 + ENV.top, 0);
  cam([lerp(5, 3.2, k), top.y + lerp(1.5, 6.5, k), lerp(11, 6.5, k)], [0, top.y - lerp(2.5, 0.5, k), 0], 48);
  ov(ctx => {
    const p = scr(wpos(E.env.userData.valve, [0.3, 0.1, 0.3]));
    callout(ctx, 'КЛАПАН', p[0], p[1], 520, 300, t - T.valve, 'orange', 30);
    if (t > T.out) { const q = scr(V(0, top.y + 2.5, 0)); popWord(ctx, 'ПШШШ...', q[0] - 140, q[1] - 40, t - T.out, 50, COL.WHITE, COL.OUT, -0.06); }
  });
}
// 26. Ваня открыл клапан — и забыл закрыть
function scForgot(f) {
  const t = f.t;
  const dropT = T.vopen + 0.4;
  const fall = Math.max(0, t - dropT);
  const y = 40 - 3.2 * fall * fall - 1.0 * fall;
  const vk = ease(win(t, T.vopen, T.vopen + 0.5));
  balloon(0, y, 0, { env: 1 - 0.25 * clamp(fall / 2), rig: true, valve: vk * 1.3, line: true, lineL: 3.4 - vk * 0.6, rz: Math.sin(t * 6) * 0.04 * clamp(fall) });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  const whistle = t > T.forgot && t < T.forgot + 1.2;
  crew(t, {
    ya: fall > 0.3 ? { aL: [0.3, 2.8], aR: [0.3, 2.8], eyes: 1.4, mouth: 1.1, brow: 1, hat: 0.1 } : { aL: [0.3, 0.4], aR: [0.3, 0.4], eyes: 1.2, mouth: 0.5, look: [0.7, 0.3], turn: 0.4 },
    va: whistle ? { aL: [0.3, 0.3], aR: [2.7, 0.2], eyes: 0.5, mouth: 0.1, look: [-1, 0.6], tilt: [-0.15, 0] } : { aL: [0.3, 0.4], aR: [2.9 - vk * 0.4, 0.2], eyes: blink(t, 2), mouth: 0.5, smile: true, look: [0, 1], tilt: [-0.3, 0] },
  });
  if (vk > 0) {
    const top = wpos(E.env, [0, ENV.top, 0]);
    for (let i = 0; i < 70; i++) {
      const ph = (t * 0.9 + hash(i)) % 1;
      const a = hash(i + 3) * Math.PI * 2, r = 0.2 + ph * 2 * hash(i + 5);
      E.airHot.add(top.x + Math.cos(a) * r, top.y + ph * 6, top.z + Math.sin(a) * r, vk * (1 - ph) * 1.8);
    }
  }
  if (fall > 0.2) streaks(t, V(0, y + 4, 0), { n: 30, w: 30, h: 26, sp: -30, len: 4, d: 8, rz: Math.PI / 2 });
  envDay(t, { pollen: false });
  sunAt(0, y + 3, 0, 9);
  const bp = V(0, y, 0);
  cam([bp.x + 3.2, bp.y + 3.2, bp.z + 8.5], [bp.x, bp.y + 2.6, bp.z], 48);
  ov(ctx => {
    if (t > T.vopen) { const p = scr(wpos(E.va, [0, 1.5, 0])); popWord(ctx, 'ДЁРГ!', p[0] + 60, p[1] - 160, t - T.vopen, 50, COL.WHITE, COL.OUT, 0.1, clamp((T.forgot - t) * 3)); }
    if (whistle) { const p = scr(wpos(E.va, [0, 1.3, 0.3])); popWord(ctx, '♪ ФЬЮ-ФЬЮ', p[0] + 90, p[1] - 80, t - T.forgot, 36, COL.WHITE, COL.OUT, -0.1); }
    if (fall > 0.3) popWord(ctx, 'А-А-А!', 360, 330, fall - 0.3, 84, COL.YEL, COL.OUT, -0.1);
  });
}
// 27. Хорошо, что внизу озеро
const LAND = V(LAKE.x + 4, WL, LAKE.z + 6);
function scLake(f) {
  const t = f.t;
  const pre = T.splash - t;
  let y;
  if (pre > 0) y = WL + 1 + pre * 14 + pre * pre * 6;
  else { const k = t - T.splash; y = WL - 0.45 - 0.35 * Math.exp(-k * 3) * Math.cos(k * 9); }
  balloon(LAND.x, y, LAND.z, { env: pre > 0 ? 0.7 : 0.7 - 0.25 * clamp(-pre / 1.2), rig: true, rz: pre > 0 ? 0.05 : 0.12 * clamp(-pre), rx: pre > 0 ? 0 : -0.08 * clamp(-pre) });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  const after = pre < 0;
  crew(t, after ? { ya: { aL: [0.2, 0.6], aR: [0.2, 0.6], eyes: 0.15, mouth: 0.2, brow: -0.2 }, va: { aL: [0.3, 2.4], aR: [0.3, 2.4], eyes: 1.2, mouth: 0.8, smile: true } }
    : { ya: { aL: [0.3, 2.8], aR: [0.3, 2.8], eyes: 1.4, mouth: 1.1, brow: 1, hat: 0.15 }, va: { aL: [0.3, 2.8], aR: [0.3, 2.8], eyes: 1.4, mouth: 1.1, brow: 1 } });
  splash(t, T.splash, LAND.x, LAND.z, 1.6);
  // утки разлетаются
  E.ducks.forEach((d, i) => {
    const a = i * 1.6 + 0.8;
    const k = Math.max(0, t - T.splash);
    d.visible = true;
    d.position.set(LAND.x + Math.cos(a) * (4 + k * 3), WL + 0.02 + k * k * 1.2, LAND.z + Math.sin(a) * (4 + k * 3));
    d.rotation.set(0, -a, -0.3 * clamp(k));
    d.scale.setScalar(0.9);
  });
  envDay(t, { ducks: false });
  sunAt(LAND.x, 1, LAND.z, 10);
  const cp = V(LAND.x + 7, WL + 2.2, LAND.z + 17);
  cam([cp.x, cp.y, cp.z], [LAND.x - 0.5, WL + 3.0 + Math.max(0, pre) * 3, LAND.z], 46);
  ov(ctx => {
    if (!after) label(ctx, 'ОЗЕРО', 360, 980, t - f.t0, 'cyan', 30);
    if (after) popWord(ctx, 'ПЛЮХ!', 360, 330, -pre, 100, COL.WHITE, COL.OUT, -0.08);
  });
}
// 28. Садиться надо мягко
function scSoft(f) {
  const t = f.t;
  const y = WL - 0.45 + Math.sin(t * 1.6) * 0.04;
  balloon(LAND.x, y, LAND.z, { env: 0.45, rig: true, rz: 0.12 + Math.sin(t * 1.3) * 0.02, rx: -0.08 });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  crew(t, { ya: { aL: [0.2, 0.3], aR: [0.2, 0.3], eyes: 0.5, mouth: 0.15, brow: -0.6, look: [0, 0.5] }, va: { aL: [0.3, 2.5], aR: [0.3, 0.4], eyes: blink(t, 2), mouth: 0.6, smile: true } });
  // утка на каске
  const d = E.ducks[0];
  attach(d, E.yaP.head, [0, 0.48, 0], [0, 0.4, 0], 0.55);
  for (let i = 0; i < 14; i++) {
    const ph = (t * 1.3 + hash(i)) % 1;
    for (const ch of [E.ya, E.va]) { const p = wpos(ch, [(hash(i) - 0.5) * 0.6, 1.5 - ph * 1.2, 0.2 + (hash(i + 3) - 0.5) * 0.3]); E.drops.add(p.x, p.y, p.z, 0.5); }
  }
  envDay(t, { ducks: false });
  sunAt(LAND.x, 1, LAND.z, 6);
  const bp = wpos(E.balloon, [0, 1.15, 0]);
  cam([bp.x + 0.6, bp.y + 0.5, bp.z + 3.6], [bp.x, bp.y + 0.15, bp.z], 44);
  ov(ctx => { label(ctx, 'МЯГКО?', 360, 290, t - at('мягко'), 'white', 34); crossMark(ctx, 520, 270, t - at('мягко') - 0.35, 34); });
}
// 29. Наземная команда: бросаешь канат
function scCrew(f) {
  const t = f.t;
  const x = -0.8 * (t - f.t0), y = 5.6;
  const tug = t > T.catch ? 0.25 * Math.exp(-(t - T.catch) * 3) * Math.sin((t - T.catch) * 12) : 0;
  balloon(x, y - tug, 0, { env: 1, rig: true, flame: 0.2, t, rz: tug * 0.5 });
  show(E.yaJacket, E.yaScarf);
  const thrown = t > T.throw;
  crew(t, {
    ya: thrown ? { aL: [0.3, 0.4], aR: [1.6, 0.3], eyes: blink(t), mouth: 0.5, smile: true, look: [0.4, -0.8], tilt: [0.3, 0], lean: [0.15, 0] } : { aL: [1.2, 0.2], aR: [1.2, 0.2], eyes: blink(t), mouth: 0.3, smile: true, look: [0, -0.8], tilt: [0.25, 0] },
    va: false,
  });
  // канат: моток в руках → летит вниз → натягивается
  const hand = wpos(E.yaP.armR, [0, -0.42, 0.1]);
  if (!thrown) {
    for (let i = 0; i < 6; i++) { const a = i * 1.05; E.rope.addPQ(V(hand.x + Math.cos(a) * 0.15, hand.y - 0.1 + Math.sin(a) * 0.15, hand.z + 0.1), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, a + Math.PI / 2)), 0.8, 0.16); }
  } else {
    const k = easeOut(win(t, T.throw, T.throw + 0.9));
    const end = V(hand.x + 1.8 * k, lerp(hand.y, -0.2, k), hand.z + 0.8 * k);
    rope(hand, end, t > T.catch ? 0.05 : 1.2 * (1 - k) + 0.3, 22, t > T.catch ? null : V(hand.x + 2.0, hand.y + 0.3 - k * 2, hand.z + 0.5));
  }
  envDay(t);
  sunAt(x, y + 1, 0, 8);
  cam([x + 4.6, y + 1.2, 8.4], [x + 0.6, y + 2.2, 0], 48);
  ov(ctx => {
    if (thrown) { const p = scr(wpos(E.yaP.armR, [0, -0.4, 0])); popWord(ctx, 'ЛОВИТЕ!', p[0] + 80, p[1] - 140, t - T.throw, 50, COL.YEL, COL.OUT, 0.08); }
    label(ctx, 'НАЗЕМНАЯ КОМАНДА ЖДЁТ ВНИЗУ', 360, 1010, t - T.crew, 'white', 22);
    if (t > T.catch) popWord(ctx, 'ДЁРГ!', 360, 300, t - T.catch, 64, COL.WHITE);
  });
}
// 30. В наземной команде — Ваня
function scVanyaCrew(f) {
  const t = f.t;
  const bx = -0.8 * (T.vcrew - at('поэтому внизу')) - 0.2 * (t - f.t0);
  place(E.va, bx + 1.6, 0, 0.8, -0.4, scene);
  show(E.vaVest, E.vaScarf);
  const grin = t > T.vcrew;
  E.vaP.pose({ aL: [2.6, 0.1], aR: [2.6, 0.1], eyes: blink(t, 2), mouth: grin ? 0.7 : 0.4, smile: true, look: [0, 0.6], lean: [-0.12, 0], lL: 0.2, lR: -0.15 });
  const hand = wpos(E.va, [0, 1.55, 0.05]);
  rope(V(hand.x - 0.3, hand.y + 8, hand.z - 0.4), hand, 0.05, 16);
  E.rope.addPQ(hand, new THREE.Quaternion(), 1, 0.5);
  envDay(t);
  sunAt(hand.x, 1, hand.z, 6);
  cam([bx + 2.6, 1.0, 4.6], [bx + 1.5, 1.55, 0.6], 44);
  ov(ctx => {
    if (t > T.vcrew - 0.2) {
      ctx.save(); ctx.translate(360, 260); ctx.rotate(-0.05);
      label(ctx, 'НАЗЕМНАЯ КОМАНДА:', 0, 0, t - T.vcrew + 0.2, 'white', 28);
      ctx.restore();
      popWord(ctx, '1 ВАНЯ', 360, 345, t - T.vcrew, 60, COL.YEL, COL.OUT, 0.06);
    }
  });
}
// 31. Шар поймал Ваню
function scCaught(f) {
  const t = f.t;
  const k = t - f.t0;
  const lift = Math.max(0, k - 0.15) * 2.4 + Math.max(0, k - 0.15) ** 2 * 0.8;
  const bx = -0.8 * (T.vcrew - at('поэтому внизу'));
  const sw = Math.sin(k * 5) * 0.18;
  place(E.va, bx + 1.6, lift, 0.8, -0.4, scene);
  E.va.rotation.z = sw;
  show(E.vaVest, E.vaScarf);
  E.vaP.pose({ aL: [2.9, 0.1], aR: [2.9, 0.1], eyes: 1.35, mouth: 1.0, brow: 1, lL: Math.sin(k * 14) * 0.8, lR: -Math.sin(k * 14) * 0.8 });
  const hand = wpos(E.va, [0, 1.55, 0.05]);
  rope(V(hand.x - 0.3, hand.y + 8, hand.z - 0.4), hand, 0.05, 16);
  // шар над ним
  balloon(hand.x - 0.6, hand.y + 8, hand.z - 0.4, { env: 1, rig: true, flame: 0.6, t });
  show(E.yaJacket, E.yaScarf);
  crew(t, { va: false, ya: { aL: [0.3, 0.4], aR: [0.3, 0.4], eyes: 1.3, mouth: 0.7, brow: 0.8, look: [0.4, -0.9], tilt: [0.4, 0] } });
  envDay(t);
  sunAt(hand.x, hand.y, hand.z, 8);
  cam([bx + 4.5, 1.2 + lift * 0.85, 8.5], [bx + 1.4, 1.8 + lift * 0.95, 0.4], 46);
  ov(ctx => { popWord(ctx, 'ОЙ!', 520, 330, t - f.t0 - 0.2, 72, COL.YEL, COL.OUT, 0.1); const p = scr(wpos(E.va, [0, 0.8, 0])); callout(ctx, 'ПОЙМАН', p[0], p[1], 200, 800, t - T.caught - 0.2, 'orange', 28); });
}
// 32. Рация, высотомер, запас газа
function scItems(f) {
  const t = f.t;
  const y = 50;
  balloon(0, y, 0, { env: 1, rig: true, flame: 0.35, t });
  show(E.yaJacket, E.yaScarf, E.vaScarf);
  crew(t, { ya: { aL: [0.3, 0.4], aR: [1.3, 0.3], eyes: blink(t), mouth: 0.4, smile: true }, va: { aL: [0.3, 0.4], aR: [0.3, 0.4], eyes: blink(t, 2), mouth: 0.4, smile: true, look: [-0.6, -0.3] } });
  const pop = (o, tt, parent, p, r, s) => { const k = backOut(win(t, tt - 0.1, tt + 0.25)); if (k > 0) attach(o, parent, p, r, s * k); };
  pop(E.radio, T.radio, E.yaP.armR, [0, -0.45, 0.06], [-1.3, 0, 0], 1.0);
  pop(E.alti, T.alti, E.basket, [-0.1, 0.98, 0.66], [-0.25, 0, 0], 1.1);
  if (E.alti.visible) E.alti.userData.needle.rotation.z = -1.5 - t * 0.6;
  pop(E.tank3, T.gas, E.basket, [-0.4, 0.04, -0.4], [0, 0, 0], 1);
  envDay(t, { pollen: false });
  sunAt(0, y + 1, 0, 6);
  const bp = wpos(E.balloon, [0, 1.0, 0]);
  cam([bp.x + 1.1, bp.y + 1.25, bp.z + 4.2], [bp.x - 0.1, bp.y + 0.25, bp.z], 44);
  ov(ctx => {
    const a = scr(wpos(E.radio, [0, 0.3, 0])), b = scr(wpos(E.alti)), c = scr(wpos(E.tank3, [0, 0.8, 0]));
    callout(ctx, 'РАЦИЯ', a[0], a[1], 150, 320, t - T.radio, 'white', 28);
    callout(ctx, 'ВЫСОТОМЕР', b[0], b[1], 520, 900, t - T.alti, 'white', 28);
    callout(ctx, 'ЗАПАС ГАЗА', c[0], c[1], 520, 300, t - T.gas, 'orange', 28);
  });
}
// 33. Поздравляю, настоящий воздушный шар
function scFinal(f) {
  const t = f.t;
  const y = 70 + 2 * (t - f.t0);
  balloon(0, y, 0, { env: 1, rig: true, flame: 0.5 + 0.3 * Math.sin(t * 9), t });
  show(E.yaJacket, E.yaScarf, E.vaScarf, E.alti);
  attach(E.alti, E.basket, [-0.1, 0.98, 0.66], [-0.25, 0, 0], 1.1);
  E.alti.userData.needle.rotation.z = -1.5 - t * 0.6;
  const ch = Math.sin(t * 9) * 0.25;
  crew(t, { ya: { aL: [0.2, 2.5 + ch], aR: [0.2, 2.5 - ch], eyes: blink(t), mouth: 0.8, smile: true }, va: { aL: [0.2, 2.5 - ch], aR: [0.2, 2.5 + ch], eyes: blink(t, 2), mouth: 0.9, smile: true } });
  confetti(t, T.final + 0.1, wpos(E.balloon, [0, 1.5, 0]), { n: 200 });
  envDay(t, { gold: 0.85, pollen: false });
  sunAt(0, y + 3, 0, 9);
  const a = lerp(-0.6, 0.45, ease(f.k));
  cam([Math.sin(a) * 15, y + 4.5, Math.cos(a) * 15], [0, y + 4.2, 0], 50);
  ov(ctx => {
    const p = scr(wpos(E.env, [1.8, 3.5, 1.0]));
    callout(ctx, 'ВОЗДУШНЫЙ ШАР 2.0', p[0], p[1], 470, 230, t - (T.final + 1.3), 'orange', 28);
  });
}
// 34. А Ваня строит дирижабль из тех самых шариков
const SHIP = [];
for (let i = 0; i < 150; i++) {
  const y = 1 - 2 * (i + 0.5) / 150, r = Math.sqrt(1 - y * y), th = i * 2.39996;
  SHIP.push({ p: V(y * 3.2, Math.sin(th) * r * 1.0, Math.cos(th) * r * 1.0), col: PBC[(i * 3) % PBC.length], ph: hash(i) * 6 });
}
function scAirship(f) {
  const t = f.t;
  const fly = Math.max(0, t - (T.airship - 0.1));
  const base = V(-1.2 + fly * 2.0, 0.02 + fly * 1.2 + fly * fly * 0.15, 0);
  // гондола + Ваня
  show(E.gondola);
  E.gondola.position.copy(base);
  E.gondola.rotation.set(0, 0, Math.sin(t * 2) * 0.03 * clamp(fly));
  E.gondola.scale.set(0.9, 0.75, 0.75);
  place(E.va, base.x + 0.1, base.y + 0.05, base.z, 0.4, scene);
  show(E.vaScarf);
  const hammer = fly <= 0;
  E.vaP.pose(hammer ? { aL: [0.3, 0.4], aR: [1.6 + Math.abs(Math.sin(t * 9)) * 0.9, 0.2], eyes: blink(t, 2), mouth: 0.4, smile: true, look: [0.3, -0.6], tilt: [0.3, 0] }
    : { aL: [0.3, 2.6 + Math.sin(t * 10) * 0.25], aR: [0.3, 0.4], eyes: blink(t, 2), mouth: 0.8, smile: true, lL: Math.sin(t * 12) * 0.5, lR: -Math.sin(t * 12) * 0.5 });
  if (hammer) attach(E.hammer, E.vaP.armR, [0, -0.36, 0.04], [-0.25, 0, 0.75], 1.2);
  // оболочка из шариков
  const C = V(base.x, base.y + 3.0, base.z);
  for (const b of SHIP) {
    const p = V().copy(C).add(b.p).add(V(0, Math.sin(t * 1.5 + b.ph) * 0.04, 0));
    E.pb.add(p.x, p.y, p.z, 0.95, 0, 0, Math.PI / 2 + Math.sin(t + b.ph) * 0.1, b.col);
  }
  for (const [x, z] of [[-1.2, 0.5], [1.2, 0.5], [-1.2, -0.5], [1.2, -0.5]]) addString(V(base.x + x * 0.55, base.y + 0.8, base.z + z * 0.8), V(C.x + x * 1.2, C.y - 0.95, C.z + z));
  // хвостовой винт
  show(E.prop);
  E.prop.position.set(C.x - 3.6, C.y - 0.2, C.z);
  E.prop.rotation.set(t * (fly > 0 ? 25 : 2), 0, 0);
  E.prop.scale.setScalar(1.6);
  envDay(t, { gold: 0.75 });
  sunAt(base.x, base.y + 2, 0, 8);
  const k = ease(win(t, T.airship - 0.3, f.t1));
  cam([base.x * 0.6 + lerp(5, 7, k), lerp(2.2, 4.5, k) + base.y * 0.6, lerp(11.5, 15, k)], [base.x * 0.8 - 0.4, lerp(2.4, 3.4, k) + base.y * 0.8, 0], 48);
  ov(ctx => {
    if (hammer) { for (let i = 0; i < 3; i++) { const tt = f.t0 + 0.4 + i * 0.4; if (t > tt && t < tt + 0.4) popWord(ctx, 'ТУК!', 470 + i * 30, 560 - i * 40, t - tt, 42, COL.WHITE, COL.OUT, 0.12); } }
    const p = scr(V(C.x + 0.5, C.y + 0.8, C.z + 0.9));
    callout(ctx, 'ДИРИЖАБЛЬ', p[0], p[1], 240, 250, t - T.airship, 'orange', 30);
    const q = scr(V(C.x - 1.4, C.y - 0.6, C.z + 0.9));
    callout(ctx, 'ТЕ САМЫЕ ШАРИКИ', q[0], q[1], 450, 800, t - T.same, 'white', 26);
  });
}

// --------------------------------------------------------------------------- //
const L = [
  [0, scLift], [at('а ваня успел'), scGrab], [at('но шарики'), scPop], [at('а ваня решил'), scBite], [at('и вы падаете'), scFall],
  [at('поэтому ты шьёшь'), scSew], [at('тёплый'), scWarm], [at('так в'), scHist], [at('первыми'), scPass], [at('но костёр'), scFeed],
  [at('ваня подкидывает'), scBurn], [at('поэтому ты ставишь газовую'), scBurner], [at('пламя'), scFlame], [at('и шар уходит'), scRise],
  [at('ваня жмёт'), scBrows], [at('но чем'), scCold], [at('на трёх'), scIce], [at('поэтому ты берёшь'), scClothes], [at('но шаром'), scNoSteer],
  [at('ваня пытается'), scOar], [at('поэтому ты меняешь'), scLayers], [at('поднялся'), scEastWest], [at('а навстречу'), scGeese],
  [at('ваня машет'), scLeader], [at('чтобы снизиться'), scValve], [at('ваня открыл'), scForgot], [at('хорошо'), scLake],
  [at('но садиться'), scSoft], [at('поэтому внизу'), scCrew], [at('в наземной'), scVanyaCrew], [at('шар поймал'), scCaught],
  [at('добавь'), scItems], [at('и поздравляю'), scFinal], [at('а ваня уже'), scAirship],
];
export const SCENES = L.map(([t0, fn], i) => [t0, i + 1 < L.length ? L[i + 1][0] : TOTAL + 1, fn]);
export function runScene(t) {
  WIND.value = t;
  FLAME_T.value = t;
  for (const [t0, t1, fn] of SCENES) if (t >= t0 && t < t1) { fn(new F(t, t0, t1)); return fn.name; }
  return '';
}

// --------------------------------------------------------------------------- //
// Тряска и вспышки
// --------------------------------------------------------------------------- //
export const SHAKES = [[T.grab, 5, 0.4], [T.chomp, 9, 0.5], [T.land, 16, 0.9], [T.ignite, 6, 1.2], [T.burner + 0.1, 4, 0.3], [T.flame, 6, 1.0],
  [T.press, 12, 0.8], [T.icicle, 6, 0.4], [T.splash, 16, 1.0], [T.catch, 8, 0.5], [T.caught, 5, 0.6]];
export const FLASHES = [[T.chomp, '#FFFFFF', 0.25], [T.press, '#FFB040', 0.6], [T.icicle, '#CFF6FF', 0.4], [T.splash, '#FFFFFF', 0.3]];
export function shake(t) {
  let dx = 0, dy = 0;
  for (const [t0, amp, dur] of SHAKES) {
    const k = t - t0;
    if (k >= 0 && k < dur) {
      const a = amp * (1 - k / dur) ** 2;
      dx += Math.sin(k * 61) * a;
      dy += Math.cos(k * 47) * a;
    }
  }
  return [dx, dy];
}

// --------------------------------------------------------------------------- //
// Звук
// --------------------------------------------------------------------------- //
{
  sfx(0.0, 'birds', 0.5);
  sfx(0.3, 'stretch', 0.4);
  sfx(T.lift - 0.1, 'whoosh_up', 0.6);
  sfx(T.congr + 0.05, 'party', 0.8);
  sfx(T.grab - 1.3, 'steps', 0.6);
  sfx(T.grab - 0.55, 'whoosh_up', 0.5);
  sfx(T.grab, 'thud', 0.6);
  for (const p of POP1) sfx(p.t, 'bpop', 0.45 + hash(p.i) * 0.3);
  sfx(at('крепкие') - 0.1, 'stretch', 0.6);
  sfx(T.chomp, 'bang', 1.0);
  sfx(T.chomp + 0.02, 'chew', 0.5);
  for (const b of BITES) if (b.i % 2) sfx(b.t, 'bpop', 0.5);
  sfx(T.fall - 0.2, 'fall_whistle', 0.8);
  sfx(T.land, 'thud', 1.0);
  sfx(T.land + 0.02, 'hay', 1.0);
  sfx(T.land + 0.6, 'boing', 0.4);
  for (let i = 0; i < 8; i++) sfx(T.sew + i * 0.32, 'stitch', 0.5);
  sfx(T.fire - 0.3, 'match', 0.7);
  sfx(T.fire, 'fire', 0.7);
  sfx(at('тёплый'), 'fire', 0.5);
  sfx(at('тёплый') + 0.2, 'whoosh_up', 0.4);
  sfx(T.pull, 'stretch', 0.7);
  sfx(T.y1783 - 0.2, 'projector', 0.6);
  sfx(T.y1783, 'stamp', 0.9);
  sfx(T.mong - 0.6, 'fire', 0.4);
  sfx(T.ram + 0.05, 'baa', 0.9);
  sfx(T.duck + 0.05, 'quack', 0.8);
  sfx(T.roost + 0.05, 'rooster', 0.9);
  sfx(T.feed - 0.5, 'fire', 0.4);
  for (let i = 0; i < 3; i++) sfx(T.toss + 0.25 + i * 0.3, 'whoosh', 0.35);
  for (let i = 0; i < 3; i++) sfx(T.toss + 0.7 + i * 0.3, 'thud', 0.4);
  sfx(T.ignite - 0.1, 'fire_big', 1.0);
  sfx(T.ignite + 0.2, 'shout', 0.6);
  sfx(T.burner - 0.3, 'whoosh', 0.4);
  sfx(T.burner, 'clank', 0.8);
  sfx(T.propane - 0.1, 'clank', 0.6);
  sfx(T.propane + 0.1, 'clank', 0.5);
  sfx(T.flame - 0.05, 'burner', 1.0);
  sfx(T.flame + 1.4, 'burner', 0.8);
  sfx(T.hundred, 'ding', 0.6);
  sfx(T.sky - 0.4, 'burner', 0.8);
  sfx(T.sky, 'whoosh_up', 0.5);
  sfx(T.press, 'burner', 1.0);
  sfx(T.press + 0.05, 'boom', 0.5);
  sfx(T.brows, 'sad', 0.55);
  sfx(at('но чем'), 'wind', 0.7);
  for (let i = 0; i < 3; i++) sfx(at('каждый') + i * 0.9, 'blip', 0.35);
  sfx(T.icicle + 0.1, 'freeze', 0.9);
  sfx(T.icicle + 0.6, 'teeth', 0.5);
  sfx(T.clothes, 'zip', 0.6);
  sfx(T.thermos, 'pop', 0.5);
  sfx(T.tea - 0.4, 'pour', 0.7);
  sfx(T.tea + 0.8, 'sparkle', 0.5);
  sfx(at('но шаром'), 'wind', 0.6);
  sfx(T.steer, 'crank', 0.5);
  for (let i = 0; i < 3; i++) sfx(T.row + i * 0.35, 'whoosh', 0.35);
  sfx(at('поэтому ты меняешь'), 'wind', 0.5);
  sfx(T.up - 0.1, 'burner', 0.6);
  sfx(T.east, 'whoosh', 0.5);
  sfx(T.down, 'hiss', 0.5);
  sfx(T.west, 'whoosh', 0.5);
  sfx(T.geese - 0.4, 'flutter', 0.5);
  sfx(T.geese, 'honk', 0.9);
  sfx(T.wave + 0.2, 'honk', 0.6);
  sfx(T.leader, 'honk', 0.9);
  sfx(T.leader + 0.1, 'party', 0.4);
  sfx(T.valve, 'click', 0.6);
  sfx(T.out - 0.2, 'hiss', 0.8);
  sfx(T.vopen, 'click', 0.7);
  sfx(T.vopen + 0.1, 'hiss', 0.9);
  sfx(T.forgot, 'whistle', 0.7);
  sfx(T.forgot + 0.6, 'fall_whistle', 0.9);
  sfx(T.splash, 'splash', 1.0);
  sfx(T.splash + 0.3, 'quack', 0.7);
  sfx(T.splash + 0.6, 'flutter', 0.5);
  sfx(at('мягко'), 'drip', 0.6);
  sfx(T.throw, 'whoosh', 0.6);
  sfx(T.catch, 'rope', 0.8);
  sfx(T.vcrew, 'ding', 0.5);
  sfx(T.caught, 'whoosh_up', 0.6);
  sfx(T.caught + 0.2, 'shout', 0.5);
  sfx(T.radio, 'radio', 0.6);
  sfx(T.alti, 'pop', 0.6);
  sfx(T.gas, 'clank', 0.6);
  sfx(T.final + 0.1, 'party', 0.9);
  sfx(T.final + 0.4, 'burner', 0.5);
  for (let i = 0; i < 3; i++) sfx(at('а ваня уже') + 0.4 + i * 0.4, 'hammer', 0.6);
  sfx(T.airship - 0.05, 'propeller', 0.7);
  sfx(T.same + 0.3, 'bpop', 0.5);
}
