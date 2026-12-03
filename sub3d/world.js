// Мир: пруд с берегом, морская глубина, свет, частицы и все актёры. Создаётся один раз.
import {
  THREE, W, H, M, G, mat, own, reg, hash, lerp, clamp, V,
  makeChar, makeBarrel, makeBarrelTanks, makeHull, makeInterior, makeDuck, makeFish, makeAngler, makeWhale,
  makeGull, makeRock, makeKettlebell, makeCan, makeFloat, makeRod, makePhone, makeRocketParts, makeHammer, Pool,
} from './engine.js';
import { mergeGeometries as _merge } from 'three/addons/utils/BufferGeometryUtils.js';
const mergeGeometries = gs => _merge(gs.map(g => (g.index ? g.toNonIndexed() : g)));

export const scene = new THREE.Scene();
export const camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 500);
export const E = {};

// ------------------------------ свет ------------------------------------- //
E.hemi = new THREE.HemisphereLight('#E4F6FF', '#6A8A58', 1.5);
scene.add(E.hemi);
E.amb = new THREE.AmbientLight('#FFFFFF', 0.25);
scene.add(E.amb);
E.sun = new THREE.DirectionalLight('#FFF1DA', 2.4);
E.sun.castShadow = true;
E.sun.shadow.mapSize.set(2048, 2048);
Object.assign(E.sun.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 0.5, far: 60 });
E.sun.shadow.bias = -0.0004;
E.sun.shadow.normalBias = 0.03;
scene.add(E.sun, E.sun.target);
E.lampL = new THREE.PointLight('#FFE6A8', 0, 7, 1.3);
E.spot = new THREE.SpotLight('#FFF4C8', 0, 16, 0.42, 0.55, 1.1);
E.lureL = new THREE.PointLight('#FFE070', 0, 6, 1.4);
E.alarm = new THREE.PointLight('#FF2A2A', 0, 9, 1.1);
E.fx = new THREE.PointLight('#FFFFFF', 0, 8, 1.2);
scene.add(E.lampL, E.spot, E.spot.target, E.lureL, E.alarm, E.fx);

// ------------------------------ небо ------------------------------------- //
{
  const g = new THREE.SphereGeometry(300, 24, 14);
  const p = g.attributes.position, col = [];
  const top = new THREE.Color('#3FA9EA'), hor = new THREE.Color('#D3F1FF'), low = new THREE.Color('#9FD8F0');
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i) / 300;
    const c = y > 0 ? hor.clone().lerp(top, Math.pow(y, 0.6)) : hor.clone().lerp(low, -y);
    col.push(c.r, c.g, c.b);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  E.sky = reg(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false, depthWrite: false })), scene);
  // облака
  E.clouds = reg(G(), scene);
  for (let i = 0; i < 9; i++) {
    const c = G(E.clouds, Math.cos(i * 0.8) * 110, 38 + hash(i) * 22, -60 - hash(i + 9) * 80);
    for (let j = 0; j < 4; j++) M(new THREE.IcosahedronGeometry(6 + hash(i * 7 + j) * 5, 1), new THREE.MeshBasicMaterial({ color: '#FFFFFF', fog: false }), j * 7 - 10, hash(j + i) * 3, 0, c, false);
  }
}

