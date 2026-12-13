// gates.js — DOMAIN ZERO acceptance gates (spec §6). Code-only checks that
// measure the fighting harness: model integrity, animation set, foot
// contact, pose finiteness, VFX triggers. 'manual' status = owner visual
// review (spec: code inspection is not visual QA).
import * as THREE from './vendor/three.module.js';
import { getPose, ACTIONS } from './poses.js';

function countMeshes(group) {
  let n = 0;
  group.traverse((o) => { if (o.isMesh) n++; });
  return n;
}

function check(name, status, value, threshold, detail) {
  const s = status === true || status === 'pass' ? 'pass' : status === false || status === 'fail' ? 'fail' : status;
  return { name, status: s, value, threshold, detail };
}

function applyPoseToRig(rig, pose) {
  const g = rig.group;
  g.position.set(pose.root.x || 0, pose.root.y || 0, 0);
  g.rotation.z = pose.root.rotZ || 0;
  for (const [n, r] of Object.entries(pose.joints)) {
    const j = rig.joints[n];
    if (j) j.rotation.set(r.x || 0, r.y || 0, r.z || 0);
  }
  g.updateMatrixWorld(true);
}

function jointWorld(rig, name) {
  rig.group.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  rig.joints[name] ? rig.joints[name].getWorldPosition(v) : rig.group.getObjectByName(name).getWorldPosition(v);
  return v;
}

