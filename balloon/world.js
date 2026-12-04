// Мир серии «Ваня строит воздушный шар»: холмы с лоскутными полями (canvas-текстура), луг с травой и цветами,
// качающимися на ветру, лес, ферма с мельницей, озеро и река с рябью, горы со снегом, облака, живность.
import {
  THREE, W, H, M, G, mat, own, reg, hash, lerp, clamp, V,
  makeChar, makeDuck, makeHammer, Pool,
} from '../sub3d/engine.js';
import {
  WIND, windify, FLAME_T, flameMat, makeFlame, TEX, BASKET, ENV, makeBasket, makeEnvelope, makeRig, makeTank, makeMontgolfier,
  makeSheep, makeRooster, makeGoose, makeCow, makeHouse, makeBarn, makeWindmill, makeHaystack, makeFence, makeOar, makeThermos,
  makeCup, makeRadio, makeAltimeter, makeLog, makeCampfire, makeNeedle, makeScarf, makeJacket, makeVest, makeIce, makeSoot, makeSteeringWheel,
} from './props.js';
import { mergeGeometries as _merge } from '../sub3d/node_modules/three/examples/jsm/utils/BufferGeometryUtils.js';
const mergeGeometries = gs => _merge(gs.map(g => (g.index ? g.toNonIndexed() : g)));

export const scene = new THREE.Scene();
export const camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 9000);
export const E = {};
const smooth = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };

// --------------------------------------------------------------------------- //
// Рельеф
// --------------------------------------------------------------------------- //
export const LAKE = { x: -70, z: -150, r: 30 };
export const WL = -0.45;          // уровень воды
export const HAY = { x: 6.5, z: -6 };
export function hgt(x, z) {
  let h = 11 + 5.5 * Math.sin(x * 0.011 + 1.3) * Math.cos(z * 0.009 + 0.4) + 3.2 * Math.sin(x * 0.023 + z * 0.017)
    + 1.6 * Math.sin(x * 0.051 - z * 0.043 + 2) + 0.5 * Math.sin(x * 0.13 + z * 0.11);
  const d = Math.hypot(x, z);
  h *= smooth(24, 80, d);
  // озеро
  const dl = Math.hypot(x - LAKE.x, z - LAKE.z);
  h *= smooth(LAKE.r * 0.9, LAKE.r * 2.6, dl);
  h = lerp(-3.2, h, smooth(LAKE.r * 0.55, LAKE.r * 1.15, dl));
  // река: от озера на запад
  if (x < LAKE.x + 5) {
    const zc = riverZ(x), dr = Math.abs(z - zc);
    const on = smooth(LAKE.x + 5, LAKE.x - 25, x);
    h = lerp(h, h * smooth(5, 45, dr), on);
    h = lerp(h, lerp(-2.4, h, smooth(4, 11, dr)), on);
  }
  // дальнее кольцо: плавный подъём к горам
  h += smooth(900, 2600, d) * (30 + 25 * Math.sin(Math.atan2(z, x) * 5));
  return h;
}
export const riverZ = x => LAKE.z + 26 * Math.sin((x - LAKE.x) * 0.012) - (x - LAKE.x) * 0.25;

