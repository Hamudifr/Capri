// characters.js — procedural BLOCKOUT hero characters for the DOMAIN ZERO
// harness (spec §8): disposable blockout/reference geometry ONLY. Primitive
// geometry, no sculpted/authored hero assets, no fidelity claim. The gates
// measure what the blockouts actually are and report honestly.
import * as THREE from './vendor/three.module.js';

// Shared 6-step toon ramp — deliberate shadow bands for the look-dev gate.
// Six bands give finer cel shading than the 4-step v1 ramp while staying
// deliberately stylized (spec §4: anime cel-shading, not photoreal).
export const GRADIENT_MAP = (() => {
  const data = new Uint8Array([70, 70, 70, 255, 120, 120, 120, 255, 170, 170, 170, 255, 205, 205, 205, 255, 235, 235, 235, 255, 255, 255, 255, 255]);
  const tex = new THREE.DataTexture(data, 6, 1, THREE.RGBAFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
})();

const toon = (hex) => new THREE.MeshToonMaterial({ color: new THREE.Color(hex), gradientMap: GRADIENT_MAP });

const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
const cyl = (rt, rb, h, seg = 10) => new THREE.CylinderGeometry(rt, rb, h, seg);
const cone = (r, h, seg = 7) => new THREE.ConeGeometry(r, h, seg);
const torus = (r, t, seg = 14) => new THREE.TorusGeometry(r, t, 8, seg);

// createRig builds a named-joint skeleton; parts are meshes attached to the
// joints so poses (poses.js) rotate real parented geometry.
export function createRig(spec) {
  const root = new THREE.Group();
  root.name = 'root';
  const joints = {};

  function addJoint(name, parent, pos) {
    const g = new THREE.Group();
    g.name = name;
    g.position.set(pos[0], pos[1], pos[2]);
    parent.add(g);
    joints[name] = g;
    return g;
  }

  const { dims } = spec;
  const hips = addJoint('hips', root, [0, dims.hipY, 0]);
  const spine = addJoint('spine', hips, [0, dims.spineLen, 0]);
  const chest = addJoint('chest', spine, [0, 0.12, 0]);
  const neck = addJoint('neck', chest, [0, 0.10, 0]);
  const head = addJoint('head', neck, [0, 0.04, 0]);
  addJoint('shoulderL', chest, [dims.shoulderW, 0.09, 0]);
  addJoint('shoulderR', chest, [-dims.shoulderW, 0.09, 0]);
  addJoint('elbowL', joints.shoulderL, [0, -dims.upperArm, 0]);
  addJoint('elbowR', joints.shoulderR, [0, -dims.upperArm, 0]);
  addJoint('handL', joints.elbowL, [0, -dims.foreArm, 0]);
  addJoint('handR', joints.elbowR, [0, -dims.foreArm, 0]);
  // thigh joints sit exactly at hip height — the IK leg root
  addJoint('thighL', hips, [dims.hipW, 0, 0]);
  addJoint('thighR', hips, [-dims.hipW, 0, 0]);
  addJoint('kneeL', joints.thighL, [0, -dims.thigh, 0]);
  addJoint('kneeR', joints.thighR, [0, -dims.thigh, 0]);

  const parts = [];
  function addPart(joint, name, geo, mat, pos, rot = [0, 0, 0]) {
    const m = new THREE.Mesh(geo, mat);
    m.name = name;
    m.position.set(pos[0], pos[1], pos[2]);
    m.rotation.set(rot[0], rot[1], rot[2]);
    joint.add(m);
    parts.push(m);
    return m;
  }

  const P = spec.palette;
  const skin = toon(P.skin);
  const hair = toon(P.hair);
  const cloth = toon(P.cloth);
  const cloth2 = toon(P.cloth2);
  const dark = toon(P.dark);
  const accent = toon(P.accent);
  const mark = toon(P.marking);

  // --- body ---
  addPart(hips, 'pelvis', box(dims.torsoW * 0.95, 0.16, dims.torsoD * 0.95), cloth2, [0, -0.04, 0]);
  addPart(spine, 'torso', box(dims.torsoW, dims.spineLen - 0.04, dims.torsoD), cloth, [0, 0, 0]);
  addPart(chest, 'neck-skin', box(0.085, 0.10, 0.085), skin, [0, 0.03, 0]);
  addPart(head, 'head', box(dims.headW, dims.headH, dims.headD), skin, [0, 0.045, 0]);

  // --- eyes (modeled separately from the blindfold — spec §3 Gojo) ---
  const eyes = new THREE.Group();
  eyes.name = 'eyes';
  eyes.visible = false;
  [[0.036, 1], [-0.036, -1]].forEach(([x, s]) => {
    const white = new THREE.Mesh(box(0.042, 0.058, 0.01), toon(0.95, 0.95, 0.95));
    white.position.set(x, 0.028, dims.headD / 2 + 0.004);
    const iris = new THREE.Mesh(box(0.022, 0.032, 0.008), toon(spec.iris));
    iris.position.set(x, 0.028, dims.headD / 2 + 0.010);
    eyes.add(white, iris);
  });
  head.add(eyes);
  parts.push(eyes);

  if (spec.features.collar) {
    // Gojo: black high-collar uniform (spec §3)
    addPart(chest, 'collar', cyl(0.108, 0.088, 0.11), dark, [0, 0.19, 0]);
    addPart(chest, 'collar-flip-l', box(0.05, 0.11, 0.008), dark, [0.058, 0.245, 0.014], [0.2, 0, 0.62]);
    addPart(chest, 'collar-flip-r', box(0.05, 0.11, 0.008), dark, [-0.058, 0.245, 0.014], [0.2, 0, -0.62]);
  }
  if (spec.features.scarf) {
    // Sukuna: black scarf (spec §3)
    addPart(chest, 'scarf', torus(0.10, 0.022), dark, [0, 0.215, 0], [0.22, 0, 0.12]);
    addPart(chest, 'scarf-tail', box(0.038, 0.20, 0.055), dark, [0.035, 0.105, -0.06], [0.35, 0, 0.25]);
  }

  // --- arms ---
  const armMatL = spec.features.sleevedFore ? [cloth, cloth] : [skin, cloth];
  [[ 'L', joints.shoulderL, joints.elbowL, joints.handL, 1], ['R', joints.shoulderR, joints.elbowR, joints.handR, -1]].forEach(([side, sh, el, hd, s]) => {
    addPart(sh, `upperArm${side}`, cyl(0.05, 0.044, dims.upperArm), armMatL[0], [0, -0.02, 0]);
    addPart(el, `foreArm${side}`, cyl(0.042, 0.036, dims.foreArm), armMatL[1], [0, -0.02, 0]);
    addPart(hd, `hand${side}`, box(0.05, 0.065, 0.03), skin, [0, -0.025, 0]);
  });

  // --- legs: ankle group rotates with the shin so the foot never detaches,
  // and is registered in the joints map so poses can drive heel-toe roll.
  [['L', joints.thighL, joints.kneeL, 1], ['R', joints.thighR, joints.kneeR, -1]].forEach(([side, th, kn, s]) => {
    addPart(th, `thigh${side}`, cyl(0.075, 0.06, dims.thigh), cloth, [0, -0.02, 0]);
    addPart(kn, `shin${side}`, cyl(0.055, 0.045, dims.shin), cloth, [0, -dims.shin / 2, 0]);
    const ankle = new THREE.Group();
    ankle.name = `ankle${side}`;
    ankle.position.set(0, -dims.shin, 0);
    kn.add(ankle);
    joints[`ankle${side}`] = ankle;
    addPart(ankle, `shoe${side}`, box(0.085, 0.05, 0.15), dark, [0, -0.01, 0.03]);
  });

  // --- hair: base shell + designed clumps (spec §3: readable clumps, not random spikes) ---
  addPart(head, 'hair-base', box(dims.headW * 1.1, 0.08, dims.headD * 1.1), hair, [0, dims.headH * 0.42, -0.005]);
  spec.hairClumps.forEach((c, i) => {
    addPart(head, `hair-c${i}`, cone(c.r, c.h, 7), hair, c.pos, c.rot);
  });

  // --- Sukuna canonical black markings (mapped reference positions, spec §3) ---
  (spec.markings || []).forEach((mk, i) => {
    addPart(joints[mk.joint], mk.name, box(mk.w, mk.h, mk.d), mark, mk.pos, mk.rot || [0, 0, 0]);
  });

  root.updateMatrixWorld(true);
  return { group: root, joints, parts, dims: spec.dims, meta: spec.meta };
}

// hipY = thigh + shin + ankle height, so a straight leg puts the foot
// exactly on the ground (the walk IK plants against the ankle point).
const GOJO_DIM = {
  hipY: 0.92, spineLen: 0.28, shoulderW: 0.185, upperArm: 0.28, foreArm: 0.26,
  hipW: 0.095, thigh: 0.46, shin: 0.42, torsoW: 0.33, torsoD: 0.20,
  headW: 0.15, headH: 0.20, headD: 0.14,
};
const SUKUNA_DIM = {
  hipY: 0.88, spineLen: 0.26, shoulderW: 0.17, upperArm: 0.27, foreArm: 0.25,
  hipW: 0.09, thigh: 0.44, shin: 0.40, torsoW: 0.30, torsoD: 0.19,
  headW: 0.145, headH: 0.19, headD: 0.135,
};

export function buildGojo() {
  return createRig({
    dims: GOJO_DIM,
    palette: { skin: '#e8c9b8', hair: '#e8e4dc', cloth: '#16161c', cloth2: '#1c1c24', dark: '#0d0d12', accent: '#1d4ed8', marking: '#0d0d12', iris: '#2f5fd0' },
    features: { collar: true, scarf: false, sleevedFore: false },
    iris: '#2f5fd0',
    hairClumps: [
      { pos: [0, 0.215, 0.075], rot: [0.55, 0, 0], r: 0.036, h: 0.13 },
      { pos: [0.055, 0.20, 0.072], rot: [0.7, 0.3, 0.3], r: 0.033, h: 0.115 },
      { pos: [-0.055, 0.20, 0.072], rot: [0.7, -0.3, -0.3], r: 0.033, h: 0.115 },
      { pos: [0, 0.255, 0.02], rot: [0.05, 0, 0], r: 0.04, h: 0.12 },
      { pos: [0.085, 0.19, 0.03], rot: [0.75, 0.9, 0.5], r: 0.032, h: 0.10 },
      { pos: [-0.085, 0.19, 0.03], rot: [0.75, -0.9, -0.5], r: 0.032, h: 0.10 },
      { pos: [0.06, 0.195, -0.075], rot: [0.5, 1.4, 0.35], r: 0.034, h: 0.11 },
      { pos: [-0.06, 0.195, -0.075], rot: [0.5, -1.4, -0.35], r: 0.034, h: 0.11 },
      { pos: [0, 0.19, -0.09], rot: [0.25, 0, 0], r: 0.045, h: 0.10 },
      { pos: [0.105, 0.15, -0.05], rot: [0.6, 1.7, 0.6], r: 0.03, h: 0.085 },
      { pos: [-0.105, 0.15, -0.05], rot: [0.6, -1.7, -0.6], r: 0.03, h: 0.085 },
    ],
    markings: [],
    meta: {
      name: 'gojo',
      label: 'Satoru Gojo — adult, blindfolded, black high-collar uniform',
      form: 'season-1 official form (locked interpretation, spec §2)',
      expectedParts: ['pelvis', 'torso', 'neck-skin', 'head', 'eyes', 'blindfold', 'blindfold-front', 'collar', 'collar-flip-l', 'collar-flip-r',
        'upperArmL', 'foreArmL', 'handL', 'upperArmR', 'foreArmR', 'handR',
        'thighL', 'shinL', 'shoeL', 'thighR', 'shinR', 'shoeR'],
      expectedHairClumps: 11,
      hasBlindfold: true,
      hasCollar: true,
      hasScarf: false,
      expectedMarkings: [],
    },
  });
}

export function buildSukuna() {
  return createRig({
    dims: SUKUNA_DIM,
    palette: { skin: '#e6c6b4', hair: '#e07a92', cloth: '#454a55', cloth2: '#3a3f48', dark: '#101015', accent: '#8a2030', marking: '#0c0c10', iris: '#1a1a2e' },
    features: { collar: false, scarf: true, sleevedFore: true },
    iris: '#1a1a2e',
    hairClumps: [
      { pos: [0, 0.21, 0.078], rot: [0.45, 0, 0], r: 0.035, h: 0.12 },
      { pos: [0.05, 0.20, 0.076], rot: [0.65, 0.35, 0.25], r: 0.032, h: 0.105 },
      { pos: [-0.05, 0.20, 0.076], rot: [0.65, -0.35, -0.25], r: 0.032, h: 0.105 },
      { pos: [0.085, 0.175, 0.04], rot: [0.8, 1.0, 0.55], r: 0.03, h: 0.095 },
      { pos: [-0.085, 0.175, 0.04], rot: [0.8, -1.0, -0.55], r: 0.03, h: 0.095 },
      { pos: [0, 0.185, -0.085], rot: [0.2, 0, 0], r: 0.042, h: 0.09 },
      { pos: [0.075, 0.17, -0.06], rot: [0.55, 1.5, 0.4], r: 0.03, h: 0.085 },
      { pos: [-0.075, 0.17, -0.06], rot: [0.55, -1.5, -0.4], r: 0.03, h: 0.085 },
      { pos: [0.10, 0.135, 0.02], rot: [0.7, 1.8, 0.6], r: 0.028, h: 0.08 },
      { pos: [-0.10, 0.135, 0.02], rot: [0.7, -1.8, -0.6], r: 0.028, h: 0.08 },
    ],
    markings: [
      { name: 'marking-forehead', joint: 'head', w: 0.10, h: 0.016, d: 0.01, pos: [0, 0.105, 0.070], rot: [0.1, 0, 0] },
      { name: 'marking-nose', joint: 'head', w: 0.012, h: 0.05, d: 0.01, pos: [0, 0.045, 0.071] },
      { name: 'marking-cheek-l', joint: 'head', w: 0.03, h: 0.012, d: 0.01, pos: [0.045, 0.03, 0.070], rot: [0, 0, 0.3] },
      { name: 'marking-cheek-r', joint: 'head', w: 0.03, h: 0.012, d: 0.01, pos: [-0.045, 0.03, 0.070], rot: [0, 0, -0.3] },
      { name: 'marking-torso', joint: 'chest', w: 0.026, h: 0.11, d: 0.012, pos: [0.02, 0.02, 0.101], rot: [0, 0, 0.45] },
      { name: 'marking-arm-l', joint: 'elbowL', w: 0.02, h: 0.10, d: 0.022, pos: [0, -0.02, 0.05] },
      { name: 'marking-thigh-r', joint: 'kneeR', w: 0.02, h: 0.14, d: 0.022, pos: [0, -0.02, 0.062] },
    ],
    meta: {
      name: 'sukuna',
      label: 'Ryomen Sukuna — Yuji vessel, season-1 official character design',
      form: 'season-1 official form (locked interpretation, spec §2)',
      expectedParts: ['pelvis', 'torso', 'neck-skin', 'head', 'eyes', 'scarf', 'scarf-tail',
        'upperArmL', 'foreArmL', 'handL', 'upperArmR', 'foreArmR', 'handR',
        'thighL', 'shinL', 'shoeL', 'thighR', 'shinR', 'shoeR'],
      expectedHairClumps: 10,
      hasBlindfold: false,
      hasCollar: false,
      hasScarf: true,
      expectedMarkings: ['marking-forehead', 'marking-nose', 'marking-cheek-l', 'marking-cheek-r', 'marking-torso', 'marking-arm-l', 'marking-thigh-r'],
    },
  });
}

// Add the Gojo blindfold (kept out of createRig so the toggle is explicit).
export function addBlindfold(rig) {
  const { joints, parts, dims } = rig;
  void dims;
  const mat = toon('#0b0b10');
  const band = new THREE.Mesh(torus(0.078, 0.017, 16), mat);
  band.name = 'blindfold';
  band.position.set(0, 0.028, 0.008);
  band.rotation.set(0.18, Math.PI / 2, 0.10);
  joints.head.add(band);
  parts.push(band);
  const front = new THREE.Mesh(box(0.105, 0.032, 0.012), mat);
  front.name = 'blindfold-front';
  front.position.set(0, 0.03, 0.072);
  joints.head.add(front);
  parts.push(front);
  return { band, front };
}

// collectGLBData — flatten a character to the pure data shape glb.js uses.
export function collectGLBData(group) {
  group.updateMatrixWorld(true);
  const meshes = [];
  const nodeData = [];
  const matIndex = new Map();
  const materials = [];
  let mi = 0;
  group.traverse((o) => {
    if (!o.isMesh) return;
    const geo = o.geometry;
    const pos = geo.attributes.position;
    const nor = geo.attributes.normal;
    const idx = geo.index;
    if (!pos) return;
    const p = new THREE.Vector3();
    const q = new THREE.Quaternion();
    const s = new THREE.Vector3();
    o.matrixWorld.decompose(p, q, s);
    const key = o.material && o.material.color ? o.material.color.getHexString() : 'x';
    let material = matIndex.get(key);
    if (material === undefined) {
      material = materials.length;
      matIndex.set(key, material);
      materials.push({
        name: 'mat-' + material,
        baseColorFactor: [o.material.color.r, o.material.color.g, o.material.color.b, 1],
        metallicFactor: 0,
        roughnessFactor: 1,
      });
    }
    const meshIdx = meshes.length;
    meshes.push({
      name: o.name || 'mesh-' + meshIdx,
      primitives: [{
        attributes: {
          POSITION: Float32Array.from(pos.array),
          ...(nor ? { NORMAL: Float32Array.from(nor.array) } : {}),
        },
        indices: idx ? (idx.array instanceof Uint32Array ? Uint32Array.from(idx.array) : Uint16Array.from(idx.array)) : null,
        material,
      }],
    });
    nodeData.push({
      name: o.name || 'node-' + meshIdx,
      mesh: meshIdx,
      position: [p.x, p.y, p.z],
      rotation: [q.x, q.y, q.z, q.w],
      scale: [s.x, s.y, s.z],
      children: [],
    });
  });
  return { nodes: nodeData, meshes, materials };
}
