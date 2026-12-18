// glb_roundtrip_test.mjs — executed evidence for the DOMAIN ZERO runtime gate.
// Runs the GLB 2.0 export -> re-import round trip in Node (no browser):
// writes two primitives with transforms + materials, exports to GLB,
// parses it back, and compares geometry / transforms / materials.
// Receipt: domain-zero/evidence/glb-roundtrip-receipt.json
import { exportGLB, parseGLB } from '../glb.js';
import { writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const outDir = join(here, '..', 'evidence');
mkdirSync(outDir, { recursive: true });

// Two triangles (a quad), slightly different sizes and transforms.
const pos1 = new Float32Array([-0.5, 0, 0, 0.5, 0, 0, 0, 0, 0.6]);
const nor1 = new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0]);
const idx1 = new Uint16Array([0, 1, 2]);
const pos2 = new Float32Array([0, 0, 0, 0.4, 0, 0, 0, 0.5, 0]);
const nor2 = new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1]);
const idx2 = new Uint16Array([0, 1, 2]);

const data = {
  nodes: [
    { name: 'tri-a', mesh: 0, position: [1.5, 0, 0], rotation: [0, 0, 0, 1], scale: [1, 1, 1], children: [] },
    { name: 'tri-b', mesh: 1, position: [-1.5, 0.25, 0.5], rotation: [0, 0, 0.3826834324, 0.9238795325], scale: [2, 1, 1], children: [] },
  ],
  meshes: [
    { name: 'mesh-a', primitives: [{ attributes: { POSITION: pos1, NORMAL: nor1 }, indices: idx1, material: 0 }] },
    { name: 'mesh-b', primitives: [{ attributes: { POSITION: pos2, NORMAL: nor2 }, indices: idx2, material: 1 }] },
  ],
  materials: [
    { name: 'mat-blue', baseColorFactor: [0.2, 0.4, 0.9, 1], metallicFactor: 0, roughnessFactor: 0.8 },
    { name: 'mat-red', baseColorFactor: [0.9, 0.2, 0.2, 1], metallicFactor: 0.1, roughnessFactor: 0.5 },
  ],
};

const glb = exportGLB(data);
const back = parseGLB(glb);

function close(a, b, eps = 1e-4) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > eps) return false;
  return true;
}

const checks = [];
function check(name, pass, detail) { checks.push({ name, pass, detail }); }

check('GLB magic + version', (() => {
  const dv = new DataView(glb);
  return dv.getUint32(0, true) === 0x46546c67 && dv.getUint32(4, true) === 2;
})(), 'header validated on parse');
check('node count preserved', back.nodes.length === data.nodes.length, `${back.nodes.length} nodes`);
check('mesh count preserved', back.meshes.length === data.meshes.length, `${back.meshes.length} meshes`);
check('material count preserved', back.materials.length === data.materials.length, `${back.materials.length} materials`);

let positionsOk = true, normalsOk = true, indicesOk = true;
back.meshes.forEach((mesh, mi) => {
  const orig = data.meshes[mi].primitives[0];
  const got = mesh.primitives[0];
  if (!close(orig.attributes.POSITION, got.attributes.POSITION)) positionsOk = false;
  if (!close(orig.attributes.NORMAL, got.attributes.NORMAL)) normalsOk = false;
  if (!close(orig.indices, got.indices, 0)) indicesOk = false;
});
check('POSITION attributes round-trip', positionsOk, 'float32 vertex data identical');
check('NORMAL attributes round-trip', normalsOk, 'float32 normal data identical');
check('index buffer round-trip', indicesOk, 'uint16 indices identical');

let transformsOk = true;
back.nodes.forEach((n, i) => {
  const o = data.nodes[i];
  if (!close(o.position, n.position, 1e-5)) transformsOk = false;
  if (!close(o.rotation, n.rotation, 1e-5)) transformsOk = false;
  if (!close(o.scale, n.scale, 1e-5)) transformsOk = false;
});
check('node transforms round-trip', transformsOk, 'translation / quaternion / scale identical');

let materialsOk = true;
back.materials.forEach((m, i) => {
  const o = data.materials[i];
  if (!close(o.baseColorFactor, m.baseColorFactor, 1e-5)) materialsOk = false;
});
check('material base colors round-trip', materialsOk, 'PBR baseColorFactor identical');

const passed = checks.filter((c) => c.pass).length;
const receipt = {
  test: 'domain-zero glb round-trip (node, no browser)',
  generated_at: new Date().toISOString(),
  glb_bytes: glb.byteLength,
  checks,
  result: passed === checks.length ? 'PASS' : 'FAIL',
};
writeFileSync(join(outDir, 'glb-roundtrip-receipt.json'), JSON.stringify(receipt, null, 2) + '\n');
console.log(JSON.stringify(receipt, null, 2));
process.exit(passed === checks.length ? 0 : 1);
