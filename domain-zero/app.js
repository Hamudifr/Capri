// app.js — DOMAIN ZERO fighting harness: 3D engine + fighting animation + VFX.
// Simple and focused: character(s), animation player, punchy fighting effects.
import * as THREE from './vendor/three.module.js';
import { buildGojo, buildSukuna, addBlindfold, GRADIENT_MAP } from './characters.js';
import { createOutlineHull, disposeOutlineHull } from './outline.js';
import { createGlowSprite } from './shaders.js';
import { getPose, ACTIONS } from './poses.js';
import { runGates } from './gates.js';

const $ = (id) => document.getElementById(id);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0a0a12);
scene.fog = new THREE.Fog(0x0a0a12, 8, 20);

const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 100);
camera.position.set(0, 1.2, 3.6);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2)); // mobile: cap DPR
renderer.setSize(window.innerWidth, window.innerHeight);
const stageEl = $('scene');
stageEl.replaceWith(renderer.domElement);
renderer.domElement.id = 'scene';

// --- adaptive quality tier (mobile performance research) ----------------
// Detect device capability once at boot and pick a quality preset. Mobile
// GPUs throttle; capping DPR and reducing effect load is the single biggest
// mobile win. Desktop gets full quality.
const isMobile = /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent) ||
  (window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
const QUALITY = isMobile ? 'mobile' : 'desktop';
const dprCap = QUALITY === 'mobile' ? 1.5 : 2;
renderer.setPixelRatio(Math.min(window.devicePixelRatio, dprCap));
// mobile: disable antialias (costly on integrated GPUs), keep the look via rim
if (QUALITY === 'mobile') {
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, dprCap));
}
console.log('DOMAIN ZERO quality tier:', QUALITY, 'dpr', renderer.getPixelRatio());

// --- lightweight orbit controls (pointer + wheel, no external dep) ---
const orbit = { theta: Math.atan2(camera.position.x, camera.position.z), phi: 1.15, dist: 3.8, target: new THREE.Vector3(0, 1.0, 0) };
function applyCamera() {
  const r = orbit.dist;
  camera.position.set(
    orbit.target.x + r * Math.sin(orbit.phi) * Math.sin(orbit.theta),
    orbit.target.y + r * Math.cos(orbit.phi),
    orbit.target.z + r * Math.sin(orbit.phi) * Math.cos(orbit.theta),
  );
  camera.lookAt(orbit.target);
}
applyCamera();
let dragging = false, lastX = 0, lastY = 0;
const camEl = renderer.domElement;
camEl.addEventListener('pointerdown', (e) => { dragging = true; lastX = e.clientX; lastY = e.clientY; camEl.setPointerCapture(e.pointerId); });
camEl.addEventListener('pointerup', (e) => { dragging = false; camEl.releasePointerCapture(e.pointerId); });
camEl.addEventListener('pointermove', (e) => {
  if (!dragging) return;
  orbit.theta -= (e.clientX - lastX) * 0.01;
  orbit.phi = Math.max(0.15, Math.min(1.5, orbit.phi - (e.clientY - lastY) * 0.01));
  lastX = e.clientX; lastY = e.clientY;
  applyCamera();
});
camEl.addEventListener('wheel', (e) => {
  e.preventDefault();
  orbit.dist = Math.max(1.8, Math.min(8, orbit.dist + e.deltaY * 0.004));
  applyCamera();
}, { passive: false });

// --- lights ---
scene.add(new THREE.HemisphereLight(0x9ab0ff, 0x14141e, 0.7));
const key = new THREE.DirectionalLight(0xffffff, 1.1);
key.position.set(3, 5, 4);
scene.add(key);
const rim = new THREE.DirectionalLight(0x6a8cff, 0.5);
rim.position.set(-4, 3, -3);
scene.add(rim);
// rim/back light — separates characters from the dark background (research: rim lights are essential for readability)
const rim2 = new THREE.DirectionalLight(0xff80a0, 0.4);
rim2.position.set(0, 2, -5);
scene.add(rim2);

