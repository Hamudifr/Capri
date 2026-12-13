// characters.js — procedural 3D character models for the DOMAIN ZERO fighting
// harness. Primitive geometry only (spec §8: no sculpted/authored assets).
// v4 = character-fidelity rebuild: anime-proportioned head with a real face
// (cranium, jaw, nose, mouth, ears, expressive eyes with iris + highlight),
// structured hair (cap + designed clumps), improved clothing (Gojo high-collar
// coat with white inner; Sukuna gray robe + wide sleeves + black scarf),
// jointed hands with fingers and feet. All geometry generated in code.
import * as THREE from './vendor/three.module.js';
import { createToonRimMaterial } from './shaders.js';

export const GRADIENT_MAP = (() => {
  const data = new Uint8Array([70, 70, 70, 255, 120, 120, 120, 255, 170, 170, 170, 255, 205, 205, 205, 255, 235, 235, 235, 255, 255, 255, 255, 255]);
  const tex = new THREE.DataTexture(data, 6, 1, THREE.RGBAFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
})();

const toon = (hex, rimHex = '#6a8cff') => createToonRimMaterial(hex, rimHex, GRADIENT_MAP);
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
  const rim = spec.rim || '#6a8cff';
  const skin = toon(P.skin, rim);
  const hair = toon(P.hair, rim);
  const cloth = toon(P.cloth, rim);
  const cloth2 = toon(P.cloth2, rim);
  const dark = toon(P.dark, rim);
  const accent = toon(P.accent, rim);
  const mark = toon(P.marking, rim);

  // --- torso: tapered, human-shaped ------------------------------------------
  addPart(hips, 'pelvis', cyl(dims.torsoW * 0.45, dims.torsoW * 0.42, 0.14, 14), cloth2, [0, -0.02, 0]);
  addPart(spine, 'waist', cyl(dims.torsoW * 0.34, dims.torsoW * 0.40, 0.12, 14), cloth2, [0, 0.02, 0]);
  addPart(spine, 'torso', cyl(dims.torsoW * 0.46, dims.torsoW * 0.36, dims.spineLen - 0.04, 14), cloth, [0, 0.04, 0]);
  addPart(chest, 'chest-cap', sphere(dims.torsoW * 0.40, 14), cloth, [0, 0.02, 0]);
  addPart(chest, 'neck-skin', cyl(0.042, 0.048, 0.11, 10), skin, [0, 0.015, 0]);

  // --- head: anime-proportioned face ---------------------------------------
  // cranium + jaw + nose + mouth + ears + expressive eyes with brows
  addPart(head, 'cranium', sphere(0.088, 18, 14), skin, [0, 0.075, 0]).scale.set(1.18, 1.30, 1.10);
  addPart(head, 'jaw', sphere(0.068, 14, 12), skin, [0, -0.075, 0.012]).scale.set(1.05, 0.72, 0.95);
  addPart(head, 'nose', cone(0.018, 0.05, 6), skin, [0, 0.005, 0.082], [Math.PI / 2, 0, 0]);
  addPart(head, 'mouth', box(0.04, 0.01, 0.01), dark, [0, -0.055, 0.068]);
  addPart(head, 'ear-l', sphere(0.022, 10, 8), skin, [0.102, 0.01, 0.0]).scale.set(0.45, 1.0, 0.65);
  addPart(head, 'ear-r', sphere(0.022, 10, 8), skin, [-0.102, 0.01, 0.0]).scale.set(0.45, 1.0, 0.65);

  // eyes — VISIBLE, expressive, anime-style focal point
  const eyes = new THREE.Group();
  eyes.name = 'eyes';
  eyes.visible = true;
  const eyeY = 0.025;
  const eyeZ = 0.088;
  [[0.05, 1], [-0.05, -1]].forEach(([x, s]) => {
    const eye = new THREE.Group();
    eye.name = x > 0 ? 'eye-l' : 'eye-r';
    eye.position.set(x, eyeY, eyeZ);
    // flattened sclera hugging the face
    const sclera = new THREE.Mesh(sphere(0.026, 14, 10), toon(0xf5f5f5));
    sclera.scale.set(1.0, 1.15, 0.55);
    eye.add(sclera);
    // iris + pupil + highlight (research: big irises, pronounced highlight)
    const iris = new THREE.Mesh(cyl(0.013, 0.013, 0.012, 14), toon(spec.iris));
    iris.position.set(0, 0, 0.008);
    eye.add(iris);
    const pupil = new THREE.Mesh(cyl(0.006, 0.006, 0.014, 10), toon(0x08080c));
    pupil.position.set(0, 0, 0.013);
    eye.add(pupil);
    const hl = new THREE.Mesh(sphere(0.0045, 8), toon(0xffffff));
    hl.position.set(0.004 * s, 0.005, 0.015);
    eye.add(hl);
    // upper lid for anime readability
    const lid = new THREE.Mesh(box(0.045, 0.012, 0.02), toon(P.dark));
    lid.position.set(0, 0.021, 0.004);
    eye.add(lid);
    eyes.add(eye);
  });
  head.add(eyes);
  parts.push(eyes);
  addPart(head, 'brow-l', box(0.04, 0.01, 0.01), hair, [0.05, 0.063, 0.094], [0, 0, 0.18]);
  addPart(head, 'brow-r', box(0.04, 0.01, 0.01), hair, [-0.05, 0.063, 0.094], [0, 0, -0.18]);

  // --- clothing --------------------------------------------------------------
  if (spec.features.collar) {
    // Gojo: tall high-collar + coat flaps + white inner
    addPart(chest, 'collar', cyl(0.115, 0.10, 0.16, 16), dark, [0, 0.20, 0]);
    addPart(chest, 'collar-flip-l', box(0.05, 0.13, 0.008), dark, [0.062, 0.27, 0.014], [0.22, 0, 0.55]);
    addPart(chest, 'collar-flip-r', box(0.05, 0.13, 0.008), dark, [-0.062, 0.27, 0.014], [0.22, 0, -0.55]);
    addPart(chest, 'coat-l', box(0.065, 0.30, 0.018), dark, [0.098, -0.05, 0.072], [0.08, 0, 0.18]);
    addPart(chest, 'coat-r', box(0.065, 0.30, 0.018), dark, [-0.098, -0.05, 0.072], [0.08, 0, -0.18]);
    addPart(chest, 'inner-white', box(0.085, 0.16, 0.02), toon(0xf2f2f2), [0, 0.06, 0.10]);
  }
  if (spec.features.scarf) {
    // Sukuna: black scarf + tail
    addPart(chest, 'scarf', torus(0.098, 0.02, 16), dark, [0, 0.21, 0], [0.2, 0, 0.1]);
    addPart(chest, 'scarf-tail', box(0.035, 0.22, 0.05), dark, [0.03, 0.095, -0.055], [0.3, 0, 0.22]);
  }
  if (spec.features.robe) {
    // Sukuna: gray robe skirt + belt
    addPart(hips, 'robe', cyl(0.20, 0.15, 0.5, 16), cloth, [0, -0.30, 0]);
    addPart(hips, 'belt', torus(0.115, 0.018, 16), dark, [0, 0.02, 0], [Math.PI / 2, 0, 0]);
  }

  // --- arms: tapered, jointed, fingers --------------------------------------
  const armMatL = spec.features.sleevedFore ? [cloth, cloth] : [skin, cloth];
  [[ 'L', joints.shoulderL, joints.elbowL, joints.handL, 1], ['R', joints.shoulderR, joints.elbowR, joints.handR, -1]].forEach(([side, sh, el, hd, s]) => {
    addPart(sh, `shoulder${side}`, sphere(0.058, 10), armMatL[0], [0, -0.02, 0]);
    addPart(sh, `upperArm${side}`, cyl(0.048, 0.042, dims.upperArm, 10), armMatL[0], [0, -0.04, 0]);
    addPart(el, `foreArm${side}`, cyl(0.042, 0.036, dims.foreArm, 10), armMatL[1], [0, -0.02, 0]);
    if (spec.features.sleevedFore) {
      // wide robe sleeve panel
      addPart(el, `sleeve${side}`, box(0.075, 0.2, 0.02), cloth, [0, -0.08, 0.032]);
    }
    addPart(hd, `hand${side}`, box(0.052, 0.062, 0.03), skin, [0, -0.024, 0]);
    addPart(hd, `finger${side}1`, box(0.011, 0.038, 0.011), skin, [0.017 * s, -0.042, 0.012]);
    addPart(hd, `finger${side}2`, box(0.011, 0.04, 0.011), skin, [0, -0.044, 0.012]);
    addPart(hd, `finger${side}3`, box(0.011, 0.036, 0.011), skin, [-0.017 * s, -0.04, 0.012]);
    addPart(hd, `thumb${side}`, box(0.012, 0.03, 0.011), skin, [0.03 * s, -0.03, 0.004]);
  });

  // --- legs: tapered thighs/shins, jointed feet, ankle rolls --------------
  [['L', joints.thighL, joints.kneeL, 1], ['R', joints.thighR, joints.kneeR, -1]].forEach(([side, th, kn, s]) => {
    addPart(th, `thigh${side}`, cyl(0.072, 0.058, dims.thigh, 12), cloth, [0, -0.02, 0]);
    addPart(kn, `shin${side}`, cyl(0.052, 0.042, dims.shin, 12), cloth, [0, -dims.shin / 2, 0]);
    const ankle = new THREE.Group();
    ankle.name = `ankle${side}`;
    ankle.position.set(0, -dims.shin, 0);
    kn.add(ankle);
    joints[`ankle${side}`] = ankle;
    addPart(ankle, `shoe${side}`, box(0.082, 0.045, 0.14), dark, [0, -0.005, 0.028]);
    addPart(ankle, `toe${side}`, box(0.075, 0.018, 0.045), dark, [0, -0.03, 0.078]);
  });

  // --- hair: base cap + designed clumps -------------------------------------
  const hairCap = sphere(0.098, 24, 14, 0, Math.PI * 2, 0, 1.5); // top cap
  addPart(head, 'hair-base', hairCap, hair, [0, 0.072, 0]).scale.set(1.18, 1.32, 1.14);
  // front fringe over the forehead
  addPart(head, 'hair-fringe', sphere(0.085, 16, 10), hair, [0, 0.078, 0.02]).scale.set(1.25, 0.55, 0.95);
  let cN = 0;
  const spike = (x, y, z, r, h, rx, ry, rz) => {
    addPart(head, `hair-c${cN++}`, cone(r, h, 7), hair, [x, y, z], [rx, ry, rz]);
  };
  spec.hairClumps.forEach((c) => spike(c.pos[0], c.pos[1], c.pos[2], c.r, c.h, c.rot[0], c.rot[1], c.rot[2]));

  // --- markings --------------------------------------------------------------
  (spec.markings || []).forEach((mk, i) => {
    addPart(joints[mk.joint], mk.name, box(mk.w, mk.h, mk.d), mark, mk.pos, mk.rot || [0, 0, 0]);
  });

  root.updateMatrixWorld(true);
  return { group: root, joints, parts, dims: spec.dims, meta: spec.meta };
}

