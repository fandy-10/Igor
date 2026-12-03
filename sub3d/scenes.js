// Таймлайн серии «Ваня строит подводную лодку»: 43 сцены, привязанные к словам озвучки через at("фраза").
import {
  THREE, LW, LH, CUT, V, clamp, lerp, ease, easeOut, easeIn, backOut, elastic, hash, win, hump, vlerp,
  show, moveTo, blink, walk, crushBarrel, crushCan, HULL,
  text, caption, popWord, callout, label, arrow, crossMark, rrect, font, COL,
} from './engine.js';
import { scene, camera, E, envSky, envPondUnder, envDeep, snowScroll, waterLevel, ceilWaves, lightAt } from './world.js';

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
const TAIL = 1.6;
export const TOTAL = WORDS[WORDS.length - 1].e + TAIL;

// --------------------------------------------------------------------------- //
// Субтитры: короткие слова приклеиваются к следующему, числа — цифрами
// --------------------------------------------------------------------------- //
const MERGE = [['тысяча девятьсот сорок пятом', '1945-м'], ['сорок пять', '45'], ['четыре с лишним', '4+'], ['углекислый газ', 'CO₂']];
const NUM = { 'десять': '10', 'ста': '100', 'двухстах': '200', 'два': '2', 'пару': '2' };
const KEY = new Set(`бочку пруд подводную лодку удочкой воздух поплавок хлеб балластные цистерны клапаны воду вниз всплыть насосом
атмосферу 100 10 килограммов сантиметр сминает газировки стали круглый равномерно прочный корпус иллюминатор стекла носом 200
солнечный прожектор рыбаудильщик фонариком селфи скалу стекло сонар эхо 4+ быстрее киты co₂ храпит регенеративные патроны кислород
руками мясорубку гребной винт электромотор аккумуляторах перископ зеркала 45 градусов чайка туалет 1945-м неправильно койки камбуз
воды настоящую ракету бочки`.split(/\s+/).map(s => s.replace(/-/g, '')));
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
    toks.push({ txt: NUM[n] || w.w.replace(/[«»,.:;!?—]/g, ''), n, s: w.s, e: w.e, end: /[.!?]$/.test(w.w), num: n in NUM });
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
// Кадр: камера, оверлеи, эффекты
// --------------------------------------------------------------------------- //
export const OV = [];          // функции рисования 2D поверх кадра
export const FX = {};          // пост-эффекты кадра (сепия, маска перископа, телефон)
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
const camOrbit = (k, a0, a1, r, h, c, fov = 40) => {
  const a = lerp(a0, a1, ease(k));
  cam([c[0] + Math.sin(a) * r, c[1] + h, c[2] + Math.cos(a) * r], c, fov);
};

class F {
  constructor(t, t0, t1) {
    this.t = t; this.t0 = t0; this.t1 = t1;
    this.lt = t - t0; this.dur = t1 - t0;
    this.k = clamp(this.lt / Math.max(this.dur, 1e-3));
  }
  s(ph) { try { return this.t - at(ph, this.t0 - 0.3); } catch (e) { return -99; } }
}

// --------------------------------------------------------------------------- //
// Помощники сцен
// --------------------------------------------------------------------------- //
const S = E.S, I = E.I;
const BY = -0.2;            // ноги персонажей в бочке
const ROD_ARM = [1.2, 0.1];  // рука с удочкой — внутри бочки, удочка торчит вверх
const _qa = new THREE.Quaternion(), _qb = new THREE.Quaternion(), _eu = new THREE.Euler();
function holdRod(lean = -0.5, fwd = 0.35) {
  attach(E.rod, E.vaP.armR, [0, -0.36, 0.03]);
  // ориентация удочки задаётся в системе Вани, независимо от позы руки
  E.vaP.armR.updateWorldMatrix(true, false);
  E.vaP.armR.getWorldQuaternion(_qa).invert();
  E.va.getWorldQuaternion(_qb).multiply(new THREE.Quaternion().setFromEuler(_eu.set(fwd, 0, lean)));
  E.rod.quaternion.copy(_qa.multiply(_qb));
}
function place(ch, x, y, z, ry = 0, parent = E.sub) {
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
function sunAt(x, y, z, dir = [6, 12, 8]) {
  E.sun.target.position.set(x, y, z);
  E.sun.position.set(x + dir[0], y + dir[1], z + dir[2]);
}
// стадия «бочка»
function barrel(o = {}) {
  show(E.sub, E.barrel);
  crushBarrel(E.barrel, o.crush ?? 0);
  if (o.lid) { show(E.barrel.userData.lid); E.barrel.userData.lid.position.y = 0.76 + (o.lidY ?? 0); E.barrel.userData.lid.rotation.z = o.lidR ?? 0; }
  if (o.tanks !== undefined) {
    show(E.btanks);
    E.btanks.scale.setScalar(o.tanks);
    for (const f of E.btanks.userData.fills) f.scale.y = clamp(o.fill ?? 0.03, 0.03, 1);
    E.btanks.children.forEach((c, i) => { if (c.userData.valve) c.userData.valve.rotation.y = (o.valve ?? 0) * (i ? -1 : 1); });
  }
  if (o.cut) CUT.constant = E.sub.position.z + 0.02;
}
// стадия «прочный корпус»
function hull(o = {}) {
  show(E.sub, E.hull, S.outer, S.inner, S.deck, S.bands, S.rivets, S.tower, S.tankB);
  if (!o.cut) show(S.tankF);
  else { CUT.constant = E.sub.position.z + 0.04; S.bands.visible = false; }
  show(o.port ? S.porthole : S.plug);
  if (o.lamp) { show(S.lamp); S.lamp.scale.setScalar(o.lampS ?? 1); }
  if (o.beam) {
    show(S.beam);
    const bl = o.beamLen ?? 1;
    S.beamM.opacity = 0.32 * o.beam;
    S.beam.scale.set(bl, 0.55 + 0.45 * bl, 0.55 + 0.45 * bl);
    S.lensM.emissive.set('#FFF2B0');
    E.spot.intensity = 60 * o.beam;
    E.spot.position.copy(wpos(S.lamp, [0.25, 0.08, 0]));
    E.spot.target.position.copy(wpos(S.lamp, [8, -0.4, 0]));
    E.spot.distance = 14 * (o.beamLen ?? 1);
  }
  if (o.sonar) { show(S.sonar); S.sonar.scale.setScalar(o.sonarS ?? 1); }
  if (o.prop) { show(S.prop, S.fins); S.prop.scale.setScalar(o.propS ?? 1); }
  S.propSpin.rotation.x = o.spin || 0;
  if (o.peri !== undefined) { show(S.peri); S.peri.position.y = 0.4 - 1.75 * (1 - o.peri); }
  if (o.inside) {
    show(E.inner);
    const map = { crank: [I.crank, I.shaft], motor: [I.motor], batts: I.batts, co2: I.co2, console: [I.console], iperi: [I.peri], toilet: [I.toilet], bunks: [I.bunks], galley: [I.galley], water: [I.water] };
    for (const k in map) if (o[k]) for (const x of map[k]) { x.visible = true; if (typeof o[k] === 'number') x.scale.setScalar(o[k]); }
    E.lampL.position.copy(wpos(E.sub, [0.2, 0.8, -0.3]));
    E.lampL.intensity = o.lampI ?? 3.5;
  }
}
function interiorEnv(t, depth = 60) {
  envDeep(t, depth, { near: 9, far: 40 });
  E.hemi.color.set('#FFF6E8'); E.hemi.groundColor.set('#55606E'); E.hemi.intensity = 1.25;
  E.amb.intensity = 0.4; E.amb.color.set('#FFFFFF');
  E.sun.color.set('#FFF3E0'); E.sun.intensity = 1.6;
  E.snow.visible = false;
  E.shafts.visible = false;
  sunAt(0, 0, 0, [3, 8, 10]);
}
// частицы
function bubbles(t, t0, t1, p, o = {}) {
  const rate = o.rate ?? 22, life = o.life ?? 2.2, sp = o.spread ?? 0.18, rise = o.rise ?? 1.1, seed = o.seed ?? 1, size = o.size ?? 1;
  const n0 = Math.max(0, Math.ceil((t - life - t0) * rate)), n1 = Math.floor((Math.min(t, t1) - t0) * rate);
  for (let i = n0; i <= n1; i++) {
    const tb = t0 + i / rate, age = t - tb;
    if (age < 0 || age > life) continue;
    const h1 = hash(i * 7 + seed * 131), h2 = hash(i * 13 + seed * 17), h3 = hash(i * 19 + seed * 7);
    const pp = typeof p === 'function' ? p(tb) : p;
    const x = pp[0] + (h1 - 0.5) * sp + Math.sin(age * 5 + h2 * 6) * 0.05 + (o.vx ?? 0) * age;
    const y = pp[1] + rise * age + 0.25 * age * age + (o.vy0 ?? 0) * age;
    const z = pp[2] + (h2 - 0.5) * sp + (o.vz ?? 0) * age;
    E.bubbles.add(x, y, z, size * (0.45 + h3 * 0.9) * Math.min(1, age * 6));
  }
}
const CONF = ['#FF4A3A', '#FFD23F', '#3AC8FF', '#7CE05A', '#FF7AD9', '#FFFFFF', '#FF9A1F'];
function confetti(t, t0, p, o = {}) {
  const age = t - t0;
  if (age < 0 || age > (o.life ?? 3.2)) return;
  const n = o.n ?? 140, g = o.g ?? 4.0, sp = o.sp ?? 1;
  for (let i = 0; i < n; i++) {
    const h1 = hash(i * 3 + 1), h2 = hash(i * 5 + 2), h3 = hash(i * 7 + 3), h4 = hash(i * 11 + 4);
    const vx = (h1 - 0.5) * 5 * sp, vy = 2.5 + h2 * 3.5, vz = (h3 - 0.5) * 4 * sp;
    const dr = 1.6, f = (1 - Math.exp(-dr * age)) / dr;
    const x = p[0] + vx * f + Math.sin(age * 3 + i) * 0.1;
    const y = p[1] + vy * f - g * 0.35 * age * age * 0.5 - 0.6 * age;
    const z = p[2] + vz * f;
    E.confetti.add(x, y, z, 1.2, age * (3 + h4 * 6), age * 4 + i, age * (2 + h1 * 5), CONF[i % CONF.length]);
  }
}
function splash(t, t0, x, z, s = 1, y0 = 0) {
  const age = t - t0;
  if (age < 0 || age > 1.6) return;
  for (let i = 0; i < 46; i++) {
    const a = hash(i * 3 + 9) * Math.PI * 2, sp = (0.8 + hash(i * 5 + 1) * 2.2) * s, vy = (2.5 + hash(i * 7) * 3.5) * s;
    const y = y0 + vy * age - 5.5 * age * age;
    if (y < y0 - 0.15) continue;
    E.drops.add(x + Math.cos(a) * sp * age, y, z + Math.sin(a) * sp * age, s * (0.6 + hash(i) * 0.9));
  }
  E.ripples.forEach((r, j) => {
    const k = age - j * 0.12;
    if (k < 0) return;
    r.visible = true;
    r.position.set(x, y0 + 0.04, z);
    r.scale.setScalar((0.5 + k * 2.4) * s);
    r.material.opacity = 0.75 * clamp(1 - k / 1.3);
  });
}
function sweat(t, p, seed = 0, rate = 5) {
  for (let i = 0; i < 8; i++) {
    const ph = ((t * rate / 8 + i / 8 + seed) % 1);
    const side = i % 2 ? 1 : -1;
    const a = ph * 0.8;
    E.sweat.add(p.x + side * (0.3 + a * 0.6), p.y + 0.2 + a * 0.5 - a * a * 1.4, p.z + 0.1, 1.3 * (1 - ph * 0.5));
  }
}
function sparks(t, t0, t1, p, o = {}) {
  if (t < t0 || t > t1 + 0.6) return;
  for (let i = 0; i < 40; i++) {
    const tb = t0 + hash(i * 3) * (t1 - t0), age = t - tb;
    if (age < 0 || age > 0.6) continue;
    const pp = typeof p === 'function' ? p(tb) : p;
    const a = hash(i * 5) * Math.PI * 2, v = 1.5 + hash(i * 7) * 2.5;
    E.sparks.add(pp.x + Math.cos(a) * v * age * (o.sx ?? 1), pp.y + Math.abs(Math.sin(a)) * v * age - 3 * age * age, pp.z + Math.sin(a) * v * age * 0.6, 1 - age);
  }
}
// стрелки давления вокруг точки (в плоскости, перпендикулярной axis)
const Q = new THREE.Quaternion(), UP = V(0, 1, 0);
function pressureRing(c, r, n, len, axis = 'x', pulse = 0) {
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2;
    const dir = axis === 'x' ? V(0, Math.cos(a), Math.sin(a)) : V(Math.cos(a), Math.sin(a), 0);
    const p = V().copy(c).addScaledVector(dir, r + pulse);
    Q.setFromUnitVectors(UP, dir.clone().negate());
    E.arrows.addPQ(p, Q, len);
  }
}
const faceTo = (ch, x) => (x > 0 ? Math.PI / 2 : -Math.PI / 2);
const screenOf = obj => scr(wpos(obj));
function sfxNote() {}

// --------------------------------------------------------------------------- //
// Звуковые события (имя → sub3d/sfx.py / bunker/audio.py)
// --------------------------------------------------------------------------- //
export const SFX = [];
const sfx = (t, name, gain = 0.7) => SFX.push([+t.toFixed(3), name, gain]);

// --------------------------------------------------------------------------- //
// Сцены
// --------------------------------------------------------------------------- //
const T = {
  hop: at('прыгнул'), splash1: at('пруд') + 0.12, congr: at('поздравляю'),
  vjump: at('запрыгнул'), vland: at('с удочкой') + 0.05,
  tanks: at('по бокам'), valves: at('открываешь'), fill: at('набирают'), sink: at('и лодка уходит'),
  blow: at('продувают'), up: at('воздухом') + 0.4, pump: at('продувает'),
  crush: at('сминает'), can: at('газировки'),
  steel: at('делаешь корпус'), round: at('так давление'), strong: at('это прочный'),
  dark: at('но внутри'), port: at('врезаешь'), nose: at('прилипает'),
  lightOn: at('прожектор', 55), angler: at('приплывает'), selfie: at('селфи'),
  crash: at('скалу') - 0.1, glass: at('стекло', 66), sonar: at('сонар', 68), ping: at('посылает'), echo: at('слушает'),
  shout: at('перекричать'), whales: at('ответили'),
  regen: at('регенеративные'), absorb: at('поглощают'), oxy: at('выделяют'),
  prop: at('гребной'), motor: at('электромотор'), batts: at('аккумуляторах'),
  peri: at('поднимаешь'), gull: at('а с той'), toilet: at('туалет'), flush: at('смыл неправильно'),
  final: at('поздравляю', 120), rocket: at('а ваня уже строит'),
};

