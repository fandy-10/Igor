// Модели серии «Ваня строит воздушный шар»: корзина, купол, горелка, пламя, шарики, животные, ферма.
// Процедурные canvas-текстуры (лоза, ткань, солома) дают детализацию без внешних файлов.
import { THREE, M, G, mat, own, hash, clamp, lerp, V } from '../sub3d/engine.js';

const ico = (r, d = 1) => new THREE.IcosahedronGeometry(r, d);
const sph = (r, w = 12, h = 8) => new THREE.SphereGeometry(r, w, h);
const cyl = (rt, rb, h, s = 10) => new THREE.CylinderGeometry(rt, rb, h, s);
const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
const cone = (r, h, s = 8) => new THREE.ConeGeometry(r, h, s);
const tor = (r, t, rs = 6, ts = 16, arc = Math.PI * 2) => new THREE.TorusGeometry(r, t, rs, ts, arc);

// --------------------------------------------------------------------------- //
// Общие анимируемые юниформы: ветер (трава, деревья) и время пламени
// --------------------------------------------------------------------------- //
export const WIND = { value: 0 };
export const WIND_AMP = { value: 1 };
export function windify(material, amp = 0.15, freq = 1.0, key = '') {
  material.onBeforeCompile = sh => {
    sh.uniforms.uWind = WIND;
    sh.uniforms.uWindAmp = WIND_AMP;
    sh.vertexShader = 'uniform float uWind;\nuniform float uWindAmp;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vec3 wp0 = modelMatrix[3].xyz;
      #ifdef USE_INSTANCING
        wp0 += instanceMatrix[3].xyz;
      #endif
      float hh = max(position.y, 0.0);
      float ph = wp0.x * 0.31 + wp0.z * 0.23;
      float gust = 0.65 + 0.35 * sin(uWind * 0.7 + wp0.x * 0.05);
      float sw = (sin(uWind * ${(2.1 * freq).toFixed(3)} + ph) * 0.6 + sin(uWind * ${(3.7 * freq).toFixed(3)} + ph * 1.7) * 0.4) * gust;
      vec3 off = vec3(sw, 0.0, cos(uWind * ${(1.6 * freq).toFixed(3)} + ph) * 0.45) * ${amp.toFixed(4)} * hh * hh * uWindAmp;
      #ifdef USE_INSTANCING
        mat3 wIm = mat3(instanceMatrix);
        off = transpose(wIm) * off / max(dot(wIm[0], wIm[0]), 1e-4);
      #endif
      transformed += off;`);
  };
  material.customProgramCacheKey = () => 'wind' + amp + '_' + freq + key;
  return material;
}

export const FLAME_T = { value: 0 };
export function flameMat(cA, cB, cC, o = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { uT: FLAME_T, uI: { value: o.i ?? 1 }, uH: { value: o.h ?? 1 }, cA: { value: new THREE.Color(cA) }, cB: { value: new THREE.Color(cB) }, cC: { value: new THREE.Color(cC) }, uW: { value: o.wob ?? 1 } },
    vertexShader: `uniform float uT; uniform float uH; uniform float uW; varying float vY; varying vec3 vN; varying vec3 vV;
      void main() {
        vec3 p = position;
        vY = clamp(p.y / uH, 0.0, 1.0);
        float sd = modelMatrix[3].x * 3.1 + modelMatrix[3].z * 1.7 + modelMatrix[3].y * 0.9;
        float w = vY * vY * uH * 0.22 * uW;
        p.x += (sin(uT * 9.0 + vY * 5.0 + sd) * 0.7 + sin(uT * 17.0 + vY * 9.0 + sd * 2.0) * 0.3) * w;
        p.z += (cos(uT * 7.3 + vY * 4.0 + sd) * 0.7 + cos(uT * 15.0 + vY * 8.0 + sd) * 0.3) * w;
        p.y *= 1.0 + 0.14 * sin(uT * 12.0 + sd) * uW;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        vN = normalize(normalMatrix * normal);
        vV = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `uniform float uI; uniform vec3 cA; uniform vec3 cB; uniform vec3 cC; varying float vY; varying vec3 vN; varying vec3 vV;
      void main() {
        float edge = pow(abs(dot(normalize(vN), normalize(vV))), 1.3);
        vec3 c = mix(cA, cB, smoothstep(0.0, 0.4, vY));
        c = mix(c, cC, smoothstep(0.4, 1.0, vY));
        float a = uI * edge * (1.0 - smoothstep(0.55, 1.0, vY)) * smoothstep(0.0, 0.06, vY);
        gl_FragColor = vec4(c, a);
      }`,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  });
}
// пламя: три вложенных конуса (горячее ядро внутри)
export function makeFlame(m, h = 1, r = 0.3) {
  const g = new THREE.Group();
  for (const [k, kh] of [[1, 1], [0.66, 0.8], [0.38, 0.58]]) {
    const c = new THREE.Mesh(new THREE.ConeGeometry(r * k, h * kh, 14, 6, true).translate(0, h * kh / 2, 0), m);
    c.renderOrder = 6;
    c.frustumCulled = false;
    g.add(c);
  }
  return g;
}