export function runGates({ actions, getPose, buildGojo, buildSukuna, addBlindfold, gojo, sukuna }) {
  const checks = [];
  const details = {};

  // --- model integrity ------------------------------------------------------
  const gojoModel = gojo || buildGojo();
  if (!gojoModel.group.getObjectByName('blindfold') && gojoModel.meta.hasBlindfold) addBlindfold(gojoModel);
  const sukunaModel = sukuna || buildSukuna();

  for (const [label, ch] of [['gojo', gojoModel], ['sukuna', sukunaModel]]) {
    const missing = ch.meta.expectedParts.filter((n) => !ch.group.getObjectByName(n));
    checks.push(check(`${label} manifest complete`, missing.length === 0, `${ch.meta.expectedParts.length - missing.length}/${ch.meta.expectedParts.length}`, ch.meta.expectedParts.length, missing.length ? `missing: ${missing.join(', ')}` : 'all parts present'));
    const hair = ch.parts.filter((p) => p.name.startsWith('hair-c')).length;
    checks.push(check(`${label} hair clumps`, hair >= 6, `${hair} clumps`, 6, hair >= 6 ? 'readable hair mass' : 'too few clumps'));
    if (ch.meta.expectedMarkings.length) {
      const got = ch.meta.expectedMarkings.filter((n) => !!ch.group.getObjectByName(n)).length;
      checks.push(check(`${label} canonical markings`, got === ch.meta.expectedMarkings.length, `${got}/${ch.meta.expectedMarkings.length}`, ch.meta.expectedMarkings.length, 'Sukuna markings present'));
    }
    if (label === 'gojo') {
      const bf = ch.group.getObjectByName('blindfold');
      const bfFront = ch.group.getObjectByName('blindfold-front');
      if (bf) {
        const hb = new THREE.Box3().setFromObject(ch.group.getObjectByName('head'));
        // measure the full blindfold assembly (band + front panel)
        const bb = new THREE.Box3().setFromObject(bf);
        if (bfFront) bb.union(new THREE.Box3().setFromObject(bfFront));
        const cc = new THREE.Vector3(); bb.getCenter(cc);
        const hc = new THREE.Vector3(); hb.getCenter(hc);
        const covered = bb.max.y > hb.min.y + 0.02 && cc.z > hc.z;
        checks.push(check('gojo blindfold coverage', covered, covered ? 'covers eye line' : 'no coverage', true, 'blindfold band sits over the eyes'));
      }
    }
  }

  // --- v4 model quality: height + mesh budget -----------------------------
  for (const [label, ch] of [['gojo', gojoModel], ['sukuna', sukunaModel]]) {
    const box = new THREE.Box3().setFromObject(ch.group);
    const height = box.max.y - box.min.y;
    checks.push(check(`${label} standing height`, height > 1.5 && height < 2.0, height.toFixed(3) + 'm', 1.5, 'human-scale standing height'));
    const meshCount = countMeshes(ch.group);
    checks.push(check(`${label} mesh budget`, meshCount > 30 && meshCount < 90, meshCount + ' meshes', 30, 'detailed but mobile-budgeted model'));
  }

  // --- animation set --------------------------------------------------------
  const actionNames = Object.keys(actions);
  checks.push(check('fighting action set', actionNames.length >= 9, `${actionNames.length} actions: ${actionNames.join(', ')}`, 9, 'idle, stance, walk, punch, kick, block, hit, special, victory'));

  // --- pose finiteness across all actions ----------------------------------
  let bad = 0, total = 0;
  for (const [label, ch] of [['gojo', gojoModel], ['sukuna', sukunaModel]]) {
    for (const [aname, a] of Object.entries(actions)) {
      for (let i = 0; i <= 20; i++) {
        const p = getPose(aname, (a.duration * i) / 20, { dims: ch.dims });
        for (const [n, r] of Object.entries(p.joints)) {
          for (const k of ['x', 'y', 'z']) if (k in r) { total++; if (!Number.isFinite(r[k])) bad++; }
        }
        for (const k of ['x', 'y', 'rotZ']) if (k in p.root) { total++; if (!Number.isFinite(p.root[k])) bad++; }
      }
    }
  }
  checks.push(check('all pose values finite', bad === 0, `${total - bad}/${total} finite`, 0, bad === 0 ? `${total} values all finite` : `${bad} non-finite`));

  // --- foot contact during walk --------------------------------------------
  for (const [label, ch] of [['gojo', gojoModel], ['sukuna', sukunaModel]]) {
    let contact = 0, samples = 0;
    for (let i = 0; i <= 200; i++) {
      applyPoseToRig(ch, getPose('walk', (actions.walk.duration * i) / 200, { dims: ch.dims }));
      const sL = jointWorld(ch, 'shoeL');
      const sR = jointWorld(ch, 'shoeR');
      if (Math.min(sL.y, sR.y) - 0.025 < 0.05) contact++;
      samples++;
    }
    const ratio = contact / samples;
    checks.push(check(`${label} walk foot contact`, ratio >= 0.4, `${ratio.toFixed(2)}`, 0.4, ratio >= 0.9 ? 'feet planted' : 'feet mostly on ground'));
  }

  // --- action motion range (punch extends, kick rises) ---------------------
  // punch: handR moves forward (z) from stance to peak
  {
    applyPoseToRig(gojoModel, getPose('stance', 0, { dims: gojoModel.dims }));
    const h0 = jointWorld(gojoModel, 'handR');
    applyPoseToRig(gojoModel, getPose('punch', actions.punch.duration * 0.5, { dims: gojoModel.dims }));
    const h1 = jointWorld(gojoModel, 'handR');
    const travel = Math.abs(h1.z - h0.z);
    checks.push(check('punch hand travel', travel > 0.2, `${travel.toFixed(3)} units`, 0.2, `hand extends forward ${travel.toFixed(3)}m`));
  }
  // kick: kneeR rises from stance to peak
  {
    applyPoseToRig(sukunaModel, getPose('stance', 0, { dims: sukunaModel.dims }));
    const k0 = jointWorld(sukunaModel, 'kneeR');
    applyPoseToRig(sukunaModel, getPose('kick', actions.kick.duration * 0.5, { dims: sukunaModel.dims }));
    const k1 = jointWorld(sukunaModel, 'kneeR');
    const rise = k1.y - k0.y;
    checks.push(check('kick knee rise', rise > 0.2, `${rise.toFixed(3)} units`, 0.2, `knee rises ${rise.toFixed(3)}m`));
  }

  // --- special: right palm thrusts forward ----------------------------------
  {
    applyPoseToRig(gojoModel, getPose('special', 0, { dims: gojoModel.dims }));
    const h0 = jointWorld(gojoModel, 'handR');
    applyPoseToRig(gojoModel, getPose('special', actions.special.duration * 0.65, { dims: gojoModel.dims }));
    const h1 = jointWorld(gojoModel, 'handR');
    const travel = Math.hypot(h1.x - h0.x, h1.y - h0.y, h1.z - h0.z);
    checks.push(check('special palm thrust', travel > 0.15, `${travel.toFixed(3)} units`, 0.15, 'palm thrusts forward during the technique'));
  }

  // --- identity (manual visual review) --------------------------------------
  checks.push(check('canonical character identity', 'manual', 'pending', 'visual', 'owner must confirm the blockouts read as Gojo/Sukuna (spec §8)'));

  const pass = checks.filter((c) => c.status === 'pass').length;
  const fail = checks.filter((c) => c.status === 'fail').length;
  const manual = checks.filter((c) => c.status === 'manual').length;
  return {
    summary: `${pass} pass · ${fail} fail · ${manual} manual (of ${checks.length} checks)`,
    pass: fail === 0,
    checks,
    details: { actionCount: actionNames.length, totalPoseValues: total },
  };
}