// 1. Залез в бочку и прыгнул в пруд
function scJump(f) {
  const t = f.t;
  envSky(t);
  let x, y, rz;
  if (t < T.hop) {
    const k = t / T.hop;
    x = lerp(-3.7, -2.35, ease(k));
    y = 1.37 + Math.abs(Math.sin(k * Math.PI * 2)) * 0.28;
    rz = Math.sin(k * Math.PI * 4) * 0.08;
  } else if (t < T.splash1) {
    const k = win(t, T.hop, T.splash1);
    x = lerp(-2.35, 0, k);
    y = lerp(1.37, -0.25, k) + Math.sin(k * Math.PI) * 1.1;
    rz = -k * 0.7;
  } else {
    const k = t - T.splash1;
    x = 0;
    y = -0.25 * Math.exp(-k * 3) * Math.cos(k * 9) + waterLevel(0, 0, t) * 0.8;
    rz = -0.7 * Math.exp(-k * 3.5) * Math.cos(k * 8);
  }
  E.sub.position.set(x, y, 0);
  E.sub.rotation.z = rz;
  barrel();
  place(E.ya, 0, BY, 0);
  const fly = t > T.hop && t < T.splash1 + 0.3;
  E.yaP.pose(fly ? { aL: [0.3, 2.7], aR: [0.3, 2.7], mouth: 1.0, eyes: 1.3, brow: 0.8 }
    : t < T.hop ? { aL: [0.2, 1.2], aR: [0.2, 1.2], mouth: 0.25, brow: -0.4, eyes: blink(t), look: [0.6, 0] }
      : { aL: [0.2, 2.2], aR: [0.2, 2.2], mouth: 0.7, smile: true, eyes: blink(t) });
  splash(t, T.splash1, 0, 0, 1.25);
  sunAt(-1, 0, 0);
  cam([x * 0.75 - 0.3, 2.0, 7.6], [x * 0.85 - 0.2, 0.75, 0], 40);
  ov(ctx => {
    if (t > T.splash1) { const p = scr(V(0, 0.9, 0)); popWord(ctx, 'БУЛТЫХ!', p[0] + 40, p[1] - 150, t - T.splash1, 64, COL.WHITE, COL.OUT, -0.1); }
  });
}
// 2. Поздравляю, ты построил подводную лодку
function scCongrats(f) {
  const t = f.t;
  envSky(t);
  const k = t - T.splash1;
  E.sub.position.set(0, -0.25 * Math.exp(-k * 3) * Math.cos(k * 9) + waterLevel(0, 0, t) * 0.8, 0);
  E.sub.rotation.z = -0.7 * Math.exp(-k * 3.5) * Math.cos(k * 8) + Math.sin(t * 1.7) * 0.03;
  barrel();
  place(E.ya, 0, BY + 0.08 * ease(f.lt / 0.4), 0);
  const ch = Math.sin(t * 9) * 0.25;
  E.yaP.pose({ aL: [0.2, 2.5 + ch], aR: [0.2, 2.5 - ch], mouth: 0.8, smile: true, eyes: blink(t), bob: Math.abs(Math.sin(t * 9)) * 0.03 });
  splash(t, T.splash1, 0, 0, 1.25);
  confetti(t, T.congr + 0.1, [0, 1.3, 0]);
  sunAt(0, 0, 0);
  camOrbit(f.k, -0.35, 0.25, 4.9, 1.25, [0, 0.45, 0]);
  ov(ctx => {
    const a = scr(V(0.45, 0.35, 0.55));
    callout(ctx, 'ПОДЛОДКА 1.0', a[0], a[1], 540, 250, t - (T.congr + 1.1), 'orange', 26);
  });
}
// 3. А Ваня запрыгнул к тебе с удочкой
function scVanya(f) {
  const t = f.t;
  envSky(t);
  const tl = T.vland, tj = T.vjump + 0.45;
  const dk = t - tl;
  const dip = dk > 0 ? -0.32 * Math.exp(-dk * 3) * Math.cos(dk * 9) : 0;
  E.sub.position.set(0, waterLevel(0, 0, t) * 0.8 + dip - (dk > 0 ? 0.08 : 0), 0);
  E.sub.rotation.z = Math.sin(t * 1.7) * 0.03 + (dk > 0 ? 0.25 * Math.exp(-dk * 3) * Math.sin(dk * 8) : 0);
  barrel();
  // «ты» в бочке
  place(E.ya, dk > 0 ? -0.22 : 0, BY, 0);
  E.yaP.pose(dk > 0 ? { aL: [0.2, 0.6], aR: [0.2, 0.3], eyes: 1.3, mouth: 0.6, brow: 0.9, look: [0.8, 0], lean: [0, 0.15] }
    : { aL: [0.2, 1.1], aR: [0.2, 1.1], eyes: blink(t), mouth: 0.2, look: [-0.8, 0], turn: -0.4 });
  // Ваня бежит по мосткам и прыгает
  let vx, vy, vr = Math.PI / 2;
  if (t < tj) {
    const k = win(t, f.t0, tj);
    vx = lerp(-7.0, -2.2, k); vy = 0.62;
    place(E.va, vx, vy, 0, vr, scene);
    E.vaP.pose({ ...walk(t, 16, 0.8), mouth: 0.7, smile: true, eyes: 1.1, lean: [0.2, 0] });
  } else if (t < tl) {
    const k = win(t, tj, tl);
    vx = lerp(-2.2, 0.24, k); vy = lerp(0.62, -0.35, k) + Math.sin(k * Math.PI) * 1.6;
    place(E.va, vx, vy, 0, vr * (1 - k), scene);
    E.va.rotation.z = -Math.sin(k * Math.PI) * 0.4;
    E.vaP.pose({ aL: [0.5, 2.6], aR: [2.2, 0.4], lL: 0.9, lR: -0.6, mouth: 1.1, eyes: 1.3, brow: 0.8 });
  } else {
    place(E.va, 0.24, BY, 0, -0.15);
    E.vaP.pose({ aL: [0.3, 2.6], aR: ROD_ARM, mouth: 0.7, smile: true, eyes: blink(t, 2) });
  }
  holdRod();
  splash(t, tl, 0, 0, 0.9);
  sunAt(-1, 0, 0);
  const k = ease(win(t, f.t0 + 0.3, tl));
  cam([lerp(-3.2, -0.5, k), 2.0, lerp(9.6, 6.4, k)], [lerp(-2.8, -0.2, k), 0.75, 0], 40);
  ov(ctx => {
    if (dk > 0) { const p = scr(V(0, 1.0, 0)); popWord(ctx, 'ПЛЮХ!', p[0] - 80, p[1] - 170, dk, 70, COL.WHITE, COL.OUT, 0.12); }
  });
  sfxNote();
}
// 4. Бочка не тонет: внутри воздух… как поплавок
function scFloat(f) {
  const t = f.t;
  envSky(t);
  const jump = t < at('внутри') ? Math.abs(Math.sin((t - f.t0) * 7)) : 0;
  const bobA = t > at('и вы болтаетесь') ? 0.16 : 0.05;
  const by = waterLevel(0, 0, t) * 0.8 - 0.08 + Math.sin(t * 3.1) * bobA - jump * 0.12;
  E.sub.position.set(0, by, 0);
  E.sub.rotation.z = Math.sin(t * 2.3) * (bobA * 0.8);
  barrel();
  place(E.ya, -0.22, BY + jump * 0.18, 0);
  place(E.va, 0.24, BY + jump * 0.18, 0, -0.15);
  const wob = t > at('и вы болтаетесь');
  E.yaP.pose({ aL: [0.2, 0.25], aR: [0.2, 0.25], eyes: wob ? 0.6 + 0.3 * Math.sin(t * 5) : blink(t), mouth: wob ? 0.35 : 0.5, brow: wob ? -0.3 : -0.6, lean: [0, Math.sin(t * 2.3) * 0.2], tilt: [0, Math.sin(t * 3.1) * 0.25] });
  E.vaP.pose({ aL: [0.3, 0.3], aR: ROD_ARM, eyes: wob ? 0.5 : blink(t, 1), mouth: wob ? 0.5 : 0.3, brow: wob ? 0.5 : 0, lean: [0, Math.sin(t * 2.3 + 1) * 0.2], tilt: [0, -Math.sin(t * 3.1) * 0.3] });
  holdRod();
  // поплавок Вани
  const tf = at('как поплавок');
  if (t > tf - 0.3) {
    E.float.visible = true;
    E.float.position.set(1.55, Math.sin(t * 3.1) * 0.16 + waterLevel(1.55, 0.4, t) - 0.04, 0.5);
    E.float.scale.setScalar(2.4 * backOut(win(t, tf - 0.3, tf + 0.1)));
  }
  sunAt(0, 0, 0);
  cam([0.8, 1.4, 7.4], [0.55, 0.35, 0], 40);
  ov(ctx => {
    const ta = at('воздух');
    const p = scr(wpos(E.sub, [-0.25, 0.35, 0.6]));
    callout(ctx, 'ВОЗДУХ', p[0], p[1], 170, 300, t - ta, 'cyan', 30);
    if (t > tf - 0.3) {
      const a = scr(wpos(E.rod, [0, 1.6, 0])), b = scr(V(1.55, E.float.position.y + 0.5, 0.5));
      ctx.strokeStyle = 'rgba(255,255,255,0.85)'; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.quadraticCurveTo((a[0] + b[0]) / 2 + 10, Math.max(a[1], b[1]) + 30, b[0], b[1]); ctx.stroke();
      const m = scr(V(0.95, 0.25, 0.3));
      popWord(ctx, '=', m[0], m[1], t - tf - 0.2, 84, COL.YEL);
    }
  });
}
// 5. Утки думают, что Ваня — это хлеб
function scDucks(f) {
  const t = f.t;
  envSky(t);
  E.sub.position.set(0, waterLevel(0, 0, t) * 0.8 - 0.08 + Math.sin(t * 3.1) * 0.05, 0);
  E.sub.rotation.z = Math.sin(t * 2.3) * 0.04;
  barrel();
  place(E.ya, -0.22, BY, 0);
  place(E.va, 0.24, BY, 0, -0.15);
  const tp = at('что ваня');
  const peck = t > tp ? Math.max(0, Math.sin((t - tp) * 11)) : 0;
  E.yaP.pose({ aL: [0.2, 0.2], aR: [2.3, 0.4], eyes: blink(t), mouth: 0.6, smile: true, look: [0.9, 0.4], turn: 0.3 });
  E.vaP.pose({ aL: [0.2, 0.2], aR: ROD_ARM, eyes: 0.7 - peck * 0.4, mouth: 0.35, brow: -0.9, look: [0, 0.9], tilt: [peck * 0.15, -peck * 0.12], hat: -peck * 0.03 });
  holdRod();
  // утки
  const arr = win(t, f.t0, f.t0 + 1.1);
  E.ducks.forEach((d, i) => {
    d.visible = true;
    const tx = [0.62, 1.25, 0.95][i], tz = [0.05, -0.55, 0.75][i];
    if (i === 0) {
      // одна садится Ване на шапку
      const fly = win(t, f.t0 + 0.5, tp - 0.05);
      const hp = wpos(E.vaP.head, [0, 0.42, 0]);
      const st = V(3.5, waterLevel(3.5, 0, t), 0.3);
      const p = st.clone().lerp(hp, ease(fly));
      p.y += Math.sin(fly * Math.PI) * 0.9;
      d.position.copy(p);
      d.rotation.set(0, Math.PI, 0);
      d.scale.setScalar(0.55);
      d.userData.head.rotation.z = -peck * 0.9;
      d.userData.head.position.y = 0.42;
    } else {
      d.position.set(lerp(4 + i, tx, ease(arr)), waterLevel(tx, tz, t) - 0.05, tz);
      d.rotation.set(0, Math.PI - 0.3 * (i - 1.5), 0);
      d.scale.setScalar(0.8);
      d.userData.head.rotation.z = 0.5 + Math.sin(t * 6 + i) * 0.15;
    }
  });
  sunAt(0, 0, 0);
  cam([1.6, 1.7, 5.6], [0.3, 0.7, 0], 40);
  ov(ctx => {
    const p = scr(V(1.3, 1.3, 0));
    popWord(ctx, 'КРЯ!', p[0] + 70, p[1] - 120, t - (f.t0 + 0.6), 58, COL.YEL, COL.OUT, 0.15);
    if (t > tp) {
      const q = scr(wpos(E.vaP.head, [0, 0.4, 0]));
      popWord(ctx, 'ТЮК!', q[0] - 140, q[1] - 70, t - tp - 0.1, 48, COL.WHITE, COL.OUT, -0.2);
      label(ctx, '🍞', q[0] + 110, q[1] - 170, t - tp - 0.3, 'white', 40);
    }
  });
}
// 6. Балластные цистерны
function scTanks(f) {
  const t = f.t;
  envSky(t);
  E.sub.position.set(0, waterLevel(0, 0, t) * 0.8 - 0.08, 0);
  E.sub.rotation.z = Math.sin(t * 2.3) * 0.03;
  const kt = win(t, T.tanks - 0.1, T.tanks + 0.35);
  barrel({ tanks: backOut(kt) });
  E.btanks.children[0].scale.setScalar(backOut(win(t, T.tanks - 0.1, T.tanks + 0.25)));
  E.btanks.children[1].scale.setScalar(backOut(win(t, T.tanks + 0.2, T.tanks + 0.55)));
  place(E.ya, -0.22, BY, 0);
  place(E.va, 0.24, BY, 0, -0.15);
  E.yaP.pose({ aL: [2.3, 0.5], aR: [0.2, 0.2], eyes: blink(t), mouth: 0.4, smile: true, look: [0.8, -0.2] });
  E.vaP.pose({ aL: [0.3, 2.6], aR: [0.3, 2.6], eyes: 1.2, mouth: 0.8, brow: 0.6, look: [-0.8, -0.3] });
  sunAt(0, 0, 0);
  cam([0, 1.45, 6.4], [0, 0.25, 0], 40);
  ov(ctx => {
    const a = scr(wpos(E.btanks.children[1], [0, 0.2, 0.2]));
    const b = scr(wpos(E.btanks.children[0], [0, 0.2, 0.2]));
    const k = t - at('балластные');
    callout(ctx, 'БАЛЛАСТНЫЕ ЦИСТЕРНЫ', a[0], a[1], 360, 210, k, 'orange', 26);
    if (k > 0.25) {
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 3.2; ctx.beginPath(); ctx.moveTo(b[0], b[1]); ctx.lineTo(360, 228); ctx.stroke();
      ctx.strokeStyle = COL.ORANGE; ctx.lineWidth = 1.6; ctx.stroke();
      ctx.beginPath(); ctx.arc(b[0], b[1], 6.5, 0, Math.PI * 2); ctx.fillStyle = COL.ORANGE; ctx.fill(); ctx.strokeStyle = COL.OUT; ctx.lineWidth = 2.4; ctx.stroke();
    }
  });
}
// 7. Клапаны — вода — вниз
function scFill(f) {
  const t = f.t;
  const fill = ease(win(t, T.fill - 0.2, T.fill + 1.1));
  const sink = easeIn(win(t, T.sink, T.sink + 1.7));
  const by = waterLevel(0, 0, t) * 0.8 * (1 - sink) - 0.08 - 0.3 * fill - 3.3 * sink;
  E.sub.position.set(0, by, 0);
  E.sub.rotation.z = Math.sin(t * 2.3) * 0.03 * (1 - sink);
  const lid = win(t, T.sink - 0.55, T.sink - 0.2);
  barrel({ tanks: 1, fill, valve: ease(win(t, T.valves, T.valves + 0.8)) * 6, lid: lid > 0, lidY: (1 - easeIn(lid)) * 1.2, lidR: (1 - lid) * 0.8 });
  const duck = ease(win(t, T.sink - 0.8, T.sink - 0.45));
  place(E.ya, -0.22, BY - duck * 0.52, 0);
  place(E.va, 0.24, BY - duck * 0.52, 0, -0.15);
  E.yaP.pose({ aL: [0.2, 0.2], aR: [0.2, 0.2], eyes: blink(t), mouth: 0.3, look: [0, -0.6], sq: 1 - duck * 0.15 });
  E.vaP.pose({ aL: [0.2, 0.2], aR: [0.2, 0.2], eyes: 1.2, mouth: 0.6, brow: 0.6, look: [0.6, -0.6], sq: 1 - duck * 0.15 });
  // пузыри из клапанов, потом за погружающейся бочкой
  for (const s of [1, -1]) bubbles(t, T.fill - 0.2, T.fill + 1.0, () => [s * 0.9, by + 0.8, 0], { rate: 18, rise: 1.0, seed: s + 3, life: 0.9 });
  bubbles(t, T.sink + 0.2, T.sink + 3, tb => [0, -0.08 - 3.3 * easeIn(win(tb, T.sink, T.sink + 1.7)) + 0.85, 0], { rate: 26, seed: 9, spread: 0.6 });
  const cy = lerp(1.35, -2.75, ease(win(t, T.sink + 0.2, T.sink + 1.9)));
  if (cy > 0.04) envSky(t); else envPondUnder(t, 3);
  sunAt(0, by, 0);
  cam([0.0, cy, 5.8], [0, Math.min(cy - 0.9, by + 0.25), 0], 40);
  ov(ctx => {
    const v = scr(wpos(E.btanks.children[0], [0, 0.8, 0]));
    popWord(ctx, 'ПШШШ!', v[0] + 160, v[1] - 120, t - T.valves - 0.2, 50, COL.WHITE, COL.OUT, 0.1);
    if (lid > 0) { const p = scr(wpos(E.sub, [0, 0.8, 0])); popWord(ctx, 'ХЛОП!', p[0] - 120, p[1] - 70, t - (T.sink - 0.2), 50, COL.YEL, COL.OUT, -0.1); }
  });
}
// 8. Продувают воздухом
function scBlow(f) {
  const t = f.t;
  envPondUnder(t, 4);
  const fill = 1 - ease(win(t, T.blow - 0.3, T.blow + 1.3));
  const rise = ease(win(t, T.up - 0.4, f.t1 + 1.5));
  const by = -3.7 + rise * 0.9 + Math.sin(t * 1.3) * 0.04;
  E.sub.position.set(0, by, 0);
  barrel({ tanks: 1, fill, lid: true });
  for (const s of [1, -1]) bubbles(t, T.blow - 0.3, f.t1 + 1, () => [s * 0.9, by - 0.6, 0], { rate: 34, rise: 1.4, seed: s + 7, spread: 0.3, life: 2.6, size: 1.3 });
  sunAt(0, by, 0);
  cam([0.3, -2.95, 5.2], [0, -3.25, 0], 40);
  ov(ctx => {
    const a = scr(wpos(E.btanks.children[0], [0, -0.6, 0.2]));
    callout(ctx, 'ВОЗДУХ ВЫТЕСНЯЕТ ВОДУ', a[0], a[1], 360, 300, t - at('продувают'), 'cyan', 24);
    for (const s of [1, -1]) {
      const p = scr(wpos(E.btanks.children[s > 0 ? 0 : 1], [0, 0, 0.3]));
      if (t > T.up - 0.2) arrow(ctx, p[0], p[1] + 10, p[0], p[1] - 70, COL.YEL, 7, 20, clamp((t - T.up + 0.2) * 3));
    }
  });
}
// 9. Продувает, конечно, Ваня — насосом
function scPump(f) {
  const t = f.t;
  envPondUnder(t, 4);
  E.hemi.intensity = 1.6;
  const by = -2.8 + f.lt * 0.15;
  E.sub.position.set(0, by, 0);
  barrel({ tanks: 1, fill: 0.3, lid: true, cut: true });
  const ph = Math.sin(t * 15);
  attach(I.pump, E.sub, [0.32, -0.74, 0.15], [0, -0.3, 0], 0.85);
  I.pumpRod.position.y = 0.38 + ph * 0.12;
  place(E.va, 0.1, -0.72, -0.05, 0.25);
  E.vaP.pose({ aL: [1.0, 0.25], aR: [1.0, 0.1], lean: [0.35 + ph * 0.12, 0], sq: 0.85, bob: ph * 0.04, eyes: 0.5, mouth: 0.9, brow: -0.8, tilt: [0.1, 0] });
  place(E.ya, -0.33, -0.72, -0.1, 0.2);
  E.yaP.pose({ aL: [1.6, 0.4], aR: [0.2, 0.2], eyes: blink(t), mouth: 0.6, smile: true, sq: 0.85, look: [0.7, -0.3] });
  sweat(t, wpos(E.vaP.head), 0.3, 6);
  for (const s of [1, -1]) bubbles(t, f.t0 - 1, f.t1, () => [s * 0.9, by - 0.6, 0], { rate: 30, rise: 1.4, seed: s + 7, spread: 0.3, life: 2.4, size: 1.2 });
  sunAt(0, by, 0, [2, 10, 9]);
  cam([0.3, by + 0.4, 5.0], [0.05, by - 0.15, 0], 40);
  ov(ctx => {
    const p = scr(wpos(E.vaP.head));
    for (let i = 0; i < 4; i++) {
      const tt = at('насосом') - 0.8 + i * 0.42;
      if (t > tt && t < tt + 0.5) popWord(ctx, 'ПФ!', p[0] + (i % 2 ? 150 : -150), p[1] - 120 - i * 25, t - tt, 52, COL.WHITE, COL.OUT, (i % 2 ? 0.15 : -0.15), clamp((tt + 0.5 - t) * 4));
    }
  });
}
// 10. Каждые 10 м — ещё одна атмосфера
function scDepth(f) {
  const t = f.t;
  const depth = lerp(8, 92, ease(f.k));
  envDeep(t, depth);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.05, 0);
  E.sub.rotation.z = Math.sin(t * 0.8) * 0.03;
  barrel({ tanks: 1, fill: 1, lid: true });
  snowScroll(depth * 0.45);
  bubbles(t, f.t0 - 2, f.t1, () => [0, 0.85, 0], { rate: 6, seed: 4, spread: 0.5, rise: 2.2, life: 2 });
  const n = Math.floor(depth / 10);
  const pulse = Math.sin(t * 6) * 0.03;
  for (let j = 0; j < n; j++) {
    const yy = -0.6 + (j % 5) * 0.3, rr = 1.02 + Math.floor(j / 5) * 0.2;
    for (let i = 0; i < 6; i++) {
      const a = (i + j * 0.37) / 6 * Math.PI * 2;
      const dir = V(Math.cos(a), 0, Math.sin(a));
      Q.setFromUnitVectors(UP, dir.clone().negate());
      E.arrows.addPQ(V(dir.x * (rr + pulse), yy, dir.z * (rr + pulse)), Q, 1);
    }
  }
  sunAt(0, 0, 0);
  cam([0.0, 0.5, 6.0], [0, 0.05, 0], 40);
  ov(ctx => gauge(ctx, depth, t, true));
}
function gauge(ctx, depth, t, atm) {
  // левая линейка глубины
  const cx = 70, cy = 470;
  ctx.save();
  rrect(ctx, cx - 36, cy - 300, 72, 600, 22);
  ctx.fillStyle = 'rgba(10,20,40,0.55)'; ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.lineWidth = 2; ctx.stroke();
  ctx.beginPath(); rrect(ctx, cx - 36, cy - 300, 72, 600, 22); ctx.clip();
  for (let d = 0; d <= 400; d += 10) {
    const y = cy + (d - depth) * 7;
    if (y < cy - 310 || y > cy + 310) continue;
    ctx.fillStyle = '#fff';
    ctx.fillRect(cx + 14, y - 1.5, 22, 3);
    text(ctx, `${d}`, cx - 6, y, 18, '#fff', { weight: 800 });
  }
  ctx.restore();
  // указатель
  arrow(ctx, cx + 70, cy, cx + 40, cy, COL.YEL, 6, 16);
  text(ctx, `${Math.round(depth)} м`, cx + 120, cy, 34, COL.YEL, { outline: 7, weight: 900 });
  if (atm) {
    const A = 1 + Math.floor(depth / 10);
    const kk = (depth % 10) / 10;
    const k = clamp(kk * 4);
    ctx.save();
    ctx.translate(560, 250);
    const sc = 0.85 + 0.15 * backOut(k);
    ctx.scale(sc, sc);
    rrect(ctx, -120, -62, 240, 124, 30);
    ctx.fillStyle = '#fff'; ctx.fill();
    ctx.strokeStyle = COL.OUT; ctx.lineWidth = 4; ctx.stroke();
    text(ctx, `${A} атм`, 0, -8, 54, COL.OUT, { weight: 900 });
    text(ctx, 'давление', 0, 38, 20, '#667', { weight: 800 });
    ctx.restore();
    if (kk < 0.35) popWord(ctx, '+1', 680, 170, kk / 0.35 * 0.6, 40, COL.YEL);
  }
}
// 11. На ста метрах — 10 кг на каждый сантиметр
function scKg(f) {
  const t = f.t;
  envDeep(t, 100);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.04, 0);
  barrel({ tanks: 1, fill: 1, lid: true });
  snowScroll(t * 0.2);
  const tk = at('десять килограммов'), tc = at('на каждый');
  // маленький квадрат 1 см² на крышке
  const sq = V(0.18, 0.795, 0.18);
  const drop = easeIn(win(t, tk - 0.35, tk + 0.05));
  E.kb.visible = true;
  E.kb.position.set(sq.x, sq.y + 3 * (1 - drop) - (t > tk + 0.05 ? 0.02 * Math.exp(-(t - tk) * 6) * Math.sin((t - tk) * 30) : 0), sq.z);
  E.kb.scale.setScalar(1.2);
  // много гирь по бокам
  const many = win(t, tc, tc + 0.9);
  const n = Math.floor(many * 40);
  for (let i = 0; i < n; i++) {
    const a = hash(i * 3) * Math.PI * 2, y = -0.6 + hash(i * 7) * 1.2;
    const r = 0.58 + 0.1 * Math.sin(Math.PI * (y + 0.75) / 1.5);
    const dir = V(Math.cos(a), 0, Math.sin(a));
    const pop = backOut(clamp(many * 40 - i));
    Q.setFromUnitVectors(UP, dir);
    E.kbs.addPQ(V(dir.x * r, y, dir.z * r), Q, 0.9 * pop);
  }
  sunAt(0, 0, 0);
  cam([lerp(1.0, 1.4, f.k), lerp(1.9, 1.2, f.k), lerp(2.9, 3.6, f.k)], [0.1, 0.45, 0], 40);
  ov(ctx => {
    label(ctx, '100 м', 600, 140, t - f.t0, 'dark', 30);
    const p = scr(V(sq.x, sq.y + 0.01, sq.z));
    callout(ctx, '1 см²', p[0], p[1], 160, 380, t - at('сантиметр'), 'white', 30);
    const q = scr(wpos(E.kb, [0, 0.25, 0.2]));
    if (t > tk) label(ctx, '10 КГ', q[0] + 120, q[1] - 40, t - tk - 0.1, 'orange', 30);
  });
  // квадрат как маленький оранжевый кубик
  E.sparks.add(sq.x, sq.y, sq.z, 2.2);
}
// 12. Бочку сминает, как банку
function scCrush(f) {
  const t = f.t;
  envDeep(t, 100);
  const ck = easeOut(win(t, T.crush, T.crush + 0.45));
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.04, 0);
  barrel({ tanks: 1 - ck * 0.15, fill: 1, lid: ck < 0.5, crush: ck });
  E.btanks.scale.set(1 - ck * 0.3, 1 - ck * 0.15, 1 - ck * 0.3);
  snowScroll(t * 0.2);
  for (let i = 0; i < 40; i++) {
    const a = hash(i * 3) * Math.PI * 2, y = -0.6 + hash(i * 7) * 1.2;
    const r = (0.58 + 0.1 * Math.sin(Math.PI * (y + 0.75) / 1.5)) * (1 - ck * 0.42);
    const dir = V(Math.cos(a), 0, Math.sin(a));
    Q.setFromUnitVectors(UP, dir);
    E.kbs.addPQ(V(dir.x * r, y * (1 - 0.3 * ck), dir.z * r), Q, 0.9 * (1 - win(t, T.crush + 0.6, T.crush + 1.0)));
  }
  // банка-сравнение
  const tc = at('банку');
  if (t > tc - 0.2) {
    E.can.visible = true;
    E.can.position.set(1.1, -0.55, 0.3);
    E.can.scale.setScalar(1.9 * backOut(win(t, tc - 0.2, tc + 0.15)));
    crushCan(E.can, easeOut(win(t, T.can, T.can + 0.3)));
  }
  // ушанка всплывает
  const th = T.can + 0.6;
  if (t > th) {
    E.ushanka.visible = true;
    const k = t - th;
    E.ushanka.position.set(0.1 + Math.sin(k * 2) * 0.15, 0.6 + k * 0.9, 0.1);
    E.ushanka.rotation.set(Math.sin(k * 3) * 0.3, k, Math.sin(k * 2.2) * 0.4);
    bubbles(t, th, th + 2, [0.1, 0.5, 0], { rate: 10, seed: 3 });
  }
  sunAt(0, 0, 0);
  const pan = ease(win(t, tc - 0.3, tc + 0.3));
  cam([lerp(0.3, 0.85, pan), 0.5, lerp(4.2, 5.0, pan)], [lerp(0, 0.8, pan), 0.05, 0], 40);
  ov(ctx => {
    const p = scr(V(0, 0.4, 0.5));
    popWord(ctx, 'ХРУСТЬ!', p[0] - 40, p[1] - 220, t - T.crush - 0.1, 76, COL.WHITE, COL.RED, -0.12);
    if (t > T.can) { const q = scr(V(1.1, 0.8, 0.3)); popWord(ctx, 'ХРУМ!', q[0] + 20, q[1] - 90, t - T.can - 0.05, 52, COL.YEL, COL.OUT, 0.15); }
    label(ctx, '100 м', 600, 140, 1, 'dark', 30);
  });
}
// 13. Корпус из толстой стали, круглый
function scSteel(f) {
  const t = f.t;
  envDeep(t, 30);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.04, 0);
  hull({});
  const k1 = win(t, f.t0 + 0.1, f.t0 + 0.6);
  S.outer.scale.setScalar(Math.max(0.01, backOut(k1)));
  S.inner.scale.setScalar(Math.max(0.01, backOut(k1)));
  S.deck.visible = false;
  S.outer.rotation.x = S.inner.rotation.x = (1 - k1) * 2;
  S.bands.scale.setScalar(Math.max(0.01, backOut(win(t, f.t0 + 0.7, f.t0 + 1.0))));
  S.rivets.visible = t > at('толстой') - 0.1;
  S.tower.scale.setScalar(Math.max(0.01, backOut(win(t, at('и обязательно') - 0.2, at('и обязательно') + 0.15))));
  const tk = backOut(win(t, at('обязательно'), at('обязательно') + 0.35));
  S.tankB.scale.setScalar(Math.max(0.01, tk));
  S.tankF.scale.setScalar(Math.max(0.01, tk));
  sparks(t, f.t0 + 0.7, f.t0 + 1.6, tb => V(0.75, Math.cos(tb * 9) * 1.17, Math.sin(tb * 9) * 1.17));
  sparks(t, f.t0 + 0.9, f.t0 + 1.8, tb => V(-0.75, Math.cos(tb * 8 + 2) * 1.17, Math.sin(tb * 8 + 2) * 1.17));
  snowScroll(t * 0.1);
  sunAt(0, 0, 0);
  const sw = ease(win(t, at('круглый') - 0.2, f.t1));
  cam([lerp(6.0, 9.0, sw), lerp(2.4, 0.4, sw), lerp(10.2, 0.6, sw)], [0, 0, 0], lerp(40, 34, sw));
  ov(ctx => {
    const p = scr(V(0.4, 0.9, 0.7));
    if (t < at('круглый')) callout(ctx, 'ТОЛСТАЯ СТАЛЬ', p[0], p[1], 470, 250, t - at('толстой'), 'orange', 28);
    if (t > at('круглый')) label(ctx, 'КРУГЛЫЙ', 360, 230, t - at('круглый'), 'white', 34);
  });
}
// 14. Давление ложится равномерно
function scRound(f) {
  const t = f.t;
  envDeep(t, 30);
  E.sub.position.set(0, 0, 0);
  hull({});
  snowScroll(t * 0.1);
  const pulse = Math.sin(t * 7) * 0.08;
  pressureRing(V(2.7, 0, 0), 1.42, 20, 1.4, 'x', 0.05 + pulse);
  sunAt(0, 0, 0, [8, 6, 4]);
  cam([9.0, 0.35, 0.6], [0, 0, 0], 34);
  ov(ctx => {
    label(ctx, 'ДАВЛЕНИЕ ВЕЗДЕ ОДИНАКОВОЕ', 360, 200, t - at('равномерно') + 0.3, 'white', 24);
  });
}
// 15. Это прочный корпус
function scStrong(f) {
  const t = f.t;
  envDeep(t, 40);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.05, 0);
  hull({});
  snowScroll(t * 0.1);
  // рыба врезается в корпус
  const fi = E.fish[1];
  fi.visible = true;
  const tb = f.t0 + 0.55, k = t - tb;
  const x = k < 0 ? lerp(4.5, 0.4, win(t, f.t0, tb)) : 0.4 + k * 1.5;
  fi.position.set(x, 0.3 + (k > 0 ? Math.sin(k * 10) * 0.1 * Math.exp(-k * 2) : 0), 1.45);
  fi.rotation.set(0, k < 0 ? Math.PI : Math.PI + k * 6, k > 0 ? 0.6 : 0);
  fi.userData.tail.rotation.y = Math.sin(t * 18) * 0.5;
  sunAt(0, 0, 0);
  camOrbit(f.k, 0.55, 0.8, 9.0, 1.1, [0, 0, 0]);
  ov(ctx => {
    const p = scr(V(0.0, 0.9, 0.9));
    callout(ctx, 'ПРОЧНЫЙ КОРПУС', p[0], p[1], 360, 250, t - at('прочный'), 'orange', 32);
    if (k > 0) { const q = scr(V(0.4, 0.5, 1.4)); popWord(ctx, 'ДЗЫНЬ!', q[0] + 60, q[1] + 100, k, 48, COL.WHITE, COL.OUT, 0.1); }
  });
}
// 16. Внутри ничего не видно
function scDark(f) {
  const t = f.t;
  scene.background = new THREE.Color('#030308');
  scene.fog = null;
  E.hemi.intensity = 0; E.amb.intensity = 0; E.sun.intensity = 0;
  hull({ inside: true, cut: true });
  E.lampL.intensity = 0;
  E.I.lampM.emissiveIntensity = 0;
  place(E.ya, 0.3, HULL.deck, -0.05, 0.25);
  place(E.va, 0.85, HULL.deck, -0.05, -0.3);
  const lk = Math.sin(t * 2.2);
  E.yaP.pose({ eyes: blink(t, 0.3), look: [lk, 0.2], aL: [0.6, 0.3], aR: [0.6, 0.3] });
  E.vaP.pose({ eyes: blink(t + 0.7, 1.1) * 1.15, look: [-lk, -0.1], aL: [0.8, 0.3], aR: [0.8, 0.3] });
  const eyeM = E.vaP.eyes[0].children[0].material;
  eyeM.emissive.set('#FFFFFF');
  cam([0.6, 0.3, 3.6], [0.6, 0.1, 0], 40);
  ov(ctx => {
    popWord(ctx, '?', 450, 300, t - f.t0 - 0.5, 80, COL.WHITE, COL.OUT, 0.15);
  });
}
// 17. Врезаешь иллюминатор
function scPorthole(f) {
  const t = f.t;
  envDeep(t, 50);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.04, 0);
  const tp = at('иллюминатор');
  const open = t > tp;
  hull({ inside: true, port: open, lampI: 6 });
  if (open) {
    S.porthole.scale.setScalar(backOut(win(t, tp, tp + 0.3)));
    S.glassM.opacity = 0.14;
  }
  // вырезанная заглушка улетает
  if (open) {
    show(S.plug);
    const k = t - tp;
    S.plug.position.set(2.33 + k * 1.2, -k * k * 1.2, k * 0.3);
    S.plug.rotation.set(k * 3, 0, k * 2);
  }
  sparks(t, T.port, tp, tb => V(2.32, Math.cos(tb * 14) * 0.43, Math.sin(tb * 14) * 0.43));
  place(E.ya, 1.1, HULL.deck, -0.05, Math.PI / 2);
  E.yaP.pose({ eyes: blink(t), aL: [1.4, 0.1], aR: [1.2, 0.1], mouth: 0.3 });
  place(E.va, 0.55, HULL.deck, -0.1, Math.PI / 2 - 0.3);
  E.vaP.pose({ eyes: 1.2, mouth: 0.6, smile: true });
  snowScroll(t * 0.1);
  sunAt(0, 0, 0);
  cam([lerp(6.6, 6.0, f.k), 1.0, lerp(5.6, 5.0, f.k)], [1.4, 0.0, 0], 40);
  ov(ctx => {
    const p = scr(V(2.4, 0.3, 0.2));
    callout(ctx, 'ИЛЛЮМИНАТОР', p[0], p[1], 360, 260, t - tp, 'orange', 30);
    if (t > at('толстого стекла')) label(ctx, 'ТОЛСТОЕ СТЕКЛО', 360, 340, t - at('толстого стекла'), 'cyan', 24);
  });
}
// 18. Ваня прилипает к нему носом
function closeUpPort(t, depth = 60) {
  envDeep(t, depth);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, lampI: 6 });
  E.fx.position.set(2.0, 0.35, 0.4);
  E.fx.intensity = 2.5;
  snowScroll(t * 0.1);
  sunAt(0, 0, 0, [10, 8, 4]);
}
function scNose(f) {
  const t = f.t;
  closeUpPort(t);
  const k = win(t, f.t0, T.nose + 0.1);
  const press = t > T.nose + 0.1;
  place(E.va, lerp(0.9, 1.72, ease(k)), HULL.deck, 0.02, Math.PI / 2);
  E.vaP.pose({ ...(press ? {} : walk(t, 10, 0.5)), lean: [press ? 0.26 : 0.1, 0], eyes: press ? 1.25 : 1.1, mouth: press ? 0.2 : 0.5, smile: !press, look: press ? [0, 0] : [0, 0.2] });
  if (press) {
    E.vaP.head.scale.set(1.05, 1.02, 0.82);
    E.vaP.pupils[0].position.x = -0.03; E.vaP.pupils[1].position.x = 0.03;
  }
  // рыбка снаружи разглядывает Ваню
  const fi = E.fish[0];
  fi.visible = true;
  fi.position.set(3.15, 0.15 + Math.sin(t * 2) * 0.05, lerp(1.4, 0.55, ease(win(t, f.t0, f.t0 + 1.2))));
  fi.rotation.set(0, Math.PI - 0.5, 0);
  fi.userData.tail.rotation.y = Math.sin(t * 10) * 0.4;
  cam([4.25, 0.18, 0.25], [2.3, 0.08, 0], 34);
  ov(ctx => {
    if (press) popWord(ctx, 'ЧМОК!', 520, 330, t - T.nose - 0.1, 60, COL.WHITE, COL.OUT, 0.15);
  });
}
// 19. На 200 метрах свет почти не доходит
function scDark2(f) {
  const t = f.t;
  const depth = lerp(110, 210, ease(win(t, f.t0, at('доходит'))));
  envDeep(t, depth);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.04, 0);
  hull({ inside: true, port: true, lampI: 6 });
  S.glassM.opacity = 0.2;
  snowScroll(depth * 0.4);
  sunAt(0, 0, 0);
  cam([3.4, 1.6, 9.6], [0.4, 0.0, 0], 40);
  ov(ctx => {
    gauge(ctx, depth, t, false);
    const tl = at('двухстах');
    label(ctx, '200 м', 560, 230, t - tl, 'dark', 34);
    if (t > at('солнечный')) {
      ctx.save();
      ctx.globalAlpha = clamp((t - at('солнечный')) * 2) * 0.9;
      text(ctx, '☀', 560, 120, 64, COL.YEL, { outline: 6 });
      ctx.restore();
      crossMark(ctx, 560, 120, t - at('почти не'), 30);
    }
  });
}
// 20. Ставишь прожектор
function scLight(f) {
  const t = f.t;
  envDeep(t, 220);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.04, 0);
  const tl = at('прожектор', 55);
  const on = t > tl + 0.1;
  hull({ inside: true, port: true, lamp: true, lampS: Math.max(0.01, backOut(win(t, at('ставишь', 55), at('ставишь', 55) + 0.3))), beam: on ? 1 : 0, lampI: 5 });
  snowScroll(t * 0.15);
  sunAt(0, 0, 0);
  cam([5.6, 1.7, 5.4], [2.8, 0.6, 0], 40);
  ov(ctx => {
    const p = scr(wpos(S.lamp, [0, 0.1, 0]));
    callout(ctx, 'ПРОЖЕКТОР', p[0], p[1], 250, 280, t - tl, 'orange', 30);
    if (on) popWord(ctx, 'ЩЁЛК!', 540, 170, t - tl - 0.1, 54, COL.YEL, COL.OUT, 0.12);
  });
}
// 21. Рыба-удильщик со своим фонариком
function anglerAt(t, x, y, jaw) {
  const A = E.angler;
  A.visible = true;
  A.position.set(x, y + Math.sin(t * 1.4) * 0.08, 0.1);
  A.rotation.set(0, Math.PI, Math.sin(t * 1.1) * 0.05);
  A.userData.jaw.rotation.z = -jaw;
  A.userData.tail.rotation.y = Math.sin(t * 4) * 0.35;
  E.lureL.position.copy(wpos(A, [1.35, 1.05, 0]));
  E.lureL.intensity = 4;
}
function scAngler(f) {
  const t = f.t;
  envDeep(t, 230);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, lamp: true, beam: 1, lampI: 5 });
  snowScroll(t * 0.15);
  const k = ease(win(t, f.t0, f.t0 + 2.0));
  anglerAt(t, lerp(10.5, 5.9, k), 0.75, 0.15 + 0.25 * Math.max(0, Math.sin(t * 2.4)));
  sunAt(3, 0, 0);
  cam([4.6, 1.3, 7.4], [4.2, 0.6, 0], 40);
  ov(ctx => {
    const p = scr(wpos(E.angler, [1.35, 1.05, 0]));
    callout(ctx, 'СВОЙ ФОНАРИК', p[0], p[1], 250, 300, t - at('фонариком'), 'white', 28);
  });
}
// 22. И Ваня делает с ней селфи
function scSelfie(f) {
  const t = f.t;
  envDeep(t, 230, { near: 4, far: 14 });
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, lamp: true, beam: 1, lampI: 7 });
  S.glassM.opacity = 0.08;
  E.fx.position.set(1.0, 0.4, 0.2);
  E.fx.intensity = 3.5;
  anglerAt(t, 3.75, -0.85, 0.35 + 0.1 * Math.sin(t * 3));
  E.angler.scale.setScalar(0.8);
  place(E.va, 1.62, HULL.deck, 0.0, -Math.PI / 2);
  E.vaP.pose({ aR: [1.9, 0.2], aL: [0.6, 2.7], eyes: t > T.selfie ? 0.15 : 1.1, mouth: 0.7, smile: true, tilt: [0, 0.25], lean: [-0.05, 0.1] });
  attach(E.phone, E.vaP.armR, [0, -0.4, 0.05], [Math.PI / 2, 0, 0]);
  if (t > T.selfie && t < T.selfie + 0.25) E.phone.userData.flashM.emissive.set('#FFFFFF');
  cam([-0.45, 0.3, 0.05], [2.2, 0.1, 0], 46);
  FX.phone = true;
  FX.flash = t > T.selfie ? 0.8 * clamp(1 - (t - T.selfie) / 0.3) : 0;
  ov(ctx => {
    if (t > T.selfie) popWord(ctx, 'ЧИК!', 560, 260, t - T.selfie, 60, COL.WHITE, COL.OUT, 0.15);
  });
}
// 23. Прожектор бьёт на несколько метров — и в скалу
function scCrash(f) {
  const t = f.t;
  envDeep(t, 240);
  const dk = t - T.crash;
  const back = dk > 0 ? -0.35 * Math.sin(Math.min(dk * 3, Math.PI)) * Math.exp(-dk * 1.5) : 0;
  E.sub.position.set(back, 0, 0);
  E.sub.rotation.z = dk > 0 ? 0.25 * Math.exp(-dk * 2.5) * Math.sin(dk * 9) : 0;
  hull({ inside: true, port: true, lamp: true, beam: 1, beamLen: 0.5, lampI: 5 });
  E.bigRock.visible = true;
  E.bigRock.position.set(lerp(9.5, 4.15, win(t, f.t0, T.crash)), -0.2, 0.0);
  snowScroll(t * 0.1, -lerp(0, 4, win(t, f.t0, T.crash)));
  if (dk > 0) bubbles(t, T.crash, T.crash + 0.4, [2.5, 0.2, 0], { rate: 60, spread: 0.8, seed: 12, life: 1.6 });
  sunAt(2, 0, 0);
  cam([5.4, 1.5, 7.6], [2.9, 0.0, 0], 40);
  ov(ctx => {
    const a = scr(wpos(S.lamp, [0.25, 0.08, 0])), b = scr(wpos(S.lamp, [3.6, 0.08, 0]));
    const k = t - at('несколько метров');
    if (k > 0 && dk < 0) {
      ctx.globalAlpha = clamp(k * 3);
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(a[0], a[1] - 60); ctx.lineTo(b[0], b[1] - 60); ctx.stroke();
      for (const x of [a, b]) { ctx.beginPath(); ctx.moveTo(x[0], x[1] - 75); ctx.lineTo(x[0], x[1] - 45); ctx.stroke(); }
      ctx.globalAlpha = 1;
      label(ctx, 'ВСЕГО 3–5 М', (a[0] + b[0]) / 2, a[1] - 105, k, 'white', 22);
    }
    if (dk > 0) popWord(ctx, 'БУМ!', 420, 330, dk, 86, COL.YEL, COL.OUT, -0.12);
  });
}
// 24. А Ваня — в стекло
function scGlass(f) {
  const t = f.t;
  closeUpPort(t, 240);
  E.sub.rotation.z = 0.06 * Math.sin(t * 5) * Math.exp(-(t - f.t0) * 1.5);
  const tg = T.glass;
  const k = easeIn(win(t, f.t0 + 0.25, tg));
  const hit = t > tg;
  place(E.va, lerp(0.6, 1.72, k), HULL.deck + (hit ? 0 : Math.sin(k * Math.PI) * 0.4), 0.02, Math.PI / 2);
  E.vaP.pose({ aL: [1.4, 0.6], aR: [1.4, 0.6], lean: [hit ? 0.26 : 0.4, 0], eyes: hit ? 0.25 : 1.35, mouth: hit ? 0.3 : 1.0, brow: hit ? -0.3 : 0.9, lL: 0.6, lR: -0.4 });
  if (hit) E.vaP.head.scale.set(1.1, 1.03, 0.78);
  cam([4.25, 0.18, 0.25], [2.3, 0.08, 0], 34);
  ov(ctx => {
    if (hit) {
      const c = scr(V(2.36, 0.1, 0.05));
      cracks(ctx, c[0], c[1], t - tg);
      popWord(ctx, 'БДЫЩ!', 360, 260, t - tg, 76, COL.WHITE, COL.RED, -0.1);
      // звёздочки
      for (let i = 0; i < 4; i++) {
        const a = (t - tg) * 4 + i * Math.PI / 2;
        text(ctx, '★', c[0] + Math.cos(a) * 110, c[1] - 140 + Math.sin(a) * 30, 34, COL.YEL, { outline: 5 });
      }
    }
  });
}
function cracks(ctx, x, y, k) {
  const L = clamp(k * 6);
  ctx.strokeStyle = 'rgba(255,255,255,0.95)';
  ctx.lineWidth = 3;
  for (let i = 0; i < 9; i++) {
    let a = i / 9 * Math.PI * 2 + hash(i) * 0.4, px = x + 15, py = y + 10, r = 0;
    ctx.beginPath(); ctx.moveTo(px, py);
    for (let j = 0; j < 4; j++) {
      r += (30 + hash(i * 9 + j) * 40) * L;
      a += (hash(i * 5 + j) - 0.5) * 0.7;
      ctx.lineTo(x + 15 + Math.cos(a) * r, y + 10 + Math.sin(a) * r);
    }
    ctx.stroke();
  }
}
// 25. Сонар: звук и эхо
function scSonar(f) {
  const t = f.t;
  envDeep(t, 240, { far: 26 });
  E.sub.position.set(0, 0, 0);
  const ts = T.sonar;
  hull({ inside: true, port: true, lamp: true, beam: 0.6, beamLen: 0.5, sonar: true, sonarS: Math.max(0.01, backOut(win(t, ts - 0.3, ts + 0.05))), lampI: 5 });
  E.bigRock.visible = true;
  E.bigRock.position.set(7.8, -0.3, -1.0);
  snowScroll(t * 0.1);
  const src = wpos(S.sonar, [0.2, -0.1, 0]), rock = V(6.2, -0.4, -0.8);
  E.rings.forEach((r, i) => {
    // 0,1 — исходящий звук; 2,3 — эхо обратно к лодке
    const echo = i >= 2;
    const t0 = (echo ? T.echo - 0.75 : T.ping + 0.1) + (i % 2) * 0.28;
    const age = t - t0, dur = 0.9;
    if (age < 0 || age > dur) return;
    const k = age / dur;
    r.visible = true;
    r.position.copy(echo ? rock.clone().lerp(src, k) : src.clone().lerp(rock, k));
    r.rotation.set(0, Math.PI / 2, 0);
    r.scale.setScalar(echo ? 1.5 - k * 1.1 : 0.3 + k * 1.3);
    r.material.opacity = 0.95 * clamp(age * 10) * (1 - k * 0.5);
    r.material.color.set(echo ? '#FFE070' : '#7FF0FF');
  });
  sunAt(3, 0, 0);
  cam([-2.2, 1.5, 6.8], [4.3, -0.4, -0.6], 44);
  ov(ctx => {
    const p = scr(wpos(S.sonar));
    callout(ctx, 'СОНАР', p[0], p[1], 190, 330, t - at('сонар', 68), 'orange', 32);
    popWord(ctx, 'ПИНГ!', p[0] + 150, p[1] - 90, t - T.ping - 0.1, 54, COL.CYAN, COL.OUT, -0.1);
    const q = scr(rock);
    popWord(ctx, 'пинг…', q[0] + 20, q[1] - 120, t - T.echo + 0.6, 40, COL.YEL, COL.OUT, 0.1);
    if (t > at('эхо')) label(ctx, 'ЭХО', q[0], q[1] - 200, t - at('эхо'), 'white', 28);
  });
}
// 26. В воде звук в 4+ раза быстрее
function scSpeed(f) {
  const t = f.t;
  envDeep(t, 240);
  hull({ inside: true, port: true, lamp: true, sonar: true, lampI: 5 });
  snowScroll(t * 0.1);
  sunAt(0, 0, 0);
  cam([2.0, 0.5, 10.5], [1.0, -0.2, 0], 40);
  FX.dim = 0.55 * clamp(f.lt * 3);
  ov(ctx => speedCard(ctx, f));
}
function speedCard(ctx, f) {
  const t = f.t, k = clamp(f.lt * 3);
  ctx.save();
  ctx.translate(LW / 2, 470);
  ctx.scale(0.85 + 0.15 * backOut(k), 0.85 + 0.15 * backOut(k));
  ctx.globalAlpha = k;
  rrect(ctx, -320, -250, 640, 500, 34);
  ctx.fillStyle = '#FFFFFF'; ctx.fill();
  ctx.strokeStyle = COL.OUT; ctx.lineWidth = 5; ctx.stroke();
  text(ctx, 'СКОРОСТЬ ЗВУКА', 0, -205, 30, COL.OUT, { weight: 900 });
  const lanes = [['ВОДА', '≈1500 м/с', '#2E8BEA', 0.62], ['ВОЗДУХ', '≈340 м/с', '#9AA4AE', 2.7]];
  lanes.forEach(([nm, v, c, per], i) => {
    const y = -100 + i * 170;
    text(ctx, nm, -280, y - 42, 26, COL.OUT, { anchor: 'l', weight: 900 });
    text(ctx, v, 280, y - 42, 26, c, { anchor: 'r', weight: 900 });
    rrect(ctx, -280, y - 18, 560, 56, 28);
    ctx.fillStyle = '#EEF3F7'; ctx.fill();
    ctx.strokeStyle = '#C9D3DC'; ctx.lineWidth = 2; ctx.stroke();
    const ph = ((t - f.t0) / per) % 1;
    const x = -250 + ph * 500;
    for (let j = 0; j < 3; j++) {
      ctx.beginPath();
      ctx.arc(x - j * 16, y + 10, 14 + j * 6, -0.9, 0.9);
      ctx.strokeStyle = c; ctx.lineWidth = 5 - j; ctx.globalAlpha = k * (1 - j * 0.28); ctx.stroke();
    }
    ctx.globalAlpha = k;
  });
  ctx.restore();
  const tx = at('четыре');
  popWord(ctx, '×4+', LW / 2, 815, t - tx, 92, COL.YEL, COL.OUT, -0.08);
}
// 27. Ваня перекрикивает сонар — отвечают киты
function scShout(f) {
  const t = f.t;
  const tw = T.whales - 0.3;
  if (t < tw) {
    interiorEnv(t, 230);
    E.sub.position.set(0, 0, 0);
    hull({ inside: true, port: true, lamp: true, sonar: true, console: true, cut: true, lampI: 4 });
    const sh = Math.sin(t * 40) * 0.03;
    place(E.va, 0.95, HULL.deck, 0.1, -0.15);
    E.vaP.pose({ aL: [0.6, 0.9], aR: [0.6, 0.9], lean: [0.15, sh], mouth: 1.35, eyes: 0.25, brow: -0.8, tilt: [-0.25, sh * 3], bob: Math.abs(sh) });
    place(E.ya, 0.0, HULL.deck, -0.05, 0.3);
    E.yaP.pose({ aL: [0.3, 2.75], aR: [0.3, 2.75], eyes: 0.3, mouth: 0.25, brow: -0.6, lean: [0, -0.15] });
    I.screenM.emissiveIntensity = 0.8 + Math.abs(Math.sin(t * 30)) * 1.2;
    cam([0.9, -0.05, 3.5], [0.65, -0.2, 0], 40);
    ov(ctx => {
      const p = scr(wpos(E.vaP.head));
      const s = 'А-А-А-А!';
      for (let i = 0; i < s.length; i++) {
        const kk = t - at('перекричать') - i * 0.05;
        if (kk > 0) popWord(ctx, s[i], p[0] - 60 + i * 34 + Math.sin(t * 50 + i) * 4, p[1] - 150 + Math.cos(t * 45 + i) * 4, kk, 58, COL.WHITE, COL.RED, 0);
      }
    });
  } else {
    envDeep(t, 120, { far: 48 });
    E.sub.position.set(0, 0, 0);
    hull({ inside: true, port: true, lamp: true, beam: 0.6, sonar: true, lampI: 5 });
    snowScroll(t * 0.1);
    const k = ease(win(t, tw, tw + 1.6));
    const W3 = [[-2.9, 3.0, -3.5, 0.45], [3.1, -2.4, -2.0, -2.7], [1.2, 6.2, -8, 1.9]];
    E.whales.forEach((w, i) => {
      const [x, y, z, ry] = W3[i];
      w.visible = true;
      w.position.set(x * lerp(2.6, 1, k), y, z);
      w.rotation.set(0, ry, Math.sin(t * 0.8 + i) * 0.05);
      w.userData.tail.rotation.z = Math.sin(t * 2 + i) * 0.25;
      w.userData.mouth.position.y = -0.25 - 0.1 * Math.max(0, Math.sin(t * 6 + i));
      w.scale.setScalar(1.1);
    });
    sunAt(0, 0, 0);
    cam([0.0, 1.4, 14.5], [0, 1.2, -1.5], 42);
    ov(ctx => {
      E.whales.forEach((w, i) => {
        const p = scr(wpos(w, [1.2, 1.4, 0]));
        popWord(ctx, 'У-У-У!', p[0], p[1] - 40, t - T.whales - i * 0.3, 46, COL.CYAN, COL.OUT, (i - 1) * 0.15);
      });
    });
  }
}
// 28–30. Углекислый газ, сонливость, регенерация
function co2Puffs(t, n, suck = 0, center = [0, 0, 0]) {
  for (let i = 0; i < n; i++) {
    const h1 = hash(i * 3 + 1), h2 = hash(i * 5 + 7), h3 = hash(i * 9 + 2);
    let p = V(-1.6 + h1 * 3.2 + Math.sin(t * 0.7 + i) * 0.12, -0.3 + h2 * 1.1 + Math.cos(t * 0.6 + i * 2) * 0.08, -0.55 + h3 * 0.5);
    let s = 0.7 + hash(i * 11) * 0.7;
    if (suck > 0) {
      const tgt = wpos(I.co2[i % 3], [0, 0, 0.12]);
      const kk = clamp(suck * 1.6 - h1 * 0.6);
      p = p.lerp(tgt, ease(kk));
      s *= 1 - ease(kk);
    }
    const pop = clamp((n - i) * 0.5);
    if (s > 0.02) E.puffs.add(p.x + center[0], p.y + center[1], p.z + center[2], s * pop);
  }
}
function scCO2(f) {
  const t = f.t;
  interiorEnv(t, 80);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, cut: true, lampI: 4 });
  place(E.ya, 0.45, HULL.deck, -0.05, -0.2);
  place(E.va, -0.55, HULL.deck, -0.05, 0.2);
  const br = Math.sin(t * 3);
  E.yaP.pose({ eyes: blink(t), mouth: 0.2 + Math.max(0, br) * 0.3, look: [0.2, 0.5], aL: [0.2, 0.2], aR: [0.2, 0.2], hat: 0 });
  E.vaP.pose({ eyes: blink(t, 2), mouth: 0.2 + Math.max(0, -br) * 0.35, look: [-0.3, 0.5], aL: [0.2, 0.2], aR: [0.2, 0.2] });
  const n = Math.floor(lerp(2, 34, f.k));
  co2Puffs(t, n);
  cam([0.0, 0.05, 6.4], [0.0, -0.15, 0], 40);
  ov(ctx => {
    const p = scr(V(-0.9, 0.55, -0.3));
    callout(ctx, 'CO₂', p[0], p[1], 170, 330, t - at('углекислый'), 'dark', 34);
  });
}
function scSleepy(f) {
  const t = f.t;
  interiorEnv(t, 80);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, cut: true, lampI: 3 });
  co2Puffs(t, 46);
  const yawn = hump(t, at('клонит'), at('клонит') + 1.1);
  const ache = t > at('болит');
  place(E.ya, 0.45, HULL.deck, -0.05, -0.2);
  E.yaP.pose({ eyes: 0.45 - yawn * 0.3, mouth: 0.15 + yawn * 1.2, aL: ache ? [2.6, 0.9] : [0.2, 0.2], aR: [0.2, 0.2], tilt: [0.15, Math.sin(t * 1.5) * 0.1], lean: [0.1, Math.sin(t * 1.3) * 0.06], brow: -0.6 });
  const ts = at('ваня уже');
  if (t < ts) {
    place(E.va, -0.55, HULL.deck, -0.05, 0.2);
    E.vaP.pose({ eyes: 0.35, mouth: 0.2, aL: [0.2, 0.2], aR: [0.2, 0.2], tilt: [0.3, 0.2], lean: [0.15, 0.1] });
  } else {
    place(E.va, -0.15, HULL.deck + 0.26, 0.05, 0);
    E.va.rotation.z = Math.PI / 2;
    const sn = Math.sin(t * 4);
    E.vaP.pose({ eyes: 0.06, mouth: 0.25 + 0.3 * Math.max(0, sn), aL: [0.4, 0.3], aR: [0.4, 0.3], bob: 0, tilt: [0, 0] });
  }
  cam([lerp(-0.1, 0.0, f.k), 0.0, lerp(6.0, 5.0, f.k)], [-0.05, -0.25, 0], 40);
  ov(ctx => {
    label(ctx, '⏱ +2 ЧАСА', 360, 190, t - at('через пару'), 'white', 30);
    if (t > ts) {
      const p = scr(wpos(E.vaP.head));
      for (let i = 0; i < 3; i++) {
        const ph = ((t - ts) * 0.8 + i / 3) % 1;
        ctx.globalAlpha = Math.sin(ph * Math.PI);
        text(ctx, 'Z', p[0] + 20 + ph * 70, p[1] - 60 - ph * 160, 30 + ph * 30, '#fff', { outline: 6, weight: 900 });
      }
      ctx.globalAlpha = 1;
      popWord(ctx, 'ХРРР…', p[0] + 150, p[1] - 40, t - at('храпит'), 44, COL.WHITE, COL.OUT, 0.1);
    }
  });
}
function scRegen(f) {
  const t = f.t;
  interiorEnv(t, 80);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, cut: true, lampI: 4, co2: true });
  I.co2.forEach((c, i) => c.scale.setScalar(Math.max(0.01, backOut(win(t, T.regen - 0.4 + i * 0.22, T.regen - 0.1 + i * 0.22)))));
  const suck = win(t, T.absorb, T.absorb + 1.4);
  co2Puffs(t, 46, suck);
  // кислород
  if (t > T.oxy) {
    for (let i = 0; i < 60; i++) {
      const tb = T.oxy + hash(i * 3) * 1.2, age = t - tb;
      if (age < 0) continue;
      const c = wpos(I.co2[i % 3], [0, 0.32, 0]);
      const a = hash(i * 7) * Math.PI * 2;
      const r = Math.min(age * 0.9, 1.4) * (0.4 + hash(i * 5));
      E.o2.add(c.x + Math.cos(a) * r * 1.5, c.y + Math.min(age, 1.2) * 0.25 + Math.sin(a) * r * 0.35 + Math.sin(t * 3 + i) * 0.03, c.z + 0.25 + hash(i * 9) * 0.5, Math.min(1, age * 4) * (0.7 + hash(i) * 0.6));
    }
  }
  const wake = t > at('кислород') + 0.1;
  place(E.ya, 0.95, HULL.deck, 0.0, -0.3);
  E.yaP.pose({ eyes: blink(t), aL: [1.5, 0.6], aR: [0.2, 0.2], mouth: 0.4, smile: true, look: [-0.8, 0.4] });
  if (!wake) {
    place(E.va, -0.35, HULL.deck + 0.26, 0.05, 0);
    E.va.rotation.z = Math.PI / 2;
    E.vaP.pose({ eyes: 0.06, mouth: 0.25 + 0.3 * Math.max(0, Math.sin(t * 4)), aL: [0.4, 0.3], aR: [0.4, 0.3] });
  } else {
    const k = t - at('кислород') - 0.1;
    place(E.va, -0.6, HULL.deck + Math.max(0, Math.sin(Math.min(k * 5, Math.PI))) * 0.35, 0.05, 0.25);
    E.vaP.pose({ eyes: 1.3, mouth: 0.8, smile: true, aL: [0.3, 2.6], aR: [0.3, 2.6], brow: 0.8 });
  }
  cam([0.5, 0.05, 5.4], [0.35, -0.15, 0], 40);
  ov(ctx => {
    const p = scr(wpos(I.co2[1], [0, 0.1, 0.12]));
    callout(ctx, 'РЕГЕНЕРАТИВНЫЕ ПАТРОНЫ', p[0], p[1], 360, 200, t - at('регенеративные'), 'orange', 22);
    if (t > T.absorb) label(ctx, 'CO₂ →', p[0] - 220, p[1] - 30, t - T.absorb, 'dark', 26);
    if (t > T.oxy) label(ctx, 'O₂', p[0] + 160, p[1] - 70, t - T.oxy - 0.2, 'cyan', 32);
  });
}
// 31. Лодка стоит на месте
function scStill(f) {
  const t = f.t;
  envDeep(t, 60);
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.03, 0);
  hull({ inside: true, port: true, lamp: true, sonar: true, lampI: 5 });
  snowScroll(t * 0.05);
  const fi = E.fish[2];
  fi.visible = true;
  fi.position.set(lerp(-5, 6, win(t, f.t0, f.t1)), 1.6, 1.6);
  fi.rotation.set(0, 0, 0);
  fi.userData.tail.rotation.y = Math.sin(t * 6) * 0.4;
  sunAt(0, 0, 0);
  cam([0, 0.8, 12.5], [0, 0.1, 0], 40);
  ov(ctx => {
    label(ctx, '0 км/ч', 360, 220, t - at('стоит'), 'dark', 40);
  });
}
// 32. Первые подлодки двигали руками
function crankPose(P, t, w, lean = 0.2) {
  const a = t * w;
  P.pose({ aL: [1.25 + Math.sin(a) * 0.35, 0.15], aR: [1.25 + Math.sin(a) * 0.35, 0.15], lean: [lean + Math.sin(a) * 0.08, 0], bob: Math.cos(a) * 0.03, eyes: 0.6, mouth: 0.5, brow: -0.6 });
}
function scHistory(f) {
  const t = f.t;
  interiorEnv(t, 60);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, cut: true, prop: true, crank: Math.max(0.01, backOut(win(t, f.t0 + 0.2, f.t0 + 0.5))), lampI: 4 });
  I.crankSpin.rotation.x = t * 4;
  S.propSpin.rotation.x = t * 4;
  place(E.ya, -0.92, HULL.deck, -0.3, -Math.PI / 2);
  crankPose(E.yaP, t, 4);
  place(E.va, 0.4, HULL.deck, -0.05, -0.3);
  E.vaP.pose({ eyes: blink(t), mouth: 0.3, look: [-0.8, 0], aL: [0.2, 0.2], aR: [0.2, 0.2] });
  cam([-2.1, 0.35, 3.6], [-1.15, -0.35, -0.2], 40);
  FX.sepia = 1;
  ov(ctx => {
    stamp(ctx, 'XVIII ВЕК', 360, 200, t - f.t0 - 0.2);
    if (t > at('мясорубку')) label(ctx, 'КАК МЯСОРУБКА', 360, 300, t - at('мясорубку'), 'white', 26);
  });
}
function stamp(ctx, s, x, y, k, size = 54, col = '#B8402A') {
  if (k <= 0) return;
  const sc = k < 0.25 ? lerp(2.2, 1, easeOut(k / 0.25)) : 1;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(-0.12);
  ctx.scale(sc, sc);
  ctx.globalAlpha = clamp(k * 5) * 0.92;
  font(ctx, size, 900);
  const w = ctx.measureText(s).width;
  rrect(ctx, -w / 2 - 22, -size * 0.72, w + 44, size * 1.44, 12);
  ctx.strokeStyle = col; ctx.lineWidth = 6; ctx.stroke();
  text(ctx, s, 0, 0, size, col, { weight: 900, alpha: clamp(k * 5) * 0.92 });
  ctx.restore();
  ctx.globalAlpha = 1;
}
// 33. Крутит, конечно, Ваня
function scCrank(f) {
  const t = f.t;
  interiorEnv(t, 60);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, cut: true, prop: true, crank: true, lampI: 4 });
  I.crankSpin.rotation.x = t * 22;
  S.propSpin.rotation.x = t * 22;
  place(E.va, -0.92, HULL.deck, -0.3, -Math.PI / 2);
  crankPose(E.vaP, t, 22, 0.3);
  sweat(t, wpos(E.vaP.head), 0, 9);
  place(E.ya, 0.25, HULL.deck, -0.05, -0.4);
  E.yaP.pose({ eyes: blink(t), aL: [1.5, 0.3], aR: [0.2, 0.2], mouth: 0.4, smile: true, look: [-0.8, 0] });
  cam([-2.0, 0.25, 2.9], [-1.1, -0.25, -0.2], 40);
  ov(ctx => {
    const p = scr(wpos(E.vaP.head));
    popWord(ctx, 'ВЖУХ-ВЖУХ!', p[0] + 60, p[1] - 170, t - f.t0 - 0.1, 46, COL.WHITE, COL.OUT, 0.1);
    label(ctx, '0,5 км/ч', 560, 140, t - f.t0 - 0.5, 'dark', 28);
  });
}
// 34. Гребной винт и электромотор на аккумуляторах
function scMotor(f) {
  const t = f.t;
  interiorEnv(t, 60);
  const go = win(t, T.batts + 0.6, f.t1);
  E.sub.position.set(0, 0, 0);
  const pk = win(t, T.prop - 0.2, T.prop + 0.15);
  hull({
    inside: true, port: true, cut: true, lampI: 4, prop: pk > 0, propS: Math.max(0.01, backOut(pk)),
    crank: t < f.t0 + 0.35 ? Math.max(0.01, 1 - win(t, f.t0, f.t0 + 0.35)) : false,
    motor: t > T.motor - 0.2 ? Math.max(0.01, backOut(win(t, T.motor - 0.2, T.motor + 0.1))) : false,
    batts: t > T.batts - 0.2,
  });
  if (t > T.batts - 0.2) I.batts.forEach((b, i) => b.scale.setScalar(Math.max(0.01, backOut(win(t, T.batts - 0.2 + i * 0.12, T.batts + 0.05 + i * 0.12)))));
  S.propSpin.rotation.x = go > 0 ? (t - T.batts - 0.6) ** 2 * 30 : 0;
  I.motorFan.rotation.x = S.propSpin.rotation.x;
  // дым от исчезнувшей рукоятки
  if (t < f.t0 + 0.9) for (let i = 0; i < 10; i++) {
    const age = t - f.t0;
    E.smoke.add(-1.35 + (hash(i) - 0.5) * age * 1.5, HULL.deck + 0.5 + hash(i + 3) * age, -0.2, 0.35 * Math.sin(Math.min(age / 0.9, 1) * Math.PI));
  }
  const lurch = go > 0;
  place(E.ya, 0.55, HULL.deck, -0.05, -0.3);
  E.yaP.pose({ eyes: blink(t), aL: [1.4, 0.4], aR: [0.2, 0.2], mouth: 0.4, smile: true, lean: [0, lurch ? -0.3 : 0] });
  place(E.va, lurch ? lerp(-0.2, -0.9, easeOut(go * 3)) : -0.2, HULL.deck, 0.0, 0.3);
  if (lurch) E.va.rotation.z = -0.9 * easeOut(clamp(go * 3));
  E.vaP.pose({ eyes: lurch ? 1.3 : blink(t, 1), mouth: lurch ? 1.0 : 0.4, smile: !lurch, aL: lurch ? [0.3, 2.4] : [0.2, 0.3], aR: lurch ? [0.3, 2.4] : [0.2, 0.3] });
  if (lurch) bubbles(t, T.batts + 0.6, f.t1 + 1, tb => [-2.75, (hash(tb * 100) - 0.5) * 0.4, 0], { rate: 40, rise: 0.4, vx: -2.5, spread: 0.3, life: 1.2, seed: 22 });
  cam([-0.55, 0.0, 6.1], [-0.75, -0.3, 0], 40);
  ov(ctx => {
    const a = scr(wpos(S.prop, [-0.1, 0.3, 0]));
    callout(ctx, 'ГРЕБНОЙ ВИНТ', a[0], a[1], 200, 210, t - T.prop, 'orange', 24);
    const b = scr(wpos(I.motor, [0, 0.25, 0]));
    callout(ctx, 'ЭЛЕКТРОМОТОР', b[0], b[1], 330, 300, t - T.motor, 'white', 24);
    const c = scr(wpos(I.batts[2], [0, 0.45, 0]));
    callout(ctx, 'АККУМУЛЯТОРЫ', c[0], c[1], 470, 390, t - T.batts, 'cyan', 24);
    if (lurch) popWord(ctx, 'ВЖЖЖЖ!', 560, 520, go * 4, 54, COL.YEL, COL.OUT, 0.1);
  });
}
// 35. Не видно, что наверху
function scBlind(f) {
  const t = f.t;
  envDeep(t, 6, { far: 26 });
  E.ceil.visible = true;
  E.ceil.position.set(0, 3.2, 0);
  ceilWaves(t);
  E.sub.position.set(0, Math.sin(t * 1.2) * 0.05, 0);
  hull({ inside: true, port: true, lamp: true, sonar: true, prop: true, spin: t * 30, lampI: 4 });
  snowScroll(t * 0.05, -t * 3 % 26);
  bubbles(t, f.t0 - 2, f.t1, tb => [-2.75 - (t - tb) * 2.5, 0, 0], { rate: 30, rise: 0.4, spread: 0.3, life: 1.4, seed: 31 });
  // стайка рыб проносится мимо
  for (let i = 0; i < 24; i++) {
    const x = ((hash(i) * 30 - (t - f.t0) * 5) % 30 + 30) % 30 - 15;
    E.fishSchool.add(x, 1.5 + hash(i * 3) * 1.2, -2 - hash(i * 5) * 3, 1, 0, Math.PI, 0);
  }
  sunAt(0, 0, 0, [2, 12, 5]);
  cam([0, -0.4, 9.6], [0, 1.0, 0], 40);
  ov(ctx => {
    popWord(ctx, '?', 300, 210, t - at('видно', 104) + 0.1, 96, COL.WHITE, COL.OUT, -0.15);
    popWord(ctx, '?', 420, 170, t - at('наверху') + 0.1, 76, COL.YEL, COL.OUT, 0.15);
  });
}
// 36. Перископ: два зеркала под 45°
function scPeriscope(f) {
  const t = f.t;
  const tc = at('два зеркала');
  envDeep(t, 5, { far: 24 });
  E.ceil.visible = true;
  E.ceil.position.set(0, 2.25, 0);
  ceilWaves(t);
  const up = ease(win(t, T.peri + 0.2, T.peri + 1.3));
  E.sub.position.set(0, -0.1, 0);
  hull({ inside: true, port: true, lamp: true, sonar: true, prop: true, spin: t * 12, peri: up, lampI: 4 });
  snowScroll(t * 0.05);
  if (up > 0.6) bubbles(t, T.peri + 0.9, f.t1, [0.25, 2.25, 0], { rate: 8, rise: 0.2, spread: 0.3, life: 0.6, seed: 40 });
  sunAt(0, 0, 0);
  cam([1.6, 0.6, 7.4], [0.3, 1.0, 0], 40);
  FX.dim = 0.6 * clamp((t - tc + 0.2) * 3);
  ov(ctx => {
    const p = scr(wpos(S.periHead));
    if (t < tc) callout(ctx, 'ПЕРИСКОП', p[0], p[1], 520, 260, t - at('перископ', 106), 'orange', 30);
    if (t > tc - 0.2) periCard(ctx, t, tc - 0.2);
  });
}
function periCard(ctx, t, t0) {
  const k = clamp((t - t0) * 3);
  ctx.save();
  ctx.translate(LW / 2, 480);
  const sc = 0.85 + 0.15 * backOut(k);
  ctx.scale(sc, sc);
  ctx.globalAlpha = k;
  rrect(ctx, -300, -330, 600, 640, 34);
  ctx.fillStyle = '#FFFFFF'; ctx.fill();
  ctx.strokeStyle = COL.OUT; ctx.lineWidth = 5; ctx.stroke();
  text(ctx, 'ПЕРИСКОП', 0, -290, 30, COL.OUT, { weight: 900 });
  // труба
  ctx.fillStyle = '#DDE4EA'; ctx.strokeStyle = COL.OUT; ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(-40, -230); ctx.lineTo(60, -230); ctx.lineTo(60, 170); ctx.lineTo(160, 170); ctx.lineTo(160, 250); ctx.lineTo(-40, 250); ctx.closePath();
  ctx.moveTo(-40, -230); ctx.lineTo(-140, -230); ctx.lineTo(-140, -150); ctx.lineTo(-40, -150);
  ctx.fill(); ctx.stroke();
  // зеркала
  const mir = (x, y) => { ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI / 4); ctx.fillStyle = '#7FDBFF'; ctx.fillRect(-62, -8, 124, 16); ctx.strokeRect(-62, -8, 124, 16); ctx.restore(); };
  mir(10, -190);
  mir(10, 210);
  // луч
  const rk = clamp((t - t0 - 0.4) / 1.2);
  const pts = [[-230, -190], [10, -190], [10, 210], [230, 210]];
  const L = [240, 400, 220], tot = 860;
  let rem = rk * tot;
  ctx.strokeStyle = COL.YEL; ctx.lineWidth = 9; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 0; i < 3 && rem > 0; i++) {
    const d = Math.min(rem, L[i]) / L[i];
    ctx.lineTo(lerp(pts[i][0], pts[i + 1][0], d), lerp(pts[i][1], pts[i + 1][1], d));
    rem -= L[i];
  }
  ctx.stroke();
  // глаз
  text(ctx, '👁', 260, 210, 46, COL.OUT, { weight: 400 });
  text(ctx, '🌊', -250, -260, 34, COL.OUT, { weight: 400 });
  ctx.restore();
  const ta = at('сорок пять');
  if (t > ta) {
    ctx.save();
    ctx.translate(LW / 2, 480);
    ctx.scale(sc, sc);
    label(ctx, '45°', 150, -175, t - ta, 'orange', 30);
    label(ctx, '45°', -130, 225, t - ta - 0.15, 'orange', 30);
    ctx.restore();
  }
}
// 37. Ваня смотрит в перископ — чайка смотрит на него
function scGull(f) {
  const t = f.t;
  if (t < T.gull) {
    interiorEnv(t, 5);
    E.sub.position.set(0, 0, 0);
    hull({ inside: true, port: true, cut: true, iperi: true, lampI: 4, peri: 1 });
    I.peri.rotation.y = Math.PI / 2;
    place(E.va, 0.66, HULL.deck, -0.05, -Math.PI / 2);
    E.vaP.pose({ aL: [1.5, 0.35], aR: [1.5, 0.35], eyes: 0.4, mouth: 0.4, smile: true, lean: [0.12, 0] });
    place(E.ya, -0.6, HULL.deck, -0.05, 0.4);
    E.yaP.pose({ eyes: blink(t), mouth: 0.2, look: [0.8, 0.3] });
    cam([1.45, 0.2, 2.9], [0.45, -0.05, -0.05], 40);
    ov(ctx => label(ctx, '👀', 520, 260, t - f.t0 - 0.3, 'white', 34));
  } else {
    // вид через перископ: над водой, чайка смотрит в объектив
    envSky(t);
    const k = ease(win(t, T.gull, at('смотрит чайка')));
    const gl = E.gull;
    gl.visible = true;
    const gx = lerp(4.6, 2.6, k);
    gl.position.set(gx, waterLevel(gx, 0, t) + 0.12, -0.05);
    gl.rotation.set(0, Math.PI, Math.sin(t * 2) * 0.05);
    gl.userData.head.rotation.set(Math.sin(t * 1.7) * 0.35 + (t > at('чайка') ? 0.3 : 0), 0, -k * 0.35);
    gl.userData.wings.forEach((w, i) => (w.rotation.x = (i ? 1 : -1) * 0.1));
    const hp = wpos(gl.userData.head);
    cam([0, 0.38, 0], [hp.x, hp.y - hp.x * 0.07, hp.z], 40);
    FX.scope = 1;
    ov(ctx => {
      popWord(ctx, 'КРА!', 470, 330, t - at('чайка') - 0.05, 66, COL.WHITE, COL.OUT, 0.15);
    });
  }
}
// 38. Осталось последнее — туалет
function scToilet(f) {
  const t = f.t;
  interiorEnv(t, 40);
  E.sub.position.set(0, 0, 0);
  const tk = at('туалет', 114);
  hull({ inside: true, port: true, cut: true, motor: true, batts: true, prop: true, lampI: 4, toilet: Math.max(0.01, backOut(win(t, f.t0 + 0.3, f.t0 + 0.65))) });
  place(E.va, -0.25, HULL.deck, 0.0, -0.6);
  E.vaP.pose({ eyes: 1.25, mouth: 0.8, smile: true, aL: [0.3, 2.4], aR: [0.3, 2.4], brow: 0.8, look: [-0.9, 0] });
  place(E.ya, 0.6, HULL.deck, -0.05, -0.3);
  E.yaP.pose({ eyes: blink(t), mouth: 0.3, smile: true, aL: [1.2, 0.3], look: [-0.8, 0] });
  sparks(t, f.t0 + 0.3, f.t0 + 0.9, () => V(-1.3 + Math.sin(t * 40) * 0.3, -0.4 + Math.cos(t * 30) * 0.3, 0.2));
  cam([-0.7, 0.0, 4.0], [-0.95, -0.35, 0], 40);
  ov(ctx => {
    const p = scr(wpos(I.toilet, [0, 0.7, 0.1]));
    callout(ctx, 'ТУАЛЕТ', p[0], p[1], 300, 300, t - tk, 'white', 32);
  });
}
// 39. 1945 год: подлодка погибла из-за туалета
function scHist1945(f) {
  const t = f.t;
  envDeep(t, 40);
  const sink = ease(win(t, at('погибла') - 0.4, f.t1 + 1));
  E.sub.position.set(0, 1.2 - sink * 2.2, 0);
  E.sub.rotation.z = -0.1 - sink * 0.35;
  hull({ inside: true, port: true, lamp: true, sonar: true, prop: true, peri: 0.6, lampI: 2 });
  snowScroll(t * 0.05 + sink * 2);
  bubbles(t, at('погибла'), f.t1 + 1, () => [0.25, E.sub.position.y + 1.6, 0], { rate: 24, seed: 50, spread: 0.6, life: 2.5 });
  sunAt(0, 0, 0);
  cam([3.6, 1.2, 10.5], [0, 0, 0], 40);
  FX.sepia = 1;
  FX.film = 1;
  ov(ctx => {
    stamp(ctx, '1945', 360, 220, t - at('тысяча') - 0.05, 90);
    if (t > at('одна подлодка')) label(ctx, 'U-1206', 520, 380, t - at('одна подлодка'), 'dark', 28);
    if (t > at('туалет', 119)) label(ctx, '🚽 НЕ ТА КНОПКА', 360, 760 - 80, t - at('туалет', 119), 'red', 26);
  });
}
// 40. Ваня смыл неправильно
function scFlush(f) {
  const t = f.t;
  interiorEnv(t, 40);
  E.sub.position.set(0, 0, 0);
  hull({ inside: true, port: true, cut: true, motor: true, batts: true, prop: true, toilet: true, lampI: 2 });
  const tf = T.flush + 0.25;
  const on = t > tf;
  I.lever.rotation.z = on ? -0.6 : 0;
  E.alarm.position.copy(wpos(E.sub, [0, 0.9, -0.3]));
  E.alarm.intensity = on ? 6 * (0.5 + 0.5 * Math.sin(t * 14)) : 0;
  E.I.lampM.emissiveIntensity = on ? 0.2 : 1;
  const k = t - tf;
  place(E.va, on ? lerp(-0.85, -0.2, easeOut(clamp(k * 3))) : -0.85, HULL.deck, 0.15, -Math.PI / 2 + 0.3);
  if (on) E.va.rotation.z = -0.3 * easeOut(clamp(k * 3));
  E.vaP.pose(on ? { eyes: 1.35, mouth: 1.1, brow: 0.9, aL: [0.3, 2.5], aR: [0.3, 2.5], lean: [-0.3, 0] } : { eyes: blink(t), mouth: 0.4, smile: true, aR: [1.2, 0.2], aL: [0.2, 0.2], look: [0, -0.4] });
  if (on) {
    const c = wpos(I.toilet, [0, 0.35, 0.05]);
    for (let i = 0; i < 90; i++) {
      const tb = tf + (i / 90) * 1.6, age = t - tb;
      if (age < 0 || age > 0.8) continue;
      const a = hash(i * 3) * Math.PI * 2;
      const v = 1 + hash(i * 7) * 1.5;
      E.drops.add(c.x + Math.cos(a) * v * age * 0.6, c.y + 4.5 * age - 6 * age * age, c.z + Math.sin(a) * v * age * 0.4, 1.4);
    }
  }
  cam([-0.95, 0.1, 4.3], [-1.3, -0.25, 0], 40);
  ov(ctx => {
    if (on) {
      const p = scr(wpos(I.toilet, [0, 0.9, 0]));
      popWord(ctx, 'БУЛЬ-БУЛЬ!', p[0] + 140, p[1] - 140, k, 54, COL.CYAN, COL.OUT, 0.1);
      ctx.fillStyle = `rgba(255,30,30,${0.18 * (0.5 + 0.5 * Math.sin(t * 14))})`;
      ctx.fillRect(0, 0, LW, LH);
    }
  });
}
// 41. Койки, камбуз и запас воды
function scItems(f) {
  const t = f.t;
  interiorEnv(t, 40);
  E.sub.position.set(0, 0, 0);
  const tb = at('койки'), tg = at('камбуз'), tw = at('запас');
  hull({
    inside: true, port: true, cut: true, motor: true, batts: true, prop: true, toilet: true, co2: true, console: true, iperi: true, lampI: 4,
    bunks: Math.max(0.01, backOut(win(t, tb - 0.2, tb + 0.15))), galley: t > tg - 0.2 ? Math.max(0.01, backOut(win(t, tg - 0.2, tg + 0.1))) : false,
    water: t > tw - 0.2 ? Math.max(0.01, backOut(win(t, tw - 0.2, tw + 0.1))) : false,
  });
  if (t < tb - 0.2) I.bunks.visible = false;
  place(E.ya, 0.55, HULL.deck, 0.1, -0.2);
  E.yaP.pose({ eyes: blink(t), mouth: 0.5, smile: true, aL: [1.4, 0.4], look: [-0.5, 0.3] });
  place(E.va, -0.45, HULL.deck, 0.15, 0.2);
  E.vaP.pose({ eyes: blink(t, 1), mouth: 0.7, smile: true, aL: [0.3, 2.2], aR: [0.3, 2.2] });
  cam([0.05, 0.05, 6.5], [0.05, -0.1, 0], 40);
  ov(ctx => {
    const a = scr(wpos(I.bunks, [0.3, 0.55, 0.2]));
    callout(ctx, 'КОЙКИ', a[0], a[1], 230, 260, t - tb, 'white', 26);
    const b = scr(wpos(I.galley, [0, 0.6, 0]));
    callout(ctx, 'КАМБУЗ', b[0], b[1], 520, 260, t - tg, 'orange', 26);
    const c = scr(wpos(I.water, [0.15, 0.55, 0]));
    callout(ctx, 'ВОДА', c[0], c[1], 160, 380, t - tw, 'cyan', 26);
  });
}
// 42. Поздравляю, ты построил настоящую подводную лодку
function scFinal(f) {
  const t = f.t;
  envDeep(t, 25, { far: 30 });
  E.sub.position.set(0, Math.sin(t * 1.1) * 0.05, 0);
  E.sub.rotation.z = Math.sin(t * 0.9) * 0.02;
  hull({ inside: true, port: true, lamp: true, beam: 0.8, sonar: true, prop: true, spin: t * 20, peri: 1, lampI: 6, motor: true, batts: true, co2: true, bunks: true, galley: true, water: true, toilet: true, console: true });
  place(E.va, 1.72, HULL.deck, 0.02, Math.PI / 2);
  E.vaP.pose({ aL: [0.4, 2.6 + Math.sin(t * 12) * 0.3], aR: [0.2, 0.2], eyes: blink(t), mouth: 0.8, smile: true, lean: [0.2, 0] });
  bubbles(t, f.t0 - 2, f.t1 + 1, tb => [-2.75, 0, 0], { rate: 20, rise: 0.4, vx: -2, spread: 0.3, life: 1.6, seed: 61 });
  for (let i = 0; i < 30; i++) {
    const a = t * 0.6 + i / 30 * Math.PI * 2;
    E.fishSchool.add(Math.cos(a) * 4.5, 1.8 + Math.sin(a * 2) * 0.4 + hash(i) * 0.6, Math.sin(a) * 3 - 1.5, 1, 0, -a, 0);
  }
  confetti(t, T.final + 0.15, [0.3, 1.4, 0.5], { n: 180, g: 1.2, sp: 1.6, life: 3.6 });
  snowScroll(t * 0.05);
  sunAt(0, 0, 0);
  camOrbit(f.k, 1.05, 0.35, 9.6, 1.4, [0.1, 0.1, 0]);
  ov(ctx => {
    const p = scr(V(0, 1.2, 0.8));
    callout(ctx, 'ПОДЛОДКА 2.0', p[0], p[1], 360, 230, t - at('настоящую'), 'orange', 34);
  });
}
// 43. А Ваня уже строит ракету. Из той самой бочки
function scRocket(f) {
  const t = f.t;
  envSky(t);
  const base = V(0, 0.45, -20.3);
  const tl = at('бочки') + 0.25;
  const lift = t > tl ? (t - tl) ** 2 * 2.2 : 0;
  E.sub.position.set(base.x, base.y + 0.72 + lift, base.z);
  E.sub.rotation.set(0, 0, lift > 0 ? Math.sin(t * 30) * 0.02 : 0);
  barrel({ crush: 0.55 });
  E.rocket.visible = true;
  moveTo(E.rocket, E.sub);
  E.rocket.position.set(0, 0.1, 0);
  E.rocket.scale.set(0.75, 0.9, 0.75);
  const climb = t > at('из той') + 0.6;
  if (!climb) {
    place(E.va, 0.95, 0, 0.35, -Math.PI / 2 + 0.3, scene);
    E.va.position.add(V(base.x, base.y, base.z));
    const hm = Math.max(0, Math.sin((t - f.t0) * 9));
    E.vaP.pose({ aR: [1.6 + hm * 0.9, 0.2], aL: [1.0, 0.3], eyes: 0.8, mouth: 0.4, brow: -0.5, lean: [0.2, 0] });
    attach(E.hammer, E.vaP.armR, [0, -0.36, 0.05], [Math.PI / 2, 0, 0], 1.2);
  } else {
    const k = ease(win(t, at('из той') + 0.6, tl - 0.1));
    place(E.va, 0.66, BY + Math.sin(k * Math.PI) * 0.4, 0.1, -Math.PI / 2 + 0.4);
    E.vaP.pose({ aL: [1.4, 0.5], aR: [1.4, 0.5], lL: 0.5 + Math.sin(t * 20) * 0.3, lR: -0.3 - Math.sin(t * 20) * 0.3, eyes: 1.25, mouth: 0.9, smile: true });
  }
  place(E.ya, -1.4, 0, 0.9, 0.5, scene);
  E.ya.position.add(V(base.x, base.y, base.z));
  E.yaP.pose({ aL: [2.4, 0.9], aR: [0.2, 0.2], eyes: 0.4, mouth: 0.15, brow: -0.7, tilt: [0.25, 0] });
  // дым и пламя
  if (t > tl - 0.5) {
    for (let i = 0; i < 110; i++) {
      const tb = tl - 0.5 + i * 0.02, age = t - tb;
      if (age < 0 || age > 2) continue;
      const by = base.y + 0.72 + (tb > tl ? (tb - tl) ** 2 * 2.2 : 0) - 0.9;
      const a = hash(i * 3) * Math.PI * 2, v = 0.6 + hash(i * 5) * 1.2;
      E.smoke.add(base.x + Math.cos(a) * v * age, Math.max(base.y + 0.1, by - age * 0.5) + age * 0.4, base.z + Math.sin(a) * v * age, 0.4 + age * 0.8);
    }
  }
  sparks(t, tl - 0.6, tl + 1.5, () => V(base.x, base.y + 0.72 + lift - 0.85, base.z), { sx: 0.5 });
  if (lift > 0) { E.fx.position.set(base.x, base.y + lift, base.z + 1); E.fx.intensity = 8; E.fx.color.set('#FFB040'); }
  sunAt(base.x, base.y, base.z);
  const lk = clamp(lift / 6);
  cam([base.x + 2.6, base.y + 1.6 + lk * 2, base.z + 5.6], [base.x, base.y + 1.2 + lift * 0.6, base.z], 40);
  ov(ctx => {
    for (let i = 0; i < 3; i++) {
      const tt = f.t0 + 0.3 + i * 0.7;
      if (!climb && t > tt && t < tt + 0.5) { const p = scr(wpos(E.vaP.armR, [0, -0.5, 0])); popWord(ctx, 'ТУК!', p[0] + 70, p[1] - 80 - i * 20, t - tt, 44, COL.WHITE, COL.OUT, 0.12, clamp((tt + 0.5 - t) * 4)); }
    }
    const p = scr(wpos(E.sub, [0.45, -0.2, 0.5]));
    callout(ctx, 'ТА САМАЯ БОЧКА', p[0], p[1], 470, 300, t - at('той самой'), 'orange', 26);
    if (lift > 0) popWord(ctx, 'ПОЕХАЛИ!', 360, 230, t - tl, 64, COL.YEL, COL.OUT, -0.08);
  });
}