// --------------------------------------------------------------------------- //
// Canvas-текстуры
// --------------------------------------------------------------------------- //
function canvasTex(w, h, draw, o = {}) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  if (o.repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(o.repeat[0], o.repeat[1]); }
  return t;
}
export const TEX = {};
TEX.wicker = canvasTex(256, 256, (x, w, h) => {
  x.fillStyle = '#7A4E22'; x.fillRect(0, 0, w, h);
  const rows = 8, rh = h / rows;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < 5; c++) {
      const off = (r % 2) * (w / 10);
      const x0 = c * (w / 5) + off - w / 10, y0 = r * rh;
      const g = x.createLinearGradient(0, y0, 0, y0 + rh);
      g.addColorStop(0, '#E2AE62'); g.addColorStop(0.45, '#C98E43'); g.addColorStop(1, '#8C5A26');
      x.fillStyle = g;
      x.beginPath(); x.ellipse(x0 + w / 10, y0 + rh / 2, w / 10 - 2, rh / 2 - 1.5, 0, 0, Math.PI * 2); x.fill();
      x.strokeStyle = 'rgba(255,240,200,0.35)'; x.lineWidth = 1.5;
      x.beginPath(); x.moveTo(x0 + 6, y0 + rh * 0.3); x.lineTo(x0 + w / 5 - 6, y0 + rh * 0.3); x.stroke();
    }
  }
  x.fillStyle = 'rgba(60,35,10,0.5)';
  for (let c = 0; c <= 5; c++) x.fillRect(c * w / 5 - 2, 0, 4, h);
}, { repeat: [3, 2] });
TEX.hay = canvasTex(256, 256, (x, w, h) => {
  x.fillStyle = '#D9B04A'; x.fillRect(0, 0, w, h);
  for (let i = 0; i < 900; i++) {
    const px = hash(i) * w, py = hash(i + 1e3) * h, l = 10 + hash(i + 2e3) * 30, a = -0.6 + hash(i + 3e3) * 1.2;
    x.strokeStyle = ['#F2D272', '#B88A2E', '#E8C25A', '#9C7426', '#FFE597'][i % 5];
    x.lineWidth = 1 + hash(i + 4e3) * 1.6;
    x.beginPath(); x.moveTo(px, py); x.lineTo(px + Math.cos(a) * l, py + Math.sin(a) * l); x.stroke();
  }
}, { repeat: [3, 2] });
TEX.wood = canvasTex(128, 128, (x, w, h) => {
  x.fillStyle = '#9A6A3A'; x.fillRect(0, 0, w, h);
  for (let i = 0; i < 40; i++) {
    x.strokeStyle = i % 2 ? 'rgba(80,50,20,0.35)' : 'rgba(200,150,90,0.25)';
    x.lineWidth = 1 + hash(i) * 2;
    const y = hash(i + 9) * h;
    x.beginPath(); x.moveTo(0, y); x.bezierCurveTo(w * 0.3, y + 4, w * 0.6, y - 4, w, y + 2); x.stroke();
  }
});

// купол: 24 клина, пояс со звёздами, швы и стропы
const GORES = 24;
TEX.envelope = canvasTex(1024, 1024, (x, w, h) => {
  const gw = w / GORES;
  const pal = ['#E8452C', '#FFB627'];
  for (let i = 0; i < GORES; i++) {
    x.fillStyle = pal[i % 2];
    x.fillRect(i * gw, 0, gw + 1, h);
  }
  // canvas: y=0 сверху = v=1 (макушка). Низ (v<0.13) — тёмно-синяя юбка, верх (v>0.88) — синяя шапка
  const vy = v => (1 - v) * h;
  x.fillStyle = '#2A4FA8'; x.fillRect(0, vy(0.13), w, h - vy(0.13));
  x.fillStyle = '#2A4FA8'; x.fillRect(0, 0, w, vy(0.88));
  // белый пояс
  x.fillStyle = '#FFF8EC'; x.fillRect(0, vy(0.56), w, vy(0.46) - vy(0.56));
  x.fillStyle = '#2A4FA8';
  x.fillRect(0, vy(0.565), w, 6); x.fillRect(0, vy(0.455) - 6, w, 6);
  // звёзды на поясе
  const star = (cx, cy, r, col) => {
    x.fillStyle = col; x.beginPath();
    for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + k * Math.PI / 5, rr = k % 2 ? r * 0.45 : r; x.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
    x.closePath(); x.fill();
  };
  for (let i = 0; i < GORES; i += 2) star((i + 1) * gw, (vy(0.56) + vy(0.46)) / 2, gw * 0.42, i % 4 ? '#E8452C' : '#2A4FA8');
  // горизонтальные швы панелей
  x.strokeStyle = 'rgba(70,25,15,0.28)'; x.lineWidth = 2;
  for (let v = 0.06; v < 1; v += 0.075) { x.beginPath(); x.moveTo(0, vy(v)); x.lineTo(w, vy(v)); x.stroke(); }
  // несущие ленты по краям клиньев
  for (let i = 0; i <= GORES; i++) {
    x.fillStyle = 'rgba(60,30,20,0.55)'; x.fillRect(i * gw - 2.5, 0, 5, h);
    x.fillStyle = 'rgba(255,255,255,0.18)'; x.fillRect(i * gw + 2.5, 0, 2, h);
  }
  // мягкая тканевая фактура
  for (let i = 0; i < 2500; i++) {
    x.fillStyle = hash(i) > 0.5 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)';
    x.fillRect(hash(i + 7) * w, hash(i + 13) * h, 2 + hash(i + 3) * 6, 1);
  }
});
TEX.montgolfier = canvasTex(1024, 1024, (x, w, h) => {
  x.fillStyle = '#7C9BE8'; x.fillRect(0, 0, w, h);
  const vy = v => (1 - v) * h;
  const gold = '#E9BC45';
  // юбка снизу — красно-золотая
  x.fillStyle = '#B5342A'; x.fillRect(0, vy(0.16), w, h - vy(0.16));
  // гирлянды-свазы
  x.strokeStyle = gold; x.lineWidth = 7;
  for (let i = 0; i < 16; i++) { x.beginPath(); x.arc((i + 0.5) * w / 16, vy(0.24), w / 34, 0, Math.PI); x.stroke(); }
  // полосы-орнаменты
  for (const v of [0.3, 0.55, 0.8]) {
    x.fillStyle = gold; x.fillRect(0, vy(v) - 5, w, 10);
    for (let i = 0; i < 24; i++) {
      const cx = (i + 0.5) * w / 24, cy = vy(v) - 34;
      x.beginPath(); x.arc(cx, cy, 13, 0, Math.PI * 2); x.fill();
      x.beginPath(); x.moveTo(cx, cy - 26); x.lineTo(cx - 8, cy - 12); x.lineTo(cx + 8, cy - 12); x.fill();
    }
  }
  // солнца-медальоны
  for (let i = 0; i < 6; i++) {
    const cx = (i + 0.5) * w / 6, cy = vy(0.43);
    x.fillStyle = gold; x.beginPath(); x.arc(cx, cy, 34, 0, Math.PI * 2); x.fill();
    for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; x.fillRect(cx + Math.cos(a) * 44 - 4, cy + Math.sin(a) * 44 - 4, 8, 8); }
    x.fillStyle = '#4A6FD0'; x.font = 'bold 34px serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('L', cx, cy + 2);
  }
  x.strokeStyle = 'rgba(0,0,0,0.25)'; x.lineWidth = 2;
  for (let i = 0; i < 16; i++) { x.beginPath(); x.moveTo(i * w / 16, 0); x.lineTo(i * w / 16, h); x.stroke(); }
});

