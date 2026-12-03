// Шапка YouTube-канала 2560×1440 в стиле серии: пруд из первой серии, строитель и Ваня на мостках,
// подлодка в воде, ракета из бочки в небе. Всё важное — в безопасной зоне 1546×423 по центру.
// window.renderBanner(title, tagline) → PNG (data URL). Рендер в 2× и уменьшение = сглаживание.
import { THREE, CUT, resetAll, show, moveTo, text, rrect, font, COL } from './engine.js';
import { scene, E, envSky, resetEnv } from './world.js';

const BW = 2560, BH = 1440, SS = 2;
const SAFE = { w: 1546, h: 423 };
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(BW * SS, BH * SS, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const camera = new THREE.PerspectiveCamera(24, BW / BH, 0.1, 500);
const S = E.S;
const _qa = new THREE.Quaternion(), _qb = new THREE.Quaternion();

function build() {
  resetAll();
  resetEnv();
  CUT.constant = 1e6;
  const t = 1.3;
  envSky(t);
  E.sun.target.position.set(0, 0, -4);
  E.sun.position.set(-5, 14, 6);
  Object.assign(E.sun.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11 });
  E.sun.shadow.camera.updateProjectionMatrix();

  // мостки слева, на них строитель с молотком; Ваня рыбачит с палубы подлодки справа
  E.pier.position.set(-0.3, 0, -4);
  E.reeds.visible = false;
  const YA = E.ya, VA = E.va;
  show(YA, VA);
  YA.position.set(-2.5, 0.62, -3.8);
  YA.rotation.set(0, 0.3, 0);
  E.yaP.pose({ aL: [0.3, 2.4], aR: [2.55, 0.45], mouth: 0.22, smile: true, eyes: 1.05, brow: 0.45, look: [0.4, 0.1], tilt: [0.04, -0.1], turn: 0.15 });
  E.yaP.mouth.scale.set(1.9, 0.42, 1);
  moveTo(E.hammer, E.yaP.armR);
  E.hammer.visible = true;
  E.hammer.position.set(0, -0.36, 0.04);
  E.hammer.rotation.set(-0.25, 0, 0.75);
  E.hammer.scale.setScalar(1.25);


  // подлодка справа, всплыла
  show(E.sub, E.hull, S.outer, S.bands, S.rivets, S.tower, S.tankB, S.tankF, S.porthole, S.lamp, S.sonar, S.prop, S.fins, S.peri);
  S.peri.position.y = 0.4;
  E.sub.position.set(3.5, 0.1, -4.9);
  E.sub.rotation.set(0, 0.32, 0.03);
  E.sub.scale.setScalar(0.66);
  scene.updateMatrixWorld(true);
  VA.position.copy(E.sub.localToWorld(new THREE.Vector3(-1.05, 1.1, 0.25)));
  VA.rotation.set(0, -0.55, 0);
  E.vaP.pose({ aL: [0.3, 2.3], aR: [1.2, 0.1], mouth: 0.75, smile: true, eyes: 1.2, brow: 0.75, look: [-0.5, 0.2], tilt: [0.05, 0.12] });
  moveTo(E.rod, E.vaP.armR);
  E.rod.visible = true;
  E.rod.position.set(0, -0.36, 0.03);
  scene.updateMatrixWorld(true);
  E.vaP.armR.getWorldQuaternion(_qa).invert();
  VA.getWorldQuaternion(_qb).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.5, 0, 0.8)));
  E.rod.quaternion.copy(_qa.multiply(_qb));
  // поплавок
  show(E.float);
  E.float.position.set(1.35, 0.02, -3.3);
  E.float.scale.setScalar(1.4);
  // утки рядом
  E.ducks.forEach((d, i) => {
    d.visible = true;
    d.position.set([-0.75, -0.2, -4.4][i], 0.0, [-2.4, -2.9, -1.6][i]);
    d.rotation.set(0, [-2.4, 2.3, 0.9][i], 0);
    d.scale.setScalar(0.7);
  });
  // ракета из той самой бочки в небе справа + дымный след
  moveTo(E.barrel, scene);
  show(E.barrel);
  E.barrel.position.set(7.3, 5.1, -14);
  E.barrel.rotation.set(0, 0, -0.42);
  E.barrel.scale.setScalar(0.75);
  moveTo(E.rocket, E.barrel);
  E.rocket.visible = true;
  E.rocket.position.set(0, 0.1, 0);
  E.rocket.rotation.set(0, 0, 0);
  E.rocket.scale.set(0.75, 0.9, 0.75);
  E.smoke.begin();
  for (let i = 0; i < 10; i++) {
    const k = i / 10;
    const L = 0.95 + k * 1.2;
    const x = 7.3 - L * Math.sin(0.42) - k * k * 0.3, y = 5.1 - L * Math.cos(0.42);
    E.smoke.add(x + Math.sin(i * 2.1) * 0.12 * k, y + Math.cos(i * 1.7) * 0.12 * k, -14 + Math.sin(i * 3.3) * 0.2, 0.3 + k * 0.55);
  }
  E.smoke.end();
  E.fx.color.set('#FFB040');
  E.fx.position.set(6.9, 4.2, -13);
  E.fx.intensity = 6;
  E.fx.visible = true;

  camera.position.set(0, 1.55, 10);
  camera.lookAt(0, 1.38, -4);
  camera.updateProjectionMatrix();
}