const GOJO_DIM = {
  hipY: 0.92, spineLen: 0.30, shoulderW: 0.195, upperArm: 0.29, foreArm: 0.27,
  hipW: 0.10, thigh: 0.47, shin: 0.42, torsoW: 0.34, headW: 0.185, headH: 0.27, headD: 0.175,
};
const SUKUNA_DIM = {
  hipY: 0.88, spineLen: 0.28, shoulderW: 0.18, upperArm: 0.28, foreArm: 0.26,
  hipW: 0.095, thigh: 0.45, shin: 0.40, torsoW: 0.31, headW: 0.18, headH: 0.265, headD: 0.17,
};

export function buildGojo() {
  return createRig({
    dims: GOJO_DIM,
    palette: { skin: '#e8c9b8', hair: '#e8e4dc', cloth: '#16161c', cloth2: '#1c1c24', dark: '#0d0d12', accent: '#1d4ed8', marking: '#0d0d12', iris: '#2f5fd0' },
    features: { collar: true, scarf: false, sleevedFore: false, robe: false },
    rim: '#6a8cff',
    iris: '#2f5fd0',
    hairClumps: [
      // white spiky hair — forward-swept, classic Gojo silhouette
      { pos: [0, 0.215, 0.0], rot: [0.05, 0, 0], r: 0.032, h: 0.11 },
      { pos: [0, 0.205, 0.05], rot: [0.6, 0, 0], r: 0.028, h: 0.10 },
      { pos: [0.05, 0.195, 0.075], rot: [0.75, 0, -0.25], r: 0.026, h: 0.09 },
      { pos: [-0.05, 0.195, 0.075], rot: [0.75, 0, 0.25], r: 0.026, h: 0.09 },
      { pos: [0.095, 0.19, 0.02], rot: [0.5, 0, -0.5], r: 0.026, h: 0.09 },
      { pos: [-0.095, 0.19, 0.02], rot: [0.5, 0, 0.5], r: 0.026, h: 0.09 },
      { pos: [0.08, 0.205, -0.06], rot: [-0.6, 0, -0.4], r: 0.028, h: 0.10 },
      { pos: [-0.08, 0.205, -0.06], rot: [-0.6, 0, 0.4], r: 0.028, h: 0.10 },
      { pos: [0.04, 0.225, 0.01], rot: [0.2, 0, -0.3], r: 0.026, h: 0.09 },
      { pos: [-0.04, 0.225, 0.01], rot: [0.2, 0, 0.3], r: 0.026, h: 0.09 },
      { pos: [0.06, 0.20, 0.055], rot: [0.8, 0, -0.35], r: 0.024, h: 0.08 },
      { pos: [-0.06, 0.20, 0.055], rot: [0.8, 0, 0.35], r: 0.024, h: 0.08 },
    ],
    markings: [],
    meta: {
      name: 'gojo',
      label: 'Satoru Gojo — blindfolded, black high-collar coat',
      form: 'season-1 official form',
      expectedParts: ['pelvis', 'waist', 'torso', 'chest-cap', 'neck-skin', 'cranium', 'jaw', 'nose', 'mouth', 'ear-l', 'ear-r', 'eyes', 'brow-l', 'brow-r', 'collar', 'collar-flip-l', 'collar-flip-r', 'coat-l', 'coat-r', 'inner-white',
        'shoulderL', 'upperArmL', 'foreArmL', 'handL', 'fingerL1', 'fingerL2', 'fingerL3', 'thumbL', 'shoulderR', 'upperArmR', 'foreArmR', 'handR', 'fingerR1', 'fingerR2', 'fingerR3', 'thumbR',
        'thighL', 'shinL', 'shoeL', 'toeL', 'thighR', 'shinR', 'shoeR', 'toeR'],
      expectedHairClumps: 12,
      hasBlindfold: true, hasCollar: true, hasScarf: false, expectedMarkings: [],
    },
  });
}