// --------------------------------------------------------------------------- //
// Корзина (дно на y=0, борт до y=0.86), 1.3 × 1.3
// --------------------------------------------------------------------------- //
export const BASKET = { w: 1.3, h: 0.86 };
export function makeBasket() {
  const g = new THREE.Group();
  const W = BASKET.w, Hh = BASKET.h, t = 0.06;
  const wm = new THREE.MeshStandardMaterial({ map: TEX.wicker, roughness: 0.95, side: THREE.DoubleSide });
  g.userData.wickerM = wm;
  for (const [x, z, sx, sz] of [[0, W / 2, W, t], [0, -W / 2, W, t], [W / 2, 0, t, W], [-W / 2, 0, t, W]]) {
    const m = M(box(sx, Hh, sz), wm, x, Hh / 2, z, g);
    m.userData.wall = true;
  }
  M(box(W, 0.06, W), mat('#5A3A1A'), 0, 0.03, 0, g);
  // кожаный кант по борту
  const leather = mat('#6B3B1E', { roughness: 0.6 });
  for (const [x, z, sx, sz] of [[0, W / 2, W + 0.1, 0.12], [0, -W / 2, W + 0.1, 0.12], [W / 2, 0, 0.12, W + 0.1], [-W / 2, 0, 0.12, W + 0.1]]) {
    M(box(sx, 0.1, sz), leather, x, Hh + 0.02, z, g);
  }
  // угловые стойки
  for (const sx of [1, -1]) for (const sz of [1, -1]) M(cyl(0.05, 0.05, Hh + 0.04, 6), leather, sx * W / 2, Hh / 2, sz * W / 2, g);
  // верёвочные ручки
  for (const s of [1, -1]) {
    const hnd = M(tor(0.12, 0.018, 4, 10, Math.PI), mat('#D8C49A'), s * (W / 2 + 0.035), 0.52, 0, g);
    hnd.rotation.y = Math.PI / 2;
  }
  // мешки с песком снаружи
  g.userData.sand = [];
  for (const [x, z] of [[0.35, W / 2 + 0.1], [-0.35, W / 2 + 0.1], [W / 2 + 0.1, -0.3]]) {
    const sb = G(g, x, 0.62, z);
    M(cyl(0.005, 0.005, 0.14, 3), mat('#D8C49A'), 0, 0.02, 0, sb, false);
    const b = M(ico(0.1, 1), mat('#C9B48A', { roughness: 1 }), 0, -0.1, 0, sb);
    b.scale.set(0.9, 1.25, 0.8);
    g.userData.sand.push(sb);
  }
  return g;
}

// --------------------------------------------------------------------------- //
// Купол (локально: горло на y=0, макушка ~ y=5.9)
// --------------------------------------------------------------------------- //
const ENV_PROF = [[0.62, 0], [0.92, 0.55], [1.45, 1.25], [1.95, 2.0], [2.32, 2.8], [2.5, 3.55], [2.52, 4.15], [2.36, 4.75], [2.0, 5.25], [1.45, 5.62], [0.85, 5.84], [0.5, 5.9]];
export const ENV = { top: 5.9, throat: 0.62 };
export function makeEnvelope() {
  const g = new THREE.Group();
  const pts = ENV_PROF.map(([r, y]) => new THREE.Vector2(r, y));
  const geo = new THREE.LatheGeometry(pts, GORES * 4);
  // выпуклые клинья между лентами
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const th = Math.atan2(z, x) + Math.PI;
    const f = ((th / (2 * Math.PI)) * GORES) % 1;
    const prof = Math.sin(Math.PI * clamp(y / ENV.top));
    const k = 1 + 0.035 * Math.sin(Math.PI * f) * prof;
    p.setXYZ(i, x * k, y, z * k);
  }
  geo.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({ map: TEX.envelope, roughness: 0.62, side: THREE.DoubleSide, transparent: false });
  const env = M(geo, m, 0, 0, 0, g);
  env.userData.orig = p.array.slice();
  g.userData.mesh = env;
  g.userData.mat = m;
  g.userData.k = -1;
  // парашютный клапан на макушке
  const valve = G(g, 0, ENV.top - 0.02, 0);
  M(new THREE.SphereGeometry(0.62, 16, 4, 0, Math.PI * 2, 0, 0.55), new THREE.MeshStandardMaterial({ map: TEX.envelope, roughness: 0.62, side: THREE.DoubleSide }), 0, -0.53, 0, valve);
  M(tor(0.5, 0.025, 4, 20), mat('#3A2A20'), 0, 0.0, 0, valve).rotation.x = Math.PI / 2;
  g.userData.valve = valve;
  // кольцо горла
  M(tor(0.62, 0.03, 4, 24), mat('#3A3F48', { metalness: 0.5 }), 0, 0, 0, g).rotation.x = Math.PI / 2;
  return g;
}
// k = 1 — надут; k → 0 — сдут, морщинистый
export function inflate(g, k) {
  if (Math.abs(g.userData.k - k) < 1e-4) return;
  g.userData.k = k;
  const env = g.userData.mesh, o = env.userData.orig, a = env.geometry.attributes.position;
  for (let i = 0; i < a.count; i++) {
    let x = o[i * 3], y = o[i * 3 + 1], z = o[i * 3 + 2];
    if (k < 1) {
      const th = Math.atan2(z, x);
      const wr = 1 + (1 - k) * (0.22 * Math.sin(7 * th + y * 2.3) + 0.12 * Math.sin(13 * th - y * 4));
      const rk = (0.16 + 0.84 * k) * wr;
      x *= rk; z *= rk;
      y *= 0.8 + 0.2 * k;
    }
    a.setXYZ(i, x, y, z);
  }
  a.needsUpdate = true;
  env.geometry.computeVertexNormals();
  g.userData.valve.position.y = (ENV.top - 0.02) * (0.8 + 0.2 * Math.min(1, k));
  g.userData.valve.scale.setScalar(0.4 + 0.6 * k);
}