const out = document.createElement('canvas');
out.width = BW;
out.height = BH;
const ctx = out.getContext('2d');

function titleBlock(title, tagline) {
  const cx = BW / 2, cy = BH / 2;
  ctx.save();
  ctx.translate(cx, cy - 38);
  ctx.rotate(-0.03);
  let size = 168;
  font(ctx, size, 900);
  while (ctx.measureText(title).width > 960 && size > 90) { size -= 4; font(ctx, size, 900); }
  text(ctx, title, 0, 0, size, COL.YEL, { outline: size * 0.2, ocolor: COL.OUT, weight: 900, shadow: 0.35 });
  ctx.restore();
  if (tagline) {
    const ts = 46;
    font(ctx, ts, 800);
    const w = ctx.measureText(tagline).width + ts * 1.3, h = ts * 1.75;
    const x = cx - w / 2, y = cy + 92 - h / 2;
    rrect(ctx, x + 4, y + 7, w, h, h / 2);
    ctx.fillStyle = 'rgba(0,0,0,0.25)'; ctx.fill();
    rrect(ctx, x, y, w, h, h / 2);
    ctx.fillStyle = '#FFFFFF'; ctx.fill();
    ctx.lineWidth = 6; ctx.strokeStyle = COL.OUT; ctx.stroke();
    text(ctx, tagline, cx, cy + 92, ts, COL.OUT, { weight: 800 });
  }
}

window.renderBanner = (title, tagline, guides = false) => {
  build();
  renderer.render(scene, camera);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(renderer.domElement, 0, 0, BW, BH);
  // леска от кончика удочки к поплавку
  const pr = v => { const p = v.clone().project(camera); return [(p.x + 1) / 2 * BW, (1 - p.y) / 2 * BH]; };
  const a = pr(E.rod.localToWorld(new THREE.Vector3(0, 1.6, 0))), b = pr(E.float.localToWorld(new THREE.Vector3(0, 0.2, 0)));
  ctx.strokeStyle = 'rgba(255,255,255,0.9)'; ctx.lineWidth = 2.5;
  ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.quadraticCurveTo((a[0] + b[0]) / 2, Math.max(a[1], b[1]) + 40, b[0], b[1]); ctx.stroke();
  titleBlock(title, tagline);
  if (guides) {   // рамки безопасных зон для проверки
    ctx.lineWidth = 4;
    ctx.strokeStyle = '#FF2A2A';
    ctx.strokeRect((BW - SAFE.w) / 2, (BH - SAFE.h) / 2, SAFE.w, SAFE.h);
    ctx.strokeStyle = '#FFFF00';
    ctx.strokeRect(0, (BH - SAFE.h) / 2, BW, SAFE.h);
  }
  return out.toDataURL('image/png');
};
window.READY = true;
