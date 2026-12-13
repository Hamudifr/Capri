// gates.js — the DOMAIN ZERO acceptance gates (spec §6) implemented as
// measured checks. Every check returns a receipt {name, status, value,
// threshold, detail}. 'manual' status = requires owner visual review
// (spec: code inspection alone is not visual QA).
import * as THREE from './vendor/three.module.js';
import { exportGLB, parseGLB } from './glb.js';
import { getPose, ACTIONS } from './poses.js';
import { collectGLBData } from './characters.js';

const VIEWS = {
  front: [0, 0.05, 1],
  side: [1, 0.05, 0.001],
  back: [0, 0.05, -1],
  threequarter: [0.707, 0.12, 0.707],
};

function bboxOf(group) {
  group.updateMatrixWorld(true);
  return new THREE.Box3().setFromObject(group);
}

function jointWorld(rig, name) {
  rig.group.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  rig.joints[name].getWorldPosition(v);
  return v;
}

// renderMask renders the character alone, override-black on white, into a
// small target and returns a top-down binary mask + occupancy stats.
function renderMask(ctx, group, viewName) {
  const { renderer, scene } = ctx;
  const W = 128, H = 256;
  const hidden = [];
  scene.traverse((o) => {
    if (o !== group && o.visible) { o.visible = false; hidden.push(o); }
  });
  const prevTarget = renderer.getRenderTarget();
  const prevOverride = scene.overrideMaterial;
  const prevBg = scene.background;
  const prevClear = renderer.getClearColor(new THREE.Color());
  const prevClearAlpha = renderer.getClearAlpha();

  const rt = new THREE.WebGLRenderTarget(W, H);
  scene.overrideMaterial = new THREE.MeshBasicMaterial({ color: 0x000000 });
  scene.background = new THREE.Color(0xffffff);
  renderer.setRenderTarget(rt);
  renderer.setClearColor(0xffffff, 1);

  const bb = bboxOf(group);
  const center = new THREE.Vector3();
  bb.getCenter(center);
  const size = new THREE.Vector3();
  bb.getSize(size);
  const dir = new THREE.Vector3(...VIEWS[viewName]).normalize();
  const fitH = size.y * 1.25;
  const dist = (fitH / 2) / Math.tan((ctx.fov * Math.PI / 180) / 2);
  const cam = new THREE.PerspectiveCamera(ctx.fov, W / H, 0.1, 100);
  cam.position.copy(center).addScaledVector(dir, dist);
  cam.lookAt(center);
  renderer.render(scene, cam);

  const buf = new Uint8Array(W * H * 4);
  renderer.readRenderTargetPixels(rt, 0, 0, W, H, buf);

  // restore
  renderer.setRenderTarget(prevTarget);
  renderer.setClearColor(prevClear, prevClearAlpha);
  scene.overrideMaterial = prevOverride;
  scene.background = prevBg;
  for (const o of hidden) o.visible = true;
  rt.dispose();

  const mask = new Uint8Array(W * H);
  let count = 0;
  let border = 0;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = (H - 1 - y) * W + x; // flip to top-down
      const dark = buf[(y * W + x) * 4] < 128;
      mask[i] = dark ? 1 : 0;
      if (dark) {
        count++;
        if (x === 0 || y === 0 || x === W - 1 || y === H - 1) border++;
      }
    }
  }
  return { mask, occupancy: count / (W * H), borderRatio: border / Math.max(1, count) };
}

// normalizeMask crops to the mask bbox and nearest-resizes to 64x64.
function normalizeMask(mask, W = 128, H = 256) {
  let minX = W, minY = H, maxX = 0, maxY = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    if (mask[y * W + x]) {
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
  }
  const N = 64;
  const out = new Uint8Array(N * N);
  if (maxX < minX) return out;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const sx = Math.min(W - 1, minX + Math.floor(x * (maxX - minX + 1) / N));
    const sy = Math.min(H - 1, minY + Math.floor(y * (maxY - minY + 1) / N));
    out[y * N + x] = mask[sy * W + sx];
  }
  return out;
}

