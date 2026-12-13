// characters.js — procedural BLOCKOUT hero characters for the DOMAIN ZERO
// harness (spec §8): disposable blockout/reference geometry ONLY. Primitive
// geometry, no sculpted/authored hero assets, no fidelity claim. The gates
// measure what the blockouts actually are and report honestly.
//
// v2 (look rebuild, driven by owner visual review): the v1 build was flat
// boxes with hidden eyes — it did not read as the characters. v2 builds a
// real face (rounded cranium + jaw + nose + mouth + VISIBLE eyes with
// sclera/iris/pupil/highlight), refined hair masses that read as Gojo's
// spiky white hair and Sukuna's swept pink hair, defined shoulders/waist,
// and iconic clothing (Gojo's standing high collar, Sukuna's gray robe +
// scarf). Still blockout primitives — no fidelity claim, gates stay honest.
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
const sphere = (r, seg = 12) => new THREE.SphereGeometry(r, seg, seg);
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

  // --- body ------------------------------------------------------------------
  addPart(hips, 'pelvis', box(dims.torsoW * 0.95, 0.16, dims.torsoD * 0.95), cloth2, [0, -0.04, 0]);
  // waist taper: narrower block under the torso for a human silhouette
  addPart(spine, 'waist', box(dims.torsoW * 0.78, 0.10, dims.torsoD * 0.82), cloth2, [0, -0.02, 0]);
  addPart(spine, 'torso', box(dims.torsoW, dims.spineLen - 0.06, dims.torsoD), cloth, [0, 0.05, 0]);
  addPart(chest, 'neck-skin', cyl(0.045, 0.05, 0.12, 10), skin, [0, 0.02, 0]);

  // --- face: rounded cranium + jaw + nose + mouth + VISIBLE eyes ----------
  // Cranium is a scaled sphere so the head reads as a head, not a box.
  addPart(head, 'cranium', sphere(dims.headW * 0.55, 14), skin, [0, dims.headH * 0.26, 0]);
  // jaw: a tapered box under the front of the cranium
  addPart(head, 'jaw', box(dims.headW * 0.48, dims.headH * 0.28, dims.headD * 0.52), skin, [0, -dims.headH * 0.08, 0.012]);
  // nose: small protruding cone
  addPart(head, 'nose', cone(0.022, 0.05, 6), skin, [0, dims.headH * 0.0, dims.headD * 0.52], [Math.PI, 0, 0]);
  // mouth: thin dark line
  addPart(head, 'mouth', box(0.05, 0.012, 0.01), dark, [0, -dims.headH * 0.10, dims.headD * 0.50]);

  // eyes — VISIBLE by default (owner: "see have eyes"). White sclera, colored
  // iris, dark pupil, white highlight. Anime-style large eyes for readability.
  const eyes = new THREE.Group();
  eyes.name = 'eyes';
  eyes.visible = true;
  const eyeY = dims.headH * 0.10;
  const eyeZ = dims.headD * 0.49;
  [[dims.headW * 0.20, 1], [-dims.headW * 0.20, -1]].forEach(([x, s]) => {
    const eye = new THREE.Group();
    eye.position.set(x, eyeY, eyeZ);
    // sclera (white)
    const sclera = new THREE.Mesh(box(0.05, 0.062, 0.02), toon(0.96, 0.96, 0.96));
    eye.add(sclera);
    // iris (character color)
    const iris = new THREE.Mesh(cyl(0.017, 0.017, 0.012, 12), toon(spec.iris));
    iris.position.set(0, 0, 0.012);
    eye.add(iris);
    // pupil (dark)
    const pupil = new THREE.Mesh(cyl(0.008, 0.008, 0.014, 10), toon(0x0a0a12));
    pupil.position.set(0, 0, 0.018);
    eye.add(pupil);
    // highlight (white dot)
    const hl = new THREE.Mesh(sphere(0.006, 8), toon(0xffffff));
    hl.position.set(0.006 * s, 0.012, 0.022);
    eye.add(hl);
    // upper eyelid line (dark) for anime read
    const lid = new THREE.Mesh(box(0.054, 0.014, 0.02), toon(P.dark));
    lid.position.set(0, 0.034, 0.004);
    eye.add(lid);
    eyes.add(eye);
  });
  head.add(eyes);
  parts.push(eyes);

  // eyebrows (Sukuna; Gojo's are under the blindfold but kept for form)
  addPart(head, 'brow-l', box(0.05, 0.014, 0.01), hair, [dims.headW * 0.20, eyeY + 0.048, eyeZ + 0.002]);
  addPart(head, 'brow-r', box(0.05, 0.014, 0.01), hair, [-dims.headW * 0.20, eyeY + 0.048, eyeZ + 0.002]);

  if (spec.features.collar) {
    // Gojo: black high-collar uniform — the STANDING collar is the iconic read
    addPart(chest, 'collar', cyl(0.112, 0.09, 0.14, 12), dark, [0, 0.20, 0]);
    addPart(chest, 'collar-flip-l', box(0.055, 0.13, 0.008), dark, [0.062, 0.265, 0.016], [0.25, 0, 0.6]);
    addPart(chest, 'collar-flip-r', box(0.055, 0.13, 0.008), dark, [-0.062, 0.265, 0.016], [0.25, 0, -0.6]);
    // coat front panels (open coat look)
    addPart(chest, 'coat-l', box(0.07, 0.30, 0.02), dark, [0.10, -0.06, 0.075], [0.1, 0, 0.2]);
    addPart(chest, 'coat-r', box(0.07, 0.30, 0.02), dark, [-0.10, -0.06, 0.075], [0.1, 0, -0.2]);
  }
  if (spec.features.scarf) {
    // Sukuna: black scarf (spec §3)
    addPart(chest, 'scarf', torus(0.10, 0.022), dark, [0, 0.215, 0], [0.22, 0, 0.12]);
    addPart(chest, 'scarf-tail', box(0.038, 0.22, 0.055), dark, [0.035, 0.105, -0.06], [0.35, 0, 0.25]);
  }

  // --- arms ------------------------------------------------------------------
  const armMatL = spec.features.sleevedFore ? [cloth, cloth] : [skin, cloth];
  [[ 'L', joints.shoulderL, joints.elbowL, joints.handL, 1], ['R', joints.shoulderR, joints.elbowR, joints.handR, -1]].forEach(([side, sh, el, hd, s]) => {
    // shoulder cap for a human read
    addPart(sh, `shoulder${side}`, sphere(0.062, 10), armMatL[0], [0, -0.02, 0]);
    addPart(sh, `upperArm${side}`, cyl(0.05, 0.044, dims.upperArm), armMatL[0], [0, -0.05, 0]);
    addPart(el, `foreArm${side}`, cyl(0.042, 0.036, dims.foreArm), armMatL[1], [0, -0.02, 0]);
    // hand with a simple thumb/fingers block
    addPart(hd, `hand${side}`, box(0.052, 0.07, 0.028), skin, [0, -0.025, 0]);
    addPart(hd, `thumb${side}`, box(0.014, 0.04, 0.024), skin, [0.03 * s, -0.03, 0.01]);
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
    addPart(ankle, `toe${side}`, box(0.08, 0.02, 0.05), dark, [0, -0.035, 0.085]);
  });

  // --- hair: base shell + designed clumps (spec §3: readable clumps, not random spikes) ----
  addPart(head, 'hair-base', box(dims.headW * 1.12, 0.07, dims.headD * 1.12), hair, [0, dims.headH * 0.46, -0.005]);
  spec.hairClumps.forEach((c, i) => {
    addPart(head, `hair-c${i}`, cone(c.r, c.h, 7), hair, c.pos, c.rot);
  });

  // --- Sukuna canonical black markings (mapped reference positions, spec §3) --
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
  headW: 0.16, headH: 0.22, headD: 0.15,
};
const SUKUNA_DIM = {
  hipY: 0.88, spineLen: 0.26, shoulderW: 0.17, upperArm: 0.27, foreArm: 0.25,
  hipW: 0.09, thigh: 0.44, shin: 0.40, torsoW: 0.30, torsoD: 0.19,
  headW: 0.155, headH: 0.21, headD: 0.145,
};

