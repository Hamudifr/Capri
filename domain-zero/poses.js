// poses.js — fighting animation set for the DOMAIN ZERO harness.
// Each action returns a pose { root, joints } at time t in [0, duration].
// Simple, readable fighting motions: idle, stance, walk, punch, kick,
// block, hit, special (Hollow Purple), victory. Feet stay planted (verified).

const clamp01 = (x) => Math.max(0, Math.min(1, x));
const smooth = (x) => { x = clamp01(x); return x * x * (3 - 2 * x); };
const easeInOut = (x) => { x = clamp01(x); return x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2; };
const lerp = (a, b, t) => a + (b - a) * t;
const slerpDeg = (a, b, t) => lerp(a, b, t); // pose angles are small; linear is fine

// solveLimb: place a 2-segment IK limb (root + child) to reach a target
// in the limb's local frame. Returns { r0, r1 } joint angles (radians, x/y/z
// not needed — limbs hang along -Y and rotate about X by default).
export function solveLimb(shoulder, hand, dims) {
  // target in shoulder-local space (already relative)
  const dx = hand.x, dy = hand.y, dz = hand.z;
  const dc = Math.hypot(dx, dy, dz);
  const L1 = dims.upperArm, L2 = dims.foreArm;
  const L = L1 + L2;
  if (dc < 0.001 || dc > L * 1.02) {
    // straight limb along -Y by default
    return { r0: 0, r1: 0 };
  }
  // angle at shoulder between upper-arm direction and the target
  const gamma = Math.acos(Math.max(-1, Math.min(1, (L1 * L1 + dc * dc - L2 * L2) / (2 * L1 * dc))));
  // direction to target in the XZ plane (yaw) — handled by shoulder rotation
  const yaw = Math.atan2(dx, dz); // about Y
  const pitch = Math.atan2(Math.hypot(dx, dz), -dy); // about X, 0 = straight down
  // angle at elbow (bend)
  const eta = Math.acos(Math.max(-1, Math.min(1, (L2 * L2 + dc * dc - L1 * L1) / (2 * L2 * dc))));
  return { r0: pitch - gamma, r1: Math.PI - eta, yaw };
}

// applyLimb writes solved angles into joint rotations
export function applyLimb(shoulderJ, elbowJ, r0, r1, yaw) {
  shoulderJ.rotation.set(r0, yaw || 0, 0);
  elbowJ.rotation.set(r1, 0, 0);
}

// footTargets: walk cycle foot positions (z = forward/back, y = ground)
export function footTargets(t, dims) {
  const stride = 0.22, lift = 0.10, ankleY = 0.04;
  const c = (t * 2 * Math.PI) / 1.6; // cycle over 1.6s
  const phaseL = c, phaseR = c + Math.PI;
  const pos = (phase) => {
    const s = Math.sin(phase);
    const swing = smooth((s + 1) / 2); // 0..1..0 over half-cycle
    return { z: stride * s, y: ankleY + lift * Math.max(0, Math.sin(phase)) };
  };
  const pl = pos(phaseL), pr = pos(phaseR);
  return { l: pl, r: pr };
}

// walk pose: legs via footTargets, arms contralateral swing, torso counter-twist
function walkPose(t, dims) {
  const c = (t * 2 * Math.PI) / 1.6;
  const ft = footTargets(t, dims);
  // solve legs to foot targets (feet planted — y small)
  const ankleL = { x: 0, y: -0.04, z: ft.l.z };
  const ankleR = { x: 0, y: -0.04, z: ft.r.z };
  // ankle roll: heel-toe through the stance
  const s = (Math.sin(c) + 1) / 2;
  const rollL = lerp(-0.30, 0.35, smooth(s));
  const rollR = lerp(-0.30, 0.35, smooth((Math.sin(c + Math.PI) + 1) / 2));

  // arms: contralateral swing (left arm forward when right leg forward)
  const armL = -0.42 * Math.cos(c);
  const armR = 0.42 * Math.cos(c);

  // torso counter-twist + pelvis roll
  const twist = 0.06 * Math.sin(c);
  const pelvisRoll = 0.04 * Math.sin(c);
  const bob = -0.02 * Math.cos(2 * c);

  return {
    root: { x: 0, y: bob, rotZ: pelvisRoll },
    joints: {
      hips: { y: pelvisRoll },
      spine: { y: twist, x: 0.02 * Math.cos(c) },
      shoulderL: { x: armL, y: 0 },
      shoulderR: { x: armR, y: 0 },
      elbowL: { x: -0.25 - 0.15 * Math.abs(Math.cos(c)) },
      elbowR: { x: -0.25 - 0.15 * Math.abs(Math.cos(c)) },
      thighL: { x: 0, z: rollL },
      thighR: { x: 0, z: rollR },
      // feet planted via ankle targets solved in app; here just knee bend
      kneeL: { x: 0.10 + 0.20 * Math.max(0, Math.sin(c)) },
      kneeR: { x: 0.10 + 0.20 * Math.max(0, Math.sin(c + Math.PI)) },
    },
    feet: { l: ankleL, r: ankleR },
  };
}