// стропы, рама горелки, горелка, баллоны (локально: дно корзины y=0)
export function makeRig() {
  const g = new THREE.Group();
  const steel = mat('#8E98A4', { metalness: 0.6, roughness: 0.35 });
  const W = BASKET.w / 2 - 0.04;
  // стойки от углов корзины к раме горелки
  const top = 2.05;
  for (const sx of [1, -1]) for (const sz of [1, -1]) {
    const a = V(sx * W, BASKET.h, sz * W), b = V(sx * 0.28, top, sz * 0.28);
    const d = V().subVectors(b, a);
    const m = M(cyl(0.022, 0.022, d.length(), 5), mat('#2B2F36'), (a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2, g);
    m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize());
  }
  // рама
  const frame = G(g, 0, top, 0);
  for (const [x, z, sx, sz] of [[0, 0.28, 0.6, 0.04], [0, -0.28, 0.6, 0.04], [0.28, 0, 0.04, 0.6], [-0.28, 0, 0.04, 0.6]]) M(box(sx, 0.04, sz), steel, x, 0, z, frame);
  g.userData.frame = frame;
  // горелка: змеевик + сопла
  const burner = G(frame, 0, 0.06, 0);
  for (let i = 0; i < 4; i++) M(tor(0.17, 0.028, 6, 18), mat('#C9CED4', { metalness: 0.8, roughness: 0.25 }), 0, 0.03 + i * 0.055, 0, burner).rotation.x = Math.PI / 2;
  M(cyl(0.08, 0.1, 0.12, 10), mat('#3A3F48', { metalness: 0.6 }), 0, 0.06, 0, burner);
  for (const s of [1, -1]) M(cyl(0.025, 0.03, 0.1, 6), mat('#2B2F36'), s * 0.06, 0.25, 0, burner);
  // рычаг (бласт-клапан)
  const lever = G(frame, 0.2, -0.05, 0.2);
  M(box(0.05, 0.05, 0.22), mat('#E03A2F'), 0, -0.05, 0.08, lever);
  g.userData.burner = burner;
  g.userData.lever = lever;
  // шланги
  for (const s of [1, -1]) {
    const c = new THREE.CatmullRomCurve3([V(s * 0.08, top - 0.02, 0), V(s * 0.4, 1.6, 0.25), V(s * 0.45, 1.0, 0.4), V(s * 0.42, 0.75, 0.42)]);
    M(new THREE.TubeGeometry(c, 14, 0.018, 5), mat('#2B2F36'), 0, 0, 0, g, false);
  }
  // стропы от рамы к горлу купола (горло на y = top + 0.75)
  const throatY = top + 0.75;
  g.userData.throatY = throatY;
  for (let i = 0; i < 8; i++) {
    const a = i / 8 * Math.PI * 2 + Math.PI / 8;
    const p0 = V(Math.sign(Math.cos(a)) * 0.28, top, Math.sign(Math.sin(a)) * 0.28), p1 = V(Math.cos(a) * 0.62, throatY, Math.sin(a) * 0.62);
    const d = V().subVectors(p1, p0);
    const m = M(cyl(0.01, 0.01, d.length(), 4), mat('#D8C49A'), (p0.x + p1.x) / 2, (p0.y + p1.y) / 2, (p0.z + p1.z) / 2, g, false);
    m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize());
  }
  // красная стропа клапана
  g.userData.valveLine = M(cyl(0.012, 0.012, 1, 4).translate(0, 0.5, 0), mat('#E03A2F'), 0.12, 0.95, -0.15, g, false);
  // вымпел
  const fl = G(g, -0.28, top + 0.02, 0.28);
  M(cyl(0.012, 0.012, 0.5, 4), mat('#2B2F36'), 0, 0.25, 0, fl);
  const flag = M(new THREE.PlaneGeometry(0.34, 0.2, 4, 1).translate(0.17, 0, 0), mat('#FFD23F', { side: THREE.DoubleSide }), 0, 0.4, 0, fl, false);
  g.userData.flag = flag;
  g.userData.flagBase = flag.geometry.attributes.position.array.slice();
  return g;
}
export function waveFlag(rig, t) {
  const f = rig.userData.flag, a = f.geometry.attributes.position, b = rig.userData.flagBase;
  for (let i = 0; i < a.count; i++) {
    const x = b[i * 3];
    a.setZ(i, Math.sin(t * 8 - x * 18) * 0.05 * x / 0.34 * 2);
  }
  a.needsUpdate = true;
}
export function makeTank() {    // пропановый баллон
  const g = new THREE.Group();
  M(new THREE.CapsuleGeometry(0.15, 0.42, 4, 12), mat('#D9DDE2', { metalness: 0.5, roughness: 0.3 }), 0, 0.36, 0, g);
  M(cyl(0.155, 0.155, 0.08, 12), mat('#E03A2F'), 0, 0.42, 0, g);
  M(cyl(0.05, 0.05, 0.08, 8), mat('#3A3F48', { metalness: 0.6 }), 0, 0.75, 0, g);
  M(tor(0.06, 0.015, 4, 10), mat('#3A3F48'), 0, 0.8, 0, g).rotation.x = Math.PI / 2;
  return g;
}