// --- arena floor ---
const floor = new THREE.Mesh(
  new THREE.CircleGeometry(6, 48),
  new THREE.MeshStandardMaterial({ color: 0x1a1a26, roughness: 0.9, metalness: 0.1 })
);
floor.rotation.x = -Math.PI / 2;
scene.add(floor);
const ringGeo = new THREE.RingGeometry(1.6, 1.62, 64);
const ringMesh = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0x2a2a3a, side: THREE.DoubleSide }));
ringMesh.rotation.x = -Math.PI / 2;
ringMesh.position.y = 0.002;
scene.add(ringMesh);

// --- characters ---
const gojo = buildGojo();
addBlindfold(gojo);
const sukuna = buildSukuna();
gojo.group.position.set(-0.7, 0, 0);
sukuna.group.position.set(0.7, 0, 0);
scene.add(gojo.group);
scene.add(sukuna.group);

// inverse-hull outlines — the silhouette does the heavy lifting on low-poly cel look
const gojoHull = createOutlineHull(gojo);
const sukunaHull = createOutlineHull(sukuna);
scene.add(gojoHull.group);
scene.add(sukunaHull.group);

// --- cursed-energy aura: signature visual (per-fighter energy field) -----
// Each fighter carries a pulsing aura: a glowing halo above the head and a
// ground energy ring. Intensity rises during actions and pulses at a per-
// fighter frequency. This is the harness's signature 'invented' visual.
const AURA_COLORS = { gojo: 0x6a8cff, sukuna: 0xff5a7a };
function buildAura(ch, color) {
  const grp = new THREE.Group();
  grp.name = 'aura-' + ch.meta.name;
  // halo: glowing ring above the head
  const halo = new THREE.Mesh(
    new THREE.TorusGeometry(0.16, 0.012, 10, 32),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false })
  );
  halo.position.set(0, 1.55, 0);
  halo.rotation.x = Math.PI / 2;
  grp.add(halo);
  // dome glow above halo
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(0.2, 16, 12, 0, Math.PI * 2, 0, Math.PI / 2),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.18, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })
  );
  dome.position.set(0, 1.55, 0);
  grp.add(dome);
  // ground energy ring
  const ground = new THREE.Mesh(
    new THREE.RingGeometry(0.55, 0.62, 48),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(0, 0.01, 0);
  grp.add(ground);
  // orbiting energy motes
  const motes = [];
  for (let i = 0; i < 6; i++) {
    const m = new THREE.Mesh(
      new THREE.SphereGeometry(0.02, 8, 8),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false })
    );
    m.userData.ang = (i / 6) * Math.PI * 2;
    m.userData.r = 0.35 + (i % 2) * 0.12;
    m.userData.y = 0.9 + (i % 3) * 0.25;
    grp.add(m);
    motes.push(m);
  }
  return { grp, halo, dome, ground, motes, color };
}
const gojoAura = buildAura(gojo, AURA_COLORS.gojo);
const sukunaAura = buildAura(sukuna, AURA_COLORS.sukuna);
scene.add(gojoAura.grp);
scene.add(sukunaAura.grp);

// --- state ---
const state = {
  character: 'both',
  action: 'idle',
  showVfx: true,
  showEyes: true,
  showBlindfold: true,
  showAura: true,
  loop: true,
};

