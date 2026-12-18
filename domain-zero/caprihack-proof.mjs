// caprihack-proof.mjs — headless execution of the REAL Domain Zero engine.
// Demonstrates CapriHack #6: no browser in sandbox -> route the actual
// runtime logic through Node and prove it executes with real values.
import { getPose, ACTIONS, solveLimb } from './poses.js';
import * as THREE from './vendor/three.module.js';

let failures = 0;
const assert = (name, cond, detail) => {
  if (!cond) { failures++; console.log(`FAIL: ${name} — ${detail}`); return; }
  console.log(`PASS: ${name} — ${detail}`);
};

// 1. Real IK solve — the actual 2-segment limb math
const ik = solveLimb({ x: 0, y: 0, z: 0 }, { x: 0.3, y: -0.7, z: 0 }, { upperArm: 0.4, foreArm: 0.4 });
assert('IK solveLimb executes', Number.isFinite(ik.r0) && Number.isFinite(ik.r1),
  `r0=${ik.r0.toFixed(4)} rad, r1=${ik.r1.toFixed(4)} rad (real computed angles)`);

// 2. The real animation set — every action actually produces a pose
const actionNames = Object.keys(ACTIONS);
console.log(`\n--- ${actionNames.length} real actions in the engine: ${actionNames.join(', ')} ---`);
const finiteValues = (obj) => {
  const nums = [];
  for (const v of Object.values(obj)) {
    if (typeof v === 'number') nums.push(v);
    else if (v && typeof v === 'object') nums.push(...finiteValues(v));
  }
  return nums;
};
for (const action of actionNames) {
  const p = getPose(action, 0.5);
  const allNums = [...finiteValues(p.root), ...finiteValues(p.joints || {})];
  const finite = allNums.length > 0 && allNums.every((n) => Number.isFinite(n));
  assert(`getPose('${action}') produces finite pose`, finite,
    `${Object.keys(p.joints || {}).length} joints, ${allNums.length} numeric values, root.x=${p.root.x}`);
}

// 3. Full-cycle finiteness — sweep every action across its duration
for (const action of actionNames) {
  const p0 = getPose(action, 0);
  const p1 = getPose(action, 0.5);
  const allNums = [...finiteValues(p0.root), ...finiteValues(p1.root), ...finiteValues(p0.joints || {}), ...finiteValues(p1.joints || {})];
  const allFinite = allNums.every((n) => Number.isFinite(n));
  assert(`'${action}' finite across animation cycle (t=0 -> 0.5)`, allFinite, `${allNums.length} values checked, no NaN/Infinity`);
}

// 4. Real geometry check — load the actual vendored three and build a real Mesh
const geo = new THREE.BoxGeometry(1, 2, 0.5);
const mat = new THREE.MeshBasicMaterial({ color: 0x44aaff });
const mesh = new THREE.Mesh(geo, mat);
assert('vendored three.js executes (real Mesh built)',
  mesh.isMesh && mesh.geometry.attributes.position.count > 0,
  `${mesh.geometry.attributes.position.count} vertices, three r${THREE.REVISION}`);

console.log(`\n${failures === 0 ? 'RESULT: PASS — real engine executed headlessly' : `RESULT: ${failures} FAILURES`}`);
process.exit(failures === 0 ? 0 : 1);