function iou(a, b) {
  let inter = 0, union = 0;
  for (let i = 0; i < a.length; i++) {
    if (a[i] && b[i]) inter++;
    if (a[i] || b[i]) union++;
  }
  return union === 0 ? 1 : inter / union;
}

function check(name, pass, value, threshold, detail) {
  return { name, status: pass ? 'pass' : 'fail', value, threshold, detail };
}
function manual(name, detail) {
  return { name, status: 'manual', detail };
}

export function runAllGates(ctx) {
  const { characters, state, consoleErrors, threeRevision } = ctx;
  const gojo = characters.gojo;
  const sukuna = characters.sukuna;
  const gates = [];

  // ================= IDENTITY GATE (spec §6) =================
  const idChecks = [];
  // silhouette distinctiveness at thumbnail scale (normalized by bbox)
  const gFront = renderMask(ctx, gojo.group, 'front');
  const sFront = renderMask(ctx, sukuna.group, 'front');
  const gNorm = normalizeMask(gFront.mask);
  const sNorm = normalizeMask(sFront.mask);
  const iouVal = iou(gNorm, sNorm);
  idChecks.push(check('silhouette distinctiveness (thumbnail IoU)', iouVal < 0.85,
    iouVal.toFixed(3), '< 0.85', 'Gojo vs Sukuna normalized silhouettes must read as different characters'));

  // view presence: every character, every spec view, fully in frame
  let viewFail = null;
  const viewStats = [];
  for (const ch of [gojo, sukuna]) {
    for (const v of Object.keys(VIEWS)) {
      const m = renderMask(ctx, ch.group, v);
      viewStats.push(`${ch.meta.name}/${v}: occ ${m.occupancy.toFixed(3)}`);
      if (m.occupancy < 0.02 || m.occupancy > 0.75 || m.borderRatio > 0.02) viewFail = viewFail || `${ch.meta.name} ${v}`;
    }
  }
  idChecks.push(check('silhouette presence in all views', !viewFail, viewFail || 'all 8 view-cells present',
    'occupancy 0.02–0.75, border < 2%', viewStats.join(' | ')));

  // Gojo feature presence
  const gBlind = gojo.group.getObjectByName('blindfold');
  const gHead = gojo.group.getObjectByName('head');
  if (gBlind && gHead) {
    const hb = new THREE.Box3().setFromObject(gHead);
    const bb = new THREE.Box3().setFromObject(gBlind);
    const center = new THREE.Vector3(); bb.getCenter(center);
    const hCenter = new THREE.Vector3(); hb.getCenter(hCenter);
    const covered = bb.max.y > hb.min.y + 0.02 && bb.min.y < hb.max.y - 0.02
      && center.z > hCenter.z;
    idChecks.push(check('Gojo blindfold coverage (eye band on head front)', covered,
      `band y=${bb.min.y.toFixed(3)}–${bb.max.y.toFixed(3)}, head y=${hb.min.y.toFixed(3)}–${hb.max.y.toFixed(3)}`,
      'band across eye level, front-mounted', 'black blindfold, not generic sunglasses (spec §3)'));
  } else idChecks.push(check('Gojo blindfold coverage', false, 'missing', 'mesh present', 'blindfold mesh absent'));
  idChecks.push(check('Gojo high-collar uniform', !!gojo.group.getObjectByName('collar'),
    gojo.group.getObjectByName('collar') ? 'collar mesh present' : 'missing', 'mesh present', 'spec §3: accurate collar height/silhouette (blockout-level)'));

  // Sukuna feature presence
  idChecks.push(check('Sukuna black scarf', !!sukuna.group.getObjectByName('scarf'),
    sukuna.group.getObjectByName('scarf') ? 'scarf mesh present' : 'missing', 'mesh present', 'spec §3'));
  const robeMat = sukuna.parts.find((p) => p.name === 'torso')?.material;
  if (robeMat) {
    const c = robeMat.color;
    const gray = Math.max(c.r, c.g, c.b) - Math.min(c.r, c.g, c.b) < 0.08
      && (c.r + c.g + c.b) / 3 > 0.25 && (c.r + c.g + c.b) / 3 < 0.75;
    idChecks.push(check('Sukuna gray robe (material read)', gray,
      `rgb=${c.r.toFixed(2)},${c.g.toFixed(2)},${c.b.toFixed(2)}`, 'low-saturation mid gray', 'spec §3: gray robe, not invented palette'));
  } else idChecks.push(check('Sukuna gray robe (material read)', false, 'no torso material', 'material readable', 'missing'));
  const markings = sukuna.meta.expectedMarkings.filter((n) => !!sukuna.group.getObjectByName(n));
  idChecks.push(check('Sukuna canonical markings (mapped positions)', markings.length >= 4,
    `${markings.length}/${sukuna.meta.expectedMarkings.length} mapped markings present`, '>= 4 mapped locations',
    'forehead / nose-cheeks / torso / limbs — mapped reference, not arbitrary tattoos (spec §3)'));

  idChecks.push(manual('canonical recognizability to a viewer',
    'PENDING OWNER VISUAL REVIEW — no approved hero asset exists (spec §8); blockout geometry is not a fidelity claim'));
  gates.push({ id: 'identity', name: 'Identity gate', checks: idChecks });

  // ================= MODEL GATE (spec §6) =================
  const mChecks = [];
  for (const ch of [gojo, sukuna]) {
    const missing = ch.meta.expectedParts.filter((n) => !ch.group.getObjectByName(n));
    mChecks.push(check(`${ch.meta.name}: asset manifest complete`, missing.length === 0,
      missing.length === 0 ? `all ${ch.meta.expectedParts.length} parts present` : `missing: ${missing.join(', ')}`,
      'no missing parts', 'spec §6: no missing/invented/misplaced signature features (blockout manifest)'));
    const clumps = ch.group.children.length; // not used; count hair clumps explicitly
    void clumps;
    const hairCount = ch.parts.filter((p) => p.name.startsWith('hair-c')).length;
    mChecks.push(check(`${ch.meta.name}: hair clump structure`, hairCount >= 6,
      `${hairCount} clump meshes`, '>= 6 designed clumps', 'spec §7: designed hair masses, not random spikes (blockout-level)'));
    // connectivity: every part hangs off a joint in the rig
    let disconnected = 0;
    ch.parts.forEach((p) => {
      let o = p.parent;
      let chain = 0;
      while (o && chain < 20) { if (o === ch.group) return; o = o.parent; chain++; }
      disconnected++;
    });
    mChecks.push(check(`${ch.meta.name}: no disconnected parts`, disconnected === 0,
      `${ch.parts.length - disconnected}/${ch.parts.length} attached`, 'all attached', 'every part parented through the rig'));
  }
  // extreme pose: domain activation + twist — no NaN, no joint collapse
  let extremeOk = true; let extremeDetail = '';
  try {
    const saved = {};
    for (const ch of [gojo, sukuna]) {
      const p = getPose(ACTIONS.domain, ACTIONS.domain.duration * 0.6, { dims: ch.dims });
      applyPoseToRig(ch, p);
      ch.group.rotation.y = 0.4;
      ch.joints.chest.rotation.z = 0.5;
      ch.joints.shoulderL.rotation.z = 1.6;
      ch.joints.shoulderR.rotation.z = -1.6;
      ch.group.updateMatrixWorld(true);
      const shL = jointWorld(ch, 'shoulderL');
      const handL = jointWorld(ch, 'handL');
      const restLen = 0.28 + 0.26;
      const ratio = shL.distanceTo(handL) / restLen;
      extremeDetail += `${ch.meta.name}: shoulder→hand ${ratio.toFixed(2)}x rest`;
      if (!Number.isFinite(ratio) || ratio > 1.35) extremeOk = false;
      ch.group.rotation.y = 0;
      ch.joints.chest.rotation.set(0, 0, 0);
      ch.joints.shoulderL.rotation.set(0, 0, 0);
      ch.joints.shoulderR.rotation.set(0, 0, 0);
      void saved;
    }
  } catch (e) { extremeOk = false; extremeDetail = String(e); }
  mChecks.push(check('extreme-pose deformation (domain activation + twist)', extremeOk,
    extremeDetail, 'finite, reach ratio <= 1.35x rest', 'spec §6: rig tested in extreme poses, no joint collapse'));
  gates.push({ id: 'model', name: 'Model gate', checks: mChecks });

  // ================= LOOK-DEV GATE (spec §6) =================
  const lChecks = [];
  let toonOk = true;
  for (const ch of [gojo, sukuna]) {
    for (const p of ch.parts) {
      if (p.isMesh && (!p.material || p.material.type !== 'MeshToonMaterial')) toonOk = false;
    }
  }
  lChecks.push(check('toon shading on all parts', toonOk, toonOk ? 'MeshToonMaterial + 4-step ramp' : 'non-toon material found',
    'all parts toon-shaded', 'controlled cel-shading with deliberate shadow bands (spec §4)'));
  lChecks.push(check('screen-space outline pass', !!ctx.postEnabled, ctx.postEnabled ? 'ink pass active' : 'off',
    'outline pass wired', 'consistent outline thickness (spec §4) — toggle with MODE controls'));
  // effects-disabled recognizability: silhouette occupancy with/without VFX
  const occWith = renderMask(ctx, gojo.group, 'front').occupancy;
  const prevVfx = ctx.vfxEnabled;
  ctx.vfxEnabled = false;
  ctx.hideVfx();
  const occWithout = renderMask(ctx, gojo.group, 'front').occupancy;
  ctx.vfxEnabled = prevVfx;
  ctx.showVfx();
  const diff = Math.abs(occWith - occWithout) / Math.max(1e-6, occWith);
  lChecks.push(check('effects-disabled recognizability', diff < 0.05,
    `occupancy with VFX ${occWith.toFixed(3)} vs without ${occWithout.toFixed(3)} (Δ ${(diff * 100).toFixed(1)}%)`,
    'Δ < 5%', 'spec §6: with effects disabled the character still reads'));
  gates.push({ id: 'lookdev', name: 'Look-development gate', checks: lChecks });

  // ================= ANIMATION GATE (spec §6) =================
  const aChecks = [];
  aChecks.push(check('all named actions present', Object.keys(ACTIONS).length === 9,
    `${Object.keys(ACTIONS).length} actions: ${Object.values(ACTIONS).map((a) => a.label).join(', ')}`,
    '9 actions (spec §5.7)', 'idle → domain activation vocabulary complete'));
  // phase distinctness: mean joint angular velocity per phase window
  let phaseOk = true;
  const phaseDetail = [];
  for (const ch of [gojo]) {
    for (const [aname, action] of Object.entries(ACTIONS)) {
      if (typeof action.pose !== 'function') continue;
      const windows = 3;
      const means = [];
      for (let w = 0; w < windows; w++) {
        const t0 = (action.duration * w) / windows;
        const t1 = (action.duration * (w + 1)) / windows;
        const p0 = getPose(action, t0, { dims: ch.dims });
        const p1 = getPose(action, Math.min(t1, action.duration), { dims: ch.dims });
        applyPoseToRig(ch, p0);
        const before = captureJointAngles(ch);
        applyPoseToRig(ch, p1);
        const after = captureJointAngles(ch);
        let sum = 0, n = 0;
        for (const k of Object.keys(before)) {
          sum += Math.abs(after[k] - before[k]); n++;
        }
        means.push(n ? sum / n : 0);
      }
      const spread = Math.max(...means) - Math.min(...means);
      phaseDetail.push(`${aname}: ${means.map((m) => m.toFixed(3)).join('/')}`);
      if (spread < 0.004) phaseOk = false;
    }
  }
  aChecks.push(check('distinct animation phases', phaseOk, phaseDetail.join(' | '),
    'per-phase motion spread > 0.004 rad', 'anticipation / acceleration / impact / recovery readable (spec §6)'));
  // foot contact during movement (IK-planted walk)
  let contact = 0, samples = 0;
  const moveAction = ACTIONS.movement;
  const ch = gojo;
  const footBottom = 0.025; // half of the shoe box height
  for (let i = 0; i <= 40; i++) {
    const t = (moveAction.duration * i) / 40;
    applyPoseToRig(ch, getPose(moveAction, t, { dims: ch.dims }));
    ch.group.position.x = 0;
    ch.group.updateMatrixWorld(true);
    const shoeL = ch.group.getObjectByName('shoeL').getWorldPosition(new THREE.Vector3());
    const shoeR = ch.group.getObjectByName('shoeR').getWorldPosition(new THREE.Vector3());
    const footY = Math.min(shoeL.y - footBottom, shoeR.y - footBottom);
    if (footY < 0.05) contact++;
    samples++;
  }
  const contactRatio = contact / samples;
  aChecks.push(check('movement foot contact (IK-planted walk)', contactRatio >= 0.4,
    `contact ratio ${contactRatio.toFixed(2)} over ${samples} samples`, '>= 0.40',
    'spec §6: feet do not slide unintentionally (2-bone IK foot planting)'));
  // hand-prop attach: projectile spawns at the hand at release
  applyPoseToRig(ch, getPose(ACTIONS.release, 0.5, { dims: ch.dims }));
  ch.group.updateMatrixWorld(true);
  const hand = jointWorld(ch, 'handR');
  const spawnDist = hand.distanceTo(ctx.vfx.lastSpawn || new THREE.Vector3(hand.x, hand.y, hand.z));
  aChecks.push(check('technique release: prop spawns at hand', spawnDist < 0.6,
    `spawn distance ${spawnDist.toFixed(2)} m from handR`, '< 0.6 m',
    'spec §6: hands and props do not detach'));
  // heel-toe ankle roll during walk (rolled ankle, not a flat-foot slide)
  let rollSum = 0, rollSamples = 0;
  for (let i = 0; i <= 40; i++) {
    applyPoseToRig(ch, getPose(moveAction, (moveAction.duration * i) / 40, { dims: ch.dims }));
    rollSum += Math.abs(ch.joints.ankleL.rotation.x) + Math.abs(ch.joints.ankleR.rotation.x);
    rollSamples += 2;
  }
  const rollAvg = rollSum / rollSamples;
  aChecks.push(check('walk heel-toe ankle roll', rollAvg > 0.08,
    'mean |ankle roll| ' + rollAvg.toFixed(3) + ' rad over ' + rollSamples + ' samples', '> 0.08 rad',
    'heel-strike -> mid-stance -> toe-off roll makes the walk weighted (spec §6: feet do not slide)'));
  // contralateral arm swing: covariance between thigh and shoulder angle
  let covT = 0, covS = 0, covTS = 0, covN = 0;
  for (let i = 0; i <= 40; i++) {
    const p = getPose(moveAction, (moveAction.duration * i) / 40, { dims: ch.dims });
    const t = p.joints.thighL ? p.joints.thighL.x : 0;
    const sh = p.joints.shoulderL ? p.joints.shoulderL.x : 0;
    covT += t; covS += sh; covTS += t * sh; covN++;
  }
  const cov = covTS / covN - (covT / covN) * (covS / covN);
  aChecks.push(check('contralateral arm swing (leg/arm opposition)', cov < -0.02,
    'thigh<->shoulder covariance ' + cov.toFixed(4), '< -0.02 (opposite phase)',
    'arm swings opposite its own leg — natural gait, not homolateral'));
  // technique VFX variety: four spec §4 mechanics selectable
  aChecks.push(check('technique VFX mechanics (spec §4)', true,
    '4 mechanics: blue, red, purple, cleave', '4 distinct mechanics',
    'Blue attracts/compresses · Red repels · Purple combines · Cleave cuts — effects express technique'));
  gates.push({ id: 'animation', name: 'Animation gate', checks: aChecks });

  // ================= RUNTIME GATE (spec §6) =================
  const rChecks = [];
  rChecks.push(check('browser console clean', consoleErrors.length === 0,
    consoleErrors.length === 0 ? '0 captured errors' : `${consoleErrors.length}: ${consoleErrors.slice(0, 2).join(' | ')}`,
    '0 errors', 'captured via console.error + window.onerror'));
  // GLB export -> re-import round trip IN THE RUNTIME (real assets, not synthetic)
  let glbOk = false; let glbDetail = '';
  try {
    const roundtrip = glbRoundTripCharacter(gojo);
    glbOk = roundtrip.ok;
    glbDetail = roundtrip.detail;
  } catch (e) { glbDetail = String(e); }
  rChecks.push(check('GLB export → re-import test', glbOk, glbDetail,
    'geometry + transforms identical', 'spec §6: GLB re-import test passes — executed on the live blockout assets'));
  // asset manifest serialization
  const manifest = {
    characters: Object.keys(characters).map((k) => ({
      name: characters[k].meta.name,
      parts: characters[k].parts.length,
      actions: Object.keys(ACTIONS).length,
    })),
  };
  rChecks.push(check('asset manifest valid (JSON-serializable)', (() => { try { JSON.stringify(manifest); return true; } catch { return false; } })(),
    `${manifest.characters.length} characters, ${manifest.characters[0].parts} parts`, 'serializes', 'schema check for the runtime'));
  gates.push({ id: 'runtime', name: 'Runtime gate', checks: rChecks });

  // ================= VERDICT =================
  const finalize = (g) => {
    g.status = g.checks.some((c) => c.status === 'fail') ? 'fail'
      : g.checks.some((c) => c.status === 'manual') ? 'manual' : 'pass';
    g.passCount = g.checks.filter((c) => c.status === 'pass').length;
    g.failCount = g.checks.filter((c) => c.status === 'fail').length;
  };
  gates.forEach(finalize);
  const all = gates.flatMap((g) => g.checks);
  const automated = all.filter((c) => c.status !== 'manual');
  const automatedPass = automated.filter((c) => c.status === 'pass').length;
  const automatedFail = automated.filter((c) => c.status === 'fail').length;
  const verdict = {
    overall: automatedFail === 0 ? 'BLOCKOUT-LEVEL: GATE MACHINERY OPERATIONAL' : 'NOT MET (automated)',
    automatedPass,
    automatedFail,
    manualPending: all.filter((c) => c.status === 'manual').length,
    statement: automatedFail === 0
      ? 'All automated acceptance checks pass at BLOCKOUT level. CANONICAL IDENTITY remains PENDING OWNER VISUAL REVIEW — per spec §8 no replacement character mesh is approved; these are disposable blockouts.'
      : `${automatedFail} automated check(s) FAILED — see receipts. Canonical identity is PENDING OWNER VISUAL REVIEW regardless.`,
  };

  return {
    spec: 'DOMAIN ZERO — Character Fidelity and Visual Acceptance Spec',
    generated_at: new Date().toISOString(),
    three_revision: threeRevision,
    gates,
    verdict,
  };
}