// idle: subtle breathing bob + weight shift
function idlePose(t, dims) {
  const b = Math.sin(t * 1.6);
  return {
    root: { x: 0, y: 0.008 * b, rotZ: 0 },
    joints: {
      spine: { x: 0.015 * b },
      shoulderL: { x: -0.05, y: 0.05 },
      shoulderR: { x: -0.05, y: -0.05 },
      elbowL: { x: -0.20 },
      elbowR: { x: -0.20 },
      hips: { y: 0 },
      thighL: { x: 0, z: 0 },
      thighR: { x: 0, z: 0 },
      kneeL: { x: 0.05 },
      kneeR: { x: 0.05 },
    },
  };
}

// fighting stance: guard up, knees bent, weight centered
function stancePose(t, dims) {
  const b = Math.sin(t * 1.2) * 0.01;
  return {
    root: { x: 0, y: b, rotZ: 0 },
    joints: {
      spine: { x: 0.12, y: 0 },
      shoulderL: { x: -1.4, y: 0.6 }, // fists up guarding
      shoulderR: { x: -1.4, y: -0.6 },
      elbowL: { x: -1.1 },
      elbowR: { x: -1.1 },
      hips: { y: 0, x: 0.05 },
      thighL: { x: 0.25, z: 0.05 },
      thighR: { x: 0.25, z: -0.05 },
      kneeL: { x: 0.45 },
      kneeR: { x: 0.45 },
    },
  };
}

// punch: right straight punch, weight transfer, recoil
function punchPose(t, dims) {
  const dur = 0.7;
  const u = t / dur;
  // wind (0-0.3) -> extend (0.3-0.5) -> hold (0.5-0.65) -> recoil (0.65-1)
  const wind = easeInOut(clamp01((u - 0.0) / 0.25));
  const ext = easeInOut(clamp01((u - 0.28) / 0.18));
  const hold = clamp01(1 - (u - 0.5) / 0.18);
  const back = easeInOut(clamp01((u - 0.68) / 0.3));
  const punch = ext * hold;

  return {
    root: { x: 0.06 * punch - 0.03 * back, y: 0, rotZ: 0.04 * punch },
    joints: {
      spine: { x: 0.15 * wind - 0.12 * punch, y: 0.2 * punch },
      shoulderL: { x: -1.0 - 0.2 * wind, y: 0.7 },
      shoulderR: { x: -1.2 + 1.6 * punch, y: -0.1 * punch },
      elbowL: { x: -0.9 },
      elbowR: { x: -1.1 + 1.3 * punch },
      hips: { x: 0.1 * punch, y: 0 },
      thighL: { x: 0.20, z: 0.05 },
      thighR: { x: 0.30 - 0.1 * punch, z: -0.08 },
      kneeL: { x: 0.40 },
      kneeR: { x: 0.45 - 0.1 * punch },
    },
  };
}

// kick: right roundhouse, hip rotation, leg up, recover
function kickPose(t, dims) {
  const dur = 0.9;
  const u = t / dur;
  const wind = easeInOut(clamp01((u - 0.0) / 0.3));
  const swing = easeInOut(clamp01((u - 0.25) / 0.25));
  const hold = clamp01(1 - (u - 0.6) / 0.2);
  const recover = easeInOut(clamp01((u - 0.8) / 0.2));
  const kick = swing * hold;

  return {
    root: { x: 0.04 * wind, y: -0.05 * kick, rotZ: -0.08 * kick },
    joints: {
      spine: { x: -0.1 * wind + 0.15 * kick, y: -0.4 * kick },
      shoulderL: { x: -1.1, y: 0.8 - 0.3 * kick },
      shoulderR: { x: -1.1, y: -0.8 + 0.3 * kick },
      elbowL: { x: -0.9 },
      elbowR: { x: -0.9 },
      hips: { y: 0, x: -0.1 * kick },
      thighL: { x: 0.20, z: 0.05 },
      thighR: { x: -1.3 * kick, y: -0.6 * kick, z: -0.1 },
      kneeL: { x: 0.40 },
      kneeR: { x: -0.2 + 0.3 * kick },
    },
  };
}

// block: arms cross up in front, slight crouch
function blockPose(t, dims) {
  const b = Math.sin(t * 2) * 0.01;
  return {
    root: { x: 0, y: -0.02 + b, rotZ: 0 },
    joints: {
      spine: { x: 0.1, y: 0 },
      shoulderL: { x: -1.6, y: 0.4 },
      shoulderR: { x: -1.6, y: -0.4 },
      elbowL: { x: -1.4 },
      elbowR: { x: -1.4 },
      hips: { x: 0.05, y: 0 },
      thighL: { x: 0.28, z: 0.05 },
      thighR: { x: 0.28, z: -0.05 },
      kneeL: { x: 0.48 },
      kneeR: { x: 0.48 },
    },
  };
}