export function buildSukuna() {
  return createRig({
    dims: SUKUNA_DIM,
    palette: { skin: '#e6c6b4', hair: '#e07a92', cloth: '#454a55', cloth2: '#3a3f48', dark: '#101015', accent: '#8a2030', marking: '#0c0c10', iris: '#8a1a2a' },
    features: { collar: false, scarf: true, sleevedFore: true, robe: true },
    rim: '#ff5a7a',
    iris: '#8a1a2a',
    hairClumps: [
      // pink swept-back hair — two long side locks + swept top
      { pos: [0.09, 0.09, -0.02], rot: [Math.PI - 0.15, 0, -0.25], r: 0.022, h: 0.26 },
      { pos: [-0.09, 0.09, -0.02], rot: [Math.PI - 0.15, 0, 0.25], r: 0.022, h: 0.26 },
      { pos: [0, 0.21, -0.01], rot: [0.3, 0, 0], r: 0.03, h: 0.10 },
      { pos: [0.075, 0.20, -0.055], rot: [-0.6, 0, -0.35], r: 0.026, h: 0.09 },
      { pos: [-0.075, 0.20, -0.055], rot: [-0.6, 0, 0.35], r: 0.026, h: 0.09 },
      { pos: [0.05, 0.195, 0.07], rot: [0.7, 0, -0.25], r: 0.022, h: 0.08 },
      { pos: [-0.05, 0.195, 0.07], rot: [0.7, 0, 0.25], r: 0.022, h: 0.08 },
    ],
    markings: [
      { name: 'marking-forehead', joint: 'head', w: 0.10, h: 0.014, d: 0.01, pos: [0, 0.10, 0.085] },
      { name: 'marking-nose', joint: 'head', w: 0.012, h: 0.05, d: 0.01, pos: [0, 0.05, 0.102] },
      { name: 'marking-cheek-l', joint: 'head', w: 0.028, h: 0.011, d: 0.01, pos: [0.052, 0.025, 0.098], rot: [0, 0, 0.3] },
      { name: 'marking-cheek-r', joint: 'head', w: 0.028, h: 0.011, d: 0.01, pos: [-0.052, 0.025, 0.098], rot: [0, 0, -0.3] },
      { name: 'marking-torso', joint: 'chest', w: 0.025, h: 0.10, d: 0.012, pos: [0.019, 0.02, 0.10], rot: [0, 0, 0.45] },
      { name: 'marking-arm-l', joint: 'elbowL', w: 0.019, h: 0.095, d: 0.02, pos: [0, -0.02, 0.05] },
      { name: 'marking-thigh-r', joint: 'kneeR', w: 0.019, h: 0.13, d: 0.02, pos: [0, -0.02, 0.062] },
    ],
    meta: {
      name: 'sukuna',
      label: 'Ryomen Sukuna — pink hair, gray robe, black scarf, canonical markings',
      form: 'season-1 official form',
      expectedParts: ['pelvis', 'waist', 'torso', 'chest-cap', 'neck-skin', 'cranium', 'jaw', 'nose', 'mouth', 'ear-l', 'ear-r', 'eyes', 'brow-l', 'brow-r', 'scarf', 'scarf-tail', 'robe', 'belt',
        'shoulderL', 'upperArmL', 'foreArmL', 'sleeveL', 'handL', 'fingerL1', 'fingerL2', 'fingerL3', 'thumbL', 'shoulderR', 'upperArmR', 'foreArmR', 'sleeveR', 'handR', 'fingerR1', 'fingerR2', 'fingerR3', 'thumbR',
        'thighL', 'shinL', 'shoeL', 'toeL', 'thighR', 'shinR', 'shoeR', 'toeR'],
      expectedHairClumps: 7,
      hasBlindfold: false, hasCollar: false, hasScarf: true,
      expectedMarkings: ['marking-forehead', 'marking-nose', 'marking-cheek-l', 'marking-cheek-r', 'marking-torso', 'marking-arm-l', 'marking-thigh-r'],
    },
  });
}