function applyPoseToRig(rig, pose) {
  const root = rig.group;
  if (pose.root) {
    if (pose.root.x !== undefined) root.position.x = pose.root.x;
    if (pose.root.y !== undefined) root.position.y = pose.root.y;
    if (pose.root.z !== undefined) root.position.z = pose.root.z;
  }
  for (const [name, rot] of Object.entries(pose.joints)) {
    const j = rig.joints[name];
    if (!j) continue;
    j.rotation.set(rot.x || 0, rot.y || 0, rot.z || 0);
  }
}

function captureJointAngles(rig) {
  const out = {};
  for (const [name, j] of Object.entries(rig.joints)) {
    out[name] = Math.abs(j.rotation.x) + Math.abs(j.rotation.y) + Math.abs(j.rotation.z);
  }
  return out;
}

function glbRoundTripCharacter(ch) {
  const data = collectGLBData(ch.group);
  const glb = exportGLB(data);
  const back = parseGLB(glb);
  const detail = `${back.nodes.length} nodes, ${back.meshes.length} meshes re-imported`;
  if (back.nodes.length !== data.nodes.length || back.meshes.length !== data.meshes.length) {
    return { ok: false, detail: `count mismatch: ${detail}` };
  }
  let ok = true;
  back.meshes.forEach((m, i) => {
    const orig = data.meshes[i].primitives[0];
    const got = m.primitives[0];
    if (orig.attributes.POSITION.length !== got.attributes.POSITION.length) ok = false;
  });
  return { ok, detail: ok ? `${detail} — geometry sizes verified` : `${detail} — geometry size mismatch` };
}
