// character_glb_test.mjs — GLB export → re-import round trip on the REAL
// blockout character assets (not synthetic data). Builds both rigs in Node
// (three core is renderer-free at build time), collects glTF data, exports,
// parses back, and compares geometry + bounds.
// Receipt: domain-zero/evidence/character-glb-receipt.json
import { buildGojo, buildSukuna, addBlindfold, collectGLBData } from '../characters.js';
import { exportGLB, parseGLB } from '../glb.js';
import { writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const outDir = join(here, '..', 'evidence');
mkdirSync(outDir, { recursive: true });

function bboxOfPositions(arr) {
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < arr.length; i += 3) {
    for (let c = 0; c < 3; c++) {
      const v = arr[i + c];
      if (v < min[c]) min[c] = v;
      if (v > max[c]) max[c] = v;
    }
  }
  return { min, max };
}

function roundTrip(ch) {
  const data = collectGLBData(ch.group);
  const glb = exportGLB(data);
  const back = parseGLB(glb);
  const checks = [];
  const pass = (name, ok, detail) => checks.push({ name, pass: ok, detail });

  pass('node count preserved', back.nodes.length === data.nodes.length, `${back.nodes.length} nodes`);
  pass('mesh count preserved', back.meshes.length === data.meshes.length, `${back.meshes.length} meshes`);
  pass('material count preserved', back.materials.length === data.materials.length, `${back.materials.length} materials`);

  let vertsOk = true, vertTotal = 0;
  back.meshes.forEach((m, i) => {
    const orig = data.meshes[i].primitives[0];
    const got = m.primitives[0];
    vertTotal += got.attributes.POSITION.length / 3;
    if (orig.attributes.POSITION.length !== got.attributes.POSITION.length) vertsOk = false;
    if (orig.indices.length !== got.indices.length) vertsOk = false;
  });
  pass('vertex + index counts preserved', vertsOk, `${vertTotal} vertices across ${back.meshes.length} meshes`);

  let bboxOk = true;
  let bboxDetail = '';
  back.meshes.forEach((m, i) => {
    const origBb = bboxOfPositions(data.meshes[i].primitives[0].attributes.POSITION);
    const gotBb = bboxOfPositions(m.primitives[0].attributes.POSITION);
    const close = (a, b) => Math.abs(a - b) < 1e-3;
    const same = close(origBb.min[0], gotBb.min[0]) && close(origBb.min[1], gotBb.min[1]) && close(origBb.min[2], gotBb.min[2])
      && close(origBb.max[0], gotBb.max[0]) && close(origBb.max[1], gotBb.max[1]) && close(origBb.max[2], gotBb.max[2]);
    if (!same) bboxOk = false;
    bboxDetail += `mesh${i} [${gotBb.min.map((v) => v.toFixed(2)).join(',')} – ${gotBb.max.map((v) => v.toFixed(2)).join(',')}] `;
  });
  pass('per-mesh bounding boxes preserved', bboxOk, bboxDetail.trim());

  return { checks, passed: checks.filter((c) => c.pass).length, total: checks.length };
}

const gojo = buildGojo();
addBlindfold(gojo);
const sukuna = buildSukuna();

const gojoRes = roundTrip(gojo);
const sukunaRes = roundTrip(sukuna);

const allChecks = [
  ...gojoRes.checks.map((c) => ({ ...c, name: `gojo: ${c.name}` })),
  ...sukunaRes.checks.map((c) => ({ ...c, name: `sukuna: ${c.name}` })),
];
const passed = allChecks.filter((c) => c.pass).length;
const receipt = {
  test: 'domain-zero character GLB round-trip (real blockout assets, node)',
  generated_at: new Date().toISOString(),
  characters: ['gojo', 'sukuna'],
  checks: allChecks,
  result: passed === allChecks.length ? 'PASS' : 'FAIL',
};
writeFileSync(join(outDir, 'character-glb-receipt.json'), JSON.stringify(receipt, null, 2) + '\n');
console.log(JSON.stringify(receipt, null, 2));
process.exit(passed === allChecks.length ? 0 : 1);