// --------------------------------------------------------------------------- //
// Шар Монгольфье (горло на y=0, низ галереи)
// --------------------------------------------------------------------------- //
export function makeMontgolfier() {
  const g = new THREE.Group();
  const prof = [[0.9, -0.6], [0.9, 0], [1.2, 0.5], [1.9, 1.4], [2.35, 2.5], [2.45, 3.4], [2.3, 4.3], [1.8, 5.1], [1.0, 5.6], [0.01, 5.8]].map(([r, y]) => new THREE.Vector2(r, y));
  M(new THREE.LatheGeometry(prof, 48), new THREE.MeshStandardMaterial({ map: TEX.montgolfier, roughness: 0.75, side: THREE.DoubleSide }), 0, 0, 0, g);
  // галерея и жаровня
  M(tor(0.95, 0.05, 4, 24), mat('#6B4226'), 0, -0.6, 0, g).rotation.x = Math.PI / 2;
  const brazier = G(g, 0, -0.9, 0);
  M(cyl(0.3, 0.2, 0.25, 10), mat('#3A3F48', { metalness: 0.5 }), 0, 0, 0, brazier);
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2;
    const d = V(Math.cos(a) * 0.65, 0.3, Math.sin(a) * 0.65);
    const m = M(cyl(0.012, 0.012, d.length(), 4), mat('#2B2F36'), d.x / 2, d.y / 2, d.z / 2, brazier, false);
    m.quaternion.setFromUnitVectors(V(0, 1, 0), d.clone().normalize());
  }
  g.userData.brazier = brazier;
  // клетка с пассажирами, висит на верёвках
  const cage = G(g, 0, -2.4, 0);
  M(cyl(0.62, 0.62, 0.06, 14), mat('#7A5233'), 0, 0, 0, cage);
  for (let i = 0; i < 14; i++) {
    const a = i / 14 * Math.PI * 2;
    M(cyl(0.015, 0.015, 0.75, 4), mat('#C9A060'), Math.cos(a) * 0.6, 0.38, Math.sin(a) * 0.6, cage, false);
  }
  M(tor(0.6, 0.025, 4, 20), mat('#C9A060'), 0, 0.75, 0, cage).rotation.x = Math.PI / 2;
  M(tor(0.6, 0.025, 4, 20), mat('#C9A060'), 0, 0.38, 0, cage).rotation.x = Math.PI / 2;
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2 + 0.4;
    const p0 = V(Math.cos(a) * 0.6, 0.75, Math.sin(a) * 0.6), p1 = V(Math.cos(a) * 0.9, 1.8, Math.sin(a) * 0.9);
    const d = V().subVectors(p1, p0);
    const m = M(cyl(0.01, 0.01, d.length(), 4), mat('#D8C49A'), (p0.x + p1.x) / 2, (p0.y + p1.y) / 2, (p0.z + p1.z) / 2, cage, false);
    m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize());
  }
  g.userData.cage = cage;
  return g;
}

// --------------------------------------------------------------------------- //
// Животные
// --------------------------------------------------------------------------- //
export function makeSheep(ram = false) {
  const g = new THREE.Group();
  const wool = mat('#F4F1EA', { roughness: 1 });
  const body = G(g, 0, 0.45, 0);
  const pts = [[0, 0, 0, 0.3], [0.2, 0.05, 0.1, 0.22], [-0.2, 0.05, -0.1, 0.22], [0.18, 0.08, -0.12, 0.2], [-0.2, 0.06, 0.12, 0.21], [0, 0.17, 0, 0.22], [0.3, 0.0, 0, 0.18], [-0.3, 0.02, 0, 0.18]];
  for (const [x, y, z, r] of pts) M(ico(r, 1), wool, x, y, z, body);
  const head = G(g, 0.38, 0.55, 0);
  const hm = M(ico(0.14, 1), mat('#2E2A2A'), 0.06, 0, 0, head);
  hm.scale.set(1.35, 1, 0.9);
  M(ico(0.1, 1), wool, -0.02, 0.1, 0, head);
  for (const s of [1, -1]) {
    M(sph(0.035, 8, 6), mat('#FFFFFF'), 0.12, 0.04, s * 0.08, head, false);
    M(sph(0.02, 6, 4), mat('#111111'), 0.14, 0.04, s * 0.095, head, false);
    const ear = M(box(0.12, 0.03, 0.06), mat('#2E2A2A'), -0.02, 0.03, s * 0.14, head);
    ear.rotation.x = s * 0.5;
    if (ram) {
      const horn = M(tor(0.08, 0.03, 5, 12, Math.PI * 1.6), mat('#B89A6A', { roughness: 0.6 }), -0.02, 0.06, s * 0.13, head);
      horn.rotation.set(0, s * 0.2, 0);
    }
  }
  g.userData.head = head;
  g.userData.legs = [];
  for (const [x, z] of [[0.2, 0.12], [0.2, -0.12], [-0.2, 0.12], [-0.2, -0.12]]) {
    const l = G(g, x, 0.3, z);
    M(cyl(0.04, 0.035, 0.3, 5), mat('#2E2A2A'), 0, -0.15, 0, l);
    g.userData.legs.push(l);
  }
  return g;
}
export function makeRooster() {
  const g = new THREE.Group();
  const b = M(ico(0.2, 1), mat('#B8452A', { roughness: 0.7 }), 0, 0.32, 0, g);
  b.scale.set(1.2, 1, 0.85);
  M(ico(0.15, 1), mat('#E8A23A'), 0.08, 0.42, 0, g).scale.set(1, 1.2, 0.8);
  const head = G(g, 0.18, 0.62, 0);
  M(ico(0.1, 1), mat('#C9552E'), 0, 0, 0, head);
  for (let i = 0; i < 3; i++) M(sph(0.04, 8, 6), mat('#E8262A'), -0.04 + i * 0.04, 0.1 + (i === 1 ? 0.02 : 0), 0, head, false);
  M(cone(0.035, 0.1, 5).rotateZ(-Math.PI / 2), mat('#FFC72C'), 0.12, -0.01, 0, head);
  M(sph(0.035, 8, 6), mat('#E8262A'), 0.08, -0.08, 0, head, false).scale.y = 1.5;
  for (const s of [1, -1]) { M(sph(0.025, 6, 4), mat('#FFFFFF'), 0.05, 0.03, s * 0.07, head, false); M(sph(0.014, 6, 4), mat('#111'), 0.06, 0.03, s * 0.085, head, false); }
  g.userData.head = head;
  // хвост — веер перьев
  const tail = G(g, -0.2, 0.42, 0);
  const cols = ['#1F4A3A', '#2B2F36', '#E8A23A', '#1F4A3A', '#B8452A'];
  for (let i = 0; i < 5; i++) {
    const f = M(new THREE.CapsuleGeometry(0.035, 0.32, 3, 6), mat(cols[i]), 0, 0.16, 0, G(tail));
    f.parent.rotation.z = 0.25 + i * 0.22;
    f.parent.rotation.x = (i - 2) * 0.12;
  }
  for (const s of [1, -1]) M(cyl(0.015, 0.015, 0.2, 4), mat('#E8A23A'), 0, 0.1, s * 0.07, g);
  return g;
}
export function makeGoose() {
  const g = new THREE.Group();
  const b = M(ico(0.24, 1), mat('#8F8A80', { roughness: 0.8 }), 0, 0, 0, g);
  b.scale.set(1.6, 0.72, 0.75);
  M(ico(0.2, 1), mat('#E8E2D6'), -0.05, -0.08, 0, g).scale.set(1.4, 0.5, 0.65);
  const neck = M(cyl(0.04, 0.07, 0.55, 6).rotateZ(-Math.PI / 2 + 0.12), mat('#1E1C1A'), 0.56, 0.05, 0, g);
  const head = G(g, 0.86, 0.09, 0);
  M(ico(0.075, 1), mat('#1E1C1A'), 0, 0, 0, head).scale.set(1.3, 0.9, 0.85);
  M(ico(0.05, 1), mat('#FFFFFF'), -0.01, -0.03, 0, head).scale.set(1.1, 0.8, 1.5);
  M(cone(0.03, 0.12, 5).rotateZ(-Math.PI / 2), mat('#2A2624'), 0.11, -0.01, 0, head);
  for (const s of [1, -1]) M(sph(0.018, 6, 4), mat('#111'), 0.04, 0.025, s * 0.05, head, false);
  M(cone(0.1, 0.2, 5).rotateZ(Math.PI / 2), mat('#5A554E'), -0.42, 0.02, 0, g).scale.z = 0.5;
  g.userData.wings = [];
  for (const s of [1, -1]) {
    const w = G(g, 0.02, 0.08, s * 0.1);
    const ww = M(box(0.42, 0.03, 0.45), mat('#857E72'), 0, 0, s * 0.24, w);
    M(box(0.28, 0.031, 0.32), mat('#5E574E'), -0.07, 0, s * 0.6, w).rotation.y = -s * 0.25;
    M(box(0.14, 0.032, 0.2), mat('#2E2A26'), -0.13, 0, s * 0.82, w).rotation.y = -s * 0.45;
    ww.rotation.y = -s * 0.1;
    g.userData.wings.push(w);
  }
  for (const s of [1, -1]) M(cyl(0.012, 0.012, 0.14, 4).rotateZ(Math.PI / 2), mat('#F0A07A'), -0.32, -0.12, s * 0.05, g, false);
  void neck;
  return g;
}
export function flap(bird, t, speed = 9, amp = 0.7, seed = 0) {
  const a = Math.sin(t * speed + seed) * amp;
  bird.userData.wings.forEach((w, i) => { w.rotation.x = (i ? -1 : 1) * a; });
}
export function makeCow() {
  const g = new THREE.Group();
  const body = M(box(1.0, 0.5, 0.5), mat('#F6F3EE'), 0, 0.72, 0, g);
  body.geometry = new THREE.CapsuleGeometry(0.27, 0.6, 4, 10).rotateZ(Math.PI / 2);
  for (const [x, y, z, r] of [[0.15, 0.85, 0.24, 0.14], [-0.25, 0.75, 0.25, 0.12], [-0.1, 0.92, -0.2, 0.16], [0.3, 0.7, -0.24, 0.1]]) {
    const s = M(sph(r, 10, 6), mat('#2B2626'), x, y, z, g, false);
    s.scale.z = 0.25;
  }
  const head = G(g, 0.62, 0.9, 0);
  M(box(0.3, 0.28, 0.26), mat('#F6F3EE'), 0, 0, 0, head);
  M(box(0.16, 0.18, 0.28), mat('#F2B6B0'), 0.17, -0.06, 0, head);
  for (const s of [1, -1]) {
    M(cone(0.03, 0.14, 5), mat('#E8DCC3'), -0.04, 0.2, s * 0.1, head).rotation.z = -0.3;
    M(box(0.06, 0.05, 0.14), mat('#2B2626'), -0.06, 0.08, s * 0.18, head);
    M(sph(0.035, 8, 6), mat('#FFFFFF'), 0.1, 0.06, s * 0.13, head, false);
    M(sph(0.02, 6, 4), mat('#111'), 0.12, 0.06, s * 0.14, head, false);
  }
  g.userData.head = head;
  for (const [x, z] of [[0.35, 0.15], [0.35, -0.15], [-0.35, 0.15], [-0.35, -0.15]]) M(cyl(0.06, 0.05, 0.5, 6), mat('#F6F3EE'), x, 0.25, z, g);
  M(sph(0.09, 8, 6), mat('#F2B6B0'), -0.15, 0.45, 0, g, false);
  M(cyl(0.015, 0.015, 0.5, 4), mat('#2B2626'), -0.62, 0.62, 0, g).rotation.z = -0.3;
  return g;
}