export function addBlindfold(rig) {
  const { joints, parts } = rig;
  const mat = toon('#0b0b10');
  const band = new THREE.Mesh(torus(0.098, 0.016, 20), mat);
  band.name = 'blindfold';
  band.position.set(0, 0.02, 0.002);
  band.rotation.set(0.1, 0, 0.08);
  joints.head.add(band);
  parts.push(band);
  const front = new THREE.Mesh(box(0.115, 0.038, 0.014), mat);
  front.name = 'blindfold-front';
  front.position.set(0, 0.024, 0.102);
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
    // Resolve the base color: ShaderMaterial (custom toon+rim) stores it in
    // the uColor uniform; standard materials expose .color directly.
    let baseColor;
    if (o.material && o.material.color) {
      baseColor = o.material.color;
    } else if (o.material && o.material.uniforms && o.material.uniforms.uColor && o.material.uniforms.uColor.value) {
      baseColor = o.material.uniforms.uColor.value;
    } else {
      baseColor = new THREE.Color(0xffffff);
    }
    const key = baseColor.getHexString();
    let material = matIndex.get(key);
    if (material === undefined) {
      material = materials.length;
      matIndex.set(key, material);
      materials.push({
        name: 'mat-' + material,
        baseColorFactor: [baseColor.r, baseColor.g, baseColor.b, 1],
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