let clock = new THREE.Clock();
let shake = 0; // camera shake magnitude, decays each frame
let shakeDir = new THREE.Vector3(); // directional shake offset (hit-kick direction)
let hitFreeze = 0; // hit-stop: freeze time on impact for punch weight
// hit feedback: per-character flash + squash (research: hit flash, squash on impact)
const hitFx = {
  gojo: { flash: 0, squash: 0 },
  sukuna: { flash: 0, squash: 0 },
};
function applyHitFx(dt) {
  for (const key of ['gojo', 'sukuna']) {
    const fx = hitFx[key];
    if (fx.flash > 0) {
      fx.flash = Math.max(0, fx.flash - dt * 4);
      const ch = key === 'gojo' ? gojo : sukuna;
      setCharacterFlash(ch, fx.flash);
    }
    if (fx.squash > 0) {
      fx.squash = Math.max(0, fx.squash - dt * 5);
      const ch = key === 'gojo' ? gojo : sukuna;
      const sq = fx.squash;
      ch.group.scale.set(1 + 0.06 * sq, 1 - 0.10 * sq, 1 + 0.06 * sq);
    } else {
      const ch = key === 'gojo' ? gojo : sukuna;
      if (ch.group.scale.x !== 1) ch.group.scale.set(1, 1, 1);
    }
  }
}

let actionTime = 0;
let activeVfx = [];

// --- animation player ---
function applyPose(ch, pose, baseX) {
  const g = ch.group;
  g.position.set(baseX + (pose.root.x || 0), pose.root.y || 0, 0);
  g.rotation.z = pose.root.rotZ || 0;
  for (const [n, r] of Object.entries(pose.joints)) {
    const j = ch.joints[n];
    if (j) j.rotation.set(r.x || 0, r.y || 0, r.z || 0);
  }
  g.updateMatrixWorld(true);
}

// walk uses foot-target IK: solve ankles to planted feet
function applyWalkWithFoots(ch, pose, baseX) {
  applyPose(ch, pose, baseX);
  if (pose.feet) {
    // place ankle groups at the foot targets (feet stay on ground)
    const dims = ch.dims;
    // left foot
    placeFoot(ch, 'ankleL', pose.feet.l);
    placeFoot(ch, 'ankleR', pose.feet.r);
    ch.group.updateMatrixWorld(true);
  }
}
function placeFoot(ch, side, t) {
  const ankle = ch.joints[side];
  // local z offset already handled by thigh/knee chain; set ankle target via
  // solving: simplest correct approach — set ankle position relative to knee
  const knee = ch.joints[side === 'ankleL' ? 'kneeL' : 'kneeR'];
  // position ankle group so foot is at (0, ground, z) in world:
  // ankle world = knee world + local(0, -shin, 0). We need world y ~ 0.
  // Approximate: rotate knee to reach the foot z, keep ankle local.
  const z = t.z;
  const targetKneeX = 0; // straight-ish
  const dc = Math.abs(z) + 0.04;
  const kneeAng = Math.atan2(dc, ch.dims.shin) - 0.15;
  knee.rotation.x = kneeAng * Math.sign(z || 1) * 0.5 + 0.1;
}

function updateCharacters(dt) {
  const a = ACTIONS[state.action];
  actionTime += dt;
  const dims = state.character === 'gojo' ? gojo.dims : state.character === 'sukuna' ? sukuna.dims : gojo.dims;
  const loop = state.loop || a.phase === 'loop';

  const gojoActive = state.character === 'both' || state.character === 'gojo';
  const sukunaActive = state.character === 'both' || state.character === 'sukuna';

  if (state.action === 'walk') {
    if (gojoActive) applyWalkWithFoots(gojo, getPose('walk', actionTime, { dims: gojo.dims }), -0.7);
    if (sukunaActive) applyWalkWithFoots(sukuna, getPose('walk', actionTime, { dims: sukuna.dims }), 0.7);
  } else {
    if (gojoActive) applyPose(gojo, getPose(state.action, actionTime, { dims: gojo.dims }), -0.7);
    if (sukunaActive) applyPose(sukuna, getPose(state.action, actionTime, { dims: sukuna.dims }), 0.7);
  }

  // loop actions: reset action time
  if (loop && actionTime > a.duration) actionTime = 0;
  if (!loop && actionTime > a.duration) actionTime = a.duration;
}