// --------------------------------------------------------------------------- //
// Ферма и пейзаж
// --------------------------------------------------------------------------- //
function gable(w, h, d, color) {   // двускатная крыша как треугольная призма
  const s = new THREE.Shape();
  s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(0, h); s.closePath();
  const geo = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }).translate(0, 0, -d / 2);
  return new THREE.Mesh(geo, mat(color, { roughness: 0.8 }));
}
export function makeHouse(wall = '#F2E4C4', roof = '#C8402E') {
  const g = new THREE.Group();
  M(box(3, 2, 2.4), mat(wall), 0, 1, 0, g);
  const r = gable(3.5, 1.5, 2.8, roof);
  r.position.y = 2; r.castShadow = true; g.add(r);
  M(box(0.35, 1, 0.35), mat('#8A5A3A'), 0.8, 2.8, -0.5, g);
  M(box(0.6, 1.1, 0.06), mat('#7A4A2A'), 0, 0.55, 1.21, g);
  for (const x of [-0.95, 0.95]) {
    M(box(0.55, 0.5, 0.06), mat('#9FD8FF', { emissive: '#2A5A70', roughness: 0.2 }), x, 1.2, 1.21, g, false);
    M(box(0.7, 0.08, 0.1), mat('#FFFFFF'), x, 0.92, 1.24, g, false);
  }
  g.userData.chimney = V(0.8, 3.4, -0.5);
  return g;
}
export function makeBarn() {
  const g = new THREE.Group();
  M(box(4, 2.6, 3.2), mat('#B8352A'), 0, 1.3, 0, g);
  const r = gable(4.4, 1.7, 3.6, '#4A4E58');
  r.position.y = 2.6; r.rotation.y = Math.PI / 2; r.castShadow = true; g.add(r);
  M(box(1.6, 1.8, 0.06), mat('#8E2A20'), 2.01, 0.9, 0, g).rotation.y = Math.PI / 2;
  for (const s of [1, -1]) M(box(0.08, 2.3, 0.1), mat('#FFFFFF'), 2.04, 0.9, 0, g).rotation.set(0, Math.PI / 2, s * 0.72);
  return g;
}
export function makeWindmill() {
  const g = new THREE.Group();
  M(cyl(0.9, 1.4, 5, 8), mat('#F4EEE2'), 0, 2.5, 0, g);
  M(cone(1.15, 1.4, 8), mat('#C8402E'), 0, 5.7, 0, g);
  M(box(0.5, 0.8, 0.06), mat('#7A4A2A'), 0, 0.4, 1.35, g);
  const hub = G(g, 0, 5.2, 1.15);
  M(cyl(0.18, 0.18, 0.4, 8).rotateX(Math.PI / 2), mat('#5A3A2A'), 0, 0, 0, hub);
  const sails = G(hub, 0, 0, 0.22);
  for (let i = 0; i < 4; i++) {
    const a = G(sails);
    a.rotation.z = i * Math.PI / 2;
    M(box(0.12, 3.4, 0.08), mat('#6B4226'), 0, 1.7, 0, a);
    const s = M(box(0.75, 2.6, 0.03), mat('#F4EEE2', { roughness: 1 }), 0.42, 2.0, 0.02, a);
    s.castShadow = true;
    for (let k = 0; k < 5; k++) M(box(0.75, 0.04, 0.05), mat('#6B4226'), 0.42, 0.8 + k * 0.6, 0.03, a, false);
  }
  g.userData.sails = sails;
  return g;
}
export function makeHaystack() {
  const g = new THREE.Group();
  const prof = [[2.0, 0], [2.15, 0.5], [2.05, 1.2], [1.7, 1.9], [1.1, 2.5], [0.4, 2.85], [0.01, 2.92]].map(([r, y]) => new THREE.Vector2(r, y));
  const geo = new THREE.LatheGeometry(prof, 22);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const n = 1 + 0.06 * Math.sin(p.getX(i) * 5 + p.getY(i) * 3) * Math.cos(p.getZ(i) * 4);
    p.setXYZ(i, p.getX(i) * n, p.getY(i), p.getZ(i) * n);
  }
  geo.computeVertexNormals();
  M(geo, new THREE.MeshStandardMaterial({ map: TEX.hay, roughness: 1 }), 0, 0, 0, g);
  // торчащие соломинки
  const st = new THREE.InstancedMesh(cyl(0.012, 0.012, 0.4, 3), mat('#F0CF6A'), 90);
  const d = new THREE.Object3D();
  for (let i = 0; i < 90; i++) {
    const a = hash(i) * Math.PI * 2, y = hash(i + 50) * 2.6;
    const r = Math.max(0.1, lerp(2.1, 0.2, (y / 2.9) ** 1.4));
    d.position.set(Math.cos(a) * r, y + 0.1, Math.sin(a) * r);
    d.rotation.set(hash(i + 3) * 2 - 1, a, Math.PI / 2 * (0.4 + hash(i + 9) * 0.6));
    d.updateMatrix();
    st.setMatrixAt(i, d.matrix);
  }
  g.add(st);
  // вилы, воткнутые в стог
  const fork = G(g, 1.4, 1.2, 1.2);
  fork.rotation.set(0.4, 0, -0.5);
  M(cyl(0.025, 0.025, 2.0, 5), mat('#8A5A2C'), 0, 0.4, 0, fork);
  for (const x of [-0.08, 0, 0.08]) M(cyl(0.01, 0.01, 0.35, 4), mat('#8E98A4', { metalness: 0.6 }), x, -0.72, 0, fork);
  return g;
}
export function makeFence(points, h = 0.75) {
  const geos = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [x0, y0, z0] = points[i], [x1, y1, z1] = points[i + 1];
    const d = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(d / 2.2));
    const ang = Math.atan2(z1 - z0, x1 - x0);
    for (let k = 0; k <= n; k++) {
      const f = k / n;
      geos.push(new THREE.BoxGeometry(0.1, h, 0.1).translate(lerp(x0, x1, f), lerp(y0, y1, f) + h / 2, lerp(z0, z1, f)));
    }
    for (const yy of [h * 0.45, h * 0.85]) {
      const r = new THREE.BoxGeometry(d, 0.06, 0.04).rotateY(-ang).translate((x0 + x1) / 2, (y0 + y1) / 2 + yy, (z0 + z1) / 2);
      geos.push(r);
    }
  }
  return geos;
}

