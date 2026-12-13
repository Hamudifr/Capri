// app.js — DOMAIN ZERO harness runtime.
// Studio turntable + silhouette + proportion-sheet modes, named-action
// playback, restrained technique VFX, and the spec §6 acceptance gates
// running live against the real runtime. Self-contained: no CDN, no
// network — everything local.
import * as THREE from './vendor/three.module.js';
import { buildGojo, buildSukuna, addBlindfold } from './characters.js';
import { ACTIONS, getPose } from './poses.js';
import { runAllGates } from './gates.js';

// ---------- console capture (runtime gate input) ----------
const consoleErrors = [];
const _err = console.error.bind(console);
console.error = (...a) => { consoleErrors.push(a.map(String).join(' ')); _err(...a); };
window.addEventListener('error', (e) => consoleErrors.push('window.onerror: ' + e.message));

// ---------- DOM ----------
const $ = (id) => document.getElementById(id);
const canvas = $('scene');
const overlay = $('overlay');
const ctx2d = overlay.getContext('2d');

// ---------- renderer / scene / camera ----------
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.setClearColor(0x0a0c12, 1);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0a0c12);

const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
camera.position.set(0, 1.05, 4.2);

// neutral studio key / fill / rim (spec §4: controlled lighting)
const key = new THREE.DirectionalLight(0xfff2e0, 1.6);
key.position.set(3, 5, 4);
const fill = new THREE.DirectionalLight(0x9db8ff, 0.5);
fill.position.set(-4, 2, 2);
const rim = new THREE.DirectionalLight(0x6688ff, 0.9);
rim.position.set(0, 3, -5);
scene.add(key, fill, rim);

// floor + grid for scale reference
const grid = new THREE.GridHelper(12, 24, 0x2a3346, 0x181f2b);
grid.position.y = -0.001;
scene.add(grid);
const floorMat = new THREE.MeshBasicMaterial({ color: 0x0e1218, transparent: true, opacity: 0.9 });
const floor = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), floorMat);
floor.rotation.x = -Math.PI / 2;
scene.add(floor);

// ---------- characters ----------
const gojo = buildGojo();
addBlindfold(gojo);
const sukuna = buildSukuna();
const turntable = new THREE.Group();
scene.add(turntable);
turntable.add(gojo.group, sukuna.group);

let showBoth = true;
let showEyes = false;
function layoutCharacters() {
  gojo.group.visible = showBoth || state.character === 'gojo';
  sukuna.group.visible = showBoth || state.character === 'sukuna';
  gojo.group.position.x = showBoth ? -0.95 : 0;
  sukuna.group.position.x = showBoth ? 0.95 : 0;
  gojo.group.rotation.y = 0;
  sukuna.group.rotation.y = Math.PI; // face each other
}

// ---------- state ----------
const state = {
  mode: 'studio',          // studio | silhouette | proportion
  view: 'threequarter',
  character: 'both',
  turntable: true,
  turntableSpeed: 0.25,
  action: 'idle',
  playing: true,
  speed: 1,
  actionTime: 0,
  vfxEnabled: true,
  postEnabled: true,
};

// ---------- orbit controls (minimal, pointer + wheel) ----------
const orbit = { theta: Math.atan2(camera.position.x, camera.position.z), phi: 1.15, dist: 4.2, target: new THREE.Vector3(0, 1.0, 0) };
function applyCamera() {
  const r = orbit.dist;
  camera.position.set(
    orbit.target.x + r * Math.sin(orbit.phi) * Math.sin(orbit.theta),
    orbit.target.y + r * Math.cos(orbit.phi),
    orbit.target.z + r * Math.sin(orbit.phi) * Math.cos(orbit.theta),
  );
  camera.lookAt(orbit.target);
}
let dragging = false, lastX = 0, lastY = 0;
canvas.addEventListener('pointerdown', (e) => { dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointerup', (e) => { dragging = false; canvas.releasePointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', (e) => {
  if (!dragging || state.mode === 'proportion') return;
  orbit.theta -= (e.clientX - lastX) * 0.01;
  orbit.phi = Math.max(0.15, Math.min(1.5, orbit.phi - (e.clientY - lastY) * 0.01));
  lastX = e.clientX; lastY = e.clientY;
  applyCamera();
});
canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  orbit.dist = Math.max(1.6, Math.min(12, orbit.dist + e.deltaY * 0.004));
  applyCamera();
}, { passive: false });

