// Аватарка канала в стиле серии: строитель (жёлтая каска) крупным планом, вариант с Ваней.
// window.renderAvatar(kind) → PNG (data URL) 1024×1024. Рендер в 2048 и уменьшение = сглаживание.
import { THREE, makeChar, makeHammer } from './engine.js';

const S = 2048, OUT = 1024;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: true });
renderer.setPixelRatio(1);
renderer.setSize(S, S, false);
renderer.setClearColor(0x000000, 0);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.add(new THREE.HemisphereLight('#E8F6FF', '#5A7A9A', 1.6));
scene.add(new THREE.AmbientLight('#FFFFFF', 0.25));
const key = new THREE.DirectionalLight('#FFF1DA', 2.6);
key.position.set(2.5, 4, 5);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -2, right: 2, top: 3, bottom: -1, near: 0.5, far: 20 });
key.shadow.bias = -0.0004;
key.shadow.normalBias = 0.02;
scene.add(key);
const rim = new THREE.DirectionalLight('#9FE4FF', 1.8);   // контровой свет: отделяет от фона
rim.position.set(-3, 2.5, -3);
scene.add(rim);

const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);

const builder = makeChar('you'), B = builder.userData.P;
const vanya = makeChar('vanya'), Vn = vanya.userData.P;
const hammer = makeHammer();
scene.add(builder, vanya);
builder.traverse(o => { if (o.isMesh) o.receiveShadow = true; });
vanya.traverse(o => { if (o.isMesh) o.receiveShadow = true; });

function setup(kind) {
  B.pose({ aL: [0.35, 2.45], aR: [2.55, 0.45], mouth: 0.22, smile: true, eyes: 1.05, brow: 0.45, look: [0.1, 0.08], tilt: [0.05, -0.12], turn: 0.12, lean: [0, 0.04] });
  B.mouth.scale.set(1.9, 0.42, 1);   // широкая улыбка
  B.hand = B.armR;
  B.armR.add(hammer);
  hammer.position.set(0, -0.36, 0.04);
  hammer.rotation.set(-0.25, 0, 0.75);
  hammer.scale.setScalar(1.25);
  if (kind === 'duo') {
    builder.position.set(-0.3, 0, 0.1);
    builder.rotation.set(0, 0.18, 0);
    B.pose({ aL: [0.25, 0.35], aR: [2.55, 0.45], mouth: 0.22, smile: true, eyes: 1.05, brow: 0.45, look: [0.1, 0.08], tilt: [0.05, -0.12], turn: 0.12 });
    B.mouth.scale.set(1.9, 0.42, 1);
    vanya.visible = true;
    vanya.position.set(0.58, -0.04, -0.5);
    vanya.rotation.set(0, -0.3, -0.1);
    Vn.pose({ aL: [0.35, 2.4], aR: [0.2, 0.2], mouth: 0.75, smile: true, eyes: 1.25, brow: 0.85, look: [-0.5, 0.15], tilt: [0.05, 0.12], turn: -0.15 });
    camera.position.set(0.18, 1.25, 3.85);
    camera.lookAt(0.04, 1.02, 0);
  } else {
    builder.position.set(0, 0, 0);
    builder.rotation.set(0, 0.12, 0);
    vanya.visible = false;
    camera.position.set(0.14, 1.22, 3.3);
    camera.lookAt(-0.08, 1.02, 0);
  }
  camera.updateProjectionMatrix();
}

// фон: солнечные лучи от головы, мягкие пузыри, виньетка
function background(ctx, cx, cy) {
  const g = ctx.createRadialGradient(cx, cy, 40, cx, cy, OUT * 0.75);
  g.addColorStop(0, '#7FD8FF');
  g.addColorStop(0.55, '#2E9BEA');
  g.addColorStop(1, '#1A5FC4');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, OUT, OUT);
  ctx.save();
  ctx.translate(cx, cy);
  const n = 18;
  for (let i = 0; i < n; i++) {
    const a0 = (i / n) * Math.PI * 2 - 0.12, a1 = a0 + Math.PI / n;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, OUT, a0, a1);
    ctx.closePath();
    ctx.fillStyle = 'rgba(255,255,255,0.09)';
    ctx.fill();
  }
  ctx.restore();
  const bub = [[150, 300, 26], [110, 420, 14], [880, 250, 30], [930, 380, 16], [820, 150, 12], [190, 180, 10], [70, 560, 18], [960, 560, 11]];
  for (const [x, y, r] of bub) {
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,255,255,0.16)'; ctx.fill();
    ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(255,255,255,0.55)'; ctx.stroke();
    ctx.beginPath(); ctx.arc(x - r * 0.35, y - r * 0.35, r * 0.22, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,255,255,0.8)'; ctx.fill();
  }
}

const out = document.createElement('canvas');
out.width = out.height = OUT;
const ctx = out.getContext('2d');
window.renderAvatar = kind => {
  setup(kind);
  renderer.render(scene, camera);
  // где голова строителя на экране — центр лучей
  const p = new THREE.Vector3();
  B.head.getWorldPosition(p);
  p.project(camera);
  const cx = (p.x + 1) / 2 * OUT, cy = (1 - p.y) / 2 * OUT;
  ctx.clearRect(0, 0, OUT, OUT);
  background(ctx, cx, cy);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(renderer.domElement, 0, 0, OUT, OUT);
  const vg = ctx.createRadialGradient(OUT / 2, OUT / 2, OUT * 0.42, OUT / 2, OUT / 2, OUT * 0.72);
  vg.addColorStop(0, 'rgba(0,0,0,0)');
  vg.addColorStop(1, 'rgba(0,10,40,0.28)');
  ctx.fillStyle = vg;
  ctx.fillRect(0, 0, OUT, OUT);
  return out.toDataURL('image/png');
};
window.READY = true;