// --------------------------------------------------------------------------- //
const L = [
  [0, scJump], [at('поздравляю') - 0.12, scCongrats], [at('а ваня запрыгнул'), scVanya], [at('но бочка'), scFloat],
  [at('а утки'), scDucks], [at('поэтому ты ставишь по'), scTanks], [at('открываешь'), scFill], [at('чтобы всплыть'), scBlow],
  [at('продувает'), scPump], [at('но каждые'), scDepth], [at('на ста'), scKg], [at('и бочку'), scCrush],
  [at('поэтому ты делаешь'), scSteel], [at('так давление'), scRound], [at('это прочный'), scStrong], [at('но внутри'), scDark],
  [at('поэтому ты врезаешь'), scPorthole], [at('ваня тут'), scNose], [at('но уже'), scDark2], [at('поэтому ты ставишь прожектор'), scLight],
  [at('а на свет'), scAngler], [at('и ваня делает'), scSelfie], [at('но прожектор'), scCrash], [at('а ваня в'), scGlass],
  [at('поэтому ты ставишь сонар'), scSonar], [at('в воде'), scSpeed], [at('а ваня решил'), scShout], [at('но вы дышите'), scCO2],
  [at('через пару'), scSleepy], [at('поэтому ты ставишь регенеративные'), scRegen], [at('но лодка стоит'), scStill],
  [at('первые'), scHistory], [at('крутит'), scCrank], [at('поэтому ты ставишь гребной'), scMotor], [at('но тебе'), scBlind],
  [at('поэтому ты поднимаешь'), scPeriscope], [at('ваня смотрит'), scGull], [at('осталось'), scToilet], [at('в тысяча'), scHist1945],
  [at('ваня смыл'), scFlush], [at('добавь'), scItems], [at('и поздравляю'), scFinal], [at('а ваня уже строит'), scRocket],
];
export const SCENES = L.map(([t0, fn], i) => [t0, i + 1 < L.length ? L[i + 1][0] : TOTAL + 1, fn]);
export function runScene(t) {
  for (const [t0, t1, fn] of SCENES) if (t >= t0 && t < t1) { fn(new F(t, t0, t1)); return fn.name; }
  return '';
}