// ------------------------------ пруд ------------------------------------- //
E.pond = reg(G(), scene);
{
  const g = new THREE.PlaneGeometry(120, 120, 60, 60).rotateX(-Math.PI / 2);
  E.waterGeo = g;
  E.waterBase = g.attributes.position.array.slice();
  E.waterM = own('#2FB2CC', { transparent: true, opacity: 0.8, roughness: 0.18, metalness: 0.05, side: THREE.DoubleSide, depthWrite: false });
  E.water = M(g, E.waterM, 0, 0, 0, null, false);
  E.water.receiveShadow = true;
  E.water.renderOrder = 1;
  reg(E.water, scene);
  // дно
  const b = new THREE.PlaneGeometry(120, 120, 50, 50).rotateX(-Math.PI / 2);
  const bp = b.attributes.position;
  for (let i = 0; i < bp.count; i++) bp.setY(i, (hash(i) - 0.5) * 0.5 + Math.sin(bp.getX(i) * 0.3) * 0.3);
  b.computeVertexNormals();
  M(b, mat('#BFA36E', { roughness: 1 }), 0, -5.2, 0, E.pond, false).receiveShadow = true;
  // водоросли на дне
  for (let i = 0; i < 40; i++) {
    const x = (hash(i * 3) - 0.5) * 30, z = -2 - hash(i * 5) * 20;
    const h = 0.8 + hash(i * 7) * 1.6;
    M(new THREE.ConeGeometry(0.12, h, 4), mat(i % 2 ? '#3E8A4A' : '#5AA34A'), x, -5.1 + h / 2, z, E.pond, false);
  }
  // берег: кольцо травы + откос
  const shore = new THREE.RingGeometry(19, 170, 48, 2).rotateX(-Math.PI / 2);
  M(shore, mat('#79C04E', { roughness: 1 }), 0, 0.45, 0, E.pond, false).receiveShadow = true;
  M(new THREE.CylinderGeometry(19.2, 17.5, 6, 48, 1, true), mat('#8A7048', { roughness: 1, side: THREE.DoubleSide }), 0, -2.6, 0, E.pond, false);
  // деревья
  for (let i = 0; i < 46; i++) {
    const a = i / 46 * Math.PI * 2 + hash(i) * 0.1;
    const r = 23 + hash(i + 50) * 30;
    const x = Math.cos(a) * r, z = Math.sin(a) * r;
    const t = G(E.pond, x, 0.45, z);
    const s = 1.4 + hash(i + 3) * 1.6;
    M(new THREE.CylinderGeometry(0.18 * s, 0.25 * s, 1.4 * s, 6), mat('#7A5233'), 0, 0.7 * s, 0, t, false);
    const pine = i % 3 === 0;
    if (pine) {
      for (let j = 0; j < 3; j++) M(new THREE.ConeGeometry((1.4 - j * 0.35) * s, 1.6 * s, 7), mat('#2F7D45'), 0, (1.6 + j * 0.9) * s, 0, t, false);
    } else {
      M(new THREE.IcosahedronGeometry(1.3 * s, 0), mat(i % 2 ? '#4FA84A' : '#66B847'), 0, 2.2 * s, 0, t, false);
    }
  }
  // холмы
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI * 0.95 + i * 0.22;
    const h = M(new THREE.IcosahedronGeometry(30 + hash(i) * 20, 1), mat(i % 2 ? '#6DB54C' : '#5FA845', { roughness: 1 }), Math.cos(a) * 130, -12, Math.sin(a) * 130, E.pond, false);
    h.scale.y = 0.5;
  }
  // камыши
  E.reeds = G(E.pond);
  for (let i = 0; i < 26; i++) {
    const x = -4 + (hash(i) - 0.5) * 5, z = -2.5 - hash(i + 4) * 3;
    const h = 1.2 + hash(i + 8) * 1.0;
    const r = G(E.reeds, x, -0.3, z);
    M(new THREE.CylinderGeometry(0.025, 0.035, h, 4), mat('#5F9A3A'), 0, h / 2, 0, r, false);
    if (i % 2) M(new THREE.CapsuleGeometry(0.06, 0.22, 2, 5), mat('#6B4226'), 0, h + 0.05, 0, r, false);
  }
  // кувшинки
  for (let i = 0; i < 14; i++) {
    const lp = M(new THREE.CylinderGeometry(0.35 + hash(i) * 0.2, 0.35, 0.03, 7, 1), mat('#3E9A44'), 3 + (hash(i + 2) - 0.5) * 8, 0.02, -2 - hash(i + 6) * 8, E.pond, false);
    lp.rotation.y = hash(i) * 6;
  }
  // мостки
  E.pier = G(E.pond, 0, 0, 0);
  for (let i = 0; i < 14; i++) M(new THREE.BoxGeometry(0.36, 0.08, 1.5), mat(i % 2 ? '#A97A4B' : '#B98A57'), -1.9 - i * 0.38, 0.58, 0, E.pier);
  for (const x of [-2.0, -3.9, -5.8]) for (const z of [-0.65, 0.65]) M(new THREE.CylinderGeometry(0.08, 0.08, 3.4, 6), mat('#7A5233'), x, -1.1, z, E.pier);
}

