// Движок серии «Ваня строит подводную лодку»: low-poly 3D на three.js + 2D-оверлей (субтитры, выноски).
// Всё детерминировано по времени t: любой кадр можно отрендерить независимо от остальных.
import * as THREE from 'three';

export { THREE };
export const W = 1080, H = 1920;          // итоговый кадр
export const LW = 720, LH = 1280;         // логические координаты оверлея (как в 2D-серии)

// --------------------------------------------------------------------------- //
// Математика
// --------------------------------------------------------------------------- //
export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, k) => a + (b - a) * k;
export const ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
export const easeOut = k => { k = clamp(k); return 1 - (1 - k) ** 3; };
export const easeIn = k => { k = clamp(k); return k * k * k; };
export const backOut = k => { k = clamp(k); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * (k - 1) ** 3 + c1 * (k - 1) ** 2; };
export const elastic = k => { k = clamp(k); if (k === 0 || k === 1) return k; return 2 ** (-10 * k) * Math.sin((k * 10 - 0.75) * (2 * Math.PI) / 3) + 1; };
export const hash = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const vlerp = (a, b, k) => V(lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k));
export const win = (t, a, b) => clamp((t - a) / (b - a));     // 0..1 в окне [a, b]
export const hump = (t, a, b) => { const k = win(t, a, b); return Math.sin(Math.PI * k); };

// --------------------------------------------------------------------------- //
// Материалы
// --------------------------------------------------------------------------- //
export const CUT = new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e6);   // разрез: оставляет z < constant
const _mats = new Map();
export function mat(color, o = {}, key = '') {
  const k = color + key + JSON.stringify(o);
  if (!_mats.has(k)) _mats.set(k, new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.78, metalness: 0.0, ...o }));
  return _mats.get(k);
}
export function cmat(color, o = {}) {      // материал, который режется плоскостью разреза
  const k = 'CUT' + color + JSON.stringify(o);
  if (!_mats.has(k)) _mats.set(k, new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.6, metalness: 0.0, side: THREE.DoubleSide, clippingPlanes: [CUT], clipShadows: true, ...o }));
  return _mats.get(k);
}
export function own(color, o = {}) {        // отдельный материал (для анимации прозрачности/свечения)
  return new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.7, ...o });
}
export function M(geo, material, x = 0, y = 0, z = 0, parent = null, shadow = true) {
  const m = new THREE.Mesh(geo, material);
  m.position.set(x, y, z);
  m.castShadow = shadow;
  m.receiveShadow = true;
  if (parent) parent.add(m);
  return m;
}
export function G(parent = null, x = 0, y = 0, z = 0) {
  const g = new THREE.Group();
  g.position.set(x, y, z);
  if (parent) parent.add(g);
  return g;
}
const ico = (r, d = 1) => new THREE.IcosahedronGeometry(r, d);
const sph = (r, w = 10, h = 7) => new THREE.SphereGeometry(r, w, h);
const cyl = (rt, rb, h, s = 10) => new THREE.CylinderGeometry(rt, rb, h, s);
const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
const tor = (r, t, rs = 5, ts = 16) => new THREE.TorusGeometry(r, t, rs, ts);
const cone = (r, h, s = 8) => new THREE.ConeGeometry(r, h, s);

// --------------------------------------------------------------------------- //
// Реестр объектов: каждый кадр всё прячется и возвращается в исходное положение
// --------------------------------------------------------------------------- //
const REG = [];
export function reg(obj, parent) {
  obj.userData.base = { p: obj.position.clone(), r: obj.rotation.clone(), s: obj.scale.clone(), parent };
  REG.push(obj);
  if (parent && obj.parent !== parent) parent.add(obj);
  return obj;
}
export function resetAll() {
  for (const o of REG) {
    const b = o.userData.base;
    if (o.parent !== b.parent) { if (o.parent) o.parent.remove(o); b.parent.add(o); }
    o.visible = false;
    o.position.copy(b.p);
    o.rotation.copy(b.r);
    o.scale.copy(b.s);
  }
}
export function show(...objs) { for (const o of objs) o.visible = true; }
export function moveTo(obj, parent) { if (obj.parent !== parent) { obj.parent && obj.parent.remove(obj); parent.add(obj); } }

// --------------------------------------------------------------------------- //
// Персонажи (чиби): Ваня — красная ушанка и зелёный костюм; «ты» — жёлтая каска и синий комбинезон
// --------------------------------------------------------------------------- //
const SKIN = '#F4C7A1';
export function makeChar(kind) {
  const V_ = kind === 'vanya';
  const C = V_ ? { suit: '#2E9F55', pants: '#2A8A4A', shoe: '#2A2A32', trim: '#FFFFFF' }
    : { suit: '#3A6FD0', pants: '#2D56A8', shoe: '#6B4226', trim: '#FFC72C' };
  const root = new THREE.Group();
  const P = { root };
  const hips = G(root, 0, 0.36, 0);
  P.hips = hips;
  // ноги
  for (const s of [1, -1]) {
    const leg = G(root, s * 0.11, 0.36, 0);
    M(cyl(0.085, 0.075, 0.3, 7), mat(C.pants), 0, -0.15, 0, leg);
    M(box(0.15, 0.09, 0.24), mat(C.shoe), 0, -0.32, 0.04, leg);
    P[s > 0 ? 'legL' : 'legR'] = leg;
  }
  // туловище
  M(cyl(0.2, 0.25, 0.44, 8), mat(C.suit), 0, 0.2, 0, hips);
  M(box(0.03, 0.4, 0.03), mat(C.trim), 0, 0.2, 0.235, hips);              // молния / пуговицы
  if (!V_) {                                                              // лямки комбинезона
    for (const s of [1, -1]) M(box(0.05, 0.3, 0.02), mat('#FFC72C'), s * 0.11, 0.27, 0.21, hips).rotation.x = -0.18;
  }
  // руки
  for (const s of [1, -1]) {
    const arm = G(hips, s * 0.25, 0.38, 0);
    M(cyl(0.065, 0.06, 0.34, 6), mat(C.suit), 0, -0.17, 0, arm);
    if (V_) M(cyl(0.068, 0.068, 0.05, 6), mat('#FFFFFF'), 0, -0.25, 0, arm);  // полоски на рукавах
    M(ico(0.08, 0), mat(SKIN), 0, -0.36, 0, arm);
    P[s > 0 ? 'armL' : 'armR'] = arm;
  }
  // голова
  const neck = G(hips, 0, 0.46, 0);
  P.neck = neck;
  const head = G(neck, 0, 0.3, 0);
  P.head = head;
  M(ico(0.34, 1), mat(SKIN), 0, 0, 0, head);
  // глаза
  P.eyes = [];
  P.pupils = [];
  for (const s of [1, -1]) {
    const eg = G(head, s * 0.12, 0.04, 0.27);
    const w = M(sph(0.085, 10, 8), mat('#FFFFFF', { roughness: 0.3 }), 0, 0, 0, eg, false);
    w.scale.z = 0.6;
    const p = M(sph(0.045, 8, 6), mat('#1B1B24', { roughness: 0.2 }), 0, 0, 0.045, eg, false);
    P.eyes.push(eg);
    P.pupils.push(p);
  }
  P.brows = [];
  for (const s of [1, -1]) {
    const b = M(box(0.12, 0.028, 0.03), mat(V_ ? '#7A4A26' : '#4A3020'), s * 0.12, 0.165, 0.3, head, false);
    P.brows.push(b);
  }
  M(ico(0.058, 0), mat(V_ ? '#F08C7C' : '#E8A888'), 0, -0.04, 0.335, head, false);   // нос
  const mouth = G(head, 0, -0.155, 0.29);
  P.mouthM = M(sph(0.07, 10, 6), mat('#5C1A22', { roughness: 0.4 }), 0, 0, 0, mouth, false);
  P.mouth = mouth;
  for (const s of [1, -1]) {
    const c = M(sph(0.055, 8, 6), mat('#F59A9A', { roughness: 0.9 }), s * 0.205, -0.075, 0.25, head, false);
    c.scale.z = 0.4;
  }
  // шапка
  const hat = G(head, 0, 0, 0);
  P.hat = hat;
  if (V_) {
    M(cyl(0.31, 0.36, 0.2, 9), mat('#D7362B'), 0, 0.27, 0, hat);
    M(cyl(0.38, 0.38, 0.11, 9), mat('#E8D8BA'), 0, 0.16, 0.0, hat);
    for (const s of [1, -1]) {
      const f = M(box(0.08, 0.27, 0.22), mat('#E8D8BA'), s * 0.35, 0.01, -0.02, hat);
      f.rotation.z = s * 0.12;
    }
    M(box(0.42, 0.1, 0.06), mat('#E8D8BA'), 0, 0.26, 0.33, hat).rotation.x = -0.35;
    M(ico(0.045, 0), mat('#FFD23F', { emissive: '#553300' }), 0, 0.26, 0.37, hat, false);   // звёздочка-кокарда
  } else {
    const d = new THREE.SphereGeometry(0.37, 12, 6, 0, Math.PI * 2, 0, Math.PI / 2);
    M(d, mat('#FFC72C', { roughness: 0.4 }), 0, 0.12, 0, hat);
    M(cyl(0.45, 0.45, 0.035, 14), mat('#FFC72C', { roughness: 0.4 }), 0, 0.12, 0.03, hat);
    M(box(0.08, 0.06, 0.62), mat('#F0B020'), 0, 0.47, 0, hat);
    M(cyl(0.06, 0.06, 0.04, 10), mat('#FFFFFF', { emissive: '#666644' }), 0, 0.32, 0.3, hat).rotation.x = 1.2;
  }
  root.userData.P = P;
  root.userData.kind = kind;
  P.pose = p => pose(P, p || {});
  pose(P, {});
  return root;
}

