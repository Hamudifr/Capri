// poses.js — named-action motion engine (spec §5.7).
// Nine actions driven by a procedural generator with a 2-bone IK solver:
// feet PLANT during walk stance (no sliding), hands AIM during technique
// (wind-up / release), plus hip bob, pelvis roll, torso counter-twist and
// CONTRALATERAL arm swing. Pure data + math, no THREE import — gates and
// app share it.
//
// Lessons applied (from verification of the v1 engine):
//  - IK child angle must come from the law of cosines on the TARGET side
//    (eta), not the root side (gamma) — otherwise the foot lands off-target.
//  - Walk arm swing must be contralateral (opposite leg), not homolateral.
//  - Ankle roll (heel-strike -> toe-off) is what makes a walk feel weighted.
//  - Pelvis roll + torso counter-twist carry the life of the cycle.

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, u) => a + (b - a) * u;
const smooth = (u) => u * u * (3 - 2 * u);
const easeOut = (u) => 1 - Math.pow(1 - u, 3);
const easeIn = (u) => Math.pow(u, 3);

// segment(t, a, b) -> clamped 0..1 progress inside [a,b], else null
function seg(t, a, b) { return (t >= a && t <= b) ? (t - a) / (b - a) : null; }

// ---- 2-bone IK (sagittal z-y plane) ------------------------------------
// solveLimb(z, y, L1, L2) — hand/foot target relative to the limb's root
// joint. Returns { a: rootRotX, b: childRotX } where NEGATIVE a tilts the
// limb forward (+z) and POSITIVE b bends the child backward (natural knee
// / elbow). Clamped to reach; straight limb when the target is unreachable.
function solveLimb(z, y, L1, L2) {
  const d = Math.hypot(z, y);
  if (d < 1e-6) return { a: 0, b: 0 };
  let dc = Math.min(d, L1 + L2 - 0.001);
  dc = Math.max(dc, Math.abs(L1 - L2) + 1e-6);
  const cz = (z / d) * dc;
  const cy = (y / d) * dc;
  const delta = Math.atan2(cz, -cy); // target direction from vertical-down
  const gamma = Math.acos(clamp((L1 * L1 + dc * dc - L2 * L2) / (2 * L1 * dc), -1, 1));
  const eta = Math.acos(clamp((L2 * L2 + dc * dc - L1 * L1) / (2 * L2 * dc), -1, 1));
  const alpha = delta + gamma;   // root tilt (knee/elbow forward of the line)
  const phi = delta - eta;       // child tilt — law of cosines on the target side
  return { a: -alpha, b: alpha - phi };
}

// ankle height above ground (foot mesh sits 0.04 below the shin end)
const ANKLE_Y = 0.04;

// ---- walk cycle foot targets (treadmill: feet travel, root stays) ------
// y is world-space: ANKLE_Y on the ground during stance, lifted in swing.
// roll is the ANKLE rotation.x phase: positive = heel down, negative =
// toe-down push (heel-strike -> mid-stance -> toe-off), toe-up in swing.
function footTargets(t, T) {
  const phase = (t / T) % 1;
  const phR = (phase + 0.5) % 1;
  const leg = (p) => {
    if (p < 0.5) { // stance: heel strike -> mid-stance -> toe-off
      const u = p / 0.5;
      return { z: lerp(-0.22, 0.22, u), y: ANKLE_Y, roll: lerp(-0.30, 0.35, smooth(u)), swing: false };
    }
    const u = (p - 0.5) / 0.5; // swing: toe-up arc back to front
    return { z: lerp(0.22, -0.22, u), y: ANKLE_Y + 0.10 * Math.sin(Math.PI * u), roll: -0.5, swing: true };
  };
  return { L: leg(phase), R: leg(phR), phase };
}

// shoulder height above the rig origin (hip + spine + chest + shoulder off)
function shoulderY(dims) { return dims.hipY + dims.spineLen + 0.12 + 0.09; }

