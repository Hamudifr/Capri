// characters.js — procedural 3D character models for the DOMAIN ZERO fighting
// harness. Primitive geometry only (spec §8: no sculpted/authored assets).
// v3 = model-quality rebuild: tapered limbs, sphere head, readable face with
// visible eyes, angled hair clumps, jointed hands/feet, iconic clothing.
import * as THREE from './vendor/three.module.js';

export const GRADIENT_MAP = (() => {
  const data = new Uint8Array([70, 70, 70, 255, 120, 120, 120, 255, 170, 170, 170, 255, 205, 205, 205, 255, 235, 235, 235, 255, 255, 255, 255, 255]);
  const tex = new THREE.DataTexture(data, 6, 1, THREE.RGBAFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
})();

const toon = (hex) => new THREE.MeshToonMaterial({ color: new THREE.Color(hex), gradientMap: GRADIENT_MAP });
const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
const cyl = (rt, rb, h, seg = 12) => new THREE.CylinderGeometry(rt, rb, h, seg);
const cone = (r, h, seg = 7) => new THREE.ConeGeometry(r, h, seg);
const sphere = (r, seg = 14) => new THREE.SphereGeometry(r, seg, seg);
const torus = (r, t, seg = 16) => new THREE.TorusGeometry(r, t, 8, seg);

// createRig builds a named-joint skeleton with mesh parts attached.
// Joint structure is what poses.js drives.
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
  const chest = addJoint('chest', spine, [0, 0.10, 0]);
  const neck = addJoint('neck', chest, [0, 0.09, 0]);
  const head = addJoint('head', neck, [0, 0.03, 0]);
  addJoint('shoulderL', chest, [dims.shoulderW, 0.07, 0]);
  addJoint('shoulderR', chest, [-dims.shoulderW, 0.07, 0]);
  addJoint('elbowL', joints.shoulderL, [0, -dims.upperArm, 0]);
  addJoint('elbowR', joints.shoulderR, [0, -dims.upperArm, 0]);
  addJoint('handL', joints.elbowL, [0, -dims.foreArm, 0]);
  addJoint('handR', joints.elbowR, [0, -dims.foreArm, 0]);
  // thigh joints at hip height — IK leg root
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

  // --- torso: tapered, human-shaped ------------------------------------------
  addPart(hips, 'pelvis', cyl(dims.torsoW * 0.45, dims.torsoW * 0.42, 0.14, 12), cloth2, [0, -0.02, 0]);
  addPart(spine, 'waist', cyl(dims.torsoW * 0.34, dims.torsoW * 0.40, 0.12, 12), cloth2, [0, 0.02, 0]);
  addPart(spine, 'torso', cyl(dims.torsoW * 0.46, dims.torsoW * 0.36, dims.spineLen - 0.04, 12), cloth, [0, 0.04, 0]);
  addPart(chest, 'chest-cap', sphere(dims.torsoW * 0.40, 12), cloth, [0, 0.02, 0]);
  addPart(chest, 'neck-skin', cyl(0.042, 0.048, 0.11, 10), skin, [0, 0.015, 0]);

  // --- head: sphere cranium + jaw + face ------------------------------------
  addPart(head, 'cranium', sphere(dims.headW * 0.55, 14), skin, [0, dims.headH * 0.26, 0]);
  addPart(head, 'jaw', cyl(dims.headW * 0.24, dims.headW * 0.18, dims.headH * 0.22, 10), skin, [0, -dims.headH * 0.07, 0.012]);
  addPart(head, 'nose', cone(0.02, 0.045, 6), skin, [0, dims.headH * 0.02, dims.headD * 0.50], [Math.PI, 0, 0]);
  addPart(head, 'mouth', box(0.045, 0.01, 0.008), dark, [0, -dims.headH * 0.09, dims.headD * 0.49]);

  // eyes — VISIBLE, anime-style, on the face surface
  const eyes = new THREE.Group();
  eyes.name = 'eyes';
  eyes.visible = true;
  const eyeY = dims.headH * 0.11;
  const eyeZ = dims.headD * 0.48;
  [[dims.headW * 0.22, 1], [-dims.headW * 0.22, -1]].forEach(([x, s]) => {
    const eye = new THREE.Group();
    eye.position.set(x, eyeY, eyeZ);
    // larger expressive eyes — anime focal point (research: big irises, pronounced highlights)
    const sclera = new THREE.Mesh(box(0.052, 0.066, 0.022), toon(0xf5f5f5));
    eye.add(sclera);
    const iris = new THREE.Mesh(cyl(0.020, 0.020, 0.012, 14), toon(spec.iris));
    iris.position.set(0, 0, 0.013); eye.add(iris);
    const pupil = new THREE.Mesh(cyl(0.009, 0.009, 0.014, 10), toon(0x08080c));
    pupil.position.set(0, 0, 0.020); eye.add(pupil);
    const hl = new THREE.Mesh(sphere(0.006, 8), toon(0xffffff));
    hl.position.set(0.006 * s, 0.013, 0.024); eye.add(hl);
    const lid = new THREE.Mesh(box(0.056, 0.014, 0.022), toon(P.dark));
    lid.position.set(0, 0.034, 0.004); eye.add(lid);
    eyes.add(eye);
  });
  head.add(eyes);
  parts.push(eyes);
  addPart(head, 'brow-l', box(0.048, 0.012, 0.01), hair, [dims.headW * 0.21, eyeY + 0.045, eyeZ + 0.002]);
  addPart(head, 'brow-r', box(0.048, 0.012, 0.01), hair, [-dims.headW * 0.21, eyeY + 0.045, eyeZ + 0.002]);

  // --- clothing ---------------------------------------------------------------
  if (spec.features.collar) {
    addPart(chest, 'collar', cyl(0.108, 0.088, 0.13, 12), dark, [0, 0.19, 0]);
    addPart(chest, 'collar-flip-l', box(0.05, 0.12, 0.008), dark, [0.06, 0.25, 0.014], [0.22, 0, 0.55]);
    addPart(chest, 'collar-flip-r', box(0.05, 0.12, 0.008), dark, [-0.06, 0.25, 0.014], [0.22, 0, -0.55]);
    addPart(chest, 'coat-l', box(0.065, 0.28, 0.018), dark, [0.095, -0.05, 0.072], [0.08, 0, 0.18]);
    addPart(chest, 'coat-r', box(0.065, 0.28, 0.018), dark, [-0.095, -0.05, 0.072], [0.08, 0, -0.18]);
  }
  if (spec.features.scarf) {
    addPart(chest, 'scarf', torus(0.098, 0.02, 14), dark, [0, 0.21, 0], [0.2, 0, 0.1]);
    addPart(chest, 'scarf-tail', box(0.035, 0.20, 0.05), dark, [0.03, 0.095, -0.055], [0.3, 0, 0.22]);
  }

  // --- arms: tapered, jointed, fists ----------------------------------------
  const armMatL = spec.features.sleevedFore ? [cloth, cloth] : [skin, cloth];
  [[ 'L', joints.shoulderL, joints.elbowL, joints.handL, 1], ['R', joints.shoulderR, joints.elbowR, joints.handR, -1]].forEach(([side, sh, el, hd, s]) => {
    addPart(sh, `shoulder${side}`, sphere(0.058, 10), armMatL[0], [0, -0.02, 0]);
    addPart(sh, `upperArm${side}`, cyl(0.048, 0.042, dims.upperArm, 10), armMatL[0], [0, -0.04, 0]);
    addPart(el, `foreArm${side}`, cyl(0.040, 0.034, dims.foreArm, 10), armMatL[1], [0, -0.02, 0]);
    addPart(hd, `hand${side}`, box(0.05, 0.06, 0.026), skin, [0, -0.022, 0]);
    addPart(hd, `thumb${side}`, box(0.012, 0.035, 0.022), skin, [0.028 * s, -0.028, 0.008]);
  });

  // --- legs: tapered thighs/shins, jointed feet, ankle rolls --------------
  [['L', joints.thighL, joints.kneeL, 1], ['R', joints.thighR, joints.kneeR, -1]].forEach(([side, th, kn, s]) => {
    addPart(th, `thigh${side}`, cyl(0.072, 0.058, dims.thigh, 10), cloth, [0, -0.02, 0]);
    addPart(kn, `shin${side}`, cyl(0.052, 0.042, dims.shin, 10), cloth, [0, -dims.shin / 2, 0]);
    const ankle = new THREE.Group();
    ankle.name = `ankle${side}`;
    ankle.position.set(0, -dims.shin, 0);
    kn.add(ankle);
    joints[`ankle${side}`] = ankle;
    addPart(ankle, `shoe${side}`, box(0.082, 0.045, 0.14), dark, [0, -0.005, 0.028]);
    addPart(ankle, `toe${side}`, box(0.075, 0.018, 0.045), dark, [0, -0.03, 0.078]);
  });

  // --- hair: base shell + designed clumps -----------------------------------
  addPart(head, 'hair-base', cyl(dims.headW * 0.56, dims.headW * 0.52, 0.06, 12), hair, [0, dims.headH * 0.44, -0.004]);
  spec.hairClumps.forEach((c, i) => {
    addPart(head, `hair-c${i}`, cone(c.r, c.h, 7), hair, c.pos, c.rot);
  });

  // --- markings --------------------------------------------------------------
  (spec.markings || []).forEach((mk, i) => {
    addPart(joints[mk.joint], mk.name, box(mk.w, mk.h, mk.d), mark, mk.pos, mk.rot || [0, 0, 0]);
  });

  root.updateMatrixWorld(true);
  return { group: root, joints, parts, dims: spec.dims, meta: spec.meta };
}