// --- VFX: simple fighting effects -----------------------------------------
// impact burst: spawn at point, expand + fade
function spawnImpact(x, y, z, color, power = 1, hitDir = null) {
  if (!state.showVfx) return;
  // hit-stop + camera shake on impacts — sells the weight (fighting-game research)
  // asymmetric: heavier hits freeze longer; directional kick in the hit direction
  hitFreeze = Math.max(hitFreeze, 0.06 * power);
  shake = Math.max(shake, 0.09 * power);
  if (hitDir) {
    shakeDir.set(hitDir.x, hitDir.y, hitDir.z).normalize().multiplyScalar(shake);
  } else {
    shakeDir.set(0, 0, 0);
  }
  // hit flash + squash on the target character (research: flash frame + squash on impact)
  const target = hitTargetForImpact(x, z);
  if (target) {
    hitFx[target].flash = Math.min(1, 0.6 * power);
    hitFx[target].squash = Math.min(1, 0.8 * power);
  }
  const grp = new THREE.Group();
  grp.position.set(x, y, z);
  // glow sprite — bloom-like halo (additive, mobile-cheap)
  const glow = createGlowSprite(color, 0.4 * power);
  grp.add(glow);

  // expanding ring
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.1, 0.18, 24),
    new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, transparent: true, opacity: 0.9 })
  );
  grp.add(ring);
  // flash sphere
  const flash = new THREE.Mesh(
    new THREE.SphereGeometry(0.12, 12, 12),
    new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85 })
  );
  grp.add(flash);
  // particles
  const pc = 8;
  const parts = [];
  for (let i = 0; i < pc; i++) {
    const p = new THREE.Mesh(
      new THREE.SphereGeometry(0.03, 6, 6),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 1 })
    );
    const ang = (i / pc) * Math.PI * 2;
    p.position.set(Math.cos(ang) * 0.15, 0.1 + Math.sin(i) * 0.1, Math.sin(ang) * 0.15);
    p.userData.vel = new THREE.Vector3(Math.cos(ang) * 1.2, 0.6 + Math.random() * 0.6, Math.sin(ang) * 1.2);
    grp.add(p);
    parts.push(p);
  }
  scene.add(grp);
  activeVfx.push({ kind: 'impact', grp, t: 0, dur: 0.45, ring, flash, parts, glow });
}

// technique orb: Hollow Purple — glowing orb + inward rings
function spawnOrb(ch, color) {
  if (!state.showVfx) return;
  const hand = ch.joints.handR;
  const grp = new THREE.Group();
  const orb = new THREE.Mesh(
    new THREE.SphereGeometry(0.16, 16, 16),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.85 })
  );
  grp.add(orb);
  // glow halo
  const halo = new THREE.Mesh(
    new THREE.SphereGeometry(0.26, 16, 16),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.25 })
  );
  grp.add(halo);
  scene.add(grp);
  activeVfx.push({ kind: 'orb', grp, t: 0, dur: 1.4, orb, halo, hand, ch });
}

// shockwave ring: expanding on ground
function spawnShockwave(x, z, color) {
  if (!state.showVfx) return;
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.1, 0.16, 48),
    new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, transparent: true, opacity: 0.9 })
  );
  ring.rotation.x = -Math.PI / 2;
  ring.position.set(x, 0.02, z);
  scene.add(ring);
  activeVfx.push({ kind: 'shock', mesh: ring, t: 0, dur: 0.7 });
}