export const ACTIONS = {
  idle: {
    label: 'Idle',
    duration: 4,
    pose(t) {
      const b = Math.sin(2 * Math.PI * t / 4);        // breathing (4s)
      const slow = Math.sin(2 * Math.PI * t / 8 + 0.7);
      const weight = Math.sin(2 * Math.PI * t / 6 + 0.4);
      return {
        root: { y: 0.012 * b, x: 0.01 * weight, rotZ: 0.008 * slow },
        joints: {
          hips: { z: 0.01 * slow, x: 0.006 * b },
          chest: { x: 0.035 * b, y: 0.012 * b },
          spine: { x: 0.02 * b, y: 0.012 * Math.sin(2 * Math.PI * t / 6 + 2) },
          shoulderL: { x: 0.06 + 0.04 * b, z: 0.03 },
          shoulderR: { x: 0.06 + 0.04 * b, z: -0.03 },
          elbowL: { x: 0.14 + 0.05 * b },
          elbowR: { x: 0.14 + 0.05 * b },
          handL: { z: 0.08 },
          handR: { z: -0.08 },
          neck: { x: 0.02 * Math.sin(2 * Math.PI * t / 8), y: 0.04 * Math.sin(2 * Math.PI * t / 10 + 0.8) },
          thighL: { x: 0 }, thighR: { x: 0 }, kneeL: { x: 0 }, kneeR: { x: 0 },
          ankleL: { x: 0 }, ankleR: { x: 0 },
        },
      };
    },
  },

  anticipation: {
    label: 'Anticipation',
    duration: 2.5,
    pose(t) {
      const u = clamp(t / 1.2, 0, 1);
      const e = easeOut(u);
      // weight settles onto the back leg, coil through the torso
      const load = Math.max(0, (u - 0.75) / 0.25); // final gather dip
      return {
        root: { x: -0.14 * e - 0.02 * load, y: 0.012 * e - 0.025 * load },
        joints: {
          hips: { y: 0.14 * e, z: -0.03 * e },
          spine: { x: 0.38 * e, y: 0.06 * e },
          chest: { x: 0.16 * e },
          shoulderL: { x: 0.4 * e, z: 0.2 * e },
          shoulderR: { x: 0.4 * e, z: -0.2 * e },
          elbowL: { x: 0.65 * e },
          elbowR: { x: 0.65 * e },
          handL: { z: 0.12 * e },
          handR: { z: -0.12 * e },
          neck: { x: 0.13 * e, y: -0.1 * e },
          thighL: { x: -0.06 * e },
          thighR: { x: -0.07 * e },
          kneeL: { x: 0.22 * e },
          kneeR: { x: 0.3 * e },
          ankleL: { x: 0.1 * e },
          ankleR: { x: 0.1 * e },
        },
      };
    },
  },

  movement: {
    label: 'Movement',
    duration: 3,
    pose(t, ctx) {
      const { dims } = ctx;
      const T = 1.5;
      const { L, R, phase } = footTargets(t, T);
      const legL = solveLimb(L.z, L.y - dims.hipY, dims.thigh, dims.shin);
      const legR = solveLimb(R.z, R.y - dims.hipY, dims.thigh, dims.shin);
      const c = 2 * Math.PI * phase;
      const bob = -0.02 * Math.cos(2 * c);                    // dips at BOTH double-supports
      // CONTRALATERAL arm swing: arm back when its own leg is forward.
      // shoulder.x > 0 = arm back (+z rotation maps the hanging arm to -z).
      const armL = -0.42 * Math.cos(c);   // left arm back when left leg forward
      const armR = 0.42 * Math.cos(c);    // right arm back when right leg forward
      return {
        root: { y: bob, x: 0.008 * Math.sin(c), rotZ: 0.006 * Math.sin(c) },
        joints: {
          hips: { z: -0.05 * Math.sin(c) },                  // pelvis roll: stance hip drops
          thighL: { x: legL.a },
          kneeL: { x: legL.b },
          thighR: { x: legR.a },
          kneeR: { x: legR.b },
          ankleL: { x: L.roll },
          ankleR: { x: R.roll },
          shoulderL: { x: armL },
          shoulderR: { x: armR },
          elbowL: { x: 0.12 + 0.24 * clamp(armL / 0.42, 0, 1) },   // cocked (bent) when arm is back
          elbowR: { x: 0.12 + 0.24 * clamp(armR / 0.42, 0, 1) },
          handL: { z: 0.07 },
          handR: { z: -0.07 },
          spine: { x: 0.07, y: -0.05 * Math.sin(c) },        // forward lean + counter-twist
          chest: { x: -0.03, y: 0.03 * Math.sin(c) },
          neck: { x: 0.02 + 0.015 * Math.sin(c) },
        },
      };
    },
  },

  windup: {
    label: 'Technique wind-up',
    duration: 2,
    pose(t, ctx) {
      const { dims } = ctx;
      const u = clamp(t / 1.2, 0, 1);
      const e = easeOut(u);
      const gather = Math.max(0, (u - 0.8) / 0.2);           // final coil dip
      const sy = shoulderY(dims);
      const arm = solveLimb(-0.28, 0.06, dims.upperArm, dims.foreArm); // cocked back-up
      return {
        root: { x: -0.1 * e - 0.02 * gather, y: 0.01 * e - 0.02 * gather },
        joints: {
          hips: { y: 0.16 * e, z: -0.03 * e },
          spine: { x: 0.42 * e, y: 0.1 * e },
          chest: { x: 0.2 * e },
          shoulderR: { x: arm.a * e, z: 0.1 * e },
          elbowR: { x: arm.b * e },
          shoulderL: { x: -0.28 * e, z: 0.22 * e },           // guard arm forward
          elbowL: { x: 0.35 * e },
          handL: { z: 0.1 * e },
          handR: { z: -0.1 * e },
          neck: { x: 0.1 * e, y: -0.15 * e },
          thighL: { x: -0.07 * e },
          thighR: { x: -0.08 * e },
          kneeL: { x: 0.16 * e },
          kneeR: { x: 0.24 * e },                             // back leg loaded
          ankleL: { x: 0.1 * e },
          ankleR: { x: 0.12 * e },
        },
      };
    },
  },

  release: {
    label: 'Release',
    duration: 1.2,
    pose(t, ctx) {
      const { dims } = ctx;
      const thrustEnd = 0.4;
      const u = t < thrustEnd ? easeIn(t / thrustEnd) : 1;
      const fo = t > thrustEnd ? smooth((t - thrustEnd) / (1.2 - thrustEnd)) : 0;
      const sy = shoulderY(dims);
      const cock = solveLimb(-0.28, 0.06, dims.upperArm, dims.foreArm);
      const thrust = solveLimb(0.62, -0.02, dims.upperArm, dims.foreArm); // full extension
      const armA = lerp(cock.a, thrust.a, u);
      const armB = lerp(cock.b, thrust.b, u);
      return {
        root: { x: lerp(-0.1, 0.06, u) + 0.02 * fo, y: -0.015 * u + 0.01 * fo },
        joints: {
          hips: { y: lerp(0.16, -0.06, u), z: lerp(-0.03, 0.04, u) - 0.02 * fo },
          spine: { x: lerp(0.42, -0.06, u) - 0.05 * fo },
          chest: { x: lerp(0.2, -0.08, u) },
          shoulderR: { x: lerp(armA, armA * 0.4, fo), z: 0.05 },
          elbowR: { x: lerp(armB, armB * 0.35, fo) },
          shoulderL: { x: lerp(-0.28, -0.18, u) },
          elbowL: { x: lerp(0.35, 0.2, u) },
          handL: { z: lerp(0.1, 0.06, u) },
          handR: { z: lerp(-0.1, -0.04, u) },
          neck: { x: lerp(0.1, -0.06, u) },
          thighL: { x: lerp(-0.07, 0.1, u) },                  // drive off the back leg
          thighR: { x: lerp(-0.08, 0.06, u) },
          kneeL: { x: lerp(0.16, 0.22, u) },
          kneeR: { x: lerp(0.24, 0.3, u) },
          ankleL: { x: lerp(0.1, -0.15, u) },
          ankleR: { x: lerp(0.12, -0.1, u) },
        },
      };
    },
  },

  hit: {
    label: 'Hit reaction',
    duration: 1.2,
    pose(t) {
      const u = clamp(t / 0.25, 0, 1);
      const e = easeOut(u);
      const k = 1 - smooth((t - 0.25) / 0.95); // recover, keep 15% residual
      const r = 0.15 + 0.85 * k;
      return {
        root: { x: -0.06 * e * r, y: -0.02 * e * r },
        joints: {
          hips: { y: -0.1 * e * r, z: 0.04 * e * r },
          spine: { x: 0.5 * e * r },
          chest: { x: 0.25 * e * r },
          neck: { x: 0.3 * e * r },
          shoulderL: { x: 0.55 * e * r, z: 0.35 * e * r },
          shoulderR: { x: 0.55 * e * r, z: -0.35 * e * r },
          elbowL: { x: 0.7 * e * r },
          elbowR: { x: 0.7 * e * r },
          handL: { z: 0.15 * e * r },
          handR: { z: -0.15 * e * r },
          thighL: { x: -0.05 * e * r },
          thighR: { x: -0.05 * e * r },
          kneeL: { x: 0.6 * e * r },
          kneeR: { x: 0.6 * e * r },
          ankleL: { x: 0.12 * e * r },
          ankleR: { x: 0.12 * e * r },
        },
      };
    },
  },

  recovery: {
    label: 'Recovery',
    duration: 1.5,
    pose(t) {
      const u = clamp(t / 1.5, 0, 1);
      const e = easeOut(u);
      const overshoot = u < 0.7 ? 0 : Math.sin(((u - 0.7) / 0.3) * Math.PI) * 0.5;
      return {
        root: { x: 0.03 * (1 - e) + 0.01 * overshoot, y: 0.008 * overshoot },
        joints: {
          hips: { y: -0.08 * (1 - e) + 0.03 * overshoot, z: 0.02 * (1 - e) },
          spine: { x: 0.18 * (1 - e) + 0.05 * overshoot },
          chest: { x: 0.08 * (1 - e) },
          shoulderL: { x: 0.12 * (1 - e) },
          shoulderR: { x: 0.12 * (1 - e) },
          elbowL: { x: 0.2 * (1 - e) },
          elbowR: { x: 0.2 * (1 - e) },
          handL: { z: 0.08 * (1 - e) },
          handR: { z: -0.08 * (1 - e) },
          neck: { x: 0.08 * (1 - e) },
          kneeL: { x: 0.25 * (1 - e) },
          kneeR: { x: 0.25 * (1 - e) },
          ankleL: { x: 0.08 * (1 - e) },
          ankleR: { x: 0.08 * (1 - e) },
        },
      };
    },
  },

  landing: {
    label: 'Landing',
    duration: 1.4,
    pose(t, ctx) {
      const { dims } = ctx;
      const t1 = 0.55;
      const u = clamp(t / t1, 0, 1);
      const e = easeOut(u);
      const s = smooth((t - t1) / (1.4 - t1));
      const k = 1 - s;
      // airborne tuck -> grounded IK absorb: ankle stays planted at ANKLE_Y
      const rootDrop = lerp(0.18, -0.16, e);
      const hipY = dims.hipY + rootDrop;
      const g = clamp(1 - rootDrop / 0.18, 0, 1); // 0 airborne, 1 grounded
      const leg = solveLimb(0, ANKLE_Y - hipY, dims.thigh, dims.shin);
      const kneeBend = lerp(0.6, leg.b, g);
      return {
        root: { y: lerp(0.18, -0.16, e) + 0.02 * Math.sin(Math.PI * s) * k },
        joints: {
          hips: { x: 0.06 * k, z: 0.02 * k },
          thighL: { x: leg.a * g },
          thighR: { x: leg.a * g },
          kneeL: { x: kneeBend * (0.25 + 0.75 * (1 - s)) + 0.12 * s },
          kneeR: { x: kneeBend * (0.3 + 0.7 * (1 - s)) + 0.1 * s },
          ankleL: { x: 0.2 * k },
          ankleR: { x: 0.15 * k },
          spine: { x: lerp(0.05, 0.3, e) * k + 0.08 },
          chest: { x: lerp(0.02, 0.15, e) * k },
          shoulderL: { x: lerp(-0.1, -0.5, e) * k - 0.1, z: 0.35 * k },   // arms out for balance
          shoulderR: { x: lerp(-0.1, -0.5, e) * k - 0.1, z: -0.35 * k },
          elbowL: { x: lerp(0.1, 0.5, e) * k + 0.15 },
          elbowR: { x: lerp(0.1, 0.5, e) * k + 0.15 },
          handL: { z: 0.15 * k },
          handR: { z: -0.15 * k },
          neck: { x: lerp(0.0, 0.12, e) * k },
        },
      };
    },
  },

  domain: {
    label: 'Domain activation',
    duration: 3,
    pose(t) {
      const u = clamp(t / 1.0, 0, 1);
      const e = easeOut(u);
      const s = smooth((t - 2.0) / 1.0);
      const k = 1 - s;
      const pulse = 0.015 * Math.sin(2 * Math.PI * t / 1.2);
      return {
        root: { y: (0.02 + pulse) * e * k },
        joints: {
          hips: { z: 0.02 * e * k },
          spine: { x: 0.12 * e * k, y: 0.25 * e * k },
          chest: { y: 0.12 * e * k },
          shoulderL: { x: -0.25 * e * k, z: 1.4 * e * k },
          shoulderR: { x: -0.25 * e * k, z: -1.4 * e * k },
          elbowL: { x: 0.25 * e * k },
          elbowR: { x: 0.25 * e * k },
          handL: { x: -0.5 * e * k, z: 0.3 * e * k },           // palms open, outward
          handR: { x: -0.5 * e * k, z: -0.3 * e * k },
          neck: { x: -0.08 * e * k },
          thighL: { z: 0.3 * e * k },
          thighR: { z: -0.3 * e * k },
          kneeL: { x: 0.18 * e * k },
          kneeR: { x: 0.18 * e * k },
          ankleL: { x: 0.1 * e * k },
          ankleR: { x: -0.1 * e * k },
        },
      };
    },
  },
};

// getPose(action, t, ctx) — wraps t into the action's duration.
export function getPose(action, t, ctx = {}) {
  const dur = action.duration;
  const tt = ((t % dur) + dur) % dur;
  return action.pose(tt, ctx);
}