// текстура полей 2048² на квадрат [-700, 700]
const TS = 2048, TE = 700;
const px = x => (x + TE) / (2 * TE) * TS;
export const FORESTS = [];
{
  const spots = [[-120, -40, 45], [-150, 60, 60], [90, -110, 55], [160, 20, 40], [40, 140, 50], [-60, 170, 45], [220, -200, 70], [-230, -60, 60],
    [-250, 180, 80], [300, 120, 70], [120, -280, 75], [-160, -280, 60], [380, -60, 60], [-380, 40, 70], [0, -330, 55], [260, 300, 80], [-330, 320, 70],
    [-20, -95, 26], [48, -70, 22], [-40, -60, 18], [470, 260, 90], [-480, -260, 90], [520, -380, 80], [-120, 420, 80], [90, 470, 80]];
  for (const [x, z, r] of spots) FORESTS.push({ x, z, r });
}
const inForest = (x, z) => FORESTS.some(f => Math.hypot(x - f.x, z - f.z) < f.r * (0.8 + 0.25 * Math.sin(Math.atan2(z - f.z, x - f.x) * 5 + f.x)));
function paintGround() {
  const c = document.createElement('canvas');
  c.width = c.height = TS;
  const x = c.getContext('2d');
  const S = TS / (2 * TE);    // пикселей на единицу
  x.fillStyle = '#6DAE45';
  x.fillRect(0, 0, TS, TS);
  // крупные пятна оттенков
  for (let i = 0; i < 420; i++) {
    const cx = hash(i) * TS, cy = hash(i + 500) * TS, r = (20 + hash(i + 900) * 70) * S;
    const g = x.createRadialGradient(cx, cy, 0, cx, cy, r);
    const col = i % 3 === 0 ? '120,186,72' : i % 3 === 1 ? '86,150,58' : '150,190,80';
    g.addColorStop(0, `rgba(${col},0.45)`); g.addColorStop(1, `rgba(${col},0)`);
    x.fillStyle = g; x.fillRect(cx - r, cy - r, 2 * r, 2 * r);
  }
  // лоскутные поля в повёрнутой сетке
  const ang = 0.35, ca = Math.cos(ang), sa = Math.sin(ang);
  const FT = [
    { c: '#E6C35C', r: '#C9A23E' }, { c: '#86C64E', r: '#6EAE3C' }, { c: '#9C6C44', r: '#7E5432' }, { c: '#BBD86C', r: '#A2C455' },
    { c: '#E9CF6E', r: '#D1B04A' }, { c: '#5FA845', r: '#4E933A' }, { c: '#A792D6', r: '#8C76C0' }, { c: '#F2C531', r: '#D9A820' },
  ];
  const cw = 54, ch = 36;
  for (let i = -16; i <= 16; i++) for (let j = -22; j <= 22; j++) {
    const u0 = i * cw, v0 = j * ch;
    const cu = u0 + cw / 2, cv = v0 + ch / 2;
    const wx = cu * ca - cv * sa, wz = cu * sa + cv * ca;
    const d = Math.hypot(wx, wz);
    if (d < 95 || Math.abs(wx) > TE + 40 || Math.abs(wz) > TE + 40) continue;
    if (Math.hypot(wx - LAKE.x, wz - LAKE.z) < LAKE.r * 2.1) continue;
    if (wx < LAKE.x + 10 && Math.abs(wz - riverZ(wx)) < 30) continue;
    if (inForest(wx, wz)) continue;
    const h = hash(i * 31 + j * 17);
    if (h < 0.12) continue;
    const ft = FT[Math.floor(hash(i * 7 + j * 13 + 5) * FT.length)];
    const ins = 1.4;
    const corner = (u, v) => { const X = u * ca - v * sa, Z = u * sa + v * ca; return [px(X), px(Z)]; };
    const q = [corner(u0 + ins, v0 + ins), corner(u0 + cw - ins, v0 + ins), corner(u0 + cw - ins, v0 + ch - ins), corner(u0 + ins, v0 + ch - ins)];
    x.beginPath(); q.forEach(([a, b], k) => (k ? x.lineTo(a, b) : x.moveTo(a, b))); x.closePath();
    x.fillStyle = ft.c; x.fill();
    // борозды
    x.save(); x.clip();
    x.strokeStyle = ft.r; x.lineWidth = 1.1;
    const along = hash(i + j * 3) > 0.5;
    for (let k = 0; k < 24; k++) {
      const f = k / 24;
      const a = along ? corner(u0, v0 + f * ch) : corner(u0 + f * cw, v0), b = along ? corner(u0 + cw, v0 + f * ch) : corner(u0 + f * cw, v0 + ch);
      x.beginPath(); x.moveTo(a[0], a[1]); x.lineTo(b[0], b[1]); x.stroke();
    }
    x.restore();
    // живая изгородь
    if (hash(i * 5 + j) > 0.45) {
      x.strokeStyle = '#3E7A34'; x.lineWidth = 2.2;
      x.beginPath(); x.moveTo(q[0][0], q[0][1]); x.lineTo(q[1][0], q[1][1]); x.stroke();
    }
  }
  // леса
  for (const f of FORESTS) {
    for (let k = 0; k < 140; k++) {
      const a = hash(k + f.x) * Math.PI * 2, rr = Math.sqrt(hash(k * 3 + f.z)) * f.r;
      const X = f.x + Math.cos(a) * rr, Z = f.z + Math.sin(a) * rr;
      if (!inForest(X, Z)) continue;
      x.fillStyle = k % 2 ? '#2F6B30' : '#3A7A36';
      x.beginPath(); x.arc(px(X), px(Z), (5 + hash(k) * 6) * S, 0, Math.PI * 2); x.fill();
    }
  }
  // дороги
  const road = (pts, w) => {
    x.lineCap = x.lineJoin = 'round';
    for (const [lw, col] of [[w + 2, '#B7955E'], [w, '#D6B98A']]) {
      x.strokeStyle = col; x.lineWidth = lw * S;
      x.beginPath(); pts.forEach(([a, b], k) => (k ? x.lineTo(px(a), px(b)) : x.moveTo(px(a), px(b)))); x.stroke();
    }
  };
  road([[-6, 22], [-14, -2], [-22, -26], [-26, -48], [-40, -90], [-55, -122]], 3.2);
  road([[-26, -48], [40, -80], [120, -95], [260, -120], [700, -170]], 3.5);
  road([[-14, -2], [-90, 30], [-200, 50], [-700, 90]], 3.5);
  // река и озеро
  x.lineCap = 'round';
  const riv = [];
  for (let X = LAKE.x; X > -TE - 50; X -= 6) riv.push([X, riverZ(X)]);
  for (const [lw, col] of [[20, '#D8C48A'], [13, '#3E86A8']]) {
    x.strokeStyle = col; x.lineWidth = lw * S;
    x.beginPath(); riv.forEach(([a, b], k) => (k ? x.lineTo(px(a), px(b)) : x.moveTo(px(a), px(b)))); x.stroke();
  }
  x.fillStyle = '#D8C48A'; x.beginPath(); x.arc(px(LAKE.x), px(LAKE.z), LAKE.r * 1.22 * S, 0, Math.PI * 2); x.fill();
  x.fillStyle = '#3E86A8'; x.beginPath(); x.arc(px(LAKE.x), px(LAKE.z), LAKE.r * 1.02 * S, 0, Math.PI * 2); x.fill();
  // луг вокруг старта
  const mg = x.createRadialGradient(px(0), px(0), 0, px(0), px(0), 60 * S);
  mg.addColorStop(0, 'rgba(132,196,78,1)'); mg.addColorStop(0.6, 'rgba(120,186,70,0.8)'); mg.addColorStop(1, 'rgba(120,186,70,0)');
  x.fillStyle = mg; x.fillRect(px(-60), px(-60), 120 * S, 120 * S);
  // мелкая фактура
  for (let i = 0; i < 40000; i++) {
    const v = hash(i * 3 + 1);
    x.fillStyle = v < 0.4 ? 'rgba(40,80,20,0.18)' : v < 0.8 ? 'rgba(200,230,120,0.14)' : 'rgba(255,255,255,0.1)';
    x.fillRect(hash(i) * TS, hash(i + 7e4) * TS, 1 + hash(i + 1e5) * 2, 1 + hash(i + 2e5) * 2);
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  return t;
}
{
  const N = 230;
  const warp = u => 1050 * u + 2950 * u ** 5;
  const pos = new Float32Array((N + 1) * (N + 1) * 3), uv = new Float32Array((N + 1) * (N + 1) * 2), idx = [];
  for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) {
    const X = warp(-1 + 2 * i / N), Z = warp(-1 + 2 * j / N);
    const k = j * (N + 1) + i;
    pos.set([X, hgt(X, Z), Z], k * 3);
    uv.set([px(X) / TS, 1 - px(Z) / TS], k * 2);
    if (i < N && j < N) idx.push(k, k + N + 1, k + 1, k + 1, k + N + 1, k + N + 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  E.groundTex = paintGround();
  E.groundM = new THREE.MeshStandardMaterial({ map: E.groundTex, roughness: 1 });
  E.ground = reg(new THREE.Mesh(g, E.groundM), scene);
  E.ground.receiveShadow = true;
}

// --------------------------------------------------------------------------- //
// Вода (озеро и река): рябь в нормалях
// --------------------------------------------------------------------------- //
{
  E.waterM = new THREE.MeshStandardMaterial({ color: '#3C9BC4', roughness: 0.08, metalness: 0.2, emissive: '#0E3A52', emissiveIntensity: 0.6 });
  E.waterM.onBeforeCompile = sh => {
    sh.uniforms.uT = WIND;
    sh.vertexShader = 'varying vec3 vWPw;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvWPw = (modelMatrix * vec4(position, 1.0)).xyz;');
    sh.fragmentShader = 'uniform float uT;\nvarying vec3 vWPw;\n' + sh.fragmentShader.replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
      {
        vec2 q = vWPw.xz;
        float dx = sin(q.x * 0.9 + uT * 1.7) * 0.5 + sin(q.x * 2.3 + q.y * 1.1 + uT * 2.9) * 0.3 + sin(q.y * 3.7 - uT * 3.3 + q.x * 0.7) * 0.2;
        float dz = cos(q.y * 1.1 + uT * 1.3) * 0.5 + cos(q.y * 2.9 - q.x * 1.3 + uT * 2.3) * 0.3 + cos(q.x * 4.1 + uT * 3.7) * 0.2;
        normal = normalize(normal + (viewMatrix * vec4(dx * 0.14, 0.0, dz * 0.14, 0.0)).xyz);
      }`);
  };
  E.water = new THREE.Mesh(new THREE.PlaneGeometry(1600, 1600).rotateX(-Math.PI / 2), E.waterM);
  E.water.position.set(-300, WL, -150);
  reg(E.water, scene);
  E.water.receiveShadow = true;
}

// --------------------------------------------------------------------------- //
// Небо: градиент + солнце; облака
// --------------------------------------------------------------------------- //
E.skyU = {
  top: { value: new THREE.Color('#3E95E0') }, hor: { value: new THREE.Color('#CDEBFF') }, bot: { value: new THREE.Color('#A9D3EA') },
  sunDir: { value: V(-0.45, 0.42, 0.78).normalize() }, sunCol: { value: new THREE.Color('#FFF2D0') },
};
E.sky = reg(new THREE.Mesh(new THREE.SphereGeometry(7000, 32, 16), new THREE.ShaderMaterial({
  uniforms: E.skyU,
  vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * modelViewMatrix * vec4(position,1.0); p.z = p.w * 0.99995; gl_Position = p; }',
  fragmentShader: `uniform vec3 top; uniform vec3 hor; uniform vec3 bot; uniform vec3 sunDir; uniform vec3 sunCol; varying vec3 vD;
    void main(){ vec3 d = normalize(vD); float y = d.y;
      vec3 c = y > 0.0 ? mix(hor, top, pow(y, 0.5)) : mix(hor, bot, pow(-y, 0.35));
      float s = max(dot(d, normalize(sunDir)), 0.0);
      c += sunCol * (pow(s, 900.0) * 3.0 + pow(s, 40.0) * 0.35 + pow(s, 6.0) * 0.12);
      gl_FragColor = vec4(c, 1.0); }`,
  side: THREE.BackSide, depthWrite: false, fog: false,
})), scene);
E.sky.renderOrder = -10;
E.sky.frustumCulled = false;
{
  const N = 64, P = 7;
  const cm = new THREE.MeshStandardMaterial({ color: '#FFFFFF', roughness: 1, emissive: '#9DB6CF', emissiveIntensity: 0.42 });
  E.cloudM = cm;
  const im = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 2), cm, N * P);
  const d = new THREE.Object3D();
  E.cloudList = [];
  let n = 0;
  for (let i = 0; i < N; i++) {
    const a = hash(i * 3) * Math.PI * 2, r = 150 + hash(i * 5) * 1700;
    const cx = Math.cos(a) * r, cz = Math.sin(a) * r, cy = 120 + hash(i * 7) * 170, s = 14 + hash(i * 11) * 18;
    E.cloudList.push([cx, cy, cz, s]);
    for (let k = 0; k < P; k++) {
      const ox = (k - 3) * s * 0.55 + (hash(i * 13 + k) - 0.5) * s * 0.4, oy = (hash(i * 17 + k) - 0.2) * s * 0.35 * (1 - Math.abs(k - 3) / 4), oz = (hash(i * 19 + k) - 0.5) * s * 0.6;
      const ss = s * (0.55 + 0.45 * (1 - Math.abs(k - 3) / 3.5)) * (0.8 + hash(i + k) * 0.4);
      d.position.set(cx + ox, cy + oy, cz + oz);
      d.scale.set(ss, ss * 0.72, ss);
      d.updateMatrix();
      im.setMatrixAt(n++, d.matrix);
    }
  }
  im.count = n;
  E.clouds = reg(G(), scene);
  E.clouds.add(im);
  // облака-«ориентиры» рядом с шаром (ими управляют сцены)
  E.puffCloud = new Pool(new THREE.IcosahedronGeometry(1, 2), cm, 120, scene);
}

// --------------------------------------------------------------------------- //
// Горы на горизонте
// --------------------------------------------------------------------------- //
E.mountains = reg(G(), scene);
{
  const geos = [];
  for (let i = 0; i < 26; i++) {
    const a = -Math.PI + i / 26 * Math.PI * 2 + hash(i) * 0.2;
    const r = 2400 + hash(i + 3) * 900, hgtM = 380 + hash(i + 7) * 520, base = 420 + hash(i + 9) * 380;
    const g = new THREE.ConeGeometry(base, hgtM, 9, 5).toNonIndexed();
    const p = g.attributes.position, col = [];
    for (let k = 0; k < p.count; k++) {
      const y = p.getY(k) + hgtM / 2;
      const n = 1 + 0.14 * Math.sin(p.getX(k) * 0.02 + i) * Math.cos(p.getZ(k) * 0.017);
      p.setXYZ(k, p.getX(k) * n, p.getY(k) * (0.95 + 0.1 * hash(k + i)), p.getZ(k) * n);
    }
    for (let k = 0; k < p.count; k += 3) {
      const y = (p.getY(k) + p.getY(k + 1) + p.getY(k + 2)) / 3 + hgtM / 2;
      const f = y / hgtM;
      const c = new THREE.Color(f > 0.62 + 0.08 * hash(k) ? '#F4F8FF' : f > 0.35 ? '#7D8794' : '#5E7A5A');
      for (let q = 0; q < 3; q++) col.push(c.r, c.g, c.b);
    }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    g.computeVertexNormals();
    g.translate(Math.cos(a) * r, hgtM / 2 + 10, Math.sin(a) * r);
    geos.push(g);
  }
  M(_merge(geos), mat('#FFFFFF', { vertexColors: true, roughness: 0.95 }), 0, 0, 0, E.mountains, false);
}

// --------------------------------------------------------------------------- //
// Лес (инстансы) и деревья у луга
// --------------------------------------------------------------------------- //
{
  const crowns = [], pines = [];
  for (const f of FORESTS) {
    const n = Math.round(f.r * f.r * 0.055);
    for (let k = 0; k < n; k++) {
      const a = hash(k * 7 + f.x * 3) * Math.PI * 2, rr = Math.sqrt(hash(k * 11 + f.z)) * f.r;
      const X = f.x + Math.cos(a) * rr, Z = f.z + Math.sin(a) * rr;
      if (!inForest(X, Z) || Math.hypot(X, Z) < 40) continue;
      (hash(k + f.r) < 0.45 ? pines : crowns).push([X, hgt(X, Z), Z, 0.8 + hash(k * 13) * 0.6]);
    }
  }
  // одиночные деревья вдоль изгородей
  for (let k = 0; k < 420; k++) {
    const X = (hash(k * 3 + 0.5) - 0.5) * 1300, Z = (hash(k * 5 + 0.7) - 0.5) * 1300;
    if (Math.hypot(X, Z) < 70 || Math.hypot(X - LAKE.x, Z - LAKE.z) < LAKE.r * 1.3) continue;
    crowns.push([X, hgt(X, Z), Z, 0.9 + hash(k) * 0.7]);
  }
  const d = new THREE.Object3D(), c = new THREE.Color();
  const crownGeo = mergeGeometries([new THREE.IcosahedronGeometry(2.6, 1).translate(0, 5.2, 0), new THREE.IcosahedronGeometry(1.8, 1).translate(1.2, 6.6, 0.4), new THREE.IcosahedronGeometry(1.7, 1).translate(-1.1, 6.2, -0.6)]);
  const trunkGeo = new THREE.CylinderGeometry(0.28, 0.4, 3.4, 5).translate(0, 1.7, 0);
  const pineGeo = mergeGeometries([new THREE.ConeGeometry(2.4, 3.6, 7).translate(0, 3.6, 0), new THREE.ConeGeometry(1.9, 3.0, 7).translate(0, 5.6, 0), new THREE.ConeGeometry(1.3, 2.6, 7).translate(0, 7.4, 0)]);
  const crownM = windify(new THREE.MeshStandardMaterial({ color: '#FFFFFF', roughness: 0.9, flatShading: true }), 0.006, 0.8, 'crown');
  const pineM = windify(new THREE.MeshStandardMaterial({ color: '#FFFFFF', roughness: 0.9, flatShading: true }), 0.004, 0.8, 'pine');
  const ic = new THREE.InstancedMesh(crownGeo, crownM, crowns.length), it = new THREE.InstancedMesh(trunkGeo, mat('#6B4A2E'), crowns.length + pines.length);
  const ip = new THREE.InstancedMesh(pineGeo, pineM, pines.length);
  const CC = ['#4E9A3E', '#5FAE44', '#3F8A3A', '#6DB84A', '#7CBF4E', '#458F3C'], PC = ['#2E6E3C', '#357A42', '#285F36'];
  crowns.forEach(([x, y, z, s], i) => {
    d.position.set(x, y - 0.2, z); d.rotation.set(0, hash(i) * 6, 0); d.scale.setScalar(s); d.updateMatrix();
    ic.setMatrixAt(i, d.matrix); it.setMatrixAt(i, d.matrix);
    ic.setColorAt(i, c.set(CC[i % CC.length]));
  });
  pines.forEach(([x, y, z, s], i) => {
    d.position.set(x, y - 0.2, z); d.rotation.set(0, hash(i) * 6, 0); d.scale.set(s, s * 1.15, s); d.updateMatrix();
    ip.setMatrixAt(i, d.matrix); it.setMatrixAt(crowns.length + i, d.matrix);
    ip.setColorAt(i, c.set(PC[i % PC.length]));
  });
  E.forest = reg(G(), scene);
  E.forest.add(ic, it, ip);
  for (const m of [ic, it, ip]) m.receiveShadow = true;
}
E.nearTrees = reg(G(), scene);
{
  const crownMs = ['#5DB247', '#79C24F', '#4C9E3E', '#8FCB58'].map((c, i) => windify(new THREE.MeshStandardMaterial({ color: c, roughness: 0.9, flatShading: true }), 0.011, 0.9, 'near' + i));
  const birchM = windify(new THREE.MeshStandardMaterial({ color: '#A8D468', roughness: 0.9, flatShading: true }), 0.014, 1.1, 'birch');
  const spots = [[-16, -22], [-9, -31], [14, -30], [22, -14], [-26, -8], [-30, -20], [30, -30], [-4, -40], [9, -44], [-38, 6], [36, -2], [28, 14], [-20, 22], [18, 26], [-44, -36], [42, -42], [0, 34], [-34, 32]];
  spots.forEach(([x, z], i) => {
    const y = hgt(x, z);
    const tg = G(E.nearTrees, x, y - 0.1, z);
    const s = 0.75 + hash(i * 3) * 0.5;
    tg.scale.setScalar(s);
    tg.rotation.y = hash(i) * 6;
    const kind = i % 3;
    if (kind === 0) {           // берёза
      M(new THREE.CylinderGeometry(0.16, 0.22, 5.2, 7), mat('#F2F0EA'), 0, 2.6, 0, tg);
      for (let k = 0; k < 6; k++) M(new THREE.BoxGeometry(0.2, 0.05, 0.05), mat('#2B2626'), 0.07, 0.8 + k * 0.7, 0.16, tg, false).rotation.y = k;
      for (let k = 0; k < 4; k++) M(new THREE.IcosahedronGeometry(1.25 - k * 0.1, 1), birchM, Math.sin(k * 2.1) * 0.7, 4.2 + k * 0.75, Math.cos(k * 2.1) * 0.6, tg);
    } else if (kind === 1) {    // дуб
      M(new THREE.CylinderGeometry(0.32, 0.5, 3.2, 7), mat('#6B4A2E'), 0, 1.6, 0, tg);
      const cm = crownMs[i % 4];
      for (let k = 0; k < 6; k++) {
        const a = k / 6 * Math.PI * 2;
        M(new THREE.IcosahedronGeometry(1.4 + hash(k + i) * 0.5, 1), cm, Math.cos(a) * 1.3, 4.0 + hash(k * 3 + i) * 0.9, Math.sin(a) * 1.3, tg);
      }
      M(new THREE.IcosahedronGeometry(1.9, 1), cm, 0, 5.0, 0, tg);
    } else {                    // ель
      M(new THREE.CylinderGeometry(0.22, 0.3, 1.6, 6), mat('#5A3E28'), 0, 0.8, 0, tg);
      const pm = windify(new THREE.MeshStandardMaterial({ color: '#2F7A44', roughness: 0.9, flatShading: true }), 0.006, 0.9, 'npine');
      for (let k = 0; k < 4; k++) M(new THREE.ConeGeometry(1.9 - k * 0.38, 2.0, 8), pm, 0, 1.8 + k * 1.15, 0, tg);
    }
  });
}

// --------------------------------------------------------------------------- //
// Луг: трава, цветы, ферма, стог, изгородь, животные
// --------------------------------------------------------------------------- //
function bladeGeo() {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-0.035, 0, 0, 0.035, 0, 0, -0.022, 0.17, 0.012, 0.022, 0.17, 0.012, 0, 0.38, 0.04], 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute([0.42, 0.6, 0.28, 0.42, 0.6, 0.28, 0.75, 0.88, 0.5, 0.75, 0.88, 0.5, 1, 1, 0.75], 3));
  const n = V(0, 0.92, 0.38).normalize();
  g.setAttribute('normal', new THREE.Float32BufferAttribute(Array(5).fill([n.x, n.y, n.z]).flat(), 3));
  g.setIndex([0, 1, 2, 1, 3, 2, 2, 3, 4]);
  return g;
}
const grassOK = (x, z) => Math.hypot(x, z) > 1.15 && Math.hypot(x - HAY.x, z - HAY.z) > 2.2 && Math.hypot(x + 3.2, z - 1.2) > 0.9 && Math.hypot(x + 3.1, z) > 1.4;
{
  const pts = [];
  for (let i = 0; pts.length < 21000 && i < 60000; i++) {
    const a = hash(i * 1.37) * Math.PI * 2, r = Math.sqrt(hash(i * 2.11 + 0.3)) * 34;
    const x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (!grassOK(x, z)) continue;
    pts.push([x, z, i]);
  }
  // берег озера
  for (let i = 0; i < 5000; i++) {
    const a = hash(i * 3.1) * Math.PI * 2, r = LAKE.r * (1.08 + hash(i * 1.9) * 0.5);
    const x = LAKE.x + Math.cos(a) * r, z = LAKE.z + Math.sin(a) * r;
    if (hgt(x, z) < WL + 0.05) continue;
    pts.push([x, z, i + 1e5]);
  }
  const gm = windify(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.95 }), 0.9, 1.3, 'grass');
  const im = new THREE.InstancedMesh(bladeGeo(), gm, pts.length);
  const d = new THREE.Object3D(), c = new THREE.Color();
  const GC = ['#8BC34A', '#7CB342', '#9CCC65', '#6FA83A', '#A5D46A', '#C5D86D', '#7BB04A'];
  pts.forEach(([x, z, i], k) => {
    d.position.set(x, hgt(x, z) - 0.02, z);
    d.rotation.set((hash(i + 5) - 0.5) * 0.4, hash(i + 9) * 6.28, (hash(i + 13) - 0.5) * 0.4);
    const s = 0.7 + hash(i + 17) * 0.9;
    d.scale.set(s, s * (0.8 + hash(i + 21) * 0.6), s);
    d.updateMatrix();
    im.setMatrixAt(k, d.matrix);
    im.setColorAt(k, c.set(GC[Math.floor(hash(i + 25) * GC.length)]));
  });
  im.receiveShadow = true;
  E.grass = reg(G(), scene);
  E.grass.add(im);
  // цветы: стебель + головка
  const FC = ['#FFFFFF', '#FFE14A', '#FF7AB6', '#B48CFF', '#FF4A3A', '#6FA8FF', '#FFFFFF', '#FFD23F'];
  const fl = [];
  for (let i = 0; fl.length < 1700 && i < 9000; i++) {
    const a = hash(i * 4.7) * Math.PI * 2, r = Math.sqrt(hash(i * 3.3 + 0.1)) * 30;
    const x = Math.cos(a) * r + Math.sin(i) * 0.3, z = Math.sin(a) * r;
    if (!grassOK(x, z) || hash(Math.floor(x / 4) * 7 + Math.floor(z / 4) * 13) < 0.35) continue;   // цветы куртинами
    fl.push([x, z, i]);
  }
  const stemGeo = new THREE.CylinderGeometry(0.008, 0.012, 0.34, 3).translate(0, 0.17, 0);
  const headGeo = mergeGeometries([new THREE.IcosahedronGeometry(0.05, 0).scale(1, 0.55, 1).translate(0, 0.35, 0), new THREE.IcosahedronGeometry(0.022, 0).translate(0, 0.37, 0)]);
  const sm = windify(new THREE.MeshStandardMaterial({ color: '#5E9A3A', roughness: 0.9 }), 0.9, 1.3, 'stem');
  const hm = windify(new THREE.MeshStandardMaterial({ color: '#FFFFFF', roughness: 0.6, emissive: '#222222' }), 0.9, 1.3, 'head');
  const ims = new THREE.InstancedMesh(stemGeo, sm, fl.length), imh = new THREE.InstancedMesh(headGeo, hm, fl.length);
  fl.forEach(([x, z, i], k) => {
    d.position.set(x, hgt(x, z), z);
    d.rotation.set(0, hash(i) * 6, 0);
    const s = 0.8 + hash(i + 3) * 0.6;
    d.scale.setScalar(s);
    d.updateMatrix();
    ims.setMatrixAt(k, d.matrix);
    imh.setMatrixAt(k, d.matrix);
    imh.setColorAt(k, c.set(FC[Math.floor(hash(Math.floor(x / 4) * 3 + Math.floor(z / 4) * 5 + i * 0.0001) * FC.length)]));
  });
  E.grass.add(ims, imh);
}
E.farm = reg(G(), scene);
{
  const put = (o, x, z, ry = 0, s = 1) => { o.position.set(x, hgt(x, z) - 0.05, z); o.rotation.y = ry; o.scale.setScalar(s); E.farm.add(o); return o; };
  E.house = put(makeHouse(), -24, -46, 0.5);
  E.house2 = put(makeHouse('#F7EEDC', '#3E6FB8'), -36, -36, 1.1, 0.9);
  E.barn = put(makeBarn(), -12, -58, 0.2);
  E.mill = put(makeWindmill(), 30, -52, -0.35, 1.25);
  E.hay = put(makeHaystack(), HAY.x, HAY.z, 0.3);
  E.hay.position.y = 0;
  for (const [x, z, s] of [[-30, -60, 0.6], [-8, -66, 0.7], [44, -36, 0.55]]) put(makeHaystack(), x, z, hash(x), s);
  const fence = [
    [[-20, 0, -4], [-18, 0, -18], [-8, 0, -27], [8, 0, -31], [24, 0, -26]],
    [[-40, 0, -28], [-46, 0, -44], [-38, 0, -60], [-20, 0, -68]],
  ];
  const geos = [];
  for (const f of fence) geos.push(...makeFence(f.map(([x, , z]) => [x, hgt(x, z), z])));
  M(mergeGeometries(geos), mat('#A57A4E', { roughness: 0.9 }), 0, 0, 0, E.farm);
}
E.sheep = [[-10, -12, 0.6], [-13, -9, 2.2], [-7, -16, -1.0], [-15, -15, 1.4]].map(([x, z, r], i) => {
  const s = reg(makeSheep(i === 1), scene);
  s.userData.home = [x, z, r];
  return s;
});
E.cows = [[15, -20, 2.4], [19, -17, -0.8]].map(([x, z, r]) => { const c = reg(makeCow(), scene); c.userData.home = [x, z, r]; return c; });
E.ducks = [0, 1, 2, 3].map(() => reg(makeDuck(), scene));

// --------------------------------------------------------------------------- //
// Свет
// --------------------------------------------------------------------------- //
E.hemi = new THREE.HemisphereLight('#E4F3FF', '#6A8A4A', 1.35);
E.amb = new THREE.AmbientLight('#FFFFFF', 0.22);
E.sun = new THREE.DirectionalLight('#FFF1DA', 2.6);
E.sun.castShadow = true;
E.sun.shadow.mapSize.set(2048, 2048);
Object.assign(E.sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 0.5, far: 120 });
E.sun.shadow.bias = -0.0004;
E.sun.shadow.normalBias = 0.03;
E.fire = new THREE.PointLight('#FF9A3A', 0, 12, 1.4);
E.fire2 = new THREE.PointLight('#FFB060', 0, 10, 1.4);
scene.add(E.hemi, E.amb, E.sun, E.sun.target, E.fire, E.fire2);
export function sunAt(x, y, z, r = 9) {
  const d = E.skyU.sunDir.value;
  E.sun.target.position.set(x, y, z);
  E.sun.position.set(x + d.x * 40, y + d.y * 40, z + d.z * 40);
  const c = E.sun.shadow.camera;
  if (c.right !== r) { c.left = c.bottom = -r; c.right = c.top = r; c.updateProjectionMatrix(); }
}

// --------------------------------------------------------------------------- //
// Актёры: персонажи, шар, реквизит
// --------------------------------------------------------------------------- //
E.va = reg(makeChar('vanya'), scene);
E.ya = reg(makeChar('you'), scene);
E.vaP = E.va.userData.P;
E.yaP = E.ya.userData.P;
const attachReg = (obj, parent, x = 0, y = 0, z = 0) => { obj.position.set(x, y, z); return reg(obj, parent); };
E.vaScarf = attachReg(makeScarf('#2E9F55', '#FFFFFF'), E.vaP.hips, 0, 0.47, 0);
E.yaScarf = attachReg(makeScarf(), E.yaP.hips, 0, 0.47, 0);
E.vaJacket = attachReg(makeJacket('#E8452C'), E.vaP.hips, 0, -0.02, 0);
E.yaJacket = attachReg(makeJacket('#FF9A1F'), E.yaP.hips, 0, -0.02, 0);
E.vaVest = attachReg(makeVest(), E.vaP.hips, 0, 0.0, 0);
E.soot = attachReg(makeSoot(), E.vaP.head);
E.ice = reg(makeIce(), scene);
E.balloon = reg(G(), scene);              // корень: дно корзины
E.basket = reg(makeBasket(), E.balloon);
E.rig = reg(makeRig(), E.balloon);
for (const k of ['burner', 'lever', 'valveLine', 'frame']) reg(E.rig.userData[k], E.rig.userData[k].parent);
E.env = makeEnvelope();
E.env.position.y = E.rig.userData.throatY;
reg(E.env, E.balloon);
reg(E.env.userData.valve, E.env);
E.tanks = [[0.42, 0.42], [-0.42, 0.42]].map(([x, z]) => attachReg(makeTank(), E.basket, x, 0.04, z));
E.tank3 = reg(makeTank(), scene);
E.burnerFlameM = flameMat('#7FB8FF', '#FFF4D0', '#FF8A2A', { h: 2.2, wob: 0.5 });
E.burnerFlame = reg(makeFlame(E.burnerFlameM, 2.2, 0.24), scene);
E.fireM = flameMat('#FFF2B0', '#FFA02A', '#E8401A', { h: 1.2, wob: 1 });
E.fires = [];
for (let i = 0; i < 12; i++) E.fires.push(reg(makeFlame(E.fireM, 1.2, 0.35), scene));
E.mont = reg(makeMontgolfier(), scene);
reg(E.mont.userData.cage, E.mont);
E.ram = reg(makeSheep(true), scene);
E.cDuck = reg(makeDuck(), scene);
E.rooster = reg(makeRooster(), scene);
E.geese = Array.from({ length: 9 }, () => reg(makeGoose(), scene));
E.campfire = reg(makeCampfire(), scene);
E.logs = [0, 1, 2].map(() => reg(makeLog(), scene));
E.needle = reg(makeNeedle(), scene);
E.oar = reg(makeOar(), scene);
E.thermos = reg(makeThermos(), scene);
E.cup = reg(makeCup(), scene);
E.radio = reg(makeRadio(), scene);
E.alti = reg(makeAltimeter(), scene);
reg(E.alti.userData.needle, E.alti);
E.wheel = reg(makeSteeringWheel(), scene);
E.hammer = reg(makeHammer(), scene);
E.gondola = reg(makeBasket(), scene);
E.prop = reg(G(), scene);
{
  for (let i = 0; i < 3; i++) {
    const b = M(new THREE.BoxGeometry(0.1, 0.55, 0.03), mat('#8A5A2C'), 0, 0.3, 0, G(E.prop));
    b.parent.rotation.x = i * Math.PI * 2 / 3;
    b.rotation.y = 0.4;
  }
  M(new THREE.CylinderGeometry(0.06, 0.06, 0.12, 8).rotateZ(Math.PI / 2), mat('#3A3F48'), 0, 0, 0, E.prop);
}
// всплеск — кольца на воде
E.ripples = [];
for (let i = 0; i < 3; i++) {
  const m = new THREE.MeshBasicMaterial({ color: '#FFFFFF', transparent: true, opacity: 0.7, depthWrite: false });
  E.ripples.push(reg(new THREE.Mesh(new THREE.RingGeometry(0.9, 1.0, 40).rotateX(-Math.PI / 2), m), scene));
}

// --------------------------------------------------------------------------- //
// Частицы
// --------------------------------------------------------------------------- //
{
  const pbGeo = mergeGeometries([new THREE.IcosahedronGeometry(0.27, 2).scale(1, 1.18, 1), new THREE.ConeGeometry(0.05, 0.07, 6).rotateX(Math.PI).translate(0, -0.33, 0)]);
  E.pbM = new THREE.MeshStandardMaterial({ color: '#FFFFFF', roughness: 0.18, metalness: 0.0, emissive: '#1A1010', emissiveIntensity: 1 });
  E.pb = new Pool(pbGeo, E.pbM, 260, scene);
  E.pb.m.castShadow = true;
}
{
  // нитки шариков и верёвка — линии, пересобираются каждый кадр
  const n = 600;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 2 * 3), 3));
  E.strings = reg(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: '#F4F0E6', transparent: true, opacity: 0.85 })), scene);
  E.strings.frustumCulled = false;
  E.strN = 0;
}
E.rope = new Pool(new THREE.CylinderGeometry(0.03, 0.03, 1, 5).translate(0, 0.5, 0), mat('#D8B47A', { roughness: 0.9 }), 80, scene);
E.drops = new Pool(new THREE.IcosahedronGeometry(0.07, 0), own('#CFF3FF', { roughness: 0.1, emissive: '#2A6A80' }), 300, scene);
E.confetti = new Pool(new THREE.BoxGeometry(0.09, 0.015, 0.06), mat('#FFFFFF', { roughness: 0.5 }), 260, scene);
E.smoke = new Pool(new THREE.IcosahedronGeometry(0.4, 1), own('#8E8A86', { transparent: true, opacity: 0.55, roughness: 1, depthWrite: false }), 160, scene);
E.steam = new Pool(new THREE.IcosahedronGeometry(0.1, 1), own('#FFFFFF', { transparent: true, opacity: 0.45, roughness: 1, depthWrite: false }), 80, scene);
E.embers = new Pool(new THREE.IcosahedronGeometry(0.03, 0), new THREE.MeshBasicMaterial({ color: '#FFB040' }), 160, scene);
E.hayBits = new Pool(new THREE.BoxGeometry(0.02, 0.02, 0.32), mat('#EBC85E'), 260, scene);
E.rubber = new Pool(new THREE.BoxGeometry(0.12, 0.012, 0.08), mat('#FFFFFF', { roughness: 0.3 }), 240, scene);
E.airHot = new Pool(new THREE.IcosahedronGeometry(0.09, 1), own('#FF7A2F', { emissive: '#A03000', roughness: 0.4 }), 160, scene);
E.airCold = new Pool(new THREE.IcosahedronGeometry(0.09, 1), own('#5FB8FF', { emissive: '#1A4A90', roughness: 0.4 }), 160, scene);
E.arrows = new Pool(new THREE.ConeGeometry(0.5, 1.4, 6).rotateZ(-Math.PI / 2), own('#FFFFFF', { emissive: '#666666', roughness: 0.5 }), 120, scene);
E.streaks = new Pool(new THREE.BoxGeometry(1, 0.035, 0.035), new THREE.MeshBasicMaterial({ color: '#FFFFFF', transparent: true, opacity: 0.55, depthWrite: false }), 120, scene);
E.frost = new Pool(new THREE.OctahedronGeometry(0.04, 0), new THREE.MeshBasicMaterial({ color: '#E8FBFF' }), 160, scene);
E.pollen = new Pool(new THREE.IcosahedronGeometry(0.018, 0), new THREE.MeshBasicMaterial({ color: '#FFF6C8', transparent: true, opacity: 0.85 }), 140, scene);
E.sweat = new Pool(new THREE.IcosahedronGeometry(0.035, 0), own('#9FE4FF', { emissive: '#2A6A90', roughness: 0.1 }), 40, scene);
E.wingB = new Pool(new THREE.PlaneGeometry(0.13, 0.1).rotateX(-Math.PI / 2).translate(0.065, 0, 0), new THREE.MeshStandardMaterial({ color: '#FFFFFF', side: THREE.DoubleSide, roughness: 0.6 }), 60, scene);
E.birdW = new Pool(new THREE.BoxGeometry(0.9, 0.04, 0.22).translate(0.45, 0, 0), mat('#3A3F48'), 60, scene);
export const POOLS = ['pb', 'rope', 'drops', 'confetti', 'smoke', 'steam', 'embers', 'hayBits', 'rubber', 'airHot', 'airCold', 'arrows', 'streaks', 'frost', 'pollen', 'sweat', 'wingB', 'birdW', 'puffCloud'].map(k => E[k]);

// --------------------------------------------------------------------------- //
// Окружения
// --------------------------------------------------------------------------- //
const C = (s) => new THREE.Color(s);
export function envDay(t, o = {}) {
  const camY = camera.position.y;
  for (const k of ['sky', 'ground', 'water', 'clouds', 'mountains', 'forest', 'nearTrees', 'farm']) E[k].visible = true;
  E.grass.visible = camY < 45 && o.grass !== false;
  const gold = o.gold ?? 0;
  E.skyU.top.value.copy(C('#3E95E0')).lerp(C('#4F78C8'), gold);
  E.skyU.hor.value.copy(C('#CDEBFF')).lerp(C('#FFD7A0'), gold);
  E.skyU.bot.value.copy(C('#A9D3EA')).lerp(C('#E8B890'), gold);
  E.skyU.sunCol.value.copy(C('#FFF2D0')).lerp(C('#FFB060'), gold);
  E.skyU.sunDir.value.set(-0.45, lerp(0.42, 0.12, gold), 0.78).normalize();
  const fogC = C('#C4E2F5').lerp(C('#F0C9A0'), gold);
  const hi = clamp((camY - 20) / 200);
  scene.fog = new THREE.Fog(fogC, lerp(160, 420, hi), lerp(4300, 6000, hi));
  E.hemi.color.copy(C('#E4F3FF').lerp(C('#FFE2C0'), gold)); E.hemi.groundColor.set('#6A8A4A'); E.hemi.intensity = 1.35 - 0.25 * gold;
  E.sun.color.copy(C('#FFF1DA').lerp(C('#FFB26A'), gold)); E.sun.intensity = 2.6 + 0.2 * gold;
  E.amb.intensity = 0.22;
  E.clouds.position.set(t * 2.2, 0, 0);
  life(t, o);
}
// живность: мельница, овцы, коровы, утки, бабочки, пыльца, птицы
function life(t, o) {
  E.mill.userData.sails.rotation.z = -t * 0.9;
  E.sheep.forEach((s, i) => {
    const [x, z, r] = s.userData.home;
    s.visible = true;
    s.position.set(x + Math.sin(t * 0.13 + i) * 0.4, 0, z + Math.cos(t * 0.11 + i) * 0.3);
    s.rotation.y = r + Math.sin(t * 0.2 + i) * 0.3;
    const graze = (Math.sin(t * 0.7 + i * 2) + 1) / 2;
    s.userData.head.position.y = lerp(0.55, 0.28, graze);
    s.userData.head.rotation.z = -graze * 0.6 + Math.sin(t * 6 + i) * 0.05 * graze;
  });
  E.cows.forEach((c, i) => {
    const [x, z, r] = c.userData.home;
    c.visible = true;
    c.position.set(x, 0, z);
    c.rotation.y = r + Math.sin(t * 0.15 + i) * 0.2;
    const graze = (Math.sin(t * 0.5 + i * 3) + 1) / 2;
    c.userData.head.position.y = lerp(0.9, 0.45, graze);
    c.userData.head.rotation.z = -graze * 0.7;
  });
  if (o.ducks !== false) E.ducks.forEach((d, i) => {
    d.visible = true;
    const a = t * 0.12 + i * 1.6;
    d.position.set(LAKE.x + Math.cos(a) * (10 + i * 3), WL + 0.02 + Math.sin(t * 2 + i) * 0.02, LAKE.z + Math.sin(a) * (8 + i * 2.5));
    d.rotation.y = -a - Math.PI;
    d.scale.setScalar(0.9);
  });
  // бабочки вокруг камеры (только у земли)
  const cp = camera.position;
  if (cp.y < 12 && o.bugs !== false) {
    const BC = ['#FF9A1F', '#FFE14A', '#FFFFFF', '#6FA8FF', '#FF7AB6'];
    for (let i = 0; i < 10; i++) {
      const cx = Math.round(cp.x / 8) * 8 + (hash(i) - 0.5) * 14, cz = Math.round(cp.z / 8) * 8 - 3 - hash(i + 3) * 12;
      const x = cx + Math.sin(t * 0.7 + i * 2) * 2.2, z = cz + Math.cos(t * 0.53 + i) * 2.2, y = 0.5 + hash(i + 7) * 1.2 + Math.sin(t * 2.3 + i) * 0.25;
      const hd = Math.atan2(Math.cos(t * 0.7 + i * 2) * 0.7 * 2.2, -Math.sin(t * 0.53 + i) * 0.53 * 2.2);
      const fl = Math.sin(t * 22 + i * 3) * 0.9;
      E.wingB.add(x, y, z, 1.2, 0, hd, fl, BC[i % BC.length]);
      E.wingB.add(x, y, z, 1.2, 0, hd + Math.PI, fl, BC[i % BC.length]);
    }
  }
  // пыльца в лучах
  if (o.pollen !== false) {
    const dir = V(); camera.getWorldDirection(dir);
    for (let i = 0; i < 90; i++) {
      const d = 2 + hash(i) * 10;
      const ox = (hash(i + 1) - 0.5) * d * 1.0, oy = (hash(i + 2) - 0.5) * d * 1.6;
      const right = V().crossVectors(dir, V(0, 1, 0)).normalize(), up = V().crossVectors(right, dir);
      const p = V().copy(cp).addScaledVector(dir, d).addScaledVector(right, ox + Math.sin(t * 0.4 + i) * 0.4).addScaledVector(up, oy + ((t * 0.12 + hash(i + 4)) % 1 - 0.5) * 0.8);
      E.pollen.add(p.x, p.y, p.z, 0.6 + hash(i + 5) * 0.8 * (0.6 + 0.4 * Math.sin(t * 3 + i)));
    }
  }
  // птицы вдали
  for (let i = 0; i < 7; i++) {
    const a = t * 0.18 + i * 0.5;
    const x = 30 + Math.cos(a) * 45 + (i % 3) * 2, y = 38 + Math.sin(t * 0.5 + i) * 2 + (i % 2) * 1.5, z = -150 + Math.sin(a) * 30 + i * 1.5;
    const fl = Math.sin(t * 9 + i * 1.3) * 0.6;
    E.birdW.add(x, y, z, 1, 0, -a, fl);
    E.birdW.add(x, y, z, 1, 0, -a + Math.PI, fl);
  }
}

export function resetEnv() {
  scene.fog = null;
  E.fire.intensity = E.fire2.intensity = 0;
  E.env.userData.mat.transparent = false;
  E.env.userData.mat.opacity = 1;
  E.env.userData.mat.depthWrite = true;
  E.env.userData.mat.emissive.set('#000000');
  E.burnerFlameM.uniforms.uI.value = 1;
  E.fireM.uniforms.uI.value = 1;
  E.pbM.emissiveIntensity = 1;
  E.basket.userData.wickerM.color.set('#FFFFFF');
  E.cloudM.emissiveIntensity = 0.42;
  E.ice.userData.m.opacity = 0.45;
  for (const P of [E.vaP, E.yaP]) for (const b of P.brows) b.visible = true;
  WIND.value = 0;
  FLAME_T.value = 0;
  E.strN = 0;
  E.waterM.color.set('#3C9BC4');
}
export function endStrings() {
  const g = E.strings.geometry;
  g.setDrawRange(0, E.strN * 2);
  g.attributes.position.needsUpdate = true;
  E.strings.visible = E.strN > 0;
}
export function addString(a, b) {
  const arr = E.strings.geometry.attributes.position.array;
  if (E.strN >= 600) return;
  arr.set([a.x, a.y, a.z, b.x, b.y, b.z], E.strN * 6);
  E.strN++;
}
export { BASKET, ENV };