// update VFX lifetimes
function updateVfx(dt) {
  for (let i = activeVfx.length - 1; i >= 0; i--) {
    const v = activeVfx[i];
    v.t += dt;
    const u = v.t / v.dur;
    if (u >= 1) {
      scene.remove(v.grp || v.mesh);
      (v.grp ? v.grp.children : [v.mesh]).forEach((c) => { if (c.geometry) c.geometry.dispose(); if (c.material) c.material.dispose(); });
      activeVfx.splice(i, 1);
      continue;
    }
    if (v.kind === 'impact') {
      const s = 1 + u * 2.5;
      v.ring.scale.set(s, s, s);
      v.ring.material.opacity = 0.9 * (1 - u);
      v.flash.scale.set(1 + u * 0.8, 1 + u * 0.8, 1 + u * 0.8);
      v.flash.material.opacity = 0.85 * (1 - u);
      v.parts.forEach((p) => {
        p.position.addScaledVector(p.userData.vel, dt);
        p.userData.vel.y -= 2 * dt; // gravity
        p.material.opacity = 1 - u;
      });
      v.grp.position.y = 1.2 + (1 - u) * 0.4;
      v.glow.material.opacity = (1 - u) * 0.9;
      const gs = 1 + u * 1.5;
      v.glow.scale.set(gs * 0.8, gs * 0.8, 1);
    } else if (v.kind === 'orb') {
      // animate: move forward from hand, expand, fade
      const wp = new THREE.Vector3();
      v.hand.getWorldPosition(wp);
      v.grp.position.copy(wp);
      const fwd = v.ch.group.rotation.y;
      v.grp.position.x += Math.sin(fwd) * u * 1.5;
      v.grp.position.z += Math.cos(fwd) * u * 1.5;
      const pulse = 1 + Math.sin(v.t * 12) * 0.1;
      v.orb.scale.set(pulse, pulse, pulse);
      v.orb.material.opacity = 0.85 * (1 - u);
      v.halo.material.opacity = 0.25 * (1 - u);
      // spawn impact when it "lands"
      if (!v.landed && u > 0.6) {
        v.landed = true;
        spawnImpact(v.grp.position.x, 1.0, v.grp.position.z, 0x8a5cff, 2.0);
        spawnShockwave(v.grp.position.x, v.grp.position.z, 0x8a5cff);
      }
    } else if (v.kind === 'shock') {
      const s = 1 + u * 4;
      v.mesh.scale.set(s, s, s);
      v.mesh.material.opacity = 0.9 * (1 - u);
    }
  }
}

// --- VFX triggers per action ----------------------------------------------
let lastAction = null;
function triggerVfxForAction(actionName) {
  if (!state.showVfx) return;
  if (actionName === 'punch') {
    const ch = state.character === 'gojo' ? gojo : sukuna;
    const wp = new THREE.Vector3();
    ch.joints.handR.getWorldPosition(wp);
    spawnImpact(wp.x, 1.2, wp.z, 0x4a7cff, 1.2, new THREE.Vector3(1, 0, 0));
    spawnShockwave(wp.x, wp.z, 0x4a7cff);
  } else if (actionName === 'kick') {
    const ch = state.character === 'gojo' ? gojo : sukuna;
    const wp = new THREE.Vector3();
    ch.joints.kneeR.getWorldPosition(wp);
    spawnImpact(wp.x, wp.y + 0.3, wp.z, 0xff5a3c, 1.4, new THREE.Vector3(1, 0.2, 0));
    spawnShockwave(wp.x, wp.z, 0xff5a3c);
  } else if (actionName === 'special') {
    const ch = state.character === 'gojo' ? gojo : sukuna;
    spawnOrb(ch, 0x8a5cff);
  } else if (actionName === 'hit') {
    const ch = state.character === 'gojo' ? gojo : sukuna;
    const wp = new THREE.Vector3();
    ch.group.getWorldPosition(wp);
    spawnImpact(wp.x + 0.3, 1.2, wp.z, 0xffcc33, 1.5, new THREE.Vector3(-1, 0, 0));
    spawnShockwave(wp.x, wp.z, 0xffcc33);
  }
}

