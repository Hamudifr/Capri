// poses.js — named actions for the blockout rig (spec §5.7: idle,
// anticipation, movement, technique wind-up, release, hit reaction,
// recovery, landing, domain activation). Pure data + interpolation, no
// THREE import, so gates and the app share one pose engine.

export const ACTIONS = {
  idle: {
    label: 'Idle',
    duration: 4,
    keyframes: [
      { t: 0, root: { y: 0 }, joints: {} },
      { t: 2, root: { y: 0.015 }, joints: { chest: { x: 0.04 }, shoulderL: { x: -0.05 }, shoulderR: { x: -0.05 } } },
      { t: 4, root: { y: 0 }, joints: {} },
    ],
  },
  anticipation: {
    label: 'Anticipation',
    duration: 2.5,
    keyframes: [
      { t: 0, root: { x: 0 }, joints: {} },
      { t: 1.2, root: { x: -0.10, y: 0.01 }, joints: { spine: { x: 0.30 }, chest: { x: 0.15 }, shoulderL: { x: -0.35 }, shoulderR: { x: -0.35 } } },
      { t: 2.5, root: { x: -0.12 }, joints: { spine: { x: 0.38 }, chest: { x: 0.20 }, shoulderL: { x: -0.40 }, shoulderR: { x: -0.40 } } },
    ],
  },
  movement: {
    label: 'Movement',
    duration: 3,
    keyframes: [
      { t: 0, root: { x: 0 }, joints: { thighL: { x: 0.35 }, thighR: { x: -0.35 }, kneeL: { x: 0.25 }, kneeR: { x: 0.05 }, shoulderL: { x: -0.35 }, shoulderR: { x: 0.35 }, elbowL: { x: 0.25 }, elbowR: { x: 0.15 } } },
      { t: 0.75, root: { x: 0.30 }, joints: { thighL: { x: -0.35 }, thighR: { x: 0.35 }, kneeL: { x: 0.05 }, kneeR: { x: 0.35 }, shoulderL: { x: 0.35 }, shoulderR: { x: -0.35 }, elbowL: { x: 0.15 }, elbowR: { x: 0.25 } } },
      { t: 1.5, root: { x: 0.60 }, joints: { thighL: { x: 0.35 }, thighR: { x: -0.35 }, kneeL: { x: 0.25 }, kneeR: { x: 0.05 }, shoulderL: { x: -0.35 }, shoulderR: { x: 0.35 }, elbowL: { x: 0.25 }, elbowR: { x: 0.15 } } },
      { t: 2.25, root: { x: 0.90 }, joints: { thighL: { x: -0.35 }, thighR: { x: 0.35 }, kneeL: { x: 0.05 }, kneeR: { x: 0.35 }, shoulderL: { x: 0.35 }, shoulderR: { x: -0.35 }, elbowL: { x: 0.15 }, elbowR: { x: 0.25 } } },
      { t: 3, root: { x: 1.20 }, joints: { thighL: { x: 0.35 }, thighR: { x: -0.35 }, kneeL: { x: 0.25 }, kneeR: { x: 0.05 }, shoulderL: { x: -0.35 }, shoulderR: { x: 0.35 }, elbowL: { x: 0.25 }, elbowR: { x: 0.15 } } },
    ],
  },
  windup: {
    label: 'Technique wind-up',
    duration: 2,
    keyframes: [
      { t: 0, root: { x: 0 }, joints: {} },
      { t: 1, root: { x: -0.08 }, joints: { spine: { x: 0.25 }, chest: { x: 0.1 }, shoulderR: { x: -1.1, z: 0.35 }, elbowR: { x: 0.9 }, thighL: { x: -0.08 }, thighR: { x: -0.08 } } },
      { t: 2, root: { x: -0.08 }, joints: { spine: { x: 0.3 }, chest: { x: 0.12 }, shoulderR: { x: -1.2, z: 0.35 }, elbowR: { x: 1.0 }, thighL: { x: -0.08 }, thighR: { x: -0.08 } } },
    ],
  },
  release: {
    label: 'Release',
    duration: 1.2,
    keyframes: [
      { t: 0, root: { x: -0.08 }, joints: { spine: { x: 0.3 }, chest: { x: 0.12 }, shoulderR: { x: -1.2, z: 0.35 }, elbowR: { x: 1.0 } } },
      { t: 0.45, root: { x: 0.02 }, joints: { spine: { x: 0.05 }, chest: { x: -0.1 }, shoulderR: { x: -1.7, z: 0.1 }, elbowR: { x: 0.35 } } },
      { t: 1.2, root: { x: 0.04 }, joints: { spine: { x: 0.08 }, chest: { x: -0.02 }, shoulderR: { x: -0.2, z: 0.05 }, elbowR: { x: 0.1 } } },
    ],
  },
  hit: {
    label: 'Hit reaction',
    duration: 1.2,
    keyframes: [
      { t: 0, root: { x: 0 }, joints: {} },
      { t: 0.3, root: { x: 0.05 }, joints: { spine: { x: -0.45 }, chest: { x: -0.25 }, neck: { x: -0.3 }, shoulderL: { x: 0.5, z: 0.4 }, shoulderR: { x: 0.5, z: -0.4 }, elbowL: { x: 0.6 }, elbowR: { x: 0.6 } } },
      { t: 1.2, root: { x: 0.02 }, joints: { spine: { x: -0.12 }, chest: { x: -0.06 }, neck: { x: -0.08 }, shoulderL: { x: 0.15, z: 0.12 }, shoulderR: { x: 0.15, z: -0.12 }, elbowL: { x: 0.2 }, elbowR: { x: 0.2 } } },
    ],
  },
  recovery: {
    label: 'Recovery',
    duration: 1.5,
    keyframes: [
      { t: 0, root: { x: 0.04 }, joints: { spine: { x: -0.12 }, chest: { x: -0.06 }, shoulderL: { x: 0.15 }, shoulderR: { x: 0.15 } } },
      { t: 1.5, root: { x: 0 }, joints: {} },
    ],
  },
  landing: {
    label: 'Landing',
    duration: 1.4,
    keyframes: [
      { t: 0, root: { y: 0.18 }, joints: { spine: { x: 0.1 }, kneeL: { x: 0.2 }, kneeR: { x: 0.2 } } },
      { t: 0.7, root: { y: -0.10 }, joints: { spine: { x: 0.25 }, chest: { x: 0.15 }, kneeL: { x: 1.0 }, kneeR: { x: 1.0 } } },
      { t: 1.4, root: { y: 0 }, joints: { spine: { x: 0.08 }, chest: { x: 0.04 }, kneeL: { x: 0.35 }, kneeR: { x: 0.35 } } },
    ],
  },
  domain: {
    label: 'Domain activation',
    duration: 3,
    keyframes: [
      { t: 0, root: { x: 0 }, joints: {} },
      { t: 1, root: { y: 0.01 }, joints: { spine: { x: 0.12, y: 0.2 }, chest: { y: 0.1 }, shoulderL: { x: -0.3, z: 1.35 }, shoulderR: { x: -0.3, z: -1.35 }, elbowL: { x: 0.3 }, elbowR: { x: 0.3 }, thighL: { z: 0.28 }, thighR: { z: -0.28 }, kneeL: { x: 0.15 }, kneeR: { x: 0.15 } } },
      { t: 2.5, root: { y: 0.01 }, joints: { spine: { x: 0.12, y: 0.25 }, chest: { y: 0.1 }, shoulderL: { x: -0.3, z: 1.35 }, shoulderR: { x: -0.3, z: -1.35 }, elbowL: { x: 0.3 }, elbowR: { x: 0.3 }, thighL: { z: 0.28 }, thighR: { z: -0.28 }, kneeL: { x: 0.15 }, kneeR: { x: 0.15 } } },
      { t: 3, root: { x: 0 }, joints: {} },
    ],
  },
};