// p: {aL:[вперёд, вбок], aR, lL, lR, lean:[x,z], tilt:[x,z], turn, bob, mouth, eyes, look:[x,y], brow, sq, hat}
export function pose(P, p) {
  const aL = p.aL || [0, 0.12], aR = p.aR || [0, 0.12];
  P.armL.rotation.set(-aL[0], 0, aL[1]);
  P.armR.rotation.set(-aR[0], 0, -aR[1]);
  P.legL.rotation.set(-(p.lL || 0), 0, 0);
  P.legR.rotation.set(-(p.lR || 0), 0, 0);
  const lean = p.lean || [0, 0];
  P.hips.rotation.set(lean[0], 0, lean[1]);
  P.hips.position.y = 0.36 + (p.bob || 0);
  const tilt = p.tilt || [0, 0];
  P.neck.rotation.set(tilt[0], p.turn || 0, tilt[1]);
  const sq = p.sq ?? 1;
  P.root.scale.set(1 / Math.sqrt(sq), sq, 1 / Math.sqrt(sq));
  const m = p.mouth ?? 0.15;
  P.mouth.scale.set(p.smile ? 1.3 : 1.0, 0.18 + m * 0.9, 1);
  const e = clamp(p.eyes ?? 1, 0.06, 1.4);
  for (const eg of P.eyes) eg.scale.set(e > 1 ? e : 1, e, 1);
  const lk = p.look || [0, 0];
  for (const pu of P.pupils) pu.position.set(lk[0] * 0.035, lk[1] * 0.03, 0.045);
  const br = p.brow || 0;
  P.brows[0].rotation.z = -br * 0.35;
  P.brows[1].rotation.z = br * 0.35;
  P.brows[0].position.y = P.brows[1].position.y = 0.165 + Math.abs(br) * 0.02 * (br > 0 ? 1 : -0.5);
  P.hat.position.y = p.hat || 0;
}
export const blink = (t, seed = 0) => { const ph = (t + seed * 1.37) % 3.1; return ph < 0.12 ? Math.abs(ph - 0.06) / 0.06 : 1; };
export function walk(t, speed = 7, amp = 0.6) {
  const s = Math.sin(t * speed);
  return { lL: s * amp, lR: -s * amp, aL: [-s * amp * 0.8, 0.15], aR: [s * amp * 0.8, 0.15], bob: Math.abs(Math.cos(t * speed)) * 0.04 };
}