// --------------------------------------------------------------------------- //
// Реквизит
// --------------------------------------------------------------------------- //
export function makeOar() {
  const g = new THREE.Group();
  M(cyl(0.025, 0.025, 1.5, 6), mat('#B98A57'), 0, -0.35, 0, g);
  M(box(0.2, 0.45, 0.03), mat('#A97A4B'), 0, -1.25, 0, g);
  return g;
}
export function makeThermos() {
  const g = new THREE.Group();
  M(cyl(0.08, 0.08, 0.34, 12), mat('#4A8FD6', { metalness: 0.4, roughness: 0.3 }), 0, 0.17, 0, g);
  M(cyl(0.085, 0.085, 0.1, 12), mat('#E03A2F'), 0, 0.37, 0, g);
  M(cyl(0.083, 0.083, 0.03, 12), mat('#C9CED4', { metalness: 0.7 }), 0, 0.04, 0, g);
  return g;
}
export function makeCup() {
  const g = new THREE.Group();
  M(cyl(0.065, 0.05, 0.1, 10), mat('#E03A2F'), 0, 0.05, 0, g);
  M(cyl(0.06, 0.06, 0.005, 10), mat('#7A4A1A', { roughness: 0.2 }), 0, 0.095, 0, g, false);
  return g;
}
export function makeRadio() {
  const g = new THREE.Group();
  M(box(0.16, 0.28, 0.08), mat('#2B2F36', { roughness: 0.4 }), 0, 0.14, 0, g);
  M(box(0.11, 0.08, 0.01), mat('#9FE8B0', { emissive: '#2A6A3A' }), 0, 0.2, 0.045, g, false);
  for (let i = 0; i < 3; i++) M(box(0.03, 0.02, 0.01), mat('#FFC72C'), -0.04 + i * 0.04, 0.08, 0.045, g, false);
  M(cyl(0.01, 0.01, 0.3, 4), mat('#2B2F36'), 0.05, 0.43, 0, g);
  M(sph(0.018, 6, 4), mat('#E03A2F'), 0.05, 0.58, 0, g, false);
  return g;
}
export function makeAltimeter() {
  const g = new THREE.Group();
  M(cyl(0.16, 0.16, 0.06, 18).rotateX(Math.PI / 2), mat('#3A3F48', { metalness: 0.5 }), 0, 0, 0, g);
  M(new THREE.CircleGeometry(0.135, 20), mat('#F8F4E8'), 0, 0, 0.032, g, false);
  for (let i = 0; i < 10; i++) {
    const a = i / 10 * Math.PI * 2;
    M(box(0.008, 0.03, 0.005), mat('#1B1B24'), Math.sin(a) * 0.11, Math.cos(a) * 0.11, 0.034, g, false).rotation.z = -a;
  }
  const needle = G(g, 0, 0, 0.036);
  M(box(0.012, 0.1, 0.004), mat('#E03A2F'), 0, 0.045, 0, needle, false);
  g.userData.needle = needle;
  return g;
}
export function makeLog() {
  const g = new THREE.Group();
  M(cyl(0.08, 0.08, 0.5, 7).rotateZ(Math.PI / 2), new THREE.MeshStandardMaterial({ map: TEX.wood, roughness: 0.9 }), 0, 0, 0, g);
  for (const s of [1, -1]) M(new THREE.CircleGeometry(0.075, 7).rotateY(s * Math.PI / 2), mat('#E2B880'), s * 0.251, 0, 0, g, false);
  return g;
}
export function makeCampfire() {
  const g = new THREE.Group();
  for (let i = 0; i < 9; i++) {
    const a = i / 9 * Math.PI * 2;
    M(ico(0.13, 0), mat('#7A7E86'), Math.cos(a) * 0.5, 0.06, Math.sin(a) * 0.5, g);
  }
  for (let i = 0; i < 5; i++) {
    const l = M(cyl(0.05, 0.05, 0.7, 6), mat('#6B4226'), 0, 0.22, 0, g);
    l.rotation.set(0.9, i * 1.25, 0);
    l.position.set(Math.cos(i * 1.25) * 0.12, 0.2, -Math.sin(i * 1.25) * 0.12);
  }
  return g;
}
export function makeNeedle() {
  const g = new THREE.Group();
  M(cyl(0.02, 0.005, 0.6, 6), mat('#DDE3EA', { metalness: 0.8, roughness: 0.2 }), 0, 0, 0, g);
  M(tor(0.025, 0.007, 4, 8), mat('#DDE3EA', { metalness: 0.8 }), 0, 0.31, 0, g);
  return g;
}
// тёплая одежда и прочие аксессуары персонажа (крепятся к P.hips / P.head)
export function makeScarf(c1 = '#E03A2F', c2 = '#FFFFFF') {
  const g = new THREE.Group();
  for (let i = 0; i < 8; i++) {
    const s = M(tor(0.19, 0.06, 6, 3, Math.PI / 4 + 0.05), mat(i % 2 ? c1 : c2), 0, 0, 0, g, false);
    s.rotation.set(Math.PI / 2, 0, i * Math.PI / 4);
  }
  const tail = M(box(0.12, 0.34, 0.04), mat(c1), 0.1, -0.16, 0.2, g, false);
  tail.rotation.z = 0.15;
  M(box(0.12, 0.06, 0.042), mat(c2), 0.11, -0.22, 0.2, g, false).rotation.z = 0.15;
  return g;
}
export function makeJacket(color = '#FF7A2F') {
  const g = new THREE.Group();
  for (let i = 0; i < 4; i++) {
    const r = M(cyl(0.245 + (i % 2) * 0.012, 0.26, 0.12, 10), mat(color, { roughness: 0.55 }), 0, 0.06 + i * 0.11, 0, g);
    r.scale.z = 0.95;
  }
  M(box(0.03, 0.42, 0.03), mat('#2B2F36'), 0, 0.22, 0.26, g, false);
  return g;
}
export function makeVest() {
  const g = new THREE.Group();
  M(cyl(0.225, 0.26, 0.34, 10, 1, true), mat('#FF6A1F', { side: THREE.DoubleSide, emissive: '#3A1000' }), 0, 0.22, 0, g);
  M(cyl(0.232, 0.25, 0.06, 10, 1, true), mat('#E8F0F0', { emissive: '#666', metalness: 0.4, side: THREE.DoubleSide }), 0, 0.17, 0, g);
  return g;
}
export function makeIce() {
  const g = new THREE.Group();
  const m = own('#BFEFFF', { transparent: true, opacity: 0.45, roughness: 0.05, metalness: 0.1, emissive: '#2A6A8A', depthWrite: false });
  const blk = M(new THREE.DodecahedronGeometry(0.62, 0), m, 0, 0.78, 0, g, false);
  blk.scale.set(0.95, 1.45, 0.9);
  blk.renderOrder = 4;
  for (let i = 0; i < 7; i++) {
    const a = i / 7 * Math.PI * 2;
    const hh = 0.22 + hash(i) * 0.18;
    M(cone(0.04, hh, 5).rotateX(Math.PI), mat('#E8FBFF', { emissive: '#4A8AAA', roughness: 0.1 }), Math.cos(a) * 0.34, 1.33 - hh / 2, Math.sin(a) * 0.34, g, false);
  }
  g.userData.m = m;
  return g;
}
export function makeSoot() {   // сажа на лице (на P.head)
  const g = new THREE.Group();
  for (let i = 0; i < 9; i++) {
    const a = -1.0 + hash(i) * 2.0, b = -0.6 + hash(i + 5) * 1.0;
    const s = M(sph(0.06 + hash(i + 9) * 0.05, 8, 6), mat('#2A2626', { roughness: 1 }), Math.sin(a) * 0.33, Math.sin(b) * 0.3, Math.cos(a) * 0.33 * Math.cos(b), g, false);
    s.scale.z = 0.25;
    s.lookAt(0, 0, 0);
  }
  return g;
}
export function makeSteeringWheel() {
  const g = new THREE.Group();
  M(tor(0.4, 0.04, 6, 24), mat('#8A5A2C'), 0, 0, 0, g);
  for (let i = 0; i < 8; i++) {
    const s = M(cyl(0.02, 0.02, 0.8, 4), mat('#8A5A2C'), 0, 0, 0, g);
    s.rotation.z = i * Math.PI / 8;
  }
  M(cyl(0.08, 0.08, 0.08, 10).rotateX(Math.PI / 2), mat('#6B4226'), 0, 0, 0, g);
  return g;
}