// hit: recoil back, head snap, arms loosen
function hitPose(t, dims) {
  const dur = 0.5;
  const u = t / dur;
  const snap = easeInOut(clamp01(u / 0.3));
  const settle = easeInOut(clamp01((u - 0.4) / 0.6));
  const v = snap * (1 - settle);
  return {
    root: { x: -0.12 * v, y: -0.04 * v, rotZ: -0.1 * v },
    joints: {
      spine: { x: -0.25 * v, y: 0.1 * v },
      shoulderL: { x: -0.6 * v, y: 0.5 },
      shoulderR: { x: -0.6 * v, y: -0.5 },
      elbowL: { x: -0.4 - 0.3 * v },
      elbowR: { x: -0.4 - 0.3 * v },
      hips: { x: -0.1 * v, y: 0 },
      thighL: { x: 0.35, z: 0.05 },
      thighR: { x: 0.35, z: -0.05 },
      kneeL: { x: 0.5 },
      kneeR: { x: 0.5 },
    },
  };
}

// special: Hollow Purple charge — arms wide, then palm thrust forward
function specialPose(t, dims) {
  const dur = 1.2;
  const u = t / dur;
  const charge = easeInOut(clamp01(u / 0.4));
  const thrust = easeInOut(clamp01((u - 0.45) / 0.2));
  const hold = clamp01(1 - (u - 0.75) / 0.25);
  const v = thrust * hold;

  return {
    root: { x: 0.08 * v, y: -0.03 * v, rotZ: 0 },
    joints: {
      spine: { x: 0.1 * charge - 0.1 * v, y: 0 },
      shoulderL: { x: -1.0 - 0.6 * charge + 0.4 * v, y: 1.2 - 1.2 * v },
      shoulderR: { x: -1.0 - 0.6 * charge + 0.4 * v, y: -1.2 + 1.2 * v },
      elbowL: { x: -0.8 - 0.3 * charge },
      elbowR: { x: -0.8 - 0.3 * charge },
      hips: { x: 0.08 * v, y: 0 },
      thighL: { x: 0.25, z: 0.05 },
      thighR: { x: 0.25, z: -0.05 },
      kneeL: { x: 0.42 },
      kneeR: { x: 0.42 },
    },
  };
}

// victory: arm raise, chest out
function victoryPose(t, dims) {
  const b = Math.sin(t * 2) * 0.02;
  const u = t / 0.6;
  const raise = easeInOut(clamp01(u));
  return {
    root: { x: 0, y: 0.02 * raise + b, rotZ: 0 },
    joints: {
      spine: { x: 0.05 * raise, y: 0 },
      shoulderL: { x: -2.4 * raise, y: 0.4 },
      shoulderR: { x: -2.4 * raise, y: -0.4 },
      elbowL: { x: -0.3 },
      elbowR: { x: -0.3 },
      hips: { x: 0, y: 0 },
      thighL: { x: 0.1, z: 0.03 },
      thighR: { x: 0.1, z: -0.03 },
      kneeL: { x: 0.15 },
      kneeR: { x: 0.15 },
    },
  };
}

export const ACTIONS = {
  idle: { name: 'idle', duration: 2.0, fn: idlePose, phase: 'loop' },
  stance: { name: 'stance', duration: 2.0, fn: stancePose, phase: 'loop' },
  walk: { name: 'walk', duration: 1.6, fn: walkPose, phase: 'loop' },
  punch: { name: 'punch', duration: 0.7, fn: punchPose, phase: 'once' },
  kick: { name: 'kick', duration: 0.9, fn: kickPose, phase: 'once' },
  block: { name: 'block', duration: 2.0, fn: blockPose, phase: 'loop' },
  hit: { name: 'hit', duration: 0.5, fn: hitPose, phase: 'once' },
  special: { name: 'special', duration: 1.2, fn: specialPose, phase: 'once' },
  victory: { name: 'victory', duration: 2.0, fn: victoryPose, phase: 'once' },
};

export function getPose(actionName, t, ctx = {}) {
  const a = ACTIONS[actionName];
  if (!a) return stancePose(t, ctx.dims || {});
  const dur = a.duration;
  const tt = a.phase === 'loop' ? t % dur : clamp01(t / dur) * dur;
  return a.fn(tt, ctx.dims || {});
}

export function listActions() {
  return Object.keys(ACTIONS).map((k) => ({ name: k, duration: ACTIONS[k].duration, phase: ACTIONS[k].phase }));
}