const GOJO_DIM = {
  hipY: 0.92, spineLen: 0.28, shoulderW: 0.185, upperArm: 0.28, foreArm: 0.26,
  hipW: 0.095, thigh: 0.46, shin: 0.42, torsoW: 0.33, headW: 0.16, headH: 0.22, headD: 0.15,
};
const SUKUNA_DIM = {
  hipY: 0.88, spineLen: 0.26, shoulderW: 0.17, upperArm: 0.27, foreArm: 0.25,
  hipW: 0.09, thigh: 0.44, shin: 0.40, torsoW: 0.30, headW: 0.155, headH: 0.21, headD: 0.145,
};

export function buildGojo() {
  return createRig({
    dims: GOJO_DIM,
    palette: { skin: '#e8c9b8', hair: '#e8e4dc', cloth: '#16161c', cloth2: '#1c1c24', dark: '#0d0d12', accent: '#1d4ed8', marking: '#0d0d12', iris: '#2f5fd0' },
    features: { collar: true, scarf: false, sleevedFore: false },
    iris: '#2f5fd0',
    hairClumps: [
      { pos: [0, 0.245, 0.07], rot: [0.5, 0, 0], r: 0.036, h: 0.14 },
      { pos: [0.058, 0.225, 0.065], rot: [0.75, 0.35, 0.3], r: 0.032, h: 0.12 },
      { pos: [-0.058, 0.225, 0.065], rot: [0.75, -0.35, -0.3], r: 0.032, h: 0.12 },
      { pos: [0, 0.285, 0.02], rot: [0.05, 0, 0], r: 0.04, h: 0.13 },
      { pos: [0.088, 0.20, 0.03], rot: [0.85, 0.95, 0.5], r: 0.03, h: 0.10 },
      { pos: [-0.088, 0.20, 0.03], rot: [0.85, -0.95, -0.5], r: 0.03, h: 0.10 },
      { pos: [0.062, 0.215, -0.07], rot: [0.5, 1.4, 0.35], r: 0.034, h: 0.11 },
      { pos: [-0.062, 0.215, -0.07], rot: [0.5, -1.4, -0.35], r: 0.034, h: 0.11 },
      { pos: [0, 0.21, -0.09], rot: [0.25, 0, 0], r: 0.046, h: 0.10 },
      { pos: [0.108, 0.16, -0.05], rot: [0.6, 1.7, 0.6], r: 0.03, h: 0.085 },
      { pos: [-0.108, 0.16, -0.05], rot: [0.6, -1.7, -0.6], r: 0.03, h: 0.085 },
      { pos: [0, 0.27, -0.03], rot: [0.9, 0, 0], r: 0.032, h: 0.09 },
      { pos: [0.04, 0.265, 0.05], rot: [0.3, 0.2, 0.1], r: 0.03, h: 0.10 },
      { pos: [-0.04, 0.265, 0.05], rot: [0.3, -0.2, -0.1], r: 0.03, h: 0.10 },
      { pos: [0.13, 0.185, -0.02], rot: [0.5, 1.9, 0.7], r: 0.028, h: 0.08 },
      { pos: [-0.13, 0.185, -0.02], rot: [0.5, -1.9, -0.7], r: 0.028, h: 0.08 },
      { pos: [0, 0.195, 0.085], rot: [0.7, 0, 0], r: 0.034, h: 0.11 },
    ],
    markings: [],
    meta: {
      name: 'gojo',
      label: 'Satoru Gojo — blindfolded, black high-collar uniform',
      form: 'season-1 official form',
      expectedParts: ['pelvis', 'waist', 'torso', 'chest-cap', 'neck-skin', 'cranium', 'jaw', 'nose', 'mouth', 'eyes', 'brow-l', 'brow-r', 'collar', 'collar-flip-l', 'collar-flip-r', 'coat-l', 'coat-r',
        'shoulderL', 'upperArmL', 'foreArmL', 'handL', 'thumbL', 'shoulderR', 'upperArmR', 'foreArmR', 'handR', 'thumbR',
        'thighL', 'shinL', 'shoeL', 'toeL', 'thighR', 'shinR', 'shoeR', 'toeR'],
      expectedHairClumps: 16,
      hasBlindfold: true, hasCollar: true, hasScarf: false, expectedMarkings: [],
    },
  });
}