// ------------------------------ море ------------------------------------- //
E.sea = reg(G(), scene);
{
  const b = new THREE.PlaneGeometry(90, 90, 46, 46).rotateX(-Math.PI / 2);
  const bp = b.attributes.position;
  for (let i = 0; i < bp.count; i++) {
    const x = bp.getX(i), z = bp.getZ(i);
    bp.setY(i, Math.sin(x * 0.35) * 0.5 + Math.cos(z * 0.27 + x * 0.1) * 0.6 + (hash(i) - 0.5) * 0.5);
  }
  b.computeVertexNormals();
  E.seabedM = own('#9C8F72', { roughness: 1 });
  E.seabed = reg(M(b, E.seabedM, 0, -4, 0, null, false), scene);
  E.seabed.receiveShadow = true;
  E.seaRocks = reg(G(), scene);
  for (let i = 0; i < 16; i++) {
    const r = makeRock(i, i % 2 ? '#5A6574' : '#4C5866');
    const s = 0.5 + hash(i * 3) * 1.4;
    r.scale.set(s * 1.3, s, s);
    r.position.set((hash(i) - 0.5) * 40, -3.6, -4 - hash(i + 1) * 18);
    E.seaRocks.add(r);
  }
  E.weeds = reg(G(), scene);
  for (let i = 0; i < 30; i++) {
    const w = G(E.weeds, (hash(i * 2) - 0.5) * 34, -3.8, -2 - hash(i * 4) * 16);
    for (let j = 0; j < 4; j++) M(new THREE.ConeGeometry(0.16 - j * 0.03, 0.6, 4), mat(i % 3 ? '#2F8A5A' : '#C2563A'), 0, 0.3 + j * 0.45, 0, w, false);
  }
  // большая скала для столкновения
  E.bigRock = reg(makeRock(77, '#4E5A68'), scene);
  E.bigRock.scale.set(1.6, 2.4, 1.8);
  // морской снег
  const N = 1400, pts = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) pts.set([(hash(i) - 0.5) * 26, (hash(i + 3e3) - 0.5) * 30, (hash(i + 6e3) - 0.5) * 22 - 3], i * 3);
  E.snowBase = pts.slice();
  const sg = new THREE.BufferGeometry();
  sg.setAttribute('position', new THREE.BufferAttribute(pts, 3));
  E.snowM = new THREE.PointsMaterial({ color: '#D8EEFF', size: 0.05, transparent: true, opacity: 0.6, depthWrite: false });
  E.snow = reg(new THREE.Points(sg, E.snowM), scene);
  E.snow.frustumCulled = false;
  // лучи света сверху
  E.shafts = reg(G(), scene);
  E.shaftM = new THREE.MeshBasicMaterial({ color: '#E8FBFF', transparent: true, opacity: 0.08, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  for (let i = 0; i < 7; i++) {
    const s = M(new THREE.PlaneGeometry(1.2 + hash(i) * 1.6, 44), E.shaftM, -12 + i * 4 + hash(i) * 2, 6, -6 - hash(i + 3) * 8, E.shafts, false);
    s.rotation.z = 0.25;
    s.rotation.y = hash(i + 7) * 0.6 - 0.3;
  }
  // поверхность снизу (для сцен у поверхности)
  const sf = new THREE.PlaneGeometry(120, 120, 40, 40).rotateX(Math.PI / 2);
  E.ceilBase = sf.attributes.position.array.slice();
  E.ceilM = new THREE.MeshBasicMaterial({ color: '#BFF2FF', transparent: true, opacity: 0.9, side: THREE.DoubleSide, fog: false });
  E.ceil = reg(new THREE.Mesh(sf, E.ceilM), scene);
}

// ------------------------------ лодка и актёры --------------------------- //
E.sub = reg(G(), scene);
E.barrel = reg(makeBarrel(), E.sub);
E.btanks = reg(makeBarrelTanks(), E.sub);
E.hull = reg(makeHull(), E.sub);
E.S = E.hull.userData.S;
E.inner = reg(makeInterior(), E.sub);
E.I = E.inner.userData.I;
for (const k of ['porthole', 'plug', 'lamp', 'sonar', 'prop', 'fins', 'peri', 'tower', 'tankF', 'tankB', 'bands', 'rivets', 'beam', 'outer', 'inner', 'deck']) reg(E.S[k], E.S[k].parent);
for (const k of ['crank', 'shaft', 'motor', 'co2', 'console', 'peri', 'toilet', 'bunks', 'galley', 'water', 'pump', 'batts', 'mic', 'lever', 'crankSpin', 'pumpRod', 'motorFan']) {
  const v = E.I[k];
  for (const o of Array.isArray(v) ? v : [v]) reg(o, o.parent);
}
reg(E.barrel.userData.lid, E.barrel);
E.va = reg(makeChar('vanya'), scene);
E.ya = reg(makeChar('you'), scene);
E.vaP = E.va.userData.P;
E.yaP = E.ya.userData.P;
E.ushanka = reg(E.vaP.hat.clone(), scene);
E.ducks = [0, 1, 2].map(() => reg(makeDuck(), scene));
E.fish = ['#FF8A3D', '#FFD23F', '#FF5A7A', '#5FD3FF'].map((c, i) => reg(makeFish(c, i === 1 ? '#2B2F36' : '#FFFFFF'), scene));
E.angler = reg(makeAngler(), scene);
E.whales = ['#4D6F96', '#5B7FA8', '#3F5F82'].map(c => reg(makeWhale(c), scene));
E.gull = reg(makeGull(), scene);
E.kb = reg(makeKettlebell(), scene);
E.can = reg(makeCan(), scene);
E.float = reg(makeFloat(), scene);
E.rod = reg(makeRod(), scene);
E.phone = reg(makePhone(), scene);
E.rocket = reg(makeRocketParts(), scene);
E.hammer = reg(makeHammer(), scene);
E.portHole2 = null;
// сонарные кольца
E.rings = [];
for (let i = 0; i < 4; i++) {
  const m = new THREE.MeshBasicMaterial({ color: '#7FF0FF', transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  const r = new THREE.Mesh(new THREE.TorusGeometry(1, 0.035, 4, 40), m);
  E.rings.push(reg(r, scene));
}
// всплеск — кольцо на воде
E.ripples = [];
for (let i = 0; i < 3; i++) {
  const m = new THREE.MeshBasicMaterial({ color: '#FFFFFF', transparent: true, opacity: 0.7, depthWrite: false });
  const r = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.0, 32).rotateX(-Math.PI / 2), m);
  E.ripples.push(reg(r, scene));
}

// ------------------------------ частицы ---------------------------------- //
E.bubbles = new Pool(new THREE.IcosahedronGeometry(0.07, 1), own('#E9FAFF', { transparent: true, opacity: 0.65, roughness: 0.05, emissive: '#2A4A60' }), 500, scene);
E.drops = new Pool(new THREE.IcosahedronGeometry(0.06, 0), own('#BDF0FF', { roughness: 0.1, emissive: '#1A5A70' }), 300, scene);
E.confetti = new Pool(new THREE.BoxGeometry(0.09, 0.015, 0.06), mat('#FFFFFF', { roughness: 0.5 }), 260, scene);
E.puffs = new Pool(new THREE.IcosahedronGeometry(0.2, 1), own('#8E949E', { transparent: true, opacity: 0.8, roughness: 1 }), 90, scene);
E.o2 = new Pool(new THREE.IcosahedronGeometry(0.08, 1), own('#7FDBFF', { emissive: '#1F7FB0', roughness: 0.1 }), 120, scene);
E.smoke = new Pool(new THREE.IcosahedronGeometry(0.4, 1), own('#F0F0F0', { roughness: 1 }), 160, scene);
E.sparks = new Pool(new THREE.IcosahedronGeometry(0.03, 0), new THREE.MeshBasicMaterial({ color: '#FFC24A' }), 120, scene);
E.arrows = new Pool(new THREE.ConeGeometry(0.09, 0.32, 6), own('#FF4A3A', { emissive: '#661A10' }), 96, scene);
E.sweat = new Pool(new THREE.IcosahedronGeometry(0.035, 0), own('#9FE4FF', { emissive: '#2A6A90', roughness: 0.1 }), 40, scene);
E.fishSchool = new Pool(mergeGeometries([new THREE.IcosahedronGeometry(0.12, 0).scale(1.5, 0.8, 0.5), new THREE.ConeGeometry(0.09, 0.14, 3).rotateZ(Math.PI / 2).translate(-0.22, 0, 0)]), own('#C8D8E8', { metalness: 0.4, roughness: 0.3 }), 60, scene);
{
  const kg = mergeGeometries([new THREE.IcosahedronGeometry(0.16, 1).translate(0, 0.15, 0), new THREE.TorusGeometry(0.09, 0.03, 4, 10).translate(0, 0.3, 0)]);
  E.kbs = new Pool(kg, mat('#2B2F36', { metalness: 0.4, roughness: 0.4 }), 60, scene);
}

// ------------------------------ окружение -------------------------------- //
const WC = [[0, '#3FB4D4'], [10, '#2C98C4'], [40, '#1A6EA0'], [100, '#0F4A7A'], [200, '#072848'], [300, '#03132A'], [1000, '#020812']];
export function waterColor(d) {
  for (let i = 1; i < WC.length; i++) {
    if (d <= WC[i][0]) {
      const k = (d - WC[i - 1][0]) / (WC[i][0] - WC[i - 1][0]);
      return new THREE.Color(WC[i - 1][1]).lerp(new THREE.Color(WC[i][1]), k);
    }
  }
  return new THREE.Color(WC[WC.length - 1][1]);
}
export const lightAt = d => clamp(Math.exp(-d / 70), 0.035, 1);

export function waves(t, amp = 1) {
  const a = E.waterGeo.attributes.position, b = E.waterBase;
  for (let i = 0; i < a.count; i++) {
    const x = b[i * 3], z = b[i * 3 + 2];
    a.setY(i, amp * (0.07 * Math.sin(x * 0.9 + t * 1.6) + 0.05 * Math.cos(z * 1.1 + t * 1.3) + 0.03 * Math.sin((x + z) * 2.1 + t * 2.4)));
  }
  a.needsUpdate = true;
}
export function ceilWaves(t) {
  const a = E.ceil.geometry.attributes.position, b = E.ceilBase;
  for (let i = 0; i < a.count; i++) {
    const x = b[i * 3], z = b[i * 3 + 2];
    a.setY(i, 0.12 * Math.sin(x * 0.7 + t * 1.4) + 0.1 * Math.cos(z * 0.9 + t * 1.1));
  }
  a.needsUpdate = true;
}
export function waterLevel(x, z, t) {
  return 0.07 * Math.sin(x * 0.9 + t * 1.6) + 0.05 * Math.cos(z * 1.1 + t * 1.3) + 0.03 * Math.sin((x + z) * 2.1 + t * 2.4);
}

// Пресеты окружения
export function envSky(t) {
  show(E.sky, E.clouds, E.pond, E.water);
  scene.background = new THREE.Color('#BFE9FF');
  scene.fog = new THREE.Fog('#CBEFFF', 40, 190);
  E.hemi.color.set('#E4F6FF'); E.hemi.groundColor.set('#6A8A58'); E.hemi.intensity = 1.5;
  E.sun.color.set('#FFF1DA'); E.sun.intensity = 2.4;
  E.amb.intensity = 0.25;
  E.waterM.color.set('#2FB2CC'); E.waterM.opacity = 0.8; E.waterM.emissive.set('#000000');
  waves(t);
}
export function envPondUnder(t, depth = 4) {     // под водой в пруду
  show(E.pond, E.water);
  const c = new THREE.Color('#2E9DB0').lerp(new THREE.Color('#1B6F86'), clamp(depth / 6));
  scene.background = c;
  scene.fog = new THREE.Fog(c, 1.5, 16);
  E.hemi.color.set('#CFF4FF'); E.hemi.groundColor.set('#2A6A6A'); E.hemi.intensity = 1.3;
  E.sun.color.set('#DFFBFF'); E.sun.intensity = 1.4;
  E.amb.intensity = 0.35;
  E.waterM.color.set('#9EEBFF'); E.waterM.opacity = 0.9; E.waterM.emissive.set('#3A8A9A');
  waves(t);
}
export function envDeep(t, depth, o = {}) {        // открытая глубина
  const c = waterColor(depth);
  const L = lightAt(depth);
  scene.background = c;
  scene.fog = new THREE.Fog(c, o.near ?? 3, o.far ?? lerp(34, 16, clamp(depth / 300)));
  E.hemi.color.set('#BFEFFF'); E.hemi.groundColor.set('#1A3A52'); E.hemi.intensity = 0.65 + 0.9 * L;
  E.sun.color.set('#CFF6FF'); E.sun.intensity = 0.35 + 1.7 * L;
  E.amb.intensity = 0.28 + 0.2 * L;
  E.amb.color.set('#9FD0FF');
  E.snow.visible = true;
  E.snowM.opacity = 0.35 + 0.3 * (1 - L);
  E.shaftM.opacity = 0.09 * clamp((L - 0.15) / 0.6);
  E.shafts.visible = E.shaftM.opacity > 0.002;
}
export function snowScroll(dy, cx = 0, cy = 0, cz = 0) {
  const a = E.snow.geometry.attributes.position, b = E.snowBase;
  for (let i = 0; i < a.count; i++) {
    let y = b[i * 3 + 1] + dy;
    y = ((y + 15) % 30 + 30) % 30 - 15;
    a.setXYZ(i, b[i * 3] + cx, y + cy, b[i * 3 + 2] + cz);
  }
  a.needsUpdate = true;
}
function show(...o) { for (const x of o) x.visible = true; }

export function resetEnv() {
  scene.fog = null;
  E.amb.color.set('#FFFFFF');
  for (const L of [E.lampL, E.spot, E.lureL, E.alarm, E.fx]) L.intensity = 0;
  E.sun.position.set(6, 12, 8);
  E.sun.target.position.set(0, 0, 0);
  E.S.glassM.opacity = 0.15;
  E.S.lensM.emissive.set('#000000');
  E.S.beamM.opacity = 0;
  E.I.lampM.emissiveIntensity = 1.0;
  E.I.screenM.emissiveIntensity = 0.8;
  E.angler.userData.lureM.emissiveIntensity = 2;
  E.phone.userData.flashM.emissive.set('#000000');
  const eyeM = mat('#FFFFFF', { roughness: 0.3 });
  eyeM.emissive.set('#000000');
  E.seabedM.color.set('#9C8F72');
}