// interpolatePose(action, t) -> { root:{x,y,z}, joints:{name:{x,y,z}} }
// with smoothstep between keyframes.
export function interpolatePose(action, t) {
  const kfs = action.keyframes;
  let k0 = kfs[0];
  let k1 = kfs[kfs.length - 1];
  for (let i = 0; i < kfs.length - 1; i++) {
    if (t >= kfs[i].t && t <= kfs[i + 1].t) { k0 = kfs[i]; k1 = kfs[i + 1]; break; }
  }
  const span = k1.t - k0.t;
  const u = span > 0 ? (t - k0.t) / span : 0;
  const s = u * u * (3 - 2 * u); // smoothstep
  const root = {};
  const joints = {};
  const merge = (target, a, b) => {
    for (const k of Object.keys(b)) {
      const av = a[k] || 0;
      const bv = b[k] || 0;
      target[k] = av + (bv - av) * s;
    }
  };
  merge(root, k0.root || {}, k1.root || {});
  for (const name of new Set([...Object.keys(k0.joints || {}), ...Object.keys(k1.joints || {})])) {
    const a = (k0.joints || {})[name] || {};
    const b = (k1.joints || {})[name] || {};
    const out = {};
    for (const axis of ['x', 'y', 'z']) {
      if (axis in a || axis in b) out[axis] = (a[axis] || 0) + ((b[axis] || 0) - (a[axis] || 0)) * s;
    }
    joints[name] = out;
  }
  return { root, joints };
}