export function buildSukuna() {
  return createRig({
    dims: SUKUNA_DIM,
    palette: { skin: '#e6c6b4', hair: '#e07a92', cloth: '#454a55', cloth2: '#3a3f48', dark: '#101015', accent: '#8a2030', marking: '#0c0c10', iris: '#8a1a2a' },
    features: { collar: false, scarf: true, sleevedFore: true },
    iris: '#8a1a2a',
    hairClumps: [
      { pos: [0, 0.235, 0.075], rot: [0.45, 0, 0], r: 0.035, h: 0.12 },
      { pos: [0.054, 0.215, 0.07], rot: [0.7, 0.4, 0.25], r: 0.031, h: 0.10 },
      { pos: [-0.054, 0.215, 0.07], rot: [0.7, -0.4, -0.25], r: 0.031, h: 0.10 },
      { pos: [0.088, 0.185, 0.04], rot: [0.85, 1.05, 0.55], r: 0.03, h: 0.095 },
      { pos: [-0.088, 0.185, 0.04], rot: [0.85, -1.05, -0.55], r: 0.03, h: 0.095 },
      { pos: [0, 0.20, -0.088], rot: [0.2, 0, 0], r: 0.042, h: 0.095 },
      { pos: [0.078, 0.18, -0.058], rot: [0.55, 1.5, 0.4], r: 0.03, h: 0.085 },
      { pos: [-0.078, 0.18, -0.058], rot: [0.55, -1.5, -0.4], r: 0.03, h: 0.085 },
      { pos: [0.103, 0.145, 0.02], rot: [0.7, 1.8, 0.6], r: 0.029, h: 0.08 },
      { pos: [-0.103, 0.145, 0.02], rot: [0.7, -1.8, -0.6], r: 0.029, h: 0.08 },
      { pos: [0, 0.255, -0.02], rot: [0.9, 0, 0], r: 0.033, h: 0.085 },
      { pos: [0.04, 0.245, 0.06], rot: [0.4, 0.25, 0.1], r: 0.03, h: 0.095 },
      { pos: [-0.04, 0.245, 0.06], rot: [0.4, -0.25, -0.1], r: 0.03, h: 0.095 },
      { pos: [0.12, 0.165, -0.03], rot: [0.6, 2.0, 0.65], r: 0.028, h: 0.075 },
      { pos: [-0.12, 0.165, -0.03], rot: [0.6, -2.0, -0.65], r: 0.028, h: 0.075 },
    ],
    markings: [
      { name: 'marking-forehead', joint: 'head', w: 0.095, h: 0.015, d: 0.01, pos: [0, 0.11, 0.07] },
      { name: 'marking-nose', joint: 'head', w: 0.011, h: 0.045, d: 0.01, pos: [0, 0.05, 0.071] },
      { name: 'marking-cheek-l', joint: 'head', w: 0.028, h: 0.011, d: 0.01, pos: [0.047, 0.03, 0.071], rot: [0, 0, 0.3] },
      { name: 'marking-cheek-r', joint: 'head', w: 0.028, h: 0.011, d: 0.01, pos: [-0.047, 0.03, 0.071], rot: [0, 0, -0.3] },
      { name: 'marking-torso', joint: 'chest', w: 0.025, h: 0.10, d: 0.012, pos: [0.019, 0.02, 0.098], rot: [0, 0, 0.45] },
      { name: 'marking-arm-l', joint: 'elbowL', w: 0.019, h: 0.095, d: 0.02, pos: [0, -0.02, 0.048] },
      { name: 'marking-thigh-r', joint: 'kneeR', w: 0.019, h: 0.13, d: 0.02, pos: [0, -0.02, 0.06] },
    ],
    meta: {
      name: 'sukuna',
      label: 'Ryomen Sukuna — pink hair, gray robe, black scarf, canonical markings',
      form: 'season-1 official form',
      expectedParts: ['pelvis', 'waist', 'torso', 'chest-cap', 'neck-skin', 'cranium', 'jaw', 'nose', 'mouth', 'eyes', 'brow-l', 'brow-r', 'scarf', 'scarf-tail',
        'shoulderL', 'upperArmL', 'foreArmL', 'handL', 'thumbL', 'shoulderR', 'upperArmR', 'foreArmR', 'handR', 'thumbR',
        'thighL', 'shinL', 'shoeL', 'toeL', 'thighR', 'shinR', 'shoeR', 'toeR'],
      expectedHairClumps: 14,
      hasBlindfold: false, hasCollar: false, hasScarf: true,
      expectedMarkings: ['marking-forehead', 'marking-nose', 'marking-cheek-l', 'marking-cheek-r', 'marking-torso', 'marking-arm-l', 'marking-thigh-r'],
    },
  });
}

export function addBlindfold(rig) {
  const { joints, parts } = rig;
  const mat = toon('#0b0b10');
  const band = new THREE.Mesh(torus(0.08, 0.017, 16), mat);
  band.name = 'blindfold';
  band.position.set(0, 0.02, 0.006);
  band.rotation.set(0.18, Math.PI / 2, 0.1);
  joints.head.add(band);
  parts.push(band);
  const front = new THREE.Mesh(box(0.108, 0.034, 0.012), mat);
  front.name = 'blindfold-front';
  front.position.set(0, 0.022, 0.072);
  joints.head.add(front);
  parts.push(front);
  return { band, front };
}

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