const VIEW_PRESETS = {
  front: [0, 1.0, 4.2],
  side: [4.2, 1.0, 0.01],
  back: [0, 1.0, -4.2],
  threequarter: [3.0, 1.15, 3.0],
};
function setView(name) {
  state.view = name;
  const [x, y, z] = VIEW_PRESETS[name];
  orbit.theta = Math.atan2(x, z);
  orbit.phi = Math.acos(Math.max(-1, Math.min(1, y / Math.hypot(x, y, z))));
  orbit.dist = Math.hypot(x, y - 1.0, z);
  orbit.target.set(0, 1.0, 0);
  applyCamera();
}

// ---------- modes ----------
const silhouetteMat = new THREE.MeshBasicMaterial({ color: 0x000000 });
function setMode(mode) {
  state.mode = mode;
  const studio = mode === 'studio';
  const prop = mode === 'proportion';
  scene.overrideMaterial = (mode === 'silhouette') ? silhouetteMat : null;
  key.visible = fill.visible = rim.visible = studio || prop;
  grid.visible = floor.visible = studio || prop;
  renderer.setClearColor(mode === 'silhouette' ? 0xffffff : 0x0a0c12, 1);
  scene.background = new THREE.Color(mode === 'silhouette' ? 0xffffff : 0x0a0c12);
  updateVfxVisibility();
  if (prop) {
    orbit.target.set(0, 1.0, 0);
    orbit.dist = 7.5;
    orbit.theta = Math.PI / 2 - 0.35;
    orbit.phi = Math.PI / 2;
    applyCamera();
    drawProportionSheet();
  } else {
    overlay.style.display = 'none';
    setView(state.view);
  }
  document.querySelectorAll('.mode-btn').forEach((b) => b.classList.toggle('active', b.dataset.mode === mode));
}

// ---------- animation ----------
let action = ACTIONS.idle;
function setAction(name) {
  state.action = name;
  action = ACTIONS[name];
  state.actionTime = 0;
  applyPose();
}
function applyPose() {
  for (const [group, ch] of [[gojo.group, gojo], [sukuna.group, sukuna]]) {
    const p = getPose(action, state.actionTime, { dims: ch.dims });
    const baseX = showBoth ? (group === gojo.group ? -0.95 : 0.95) : 0;
    group.position.x = baseX + (p.root.x || 0);
    group.position.y = p.root.y || 0;
    group.position.z = p.root.z || 0;
    group.rotation.z = p.root.rotZ || 0;
    for (const [jname, rot] of Object.entries(p.joints)) {
      const j = ch.joints[jname];
      if (j) j.rotation.set(rot.x || 0, rot.y || 0, rot.z || 0);
    }
  }
}