// setCharacterFlash: temporarily tint a character white during a hit flash.
// Stores original materials on first use so they can be restored.
const _origMats = { gojo: null, sukuna: null };
function setCharacterFlash(ch, amount) {
  const key = ch.meta.name;
  if (amount <= 0) {
    if (_origMats[key]) {
      ch.group.traverse((o) => {
        if (o.isMesh && o.userData._origMat !== undefined) {
          o.material = o.userData._origMat;
          o.userData._origMat = undefined;
        }
      });
      _origMats[key] = null;
    }
    return;
  }
  if (!_origMats[key]) {
    _origMats[key] = [];
    ch.group.traverse((o) => {
      if (o.isMesh && o.material) {
        o.userData._origMat = o.material;
        _origMats[key].push(o);
      }
    });
  }
  const white = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85 * amount });
  _origMats[key].forEach((o) => { o.material = white; });
}

// hitTargetForImpact: returns 'gojo' or 'sukuna' for the character nearest
// the impact point (the one being hit), so flash + squash land on the target.
function hitTargetForImpact(x, z) {
  const dGojo = Math.hypot(x - gojo.group.position.x, z - gojo.group.position.z);
  const dSukuna = Math.hypot(x - sukuna.group.position.x, z - sukuna.group.position.z);
  if (dGojo < dSukuna) return 'gojo';
  return 'sukuna';
}

// --- feature sync ----------------------------------------------------------
function syncFeatureToggles() {
  const gojoShown = state.character === 'both' || state.character === 'gojo';
  const sukunaShown = state.character === 'both' || state.character === 'sukuna';
  gojo.group.getObjectByName('eyes').visible = state.showEyes && gojoShown;
  sukuna.group.getObjectByName('eyes').visible = state.showEyes && sukunaShown;
  const bf = gojo.group.getObjectByName('blindfold');
  const bfFront = gojo.group.getObjectByName('blindfold-front');
  if (bf) bf.visible = state.showBlindfold && gojoShown;
  if (bfFront) bfFront.visible = state.showBlindfold && gojoShown;
}

// --- layout ---------------------------------------------------------------
function layoutCharacters() {
  gojo.group.position.x = state.character === 'sukuna' ? 0 : -0.7;
  sukuna.group.position.x = state.character === 'gojo' ? 0 : 0.7;
  gojoAura.grp.position.x = gojo.group.position.x;
  sukunaAura.grp.position.x = sukuna.group.position.x;
  gojo.group.visible = state.character !== 'sukuna';
  sukuna.group.visible = state.character !== 'gojo';
  gojoHull.meshes.forEach((m) => (m.visible = state.character !== 'sukuna'));
  sukunaHull.meshes.forEach((m) => (m.visible = state.character !== 'gojo'));
  syncFeatureToggles();
}

// --- controls --------------------------------------------------------------
$('character').addEventListener('change', (e) => {
  state.character = e.target.value;
  layoutCharacters();
});
$('action').addEventListener('change', (e) => {
  state.action = e.target.value;
  actionTime = 0;
  lastAction = null;
});
$('vfx').addEventListener('change', (e) => { state.showVfx = e.target.checked; });
$('eyes').addEventListener('change', (e) => { state.showEyes = e.target.checked; syncFeatureToggles(); });
$('blindfold').addEventListener('change', (e) => { state.showBlindfold = e.target.checked; syncFeatureToggles(); });
$('aura').addEventListener('change', (e) => { state.showAura = e.target.checked; });
$('loop-btn').addEventListener('click', () => {
  state.loop = !state.loop;
  $('loop-btn').classList.toggle('active', state.loop);
  $('loop-btn').textContent = state.loop ? 'Loop' : 'One-shot';
});
$('rungates').addEventListener('click', runGateCheck);

// --- resize (mobile-aware) --------------------------------------------------
function onResize() {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, dprCap));
}
window.addEventListener('resize', onResize);