export function buildGojo() {
  return createRig({
    dims: GOJO_DIM,
    palette: { skin: '#e8c9b8', hair: '#e8e4dc', cloth: '#16161c', cloth2: '#1c1c24', dark: '#0d0d12', accent: '#1d4ed8', marking: '#0d0d12', iris: '#2f5fd0' },
    features: { collar: true, scarf: false, sleevedFore: false },
    iris: '#2f5fd0',
    // Gojo: tall sharp spiky white hair — clumps angled outward and back
    hairClumps: [
      { pos: [0, 0.245, 0.075], rot: [0.5, 0, 0], r: 0.038, h: 0.15 },
      { pos: [0.06, 0.225, 0.07], rot: [0.75, 0.35, 0.3], r: 0.034, h: 0.13 },
      { pos: [-0.06, 0.225, 0.07], rot: [0.75, -0.35, -0.3], r: 0.034, h: 0.13 },
      { pos: [0, 0.285, 0.02], rot: [0.05, 0, 0], r: 0.042, h: 0.14 },
      { pos: [0.09, 0.20, 0.03], rot: [0.85, 0.95, 0.5], r: 0.033, h: 0.11 },
      { pos: [-0.09, 0.20, 0.03], rot: [0.85, -0.95, -0.5], r: 0.033, h: 0.11 },
      { pos: [0.065, 0.215, -0.075], rot: [0.5, 1.4, 0.35], r: 0.036, h: 0.12 },
      { pos: [-0.065, 0.215, -0.075], rot: [0.5, -1.4, -0.35], r: 0.036, h: 0.12 },
      { pos: [0, 0.21, -0.095], rot: [0.25, 0, 0], r: 0.048, h: 0.11 },
      { pos: [0.11, 0.16, -0.05], rot: [0.6, 1.7, 0.6], r: 0.032, h: 0.09 },
      { pos: [-0.11, 0.16, -0.05], rot: [0.6, -1.7, -0.6], r: 0.032, h: 0.09 },
      { pos: [0, 0.27, -0.03], rot: [0.9, 0, 0], r: 0.034, h: 0.10 },
    ],
    markings: [],
    meta: {
      name: 'gojo',
      label: 'Satoru Gojo — adult, blindfolded, black high-collar uniform',
      form: 'season-1 official form (locked interpretation, spec §2)',
      expectedParts: ['pelvis', 'torso', 'waist', 'neck-skin', 'cranium', 'jaw', 'nose', 'mouth', 'eyes', 'brow-l', 'brow-r', 'blindfold', 'blindfold-front', 'collar', 'collar-flip-l', 'collar-flip-r', 'coat-l', 'coat-r',
        'shoulderL', 'upperArmL', 'foreArmL', 'handL', 'thumbL', 'shoulderR', 'upperArmR', 'foreArmR', 'handR', 'thumbR',
        'thighL', 'shinL', 'shoeL', 'toeL', 'thighR', 'shinR', 'shoeR', 'toeR'],
      expectedHairClumps: 12,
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
    palette: { skin: '#e6c6b4', hair: '#e07a92', cloth: '#454a55', cloth2: '#3a3f48', dark: '#101015', accent: '#8a2030', marking: '#0c0c10', iris: '#8a1a2a' },
    features: { collar: false, scarf: true, sleevedFore: true },
    iris: '#8a1a2a',
    // Sukuna: pink hair swept back with forward side strands
    hairClumps: [
      { pos: [0, 0.235, 0.078], rot: [0.45, 0, 0], r: 0.037, h: 0.13 },
      { pos: [0.055, 0.215, 0.074], rot: [0.7, 0.4, 0.25], r: 0.033, h: 0.11 },
      { pos: [-0.055, 0.215, 0.074], rot: [0.7, -0.4, -0.25], r: 0.033, h: 0.11 },
      { pos: [0.09, 0.185, 0.04], rot: [0.85, 1.05, 0.55], r: 0.031, h: 0.10 },
      { pos: [-0.09, 0.185, 0.04], rot: [0.85, -1.05, -0.55], r: 0.031, h: 0.10 },
      { pos: [0, 0.20, -0.09], rot: [0.2, 0, 0], r: 0.044, h: 0.10 },
      { pos: [0.08, 0.18, -0.06], rot: [0.55, 1.5, 0.4], r: 0.031, h: 0.09 },
      { pos: [-0.08, 0.18, -0.06], rot: [0.55, -1.5, -0.4], r: 0.031, h: 0.09 },
      { pos: [0.105, 0.145, 0.02], rot: [0.7, 1.8, 0.6], r: 0.03, h: 0.085 },
      { pos: [-0.105, 0.145, 0.02], rot: [0.7, -1.8, -0.6], r: 0.03, h: 0.085 },
      { pos: [0, 0.255, -0.02], rot: [0.9, 0, 0], r: 0.034, h: 0.09 },
    ],
    markings: [
      { name: 'marking-forehead', joint: 'head', w: 0.10, h: 0.016, d: 0.01, pos: [0, 0.115, 0.072], rot: [0.1, 0, 0] },
      { name: 'marking-nose', joint: 'head', w: 0.012, h: 0.05, d: 0.01, pos: [0, 0.05, 0.073] },
      { name: 'marking-cheek-l', joint: 'head', w: 0.03, h: 0.012, d: 0.01, pos: [0.048, 0.03, 0.072], rot: [0, 0, 0.3] },
      { name: 'marking-cheek-r', joint: 'head', w: 0.03, h: 0.012, d: 0.01, pos: [-0.048, 0.03, 0.072], rot: [0, 0, -0.3] },
      { name: 'marking-torso', joint: 'chest', w: 0.026, h: 0.11, d: 0.012, pos: [0.02, 0.02, 0.101], rot: [0, 0, 0.45] },
      { name: 'marking-arm-l', joint: 'elbowL', w: 0.02, h: 0.10, d: 0.022, pos: [0, -0.02, 0.05] },
      { name: 'marking-thigh-r', joint: 'kneeR', w: 0.02, h: 0.14, d: 0.022, pos: [0, -0.02, 0.062] },
    ],
    meta: {
      name: 'sukuna',
      label: 'Ryomen Sukuna — Yuji vessel, season-1 official character design',
      form: 'season-1 official form (locked interpretation, spec §2)',
      expectedParts: ['pelvis', 'torso', 'waist', 'neck-skin', 'cranium', 'jaw', 'nose', 'mouth', 'eyes', 'brow-l', 'brow-r', 'scarf', 'scarf-tail',
        'shoulderL', 'upperArmL', 'foreArmL', 'handL', 'thumbL', 'shoulderR', 'upperArmR', 'foreArmR', 'handR', 'thumbR',
        'thighL', 'shinL', 'shoeL', 'toeL', 'thighR', 'shinR', 'shoeR', 'toeR'],
      expectedHairClumps: 11,
      hasBlindfold: false,
      hasCollar: false,
      hasScarf: true,
      expectedMarkings: ['marking-forehead', 'marking-nose', 'marking-cheek-l', 'marking-cheek-r', 'marking-torso', 'marking-arm-l', 'marking-thigh-r'],
    },
  });
}

// Add the Gojo blindfold (kept out of createRig so the toggle is explicit).
export function addBlindfold(rig) {
  const { joints, parts } = rig;
  const mat = toon('#0b0b10');
  const band = new THREE.Mesh(torus(0.082, 0.018, 16), mat);
  band.name = 'blindfold';
  band.position.set(0, 0.02, 0.008);
  band.rotation.set(0.18, Math.PI / 2, 0.10);
  joints.head.add(band);
  parts.push(band);
  const front = new THREE.Mesh(box(0.11, 0.036, 0.014), mat);
  front.name = 'blindfold-front';
  front.position.set(0, 0.022, 0.074);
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