// ---------- VFX (restrained: technique mechanics only, spec §4) ----------
const vfx = { orbs: [], rings: [], lastSpawn: new THREE.Vector3(0, 1, 3), spawnedRelease: false, spawnedDomain: false };
function makeOrb(color) {
  const m = new THREE.Mesh(
    new THREE.SphereGeometry(0.09, 12, 12),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.9 }),
  );
  return m;
}
function spawnOrb(from, color) {
  const orb = makeOrb(color);
  orb.position.copy(from);
  orb.userData = { v: new THREE.Vector3(0, 0, -3.2), life: 1.4 };
  scene.add(orb);
  vfx.orbs.push(orb);
}
function makeRing() {
  const m = new THREE.Mesh(
    new THREE.TorusGeometry(1.1, 0.03, 8, 40),
    new THREE.MeshBasicMaterial({ color: 0x8a5cf6, transparent: true, opacity: 0.75 }),
  );
  m.rotation.x = -Math.PI / 2;
  scene.add(m);
  vfx.rings.push(m);
}
function updateVfx(dt) {
  for (let i = vfx.orbs.length - 1; i >= 0; i--) {
    const orb = vfx.orbs[i];
    orb.position.addScaledVector(orb.userData.v, dt);
    orb.userData.life -= dt;
    orb.material.opacity = Math.max(0, orb.userData.life) * 0.9;
    if (orb.userData.life <= 0) { scene.remove(orb); orb.geometry.dispose(); orb.material.dispose(); vfx.orbs.splice(i, 1); }
  }
  for (let i = vfx.rings.length - 1; i >= 0; i--) {
    const ring = vfx.rings[i];
    ring.userData.life -= dt;
    const k = 1 + (1 - Math.max(0, ring.userData.life)) * 1.4;
    ring.scale.setScalar(k);
    ring.material.opacity = Math.max(0, ring.userData.life) * 0.75;
    if (ring.userData.life <= 0) { scene.remove(ring); ring.geometry.dispose(); ring.material.dispose(); vfx.rings.splice(i, 1); }
  }
  // technique event triggers: release spawns Blue at the hand, domain spawns a ring
  if (state.vfxEnabled) {
    if (state.action === 'release' && state.actionTime > 0.32 && state.actionTime < 0.5 && !vfx.spawnedRelease) {
      vfx.spawnedRelease = true;
      const hand = gojo.joints.handR.getWorldPosition(new THREE.Vector3());
      vfx.lastSpawn.copy(hand);
      spawnOrb(hand, 0x2f6dff);
    }
    if (state.action === 'domain' && state.actionTime > 0.8 && !vfx.spawnedDomain) {
      vfx.spawnedDomain = true;
      makeRing();
      vfx.rings[vfx.rings.length - 1].userData.life = 1.6;
      vfx.rings[vfx.rings.length - 1].position.set(gojo.group.position.x, 0.02, gojo.group.position.z);
    }
  }
  if (state.action !== 'release') vfx.spawnedRelease = false;
  if (state.action !== 'domain') vfx.spawnedDomain = false;
}
function updateVfxVisibility() {
  const vis = state.mode === 'studio' && state.vfxEnabled;
  vfx.orbs.forEach((o) => (o.visible = vis));
  vfx.rings.forEach((r) => (r.visible = vis));
}