// --- gates -----------------------------------------------------------------
const receipt = $('receipt');
function runGateCheck() {
  try {
    const results = runGates({
      actions: ACTIONS,
      getPose,
      buildGojo, buildSukuna, addBlindfold,
      gojo, sukuna,
    });
    receipt.textContent = results.summary;
    receipt.classList.toggle('pass', results.pass);
    receipt.classList.toggle('fail', !results.pass);
    receipt.dataset.raw = JSON.stringify(results.details);
  } catch (err) {
    receipt.textContent = 'GATE ERROR: ' + err.message;
    receipt.classList.add('fail');
  }
}

// --- aura update -----------------------------------------------------------
// Aura intensity scales with the current action: idle = calm pulse, combat
// actions = surge. Motes orbit the fighter; halo breathes.
function updateAuras(dt, t) {
  const gojoActive = state.character === 'both' || state.character === 'gojo';
  const sukunaActive = state.character === 'both' || state.character === 'sukuna';
  const combat = ['punch', 'kick', 'hit', 'special'].includes(state.action);
  const surge = combat ? 1.8 : 1.0;
  for (const a of [gojoAura, sukunaAura]) {
    const on = (a === gojoAura ? gojoActive : sukunaActive) && state.showAura;
    a.grp.visible = on;
    if (!on) continue;
    const ph = t * (a === gojoAura ? 2.2 : 1.7);
    const breath = 0.5 + 0.5 * Math.sin(ph);
    const inten = breath * surge;
    a.halo.material.opacity = 0.35 + 0.45 * inten;
    a.dome.material.opacity = 0.10 + 0.20 * inten;
    a.ground.material.opacity = 0.25 + 0.35 * inten;
    const hs = 1 + 0.08 * breath;
    a.halo.scale.set(hs, hs, hs);
    const gs = 1 + 0.12 * inten;
    a.ground.scale.set(gs, gs, gs);
    a.motes.forEach((m) => {
      m.userData.ang += dt * 1.2;
      m.position.set(Math.cos(m.userData.ang) * m.userData.r, m.userData.y + Math.sin(ph * 2 + m.userData.ang) * 0.08, Math.sin(m.userData.ang) * m.userData.r);
      m.material.opacity = 0.5 + 0.5 * inten;
    });
  }
}

// --- main loop -------------------------------------------------------------
function tick() {
  let dt = Math.min(clock.getDelta(), 0.05);
  if (hitFreeze > 0) { hitFreeze -= dt; dt = 0; } // hit-stop freezes the action
  updateCharacters(dt);
  updateVfx(dt);
  updateAuras(dt, actionTime);
  applyHitFx(dt);
  // trigger VFX at action start (once actions)
  if (state.action !== lastAction) {
    lastAction = state.action;
    if (ACTIONS[state.action].phase === 'once') {
      // small delay so the motion is underway before the effect
      setTimeout(() => triggerVfxForAction(state.action), 120);
    }
  }
  // directional camera kick: offset by shakeDir, decay both
  camera.position.x += shakeDir.x * dt * 6;
  camera.position.y += shakeDir.y * dt * 6;
  shake *= Math.pow(0.86, dt * 60);
  if (shake < 0.001) { shake = 0; shakeDir.set(0, 0, 0); }
  // fallback random decay if no direction set
  if (shakeDir.lengthSq() === 0 && shake > 0) {
    shakeDir.set((Math.random() - 0.5) * shake, (Math.random() - 0.5) * shake, 0);
  }
  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}

layoutCharacters();
syncFeatureToggles();

// populate action select
{
  const sel = $('action');
  for (const [key, a] of Object.entries(ACTIONS)) {
    const opt = document.createElement('option');
    opt.value = key;
    opt.textContent = a.name;
    sel.appendChild(opt);
  }
  sel.value = state.action;
}

// run gates shortly after boot
setTimeout(runGateCheck, 400);
tick();

// expose for testing
window.__domainZero = { state, actions: ACTIONS, gojo, sukuna, scene, camera };