// --------------------------------------------------------------------------- //
// Бочка (сминаемая)
// --------------------------------------------------------------------------- //
function staveColors(geo, a, b, n) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  const pos = g.attributes.position;
  const col = new Float32Array(pos.count * 3);
  const ca = new THREE.Color(a), cb = new THREE.Color(b);
  for (let i = 0; i < pos.count; i += 3) {
    const x = (pos.getX(i) + pos.getX(i + 1) + pos.getX(i + 2)) / 3, z = (pos.getZ(i) + pos.getZ(i + 1) + pos.getZ(i + 2)) / 3;
    const seg = Math.floor(((Math.atan2(z, x) + Math.PI) / (2 * Math.PI)) * n + 0.5) % n;
    const c = seg % 2 ? ca : cb;
    for (let j = 0; j < 3; j++) col.set([c.r, c.g, c.b], (i + j) * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}
export function makeBarrel() {
  const g = new THREE.Group();
  const N = 10, SEG = 14;
  const prof = [];
  for (let i = 0; i <= N; i++) {
    const y = -0.75 + 1.5 * i / N;
    prof.push(new THREE.Vector2(0.58 + 0.1 * Math.sin(Math.PI * i / N), y));
  }
  const parts = [];
  const body = staveColors(new THREE.LatheGeometry(prof, SEG), '#B8743C', '#A5652F', SEG);
  parts.push(M(body, cmat('#FFFFFF', { vertexColors: true, roughness: 0.85 }), 0, 0, 0, g));
  const bottom = new THREE.CircleGeometry(0.585, SEG).rotateX(Math.PI / 2).translate(0, -0.74, 0);
  parts.push(M(bottom, cmat('#8E5A2C'), 0, 0, 0, g));
  for (const y of [-0.55, -0.2, 0.2, 0.55]) {
    const r = 0.58 + 0.1 * Math.sin(Math.PI * (y + 0.75) / 1.5) + 0.012;
    const h = tor(r, 0.028, 4, SEG).rotateX(Math.PI / 2).translate(0, y, 0);
    parts.push(M(h, cmat('#4A4E58', { metalness: 0.4, roughness: 0.5 }), 0, 0, 0, g));
  }
  for (const p of parts) p.userData.orig = p.geometry.attributes.position.array.slice();
  g.userData.parts = parts;
  g.userData.crush = -1;
  // крышка-люк
  const lid = G(g, 0, 0.76, 0);
  M(cyl(0.6, 0.6, 0.05, SEG), cmat('#8E5A2C'), 0, 0, 0, lid);
  M(tor(0.12, 0.025, 4, 10), mat('#4A4E58', { metalness: 0.5 }), 0, 0.06, 0, lid).rotation.x = Math.PI / 2;
  g.userData.lid = lid;
  return g;
}
export function crushBarrel(g, k) {
  if (Math.abs(g.userData.crush - k) < 1e-4) return;
  g.userData.crush = k;
  for (const p of g.userData.parts) {
    const o = p.userData.orig, a = p.geometry.attributes.position;
    for (let i = 0; i < a.count; i++) {
      let x = o[i * 3], y = o[i * 3 + 1], z = o[i * 3 + 2];
      if (k > 0) {
        const ang = Math.atan2(z, x) + k * 0.25 * y;
        const r = Math.hypot(x, z);
        const dent = 0.55 + 0.45 * Math.sin(3 * ang + 1.3) * Math.cos(2.3 * y) + 0.25 * Math.sin(5 * ang + y * 4);
        const rr = r * (1 - k * 0.5 * clamp(dent, 0, 1.3));
        x = Math.cos(ang) * rr; z = Math.sin(ang) * rr;
        y = y * (1 - 0.3 * k) + k * 0.06 * Math.sin(4 * ang);
      }
      a.setXYZ(i, x, y, z);
    }
    a.needsUpdate = true;
    p.geometry.computeVertexNormals();
  }
}
// вертикальные балластные цистерны для бочки
export function makeBarrelTanks() {
  const g = new THREE.Group();
  const fills = [];
  for (const s of [1, -1]) {
    const t = G(g, s * 0.9, -0.05, 0);
    const shell = M(new THREE.CapsuleGeometry(0.22, 0.85, 4, 12), own('#D8F0FA', { transparent: true, opacity: 0.42, roughness: 0.1, depthWrite: false }), 0, 0, 0, t, false);
    shell.renderOrder = 2;
    const w = M(cyl(0.19, 0.19, 1, 12).translate(0, 0.5, 0), mat('#2F7FCB', { roughness: 0.2, emissive: '#0A2A55' }), 0, -0.52, 0, t, false);
    fills.push(w);
    M(cyl(0.12, 0.12, 0.06, 10), mat('#5A5F6A', { metalness: 0.5 }), 0, 0.68, 0, t);
    const valve = G(t, 0, 0.74, 0);
    M(tor(0.09, 0.022, 4, 10), mat('#E03A2F'), 0, 0.04, 0, valve).rotation.x = Math.PI / 2;
    M(cyl(0.02, 0.02, 0.08, 6), mat('#5A5F6A'), 0, 0, 0, valve);
    for (const y of [0.3, -0.3]) M(box(0.3, 0.06, 0.08), mat('#4A4E58', { metalness: 0.4 }), -s * 0.2, y, 0, t);
    t.userData.valve = valve;
  }
  g.userData.fills = fills;
  return g;
}

// --------------------------------------------------------------------------- //
// Прочный корпус (ось — X, нос в +X): токарный профиль с отверстием под иллюминатор
// --------------------------------------------------------------------------- //
function hullProfile(R, L, rh) {
  const pts = [];
  const ph0 = Math.asin(rh / R);
  for (let i = 0; i <= 6; i++) {
    const ph = ph0 + (Math.PI / 2 - ph0) * i / 6;
    pts.push(new THREE.Vector2(R * Math.sin(ph), L + R * Math.cos(ph)));
  }
  for (let i = 1; i <= 3; i++) pts.push(new THREE.Vector2(R, L - 2 * L * i / 3));
  for (let i = 1; i <= 6; i++) {
    const ph = Math.PI / 2 + Math.PI / 2 * i / 6;
    pts.push(new THREE.Vector2(Math.max(R * Math.sin(ph), 0.0001), -L + R * Math.cos(ph)));
  }
  return pts;
}
export const HULL = { R: 1.15, L: 1.25, deck: -0.9 };
export function makeHull() {
  const g = new THREE.Group();
  const S = {};
  const outer = new THREE.LatheGeometry(hullProfile(1.15, 1.25, 0.42), 18).rotateZ(-Math.PI / 2);
  const inner = new THREE.LatheGeometry(hullProfile(1.07, 1.25, 0.42), 18).rotateZ(-Math.PI / 2);
  S.outer = M(outer, cmat('#8FA3AE', { metalness: 0.35, roughness: 0.45, side: THREE.FrontSide }), 0, 0, 0, g);
  S.inner = M(inner, cmat('#E8DCC3', { side: THREE.BackSide, roughness: 0.9 }), 0, 0, 0, g, false);
  S.inner.receiveShadow = true;
  // торец разреза (толщина стали)
  S.bands = G(g);
  for (const x of [-0.75, 0.75]) M(tor(1.165, 0.05, 4, 22), cmat('#FF7A2F', { roughness: 0.5 }), x, 0, 0, S.bands).rotation.y = Math.PI / 2;
  // заклёпки
  const rv = new THREE.InstancedMesh(ico(0.035, 0), cmat('#6E808B', { metalness: 0.5 }), 120);
  let n = 0;
  const m4 = new THREE.Matrix4();
  for (const x of [-1.25, -0.25, 0.25, 1.25]) for (let i = 0; i < 26; i++) {
    const a = i / 26 * Math.PI * 2;
    m4.makeTranslation(x, Math.cos(a) * 1.16, Math.sin(a) * 1.16);
    rv.setMatrixAt(n++, m4);
  }
  rv.count = n;
  rv.castShadow = true;
  g.add(rv);
  S.rivets = rv;
  // рубка + люк
  S.tower = G(g, 0.15, 1.0, 0);
  const tw = M(cyl(0.42, 0.5, 0.55, 10), cmat('#8FA3AE', { metalness: 0.35, roughness: 0.45 }), 0, 0.22, 0, S.tower);
  tw.scale.z = 0.62;
  M(cyl(0.3, 0.3, 0.06, 10), cmat('#FF7A2F'), 0, 0.52, 0, S.tower).scale.z = 0.7;
  M(tor(0.16, 0.03, 4, 10), mat('#4A4E58', { metalness: 0.5 }), 0, 0.57, 0, S.tower).rotation.x = Math.PI / 2;
  // пол и интерьер
  S.deck = M(box(4.1, 0.08, 1.3), cmat('#B88A57'), 0, HULL.deck - 0.04, -0.05, g);
  // балластные цистерны вдоль бортов
  S.tankB = M(new THREE.CapsuleGeometry(0.34, 2.0, 4, 12).rotateZ(Math.PI / 2), cmat('#5D6E78', { metalness: 0.3 }), -0.1, -0.78, -1.12, g);
  S.tankF = M(new THREE.CapsuleGeometry(0.34, 2.0, 4, 12).rotateZ(Math.PI / 2), cmat('#5D6E78', { metalness: 0.3 }), -0.1, -0.78, 1.12, g);
  // иллюминатор (нос)
  S.porthole = G(g, 2.3, 0, 0);
  M(tor(0.44, 0.08, 6, 18), mat('#C8A04A', { metalness: 0.6, roughness: 0.35 }), 0, 0, 0, S.porthole).rotation.y = Math.PI / 2;
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2;
    M(ico(0.03, 0), mat('#8A6A2A', { metalness: 0.6 }), 0.07, Math.cos(a) * 0.44, Math.sin(a) * 0.44, S.porthole, false);
  }
  S.glassM = own('#BFEFFF', { transparent: true, opacity: 0.15, roughness: 0.05, metalness: 0.1, depthWrite: false, emissive: '#1A4A5A' });
  S.glass = M(new THREE.CircleGeometry(0.43, 18).rotateY(Math.PI / 2), S.glassM, 0.02, 0, 0, S.porthole, false);
  S.glass.renderOrder = 3;
  S.plug = M(new THREE.SphereGeometry(0.44, 16, 6, 0, Math.PI * 2, 0, Math.PI / 2).rotateZ(-Math.PI / 2).scale(0.22, 1, 1), cmat('#8FA3AE', { metalness: 0.35, roughness: 0.45 }), 0.03, 0, 0, g);
  S.plug.position.x = 2.29;
  // прожектор
  S.lamp = G(g, 1.55, 0.92, 0);
  M(cyl(0.05, 0.05, 0.3, 6), mat('#4A4E58'), 0, -0.12, 0, S.lamp);
  const hs = G(S.lamp, 0, 0.08, 0);
  M(cyl(0.17, 0.12, 0.32, 10).rotateZ(-Math.PI / 2), mat('#3A3F48', { metalness: 0.5, roughness: 0.4 }), 0, 0, 0, hs);
  S.lensM = own('#FFF6C8', { emissive: '#000000', roughness: 0.2 });
  M(new THREE.CircleGeometry(0.16, 12).rotateY(Math.PI / 2), S.lensM, 0.165, 0, 0, hs, false);
  // объёмный луч: ярко у лампы, гаснет к концу и к краям конуса
  S.beamM = new THREE.ShaderMaterial({
    uniforms: { uOp: { value: 0 }, uCol: { value: new THREE.Color('#FFF1B8') } },
    vertexShader: `varying float vL; varying vec3 vN; varying vec3 vV;
      void main() {
        vL = clamp(position.x / 7.0, 0.0, 1.0);
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vN = normalize(normalMatrix * normal);
        vV = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `uniform float uOp; uniform vec3 uCol; varying float vL; varying vec3 vN; varying vec3 vV;
      void main() {
        float along = pow(1.0 - vL, 1.6) * smoothstep(0.0, 0.05, vL);
        float edge = smoothstep(0.05, 0.85, abs(dot(normalize(vN), normalize(vV))));
        gl_FragColor = vec4(uCol, uOp * along * edge);
      }`,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  });
  Object.defineProperty(S.beamM, 'opacity', { get() { return this.uniforms.uOp.value; }, set(v) { if (this.uniforms) this.uniforms.uOp.value = v; }, configurable: true });
  S.beam = new THREE.Mesh(new THREE.ConeGeometry(1.6, 7, 18, 1, true).translate(0, -3.5, 0).rotateZ(Math.PI / 2), S.beamM);
  S.beam.position.set(0.18, 0, 0);
  S.beam.renderOrder = 5;
  hs.add(S.beam);
  // сонар
  S.sonar = G(g, 1.55, -0.95, 0);
  M(new THREE.SphereGeometry(0.3, 12, 6, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), mat('#2F3A44', { metalness: 0.3, roughness: 0.4 }), 0, 0, 0, S.sonar);
  M(tor(0.3, 0.03, 4, 14), mat('#FF7A2F'), 0, 0, 0, S.sonar).rotation.x = Math.PI / 2;
  // винт
  S.prop = G(g, -2.45, 0, 0);
  M(cyl(0.07, 0.07, 0.35, 8).rotateZ(Math.PI / 2), mat('#4A4E58', { metalness: 0.6 }), 0.1, 0, 0, S.prop);
  S.propSpin = G(S.prop, -0.1, 0, 0);
  M(cone(0.12, 0.25, 8).rotateZ(Math.PI / 2), mat('#C8A04A', { metalness: 0.7, roughness: 0.3 }), -0.12, 0, 0, S.propSpin);
  for (let i = 0; i < 3; i++) {
    const b = G(S.propSpin);
    b.rotation.x = i * Math.PI * 2 / 3;
    const bl = M(box(0.06, 0.45, 0.18), mat('#C8A04A', { metalness: 0.7, roughness: 0.3 }), 0, 0.26, 0, b);
    bl.rotation.y = 0.5;
  }
  // руль/стабилизаторы
  S.fins = G(g, -2.0, 0, 0);
  M(box(0.5, 0.05, 1.2), cmat('#FF7A2F'), 0, 0, 0, S.fins);
  M(box(0.5, 1.2, 0.05), cmat('#FF7A2F'), 0, 0, 0, S.fins);
  // перископ (наружная часть поднимается)
  S.peri = G(S.tower, 0.1, 0.4, 0);
  M(cyl(0.055, 0.055, 1.6, 8), mat('#4A4E58', { metalness: 0.6, roughness: 0.4 }), 0, 0.8, 0, S.peri);
  const ph = G(S.peri, 0, 1.6, 0);
  M(box(0.16, 0.2, 0.14), mat('#3A3F48', { metalness: 0.5 }), 0, 0, 0, ph);
  M(box(0.12, 0.12, 0.12), mat('#3A3F48', { metalness: 0.5 }), 0.1, 0.0, 0, ph);
  S.periLens = M(new THREE.CircleGeometry(0.05, 10).rotateY(Math.PI / 2), mat('#9FE8FF', { emissive: '#2A6A80', roughness: 0.1 }), 0.165, 0, 0, ph, false);
  S.periHead = ph;
  g.userData.S = S;
  return g;
}

// --------------------------------------------------------------------------- //
// Интерьер (внутри корпуса, координаты корпуса; пол на y = HULL.deck)
// --------------------------------------------------------------------------- //
export function makeInterior() {
  const g = new THREE.Group();
  const I = {};
  const d = HULL.deck;
  // плафон + свет
  I.lampM = own('#FFF4C8', { emissive: '#FFE08A', emissiveIntensity: 1.0 });
  M(sph(0.09, 8, 6), I.lampM, 0.2, 0.98, -0.3, g, false);
  // ручной привод
  I.crank = G(g, -1.35, d, -0.1);
  M(box(0.12, 0.62, 0.12), mat('#7A5A3A'), 0, 0.31, -0.25, I.crank);
  I.crankSpin = G(I.crank, 0, 0.62, -0.25);
  M(cyl(0.04, 0.04, 0.4, 6).rotateZ(Math.PI / 2), mat('#5A5F6A', { metalness: 0.5 }), -0.2, 0, 0, I.crankSpin);
  M(box(0.05, 0.36, 0.05), mat('#5A5F6A', { metalness: 0.5 }), 0, 0.16, 0, I.crankSpin);
  M(cyl(0.035, 0.035, 0.22, 6), mat('#C0392B'), 0.08, 0.32, 0, I.crankSpin).rotation.z = Math.PI / 2;
  I.shaft = M(cyl(0.035, 0.035, 1.3, 6).rotateZ(Math.PI / 2), mat('#5A5F6A', { metalness: 0.6 }), -2.0, d + 0.62, -0.35, g);
  // мотор и аккумуляторы
  I.motor = G(g, -1.85, d + 0.32, -0.25);
  M(cyl(0.24, 0.24, 0.55, 12).rotateZ(Math.PI / 2), mat('#2E7FCB', { metalness: 0.3, roughness: 0.4 }), 0, 0, 0, I.motor);
  for (const x of [-0.18, 0, 0.18]) M(tor(0.245, 0.03, 4, 14), mat('#C87533', { metalness: 0.7, roughness: 0.3 }), x, 0, 0, I.motor).rotation.y = Math.PI / 2;
  I.motorFan = G(I.motor, 0.3, 0, 0);
  M(box(0.03, 0.34, 0.06), mat('#DDDDDD'), 0, 0, 0, I.motorFan);
  I.batts = [];
  for (let i = 0; i < 4; i++) {
    const b = G(g, -0.85 + i * 0.34, d, -0.42);
    M(box(0.28, 0.4, 0.26), mat('#2B2F36'), 0, 0.2, 0, b);
    M(box(0.28, 0.06, 0.26), mat('#FFC72C'), 0, 0.37, 0, b);
    M(box(0.06, 0.05, 0.05), mat('#E03A2F'), 0.07, 0.43, 0, b);
    M(box(0.06, 0.05, 0.05), mat('#DDDDDD'), -0.07, 0.43, 0, b);
    I.batts.push(b);
  }
  // регенеративные патроны
  I.co2 = [];
  for (let i = 0; i < 3; i++) {
    const c = G(g, 0.1 + i * 0.32, 0.05, -0.78);
    M(cyl(0.11, 0.11, 0.55, 10), mat('#FFB020', { roughness: 0.5 }), 0, 0, 0, c);
    M(cyl(0.115, 0.115, 0.08, 10), mat('#2B2F36'), 0, 0.12, 0, c);
    M(cyl(0.05, 0.05, 0.08, 8), mat('#9AA4AE', { metalness: 0.5 }), 0, 0.31, 0, c);
    I.co2.push(c);
  }
  // пульт сонара
  I.console = G(g, 1.05, d, -0.5);
  M(box(0.5, 0.75, 0.3), mat('#55606C'), 0, 0.375, 0, I.console);
  I.screenM = own('#0E3A24', { emissive: '#0B5A2A', emissiveIntensity: 0.8 });
  const scr = M(box(0.36, 0.28, 0.02), I.screenM, 0, 0.55, 0.16, I.console, false);
  scr.rotation.x = -0.25;
  I.mic = G(I.console, 0.12, 0.78, 0.1);
  M(cyl(0.012, 0.012, 0.2, 5), mat('#2B2F36'), 0, 0.1, 0, I.mic);
  M(sph(0.04, 8, 6), mat('#2B2F36'), 0, 0.2, 0.02, I.mic);
  // перископ (окуляр внутри)
  I.peri = G(g, 0.25, 0, -0.05);
  M(cyl(0.06, 0.06, 0.8, 8), mat('#4A4E58', { metalness: 0.6 }), 0, 0.68, 0, I.peri);
  M(box(0.2, 0.18, 0.18), mat('#3A3F48', { metalness: 0.5 }), 0, 0.22, 0, I.peri);
  for (const s of [1, -1]) M(box(0.22, 0.04, 0.04), mat('#2B2F36'), s * 0.2, 0.18, 0, I.peri);
  M(cyl(0.05, 0.05, 0.08, 8).rotateX(Math.PI / 2), mat('#1B1B24'), 0, 0.22, 0.12, I.peri);
  // туалет
  I.toilet = G(g, -1.75, d, -0.05);
  M(cyl(0.2, 0.15, 0.32, 10), mat('#F4F6F8', { roughness: 0.3 }), 0, 0.16, 0.05, I.toilet);
  M(tor(0.18, 0.04, 5, 12), mat('#F4F6F8', { roughness: 0.3 }), 0, 0.34, 0.05, I.toilet).rotation.x = Math.PI / 2;
  M(box(0.34, 0.36, 0.14), mat('#F4F6F8', { roughness: 0.3 }), 0, 0.5, -0.2, I.toilet);
  I.lever = G(I.toilet, 0.17, 0.62, -0.13);
  M(box(0.14, 0.03, 0.03), mat('#9AA4AE', { metalness: 0.6 }), 0.07, 0, 0, I.lever);
  M(cyl(0.06, 0.06, 0.4, 6), mat('#9AA4AE', { metalness: 0.6 }), 0.0, 0.85, -0.25, I.toilet);
  // койки
  I.bunks = G(g, -0.35, 0.42, -0.6);
  for (const y of [0, 0.42]) {
    M(box(1.2, 0.06, 0.45), mat('#7A5A3A'), 0, y, 0, I.bunks);
    M(box(1.1, 0.07, 0.4), mat('#D64545'), 0, y + 0.06, 0.02, I.bunks);
    M(box(0.25, 0.08, 0.3), mat('#FFFFFF'), -0.45, y + 0.12, 0.0, I.bunks);
  }
  // камбуз
  I.galley = G(g, 1.6, d, -0.35);
  M(box(0.4, 0.5, 0.36), mat('#C9CED4', { metalness: 0.3 }), 0, 0.25, 0, I.galley);
  M(cyl(0.11, 0.1, 0.14, 10), mat('#3A3F48', { metalness: 0.4 }), 0, 0.57, 0, I.galley);
  // запас воды
  I.water = G(g, -0.95, d, -0.42);
  for (const x of [0, 0.3]) {
    M(cyl(0.13, 0.13, 0.5, 10), mat('#4AA8E8', { roughness: 0.25 }), x, 0.25, 0, I.water);
    M(cyl(0.05, 0.05, 0.06, 8), mat('#FFFFFF'), x, 0.53, 0, I.water);
  }
  // насос
  I.pump = G(g, 0.6, d, 0.05);
  M(cyl(0.06, 0.06, 0.5, 8), mat('#E03A2F'), 0, 0.25, 0, I.pump);
  M(box(0.3, 0.04, 0.1), mat('#2B2F36'), 0, 0.02, 0, I.pump);
  I.pumpRod = G(I.pump, 0, 0.5, 0);
  M(cyl(0.015, 0.015, 0.3, 5), mat('#9AA4AE', { metalness: 0.6 }), 0, 0.1, 0, I.pumpRod);
  M(box(0.26, 0.05, 0.05), mat('#2B2F36'), 0, 0.26, 0, I.pumpRod);
  g.userData.I = I;
  return g;
}

// --------------------------------------------------------------------------- //
// Животные и реквизит
// --------------------------------------------------------------------------- //
export function makeDuck() {
  const g = new THREE.Group();
  const b = M(ico(0.32, 1), mat('#F2EEE4'), 0, 0.16, 0, g);
  b.scale.set(1.35, 0.8, 0.95);
  M(cone(0.12, 0.3, 5).rotateZ(-Math.PI / 2 - 0.6), mat('#F2EEE4'), -0.45, 0.32, 0, g);
  const head = G(g, 0.3, 0.42, 0);
  M(ico(0.17, 1), mat('#2F8A5A'), 0, 0.08, 0, head);
  M(box(0.2, 0.06, 0.12), mat('#FF9A1F'), 0.2, 0.05, 0, head);
  for (const s of [1, -1]) M(sph(0.03, 6, 4), mat('#111111'), 0.1, 0.14, s * 0.13, head, false);
  M(cyl(0.17, 0.17, 0.05, 8), mat('#FFFFFF'), 0, -0.07, 0, head);
  for (const s of [1, -1]) {
    const w = M(ico(0.2, 0), mat('#8C7A62'), -0.05, 0.25, s * 0.25, g);
    w.scale.set(1.3, 0.45, 0.4);
  }
  g.userData.head = head;
  return g;
}
export function makeFish(color = '#FF8A3D', stripe = '#FFFFFF') {
  const g = new THREE.Group();
  const b = M(ico(0.22, 1), mat(color, { roughness: 0.5 }), 0, 0, 0, g);
  b.scale.set(1.4, 0.9, 0.55);
  M(box(0.06, 0.32, 0.25), mat(stripe), 0.05, 0, 0, g);
  const tail = G(g, -0.28, 0, 0);
  const tl = M(cone(0.16, 0.24, 4).rotateZ(Math.PI / 2), mat(color), -0.08, 0, 0, tail);
  tl.scale.z = 0.35;
  for (const s of [1, -1]) {
    M(sph(0.055, 8, 6), mat('#FFFFFF'), 0.17, 0.05, s * 0.09, g, false);
    M(sph(0.03, 6, 4), mat('#111111'), 0.2, 0.05, s * 0.115, g, false);
  }
  g.userData.tail = tail;
  return g;
}
export function makeAngler() {
  const g = new THREE.Group();
  const b = M(ico(0.75, 1), mat('#3A2A4A', { roughness: 0.6 }), 0, 0, 0, g);
  b.scale.set(1.15, 0.95, 0.85);
  const jaw = G(g, 0.35, -0.3, 0);
  const jm = M(ico(0.55, 1), mat('#2C1F3A'), 0.15, -0.05, 0, jaw);
  jm.scale.set(1.0, 0.45, 0.9);
  // зубы
  for (let i = 0; i < 9; i++) {
    const a = -0.9 + i * 0.225;
    M(cone(0.045, 0.2, 4), mat('#F4F0E0'), 0.62 * Math.cos(a) + 0.2, 0.12, 0.55 * Math.sin(a), jaw, false);
    const up = M(cone(0.045, 0.2, 4), mat('#F4F0E0'), 0.75 * Math.cos(a) + 0.08, -0.12, 0.6 * Math.sin(a), g, false);
    up.rotation.z = Math.PI;
  }
  g.userData.jaw = jaw;
  for (const s of [1, -1]) {
    M(sph(0.13, 10, 8), mat('#F4F0C0', { emissive: '#444422' }), 0.55, 0.32, s * 0.38, g, false);
    M(sph(0.06, 8, 6), mat('#111111'), 0.65, 0.33, s * 0.43, g, false);
  }
  const tail = G(g, -0.85, 0, 0);
  M(cone(0.4, 0.5, 4).rotateZ(Math.PI / 2), mat('#3A2A4A'), -0.15, 0, 0, tail).scale.z = 0.3;
  g.userData.tail = tail;
  // удочка-фонарик
  const curve = new THREE.QuadraticBezierCurve3(V(0.2, 0.65, 0), V(0.5, 1.6, 0), V(1.35, 1.15, 0));
  M(new THREE.TubeGeometry(curve, 10, 0.025, 5), mat('#3A2A4A'), 0, 0, 0, g, false);
  g.userData.lureM = own('#FFF6A0', { emissive: '#FFE060', emissiveIntensity: 2 });
  M(sph(0.13, 10, 8), g.userData.lureM, 1.35, 1.05, 0, g, false);
  g.userData.lurePos = V(1.35, 1.05, 0);
  for (const s of [1, -1]) {
    const f = M(cone(0.25, 0.4, 4), mat('#4A3A5A'), -0.1, -0.1, s * 0.6, g);
    f.rotation.x = s * 1.9;
  }
  return g;
}
export function makeWhale(color = '#4D6F96') {
  const g = new THREE.Group();
  const b = M(ico(1, 1), mat(color, { roughness: 0.6 }), 0, 0, 0, g);
  b.scale.set(2.3, 0.95, 1.0);
  const belly = M(ico(0.9, 1), mat('#D9E3EC'), 0.2, -0.35, 0, g);
  belly.scale.set(2.0, 0.6, 0.85);
  const tail = G(g, -2.1, 0.1, 0);
  M(cone(0.5, 1.2, 5).rotateZ(Math.PI / 2), mat(color), -0.3, 0, 0, tail).scale.z = 0.6;
  const fl = M(box(0.5, 0.08, 1.6), mat(color), -0.9, 0.05, 0, tail);
  fl.rotation.y = 0;
  g.userData.tail = tail;
  for (const s of [1, -1]) {
    M(sph(0.11, 8, 6), mat('#FFFFFF'), 1.35, 0.05, s * 0.72, g, false);
    M(sph(0.06, 6, 4), mat('#111111'), 1.42, 0.05, s * 0.78, g, false);
    const fin = M(box(0.6, 0.06, 0.4), mat(color), 0.4, -0.45, s * 0.95, g);
    fin.rotation.x = s * 0.5;
  }
  g.userData.mouth = M(box(0.6, 0.05, 1.2), mat('#2B2F3A'), 1.65, -0.25, 0, g, false);
  return g;
}
export function makeGull() {
  const g = new THREE.Group();
  const b = M(ico(0.3, 1), mat('#FAFAFA'), 0, 0, 0, g);
  b.scale.set(1.4, 0.8, 0.8);
  const head = G(g, 0.38, 0.2, 0);
  M(ico(0.2, 1), mat('#FAFAFA'), 0, 0, 0, head);
  M(cone(0.06, 0.26, 5).rotateZ(-Math.PI / 2), mat('#FFC72C'), 0.27, -0.03, 0, head);
  M(sph(0.022, 6, 4), mat('#E03A2F'), 0.3, -0.06, 0, head, false);
  for (const s of [1, -1]) {
    M(sph(0.06, 8, 6), mat('#FFFFFF'), 0.12, 0.06, s * 0.15, head, false);
    M(sph(0.035, 6, 4), mat('#111111'), 0.15, 0.06, s * 0.18, head, false);
  }
  g.userData.head = head;
  g.userData.wings = [];
  for (const s of [1, -1]) {
    const w = G(g, 0, 0.12, s * 0.15);
    M(box(0.5, 0.04, 0.7), mat('#AEB8C2'), 0, 0, s * 0.35, w);
    M(box(0.35, 0.041, 0.2), mat('#2B2F36'), -0.05, 0, s * 0.65, w);
    g.userData.wings.push(w);
  }
  M(box(0.3, 0.04, 0.24), mat('#AEB8C2'), -0.45, 0.05, 0, g);
  return g;
}
export function makeRock(seed = 1, color = '#566270') {
  const geo = new THREE.DodecahedronGeometry(1, 1);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const v = V(p.getX(i), p.getY(i), p.getZ(i));
    const n = 0.75 + 0.45 * hash(Math.round((v.x * 7 + v.y * 13 + v.z * 17) * 10) + seed * 31);
    p.setXYZ(i, v.x * n, v.y * n, v.z * n);
  }
  geo.computeVertexNormals();
  return M(geo, mat(color, { roughness: 0.95 }));
}
export function makeKettlebell() {
  const g = new THREE.Group();
  M(ico(0.22, 1), mat('#2B2F36', { metalness: 0.4, roughness: 0.4 }), 0, 0.2, 0, g);
  M(tor(0.12, 0.04, 5, 10), mat('#2B2F36', { metalness: 0.4, roughness: 0.4 }), 0, 0.42, 0, g);
  M(box(0.2, 0.08, 0.02), mat('#FFFFFF'), 0, 0.2, 0.215, g, false);
  return g;
}
export function makeCan() {
  const g = new THREE.Group();
  const geo = cyl(0.18, 0.18, 0.55, 12);
  const body = M(geo, mat('#E03A2F', { metalness: 0.5, roughness: 0.35 }), 0, 0.275, 0, g);
  body.userData.orig = geo.attributes.position.array.slice();
  M(cyl(0.16, 0.18, 0.04, 12), mat('#C8CED4', { metalness: 0.7, roughness: 0.3 }), 0, 0.57, 0, g);
  M(box(0.37, 0.12, 0.02), mat('#FFFFFF'), 0, 0.3, 0.17, g, false);
  g.userData.body = body;
  return g;
}
export function crushCan(g, k) {
  const b = g.userData.body, o = b.userData.orig, a = b.geometry.attributes.position;
  for (let i = 0; i < a.count; i++) {
    let x = o[i * 3], y = o[i * 3 + 1], z = o[i * 3 + 2];
    const ang = Math.atan2(z, x);
    const f = 1 - k * 0.45 * (0.6 + 0.4 * Math.sin(ang * 3 + y * 9));
    x *= f; z *= f; y *= 1 - 0.45 * k;
    a.setXYZ(i, x, y, z);
  }
  a.needsUpdate = true;
  b.geometry.computeVertexNormals();
  g.children[1].position.y = 0.57 - 0.25 * k;
}
export function makeFloat() {   // поплавок
  const g = new THREE.Group();
  M(sph(0.1, 10, 8), mat('#E03A2F', { roughness: 0.4 }), 0, 0.05, 0, g);
  M(sph(0.1, 10, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), mat('#FFFFFF'), 0, 0.05, 0, g);
  M(cyl(0.012, 0.012, 0.22, 5), mat('#E03A2F'), 0, 0.22, 0, g);
  return g;
}
export function makeRod() {     // удочка
  const g = new THREE.Group();
  M(cyl(0.012, 0.022, 1.6, 5).translate(0, 0.8, 0), mat('#6B4226'), 0, 0, 0, g);
  M(cyl(0.035, 0.035, 0.08, 8).rotateX(Math.PI / 2), mat('#2B2F36'), 0, 0.25, 0.04, g);
  return g;
}
export function makePhone() {
  const g = new THREE.Group();
  M(box(0.14, 0.26, 0.02), mat('#1B1B24', { roughness: 0.3 }), 0, 0, 0, g);
  g.userData.flashM = own('#FFFFFF', { emissive: '#000000' });
  M(sph(0.015, 6, 4), g.userData.flashM, 0.04, 0.1, -0.012, g, false);
  return g;
}
export function makeRocketParts() {
  const g = new THREE.Group();
  M(cone(0.66, 1.0, 14), mat('#E03A2F', { roughness: 0.45 }), 0, 1.25, 0, g);
  for (let i = 0; i < 3; i++) {
    const f = G(g);
    f.rotation.y = i * Math.PI * 2 / 3;
    const fin = M(box(0.06, 0.7, 0.55), mat('#E03A2F', { roughness: 0.45 }), 0, -0.5, 0.75, f);
    fin.rotation.x = -0.25;
  }
  M(cyl(0.3, 0.42, 0.3, 12), mat('#4A4E58', { metalness: 0.5 }), 0, -0.88, 0, g);
  M(cyl(0.04, 0.04, 0.3, 5), mat('#2B2F36'), 0.2, -1.1, 0.2, g).rotation.z = 0.5;   // фитиль
  return g;
}
export function makeHammer() {
  const g = new THREE.Group();
  M(cyl(0.025, 0.025, 0.4, 6).translate(0, -0.2, 0), mat('#8A5A2C'), 0, 0, 0, g);
  M(box(0.22, 0.08, 0.08), mat('#5A5F6A', { metalness: 0.6 }), 0, -0.42, 0, g);
  return g;
}

// --------------------------------------------------------------------------- //
// Частицы
// --------------------------------------------------------------------------- //
export class Pool {           // инстансы (пузыри, конфетти, облака), перерисовываются каждый кадр
  constructor(geo, material, n, parent) {
    this.m = new THREE.InstancedMesh(geo, material, n);
    this.m.frustumCulled = false;
    this.n = n;
    this.i = 0;
    this.d = new THREE.Object3D();
    this.c = new THREE.Color();
    reg(this.m, parent);
  }
  begin() { this.i = 0; this.m.visible = true; }
  add(x, y, z, s = 1, rx = 0, ry = 0, rz = 0, color = null, sy = null) {
    if (this.i >= this.n) return;
    const d = this.d;
    d.position.set(x, y, z);
    d.rotation.set(rx, ry, rz);
    d.scale.set(s, sy ?? s, s);
    d.updateMatrix();
    this.m.setMatrixAt(this.i, d.matrix);
    if (color) { this.c.set(color); this.m.setColorAt(this.i, this.c); }
    this.i++;
  }
  addPQ(p, q, s = 1, sy = null) {
    if (this.i >= this.n) return;
    const d = this.d;
    d.position.copy(p);
    d.quaternion.copy(q);
    d.scale.set(s, sy ?? s, s);
    d.updateMatrix();
    this.m.setMatrixAt(this.i++, d.matrix);
  }
  end() {
    this.m.count = this.i;
    this.m.instanceMatrix.needsUpdate = true;
    if (this.m.instanceColor) this.m.instanceColor.needsUpdate = true;
  }
}

// --------------------------------------------------------------------------- //
// 2D-оверлей (логический холст 720x1280, масштаб 1.5)
// --------------------------------------------------------------------------- //
export const COL = { YEL: '#FFD23F', WHITE: '#FFFFFF', OUT: '#1A1420', ORANGE: '#FF7A2F', DARK: '#2A2230', CYAN: '#5FE3FF', RED: '#FF4A3A' };
export function font(ctx, size, weight = 800) { ctx.font = `${weight} ${size}px Inter`; }
export function text(ctx, s, x, y, size = 40, color = '#fff', o = {}) {
  const { outline = 0, ocolor = COL.OUT, weight = 800, alpha = 1, anchor = 'c', shadow = 0 } = o;
  font(ctx, size, weight);
  ctx.textAlign = anchor === 'c' ? 'center' : anchor === 'l' ? 'left' : 'right';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  const yy = y + size * 0.04;
  if (shadow) {
    ctx.globalAlpha = shadow * alpha;
    ctx.fillStyle = ctx.strokeStyle = '#000';
    if (outline) { ctx.lineWidth = outline; ctx.strokeText(s, x + size * 0.04, yy + size * 0.07); }
    ctx.fillText(s, x + size * 0.04, yy + size * 0.07);
  }
  ctx.globalAlpha = alpha;
  if (outline) { ctx.lineWidth = outline; ctx.strokeStyle = ocolor; ctx.strokeText(s, x, yy); }
  ctx.fillStyle = color;
  ctx.fillText(s, x, yy);
  ctx.globalAlpha = 1;
  return ctx.measureText(s).width;
}
export function rrect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
export function caption(ctx, s, k, yellow = false, y = LH * 0.735) {
  const sc = k < 0.12 ? 0.82 + 0.18 * backOut(k / 0.12) : 1;
  const size = s.length <= 12 ? 66 : Math.max(42, Math.floor(66 * 12 / s.length));
  ctx.save();
  ctx.translate(LW / 2, y);
  ctx.scale(sc, sc);
  text(ctx, s, 0, 0, size, yellow ? COL.YEL : COL.WHITE, { outline: 11, ocolor: COL.OUT, weight: 900, shadow: 0.35 });
  ctx.restore();
}
export function popWord(ctx, s, x, y, k, size = 60, color = COL.WHITE, ocolor = COL.OUT, rot = 0, alpha = 1) {
  if (k <= 0) return;
  const sc = k < 0.35 ? backOut(k / 0.35) : 1;
  font(ctx, size, 900);
  const hw = ctx.measureText(s).width / 2 + size * 0.3;
  x = Math.min(Math.max(x, hw + 14), LW - hw - 14);
  y = Math.min(Math.max(y, size * 0.8 + 20), LH - size * 0.8 - 20);
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot);
  ctx.scale(sc, sc);
  text(ctx, s, 0, 0, size, color, { outline: size * 0.16, ocolor, weight: 900, alpha, shadow: 0.25 });
  ctx.restore();
}
export function callout(ctx, s, ax, ay, bx, by, k, style = 'white', size = 24) {
  if (k <= 0) return;
  const a = clamp(k / 0.25), sc = backOut(k / 0.3), lk = ease(k / 0.25);
  const mx = ax + (bx - ax) * lk, my = ay + (by - ay) * lk;
  ctx.globalAlpha = a;
  ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(mx, my);
  ctx.strokeStyle = '#fff'; ctx.lineWidth = 3.2; ctx.stroke();
  ctx.strokeStyle = style === 'orange' ? COL.ORANGE : COL.OUT; ctx.lineWidth = 1.6; ctx.stroke();
  ctx.beginPath(); ctx.arc(ax, ay, 6.5, 0, Math.PI * 2);
  ctx.fillStyle = style === 'orange' ? COL.ORANGE : '#fff'; ctx.fill();
  ctx.strokeStyle = COL.OUT; ctx.lineWidth = 2.4; ctx.stroke();
  font(ctx, size, 800);
  const tw = ctx.measureText(s).width;
  const pw = tw + size * 1.1, ph = size * 1.65;
  ctx.save();
  ctx.translate(bx, by);
  ctx.scale(sc, sc);
  rrect(ctx, -pw / 2 + 2, -ph / 2 + 4, pw, ph, ph / 2);
  ctx.fillStyle = 'rgba(0,0,0,0.25)'; ctx.fill();
  rrect(ctx, -pw / 2, -ph / 2, pw, ph, ph / 2);
  ctx.fillStyle = style === 'orange' ? COL.ORANGE : style === 'white' ? '#fff' : style === 'cyan' ? COL.CYAN : COL.DARK;
  ctx.fill();
  ctx.strokeStyle = COL.OUT; ctx.lineWidth = 2.6; ctx.stroke();
  ctx.globalAlpha = a;
  text(ctx, s, 0, 1, size, style === 'orange' || style === 'dark' ? '#fff' : COL.OUT, { weight: 800, alpha: a });
  ctx.restore();
  ctx.globalAlpha = 1;
}
export function label(ctx, s, x, y, k, style = 'white', size = 26) {   // таблетка без линии
  if (k <= 0) return;
  const a = clamp(k / 0.2), sc = backOut(k / 0.3);
  font(ctx, size, 800);
  const tw = ctx.measureText(s).width;
  const pw = tw + size * 1.1, ph = size * 1.65;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.globalAlpha = a;
  rrect(ctx, -pw / 2 + 2, -ph / 2 + 4, pw, ph, ph / 2);
  ctx.fillStyle = 'rgba(0,0,0,0.25)'; ctx.fill();
  rrect(ctx, -pw / 2, -ph / 2, pw, ph, ph / 2);
  ctx.fillStyle = style === 'orange' ? COL.ORANGE : style === 'white' ? '#fff' : style === 'cyan' ? COL.CYAN : style === 'red' ? COL.RED : COL.DARK;
  ctx.fill();
  ctx.strokeStyle = COL.OUT; ctx.lineWidth = 2.6; ctx.stroke();
  text(ctx, s, 0, 1, size, style === 'white' || style === 'cyan' ? COL.OUT : '#fff', { weight: 800, alpha: a });
  ctx.restore();
  ctx.globalAlpha = 1;
}
export function arrow(ctx, x0, y0, x1, y1, color = '#fff', w = 6, head = 18, a = 1) {
  const ang = Math.atan2(y1 - y0, x1 - x0);
  ctx.globalAlpha = a;
  ctx.strokeStyle = COL.OUT; ctx.lineWidth = w + 5; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1 - Math.cos(ang) * head * 0.6, y1 - Math.sin(ang) * head * 0.6); ctx.stroke();
  ctx.strokeStyle = color; ctx.lineWidth = w; ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x1 - Math.cos(ang - 0.5) * head, y1 - Math.sin(ang - 0.5) * head);
  ctx.lineTo(x1 - Math.cos(ang + 0.5) * head, y1 - Math.sin(ang + 0.5) * head);
  ctx.closePath();
  ctx.fillStyle = color; ctx.fill();
  ctx.strokeStyle = COL.OUT; ctx.lineWidth = 2.5; ctx.stroke();
  ctx.globalAlpha = 1;
}
export function crossMark(ctx, x, y, k, r = 34) {
  if (k <= 0) return;
  const s = backOut(k / 0.3) * r;
  ctx.lineCap = 'round';
  for (const [w, c] of [[17, COL.OUT], [10, COL.RED]]) {
    ctx.strokeStyle = c; ctx.lineWidth = w;
    ctx.beginPath(); ctx.moveTo(x - s, y - s); ctx.lineTo(x + s, y + s); ctx.moveTo(x + s, y - s); ctx.lineTo(x - s, y + s); ctx.stroke();
  }
}