// --------------------------------------------------------------------------- //
// Тряска и вспышки
// --------------------------------------------------------------------------- //
export const SHAKES = [[T.splash1, 6, 0.5], [T.vland, 7, 0.5], [T.crush, 14, 0.9], [T.can, 5, 0.3], [T.crash, 18, 1.0], [T.glass, 10, 0.6],
  [T.whales, 4, 1.5], [T.batts + 0.6, 5, 0.8], [T.flush + 0.25, 8, 1.0], [at('бочки') + 0.25, 10, 1.4]];
export const FLASHES = [[T.crash, '#FFFFFF', 0.3], [at('бочки') + 0.25, '#FFD27A', 0.5]];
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
  for (const k of [0.15, 0.6, 1.05]) sfx(k * T.hop / 1.2, 'thud', 0.35);
  sfx(T.hop, 'whoosh', 0.5);
  sfx(T.splash1, 'splash', 1.0);
  sfx(T.congr + 0.1, 'party', 0.8);
  sfx(T.vjump - 0.1, 'steps', 0.6);
  sfx(T.vjump + 0.45, 'whoosh_up', 0.5);
  sfx(T.vland, 'splash', 0.9);
  sfx(at('не тонет'), 'boing', 0.5);
  sfx(at('воздух'), 'blip', 0.4);
  sfx(at('как поплавок') - 0.2, 'pop', 0.6);
  sfx(at('а утки') + 0.6, 'quack', 0.8);
  sfx(at('что ваня') + 0.1, 'peck', 0.7);
  sfx(at('хлеб') + 0.1, 'quack', 0.6);
  sfx(T.tanks, 'clank', 0.6);
  sfx(T.tanks + 0.3, 'clank', 0.6);
  sfx(T.valves + 0.1, 'hiss', 0.7);
  sfx(T.fill, 'gurgle', 0.7);
  sfx(T.sink - 0.2, 'thud', 0.6);
  sfx(T.sink + 0.4, 'dive', 0.8);
  sfx(T.blow, 'bubbles', 0.8);
  sfx(T.pump + 0.1, 'pump', 0.9);
  sfx(at('но каждые'), 'deep', 0.6);
  for (let d = 10; d < 92; d += 10) {
    // тик на каждые 10 метров
    const tt = at('но каждые') + (d - 8) / 84 * (at('на ста') - at('но каждые'));
    sfx(tt, 'blip', 0.25);
  }
  sfx(at('десять килограммов') + 0.05, 'thud', 0.9);
  sfx(at('на каждый'), 'creak', 0.8);
  sfx(T.crush, 'crunch', 1.0);
  sfx(T.crush + 0.05, 'boom', 0.5);
  sfx(T.can, 'cancrush', 0.8);
  sfx(T.can + 0.6, 'bubbles', 0.4);
  sfx(T.steel + 0.1, 'whoosh', 0.5);
  sfx(T.steel + 0.35, 'clank', 0.8);
  sfx(T.steel + 0.75, 'weld', 0.7);
  sfx(at('толстой') - 0.1, 'rivets', 0.6);
  sfx(at('и обязательно'), 'clank', 0.6);
  sfx(at('обязательно') + 0.1, 'clank', 0.5);
  sfx(T.round, 'whoosh', 0.4);
  sfx(T.strong + 0.55, 'dong', 0.9);
  sfx(T.dark + 0.1, 'click', 0.6);
  sfx(T.port, 'weld', 0.8);
  sfx(at('иллюминатор'), 'pop', 0.7);
  sfx(at('иллюминатор') + 0.2, 'clank', 0.4);
  sfx(at('толстого стекла'), 'ding', 0.4);
  sfx(T.nose + 0.1, 'squeak', 0.8);
  sfx(at('но уже'), 'deep', 0.5);
  sfx(at('ставишь', 55), 'pop', 0.6);
  sfx(T.lightOn + 0.1, 'switch', 0.9);
  sfx(T.angler, 'eerie', 0.7);
  sfx(at('фонариком'), 'ding', 0.4);
  sfx(T.selfie, 'shutter', 0.9);
  sfx(T.crash, 'boom', 1.0);
  sfx(T.crash + 0.05, 'clank', 0.7);
  sfx(T.glass - 0.3, 'whoosh', 0.5);
  sfx(T.glass, 'glass', 0.9);
  sfx(T.glass + 0.1, 'thud', 0.7);
  sfx(T.sonar - 0.2, 'pop', 0.6);
  sfx(T.ping + 0.1, 'ping', 0.9);
  sfx(T.echo - 0.55, 'ping_echo', 0.6);
  sfx(at('в воде'), 'whoosh', 0.3);
  for (let i = 0; i < 6; i++) sfx(at('в воде') + 0.2 + i * 0.62, 'blip', 0.15);
  sfx(at('четыре'), 'ding', 0.5);
  sfx(T.shout + 0.0, 'shout', 0.8);
  sfx(T.whales - 0.1, 'whale', 1.0);
  sfx(T.whales + 0.5, 'whale2', 0.8);
  sfx(at('но вы дышите'), 'breath', 0.5);
  sfx(at('через пару'), 'tick', 0.6);
  sfx(at('клонит'), 'yawn', 0.6);
  sfx(at('храпит') - 0.4, 'snore', 0.9);
  for (let i = 0; i < 3; i++) sfx(T.regen - 0.4 + i * 0.22, 'pop', 0.5);
  sfx(T.absorb, 'suck', 0.7);
  sfx(T.oxy, 'bubbles', 0.6);
  sfx(at('кислород') + 0.1, 'boing', 0.5);
  sfx(at('стоит') + 0.2, 'cricket', 0.6);
  sfx(at('первые'), 'projector', 0.5);
  sfx(at('крутил'), 'crank', 0.6);
  sfx(at('крутит'), 'crank_fast', 0.8);
  sfx(T.prop - 0.15, 'pop', 0.4);
  sfx(T.prop - 0.2, 'clank', 0.4);
  sfx(T.motor - 0.2, 'clank', 0.5);
  for (let i = 0; i < 4; i++) sfx(T.batts - 0.2 + i * 0.12, 'blip', 0.35);
  sfx(T.batts + 0.6, 'motor', 0.7);
  sfx(at('видно', 104) + 0.1, 'blip', 0.4);
  sfx(T.peri + 0.2, 'servo', 0.7);
  sfx(at('два зеркала') - 0.2, 'whoosh', 0.4);
  sfx(at('сорок пять'), 'ding', 0.4);
  sfx(T.gull - 0.1, 'waves', 0.6);
  sfx(at('чайка') - 0.05, 'squawk', 0.9);
  sfx(at('осталось') + 0.3, 'sparkle', 0.7);
  sfx(at('в тысяча'), 'projector', 0.6);
  sfx(at('тысяча') - 0.05, 'stamp', 0.8);
  sfx(at('погибла') - 0.3, 'sad', 0.6);
  sfx(T.flush + 0.25, 'flush', 0.8);
  sfx(T.flush + 0.3, 'alarm', 0.4);
  sfx(at('койки') - 0.15, 'pop', 0.6);
  sfx(at('камбуз') - 0.15, 'pop', 0.6);
  sfx(at('запас') - 0.15, 'pop', 0.6);
  sfx(T.final + 0.15, 'party', 0.9);
  for (let i = 0; i < 3; i++) sfx(at('а ваня уже строит') + 0.3 + i * 0.7, 'hammer', 0.6);
  sfx(at('бочки') - 0.3, 'fuse', 0.7);
  sfx(at('бочки') + 0.25, 'launch', 1.0);
}