// ---------- post pipeline: screen-space ink (outline), spec §4 ----------
let rtScene = null, inkMat = null, postQuad = null, postScene = null;
function initPost(w, h) {
  if (rtScene) rtScene.setSize(w, h);
  else {
    rtScene = new THREE.WebGLRenderTarget(w, h);
    postScene = new THREE.Scene();
    inkMat = new THREE.ShaderMaterial({
      uniforms: { tDiffuse: { value: rtScene.texture } },
      vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }`,
      fragmentShader: `
        uniform sampler2D tDiffuse; varying vec2 vUv;
        float lum(vec3 c){ return dot(c, vec3(0.299,0.587,0.114)); }
        void main(){
          vec2 px = 1.0 / vec2(textureSize(tDiffuse, 0));
          float l0 = lum(texture2D(tDiffuse, vUv).rgb);
          float lx = lum(texture2D(tDiffuse, vUv + vec2(px.x, 0.)).rgb);
          float lxm = lum(texture2D(tDiffuse, vUv - vec2(px.x, 0.)).rgb);
          float ly = lum(texture2D(tDiffuse, vUv + vec2(0., px.y)).rgb);
          float lym = lum(texture2D(tDiffuse, vUv - vec2(0., px.y)).rgb);
          float gx = l0 - (lx + lxm) * 0.5;
          float gy = l0 - (ly + lym) * 0.5;
          float edge = clamp(sqrt(gx * gx + gy * gy) * 3.0, 0., 1.);
          vec3 col = texture2D(tDiffuse, vUv).rgb;
          col = mix(col, col * 0.35, edge * 0.9);
          gl_FragColor = vec4(col, 1.);
        }`,
    });
    postQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), inkMat);
    postQuad.frustumCulled = false;
    postScene.add(postQuad);
  }
}
const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
function renderFrame() {
  if (state.postEnabled && state.mode === 'studio' && rtScene) {
    renderer.setRenderTarget(rtScene);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    renderer.render(postScene, postCam);
  } else {
    renderer.render(scene, camera);
  }
}

// ---------- proportion sheet (spec §5.2: orthographic proportion sheets) ----------
function drawProportionSheet() {
  overlay.style.display = 'block';
  const w = overlay.width = canvas.clientWidth * window.devicePixelRatio;
  const h = overlay.height = canvas.clientHeight * window.devicePixelRatio;
  ctx2d.clearRect(0, 0, w, h);
  const rows = [
    ['Gojo', gojo, -0.95],
    ['Sukuna', sukuna, 0.95],
  ];
  rows.forEach(([label, ch, xOff]) => {
    ch.group.updateMatrixWorld(true);
    const bb = new THREE.Box3().setFromObject(ch.group);
    const p0 = bb.min.clone().project(camera);
    const p1 = bb.max.clone().project(camera);
    const x0 = (p0.x * 0.5 + 0.5) * w, y0 = (-p0.y * 0.5 + 0.5) * h;
    const x1 = (p1.x * 0.5 + 0.5) * w, y1 = (-p1.y * 0.5 + 0.5) * h;
    ctx2d.strokeStyle = 'rgba(120,180,255,0.8)';
    ctx2d.strokeRect(x0, y1, x1 - x0, y0 - y1);
    ctx2d.fillStyle = '#9fc7ff';
    ctx2d.font = '13px monospace';
    const height = bb.max.y - bb.min.y;
    const headH = ch.group.getObjectByName('head') ? (new THREE.Box3().setFromObject(ch.group.getObjectByName('head')).getSize(new THREE.Vector3()).y) : 0;
    const hipY = ch.joints.hips.getWorldPosition(new THREE.Vector3()).y;
    ctx2d.fillText(`${label}  H=${height.toFixed(2)}  head:body=1:${(height / Math.max(0.01, headH)).toFixed(1)}  hip=${hipY.toFixed(2)}`, x0, Math.max(14, y1 - 8));
  });
  ctx2d.fillStyle = 'rgba(180,200,230,0.6)';
  ctx2d.font = '12px monospace';
  ctx2d.fillText('ORTHO PROPORTION SHEET — measurements from live bounds (spec §5.2)', 12, h - 12);
}

// ---------- contact sheet capture (spec §6: capture from the real runtime) ----------
function captureCell(ch, viewName, mode) {
  const W = 200, H = 400;
  const rt = new THREE.WebGLRenderTarget(W, H);
  const prevTarget = renderer.getRenderTarget();
  const prevOverride = scene.overrideMaterial;
  const prevBg = scene.background;
  const prevClear = renderer.getClearColor(new THREE.Color());
  const prevClearA = renderer.getClearAlpha();
  const prevVis = [];
  scene.traverse((o) => { if (o !== ch.group && o.visible) { o.visible = false; prevVis.push([o, true]); } });
  ch.group.visible = true;
  ch.group.position.x = 0;
  const savedVis = ch.group.visible;
  void savedVis;
  scene.overrideMaterial = mode === 'silhouette' ? silhouetteMat : null;
  scene.background = new THREE.Color(mode === 'silhouette' ? 0xffffff : 0x0a0c12);
  renderer.setRenderTarget(rt);
  renderer.setClearColor(mode === 'silhouette' ? 0xffffff : 0x0a0c12, 1);
  key.visible = fill.visible = rim.visible = mode !== 'silhouette';
  grid.visible = floor.visible = mode !== 'silhouette';
  const bb = new THREE.Box3().setFromObject(ch.group);
  const center = new THREE.Vector3(); bb.getCenter(center);
  const size = new THREE.Vector3(); bb.getSize(size);
  const dir = new THREE.Vector3(...(VIEWS_DIRS[viewName]));
  const cam = new THREE.PerspectiveCamera(40, W / H, 0.1, 100);
  cam.position.copy(center).addScaledVector(dir, (size.y * 1.3) / (2 * Math.tan((40 * Math.PI / 180) / 2)));
  cam.lookAt(center);
  renderer.render(scene, cam);
  const buf = new Uint8Array(W * H * 4);
  renderer.readRenderTargetPixels(rt, 0, 0, W, H, buf);
  renderer.setRenderTarget(prevTarget);
  renderer.setClearColor(prevClear, prevClearA);
  scene.overrideMaterial = prevOverride;
  scene.background = prevBg;
  for (const [o] of prevVis) o.visible = true;
  key.visible = fill.visible = rim.visible = true;
  grid.visible = floor.visible = true;
  rt.dispose();
  layoutCharacters();
  applyPose();
  return { buf, W, H };
}
const VIEWS_DIRS = { front: [0, 0.05, 1], side: [1, 0.05, 0.001], back: [0, 0.05, -1], threequarter: [0.707, 0.12, 0.707] };

function captureContactSheet() {
  const cols = 4, rows = 4;
  const CW = 200, CH = 400;
  const sheet = document.createElement('canvas');
  sheet.width = cols * CW; sheet.height = rows * CH;
  const sctx = sheet.getContext('2d');
  sctx.fillStyle = '#05060a';
  sctx.fillRect(0, 0, sheet.width, sheet.height);
  const chars = [['Gojo', gojo], ['Sukuna', sukuna]];
  let idx = 0;
  for (const [label, ch] of chars) {
    for (const view of ['front', 'side', 'back', 'threequarter']) {
      for (const mode of ['studio', 'silhouette']) {
        const { buf, W, H } = captureCell(ch, view, mode);
        const img = sctx.createImageData(W, H);
        for (let i = 0; i < W * H; i++) {
          img.data[i * 4] = buf[(H - 1 - i / W | 0) * W * 4 + (i % W) * 4];
          img.data[i * 4 + 1] = buf[(H - 1 - (i / W | 0)) * W * 4 + (i % W) * 4 + 1];
          img.data[i * 4 + 2] = buf[(H - 1 - (i / W | 0)) * W * 4 + (i % W) * 4 + 2];
          img.data[i * 4 + 3] = 255;
        }
        const off = document.createElement('canvas');
        off.width = W; off.height = H;
        off.getContext('2d').putImageData(img, 0, 0);
        sctx.drawImage(off, (idx % cols) * CW, ((idx / cols) | 0) * CH);
        sctx.fillStyle = '#7fa8ff';
        sctx.font = '13px monospace';
        sctx.fillText(`${label} · ${view} · ${mode}`, (idx % cols) * CW + 6, ((idx / cols) | 0) * CH + 18);
        idx++;
      }
    }
  }
  const a = document.createElement('a');
  a.download = 'domain-zero-contact-sheet.png';
  a.href = sheet.toDataURL('image/png');
  a.click();
  setStatus('Contact sheet captured from the real runtime (16 cells)');
}

// ---------- gates wiring ----------
let lastReceipt = null;
function renderGates(receipt) {
  lastReceipt = receipt;
  const box = $('gates');
  box.innerHTML = '';
  for (const g of receipt.gates) {
    const card = document.createElement('div');
    card.className = 'gate-card ' + g.status;
    card.innerHTML = `<div class="gate-head"><span class="gate-badge ${g.status}">${g.status}</span><b>${g.name}</b><span class="gate-count">${g.passCount}/${g.checks.length}</span></div>`;
    const list = document.createElement('ul');
    for (const c of g.checks) {
      const li = document.createElement('li');
      li.className = 'check ' + c.status;
      li.innerHTML = `<span class="check-badge ${c.status}">${c.status === 'pass' ? '✓' : c.status === 'fail' ? '✗' : '◻'}</span>
        <span class="check-name">${c.name}</span>
        <span class="check-val">${c.status === 'manual' ? '' : `${c.value}${c.threshold ? ` <em>vs ${c.threshold}` : ''}`}</span>
        <span class="check-detail">${c.detail}</span>`;
      list.appendChild(li);
    }
    card.appendChild(list);
    box.appendChild(card);
  }
  const v = receipt.verdict;
  $('verdict').className = 'verdict ' + (v.automatedFail === 0 ? 'ok' : 'fail');
  $('verdict').innerHTML = `<b>VERDICT: ${v.overall}</b><br>automated: ${v.automatedPass} pass / ${v.automatedFail} fail · manual review pending: ${v.manualPending}<br><span class="verdict-stmt">${v.statement}</span>`;
  $('receipt').textContent = JSON.stringify(receipt, null, 2);
  setStatus(`Gates executed — ${v.automatedPass} automated pass, ${v.automatedFail} fail, ${receipt.gates.length} gates`);
}
function runGates() {
  try {
    const receipt = runAllGates({
      renderer, scene, fov: camera.fov,
      characters: { gojo, sukuna },
      state, consoleErrors, threeRevision: THREE.REVISION,
      vfxEnabled: state.vfxEnabled,
      hideVfx: () => vfx.orbs.forEach((o) => (o.visible = false)) || vfx.rings.forEach((r) => (r.visible = false)),
      showVfx: updateVfxVisibility,
      vfx,
    });
    renderGates(receipt);
  } catch (e) {
    consoleErrors.push('gates: ' + String(e));
    $('verdict').className = 'verdict fail';
    $('verdict').innerHTML = `<b>GATES ERRORED</b><br>${String(e)}`;
  }
}

// ---------- UI wiring ----------
function setStatus(msg) { $('status').textContent = msg; }
document.querySelectorAll('.mode-btn').forEach((b) => b.addEventListener('click', () => setMode(b.dataset.mode)));
document.querySelectorAll('.view-btn').forEach((b) => b.addEventListener('click', () => { setView(b.dataset.view); setStatus(`View: ${b.dataset.view}`); }));
$('character').addEventListener('change', (e) => {
  state.character = e.target.value;
  showBoth = e.target.value === 'both';
  layoutCharacters();
});
$('turntable').addEventListener('change', (e) => { state.turntable = e.target.checked; });
$('tspeed').addEventListener('input', (e) => { state.turntableSpeed = parseFloat(e.target.value); });
$('action').addEventListener('change', (e) => setAction(e.target.value));
$('play').addEventListener('click', () => { state.playing = !state.playing; $('play').textContent = state.playing ? 'Pause' : 'Play'; });
$('speed').addEventListener('input', (e) => { state.speed = parseFloat(e.target.value); });
$('vfx').addEventListener('change', (e) => { state.vfxEnabled = e.target.checked; updateVfxVisibility(); });
$('post').addEventListener('change', (e) => { state.postEnabled = e.target.checked; });
$('eyes').addEventListener('change', (e) => {
  showEyes = e.target.checked;
  gojo.group.getObjectByName('eyes').visible = showEyes && (state.character === 'both' || state.character === 'gojo');
  sukuna.group.getObjectByName('eyes').visible = showEyes && (state.character === 'both' || state.character === 'sukuna');
});
$('rungates').addEventListener('click', runGates);
$('capture').addEventListener('click', captureContactSheet);
$('download').addEventListener('click', () => {
  if (!lastReceipt) return;
  const a = document.createElement('a');
  a.download = 'domain-zero-gate-receipt.json';
  a.href = URL.createObjectURL(new Blob([JSON.stringify(lastReceipt, null, 2)], { type: 'application/json' }));
  a.click();
});

// ---------- resize ----------
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  initPost(w * renderer.getPixelRatio(), h * renderer.getPixelRatio());
  if (state.mode === 'proportion') drawProportionSheet();
}
window.addEventListener('resize', resize);

// ---------- boot ----------
layoutCharacters();
applyCamera();
setView('threequarter');
resize();
setMode('studio');
applyPose();
$('action').innerHTML = Object.entries(ACTIONS).map(([k, a]) => `<option value="${k}">${a.label}</option>`).join('');
$('action').value = 'idle';

const clock = new THREE.Clock();
function loop() {
  requestAnimationFrame(loop);
  const dt = Math.min(0.05, clock.getDelta());
  if (state.turntable && state.mode !== 'proportion') {
    turntable.rotation.y += state.turntableSpeed * dt;
  }
  if (state.playing) {
    state.actionTime += dt * state.speed;
    if (state.actionTime > action.duration) state.actionTime -= action.duration;
    applyPose();
  }
  updateVfx(dt);
  renderFrame();
}
loop();

// auto-run the full gate suite once the runtime is live (spec: see it in action)
setTimeout(runGates, 400);
setStatus('DOMAIN ZERO harness live — gates auto-running');
