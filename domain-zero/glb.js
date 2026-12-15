// glb.js — minimal glTF 2.0 GLB writer + parser.
// Pure ESM, zero dependencies, no WebGL: runs in Node and the browser alike.
// Implements the subset the DOMAIN ZERO runtime gate needs: nodes with
// transforms, indexed primitives, POSITION + NORMAL attributes, one PBR
// material per primitive — enough for a real export -> re-import round trip.

const JSON_CHUNK = 0x4e4f534a;
const BIN_CHUNK = 0x004e4942;
const MAGIC = 0x46546c67; // 'glTF'

const COMP_FLOAT = 5126;
const COMP_UINT16 = 5123;
const COMP_UINT32 = 5125;
const TARGET_ARRAY = 34962;
const TARGET_ELEMENT = 34963;

function typeComponents(type) {
  if (type === 'VEC3') return 3;
  if (type === 'VEC2') return 2;
  if (type === 'VEC4') return 4;
  return 1;
}

function align4(n) { return (n + 3) & ~3; }

// Export data shape (produced by collectGLBData in characters.js, or built
// directly by tests):
// {
//   nodes:    [{ name, mesh, position:[x,y,z], rotation:[x,y,z,w], scale:[x,y,z], children:[] }],
//   meshes:   [{ name, primitives: [{ attributes:{POSITION,NORMAL}, indices, material }] }],
//   materials:[{ name, baseColorFactor:[r,g,b,a], metallicFactor, roughnessFactor }]
// }
export function exportGLB(data) {
  const enc = new TextEncoder();
  const binParts = [];
  let binCursor = 0;
  const views = [];
  const accessors = [];

  function addView(array, target) {
    // GLB bufferViews must be 4-byte aligned
    const byteOffset = align4(binCursor);
    views.push({ buffer: 0, byteOffset, byteLength: array.byteLength, target });
    binParts.push(array);
    binCursor = byteOffset + array.byteLength;
    return views.length - 1;
  }

  function minMax(arr) {
    const min = [Infinity, Infinity, Infinity];
    const max = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < arr.length; i += 3) {
      for (let c = 0; c < 3; c++) {
        const v = arr[i + c];
        if (v < min[c]) min[c] = v;
        if (v > max[c]) max[c] = v;
      }
    }
    return [min, max];
  }

  function addAccessor(array, type, target, minmax) {
    const comps = typeComponents(type);
    let componentType;
    if (array instanceof Float32Array) componentType = COMP_FLOAT;
    else if (array instanceof Uint16Array) componentType = COMP_UINT16;
    else componentType = COMP_UINT32;
    const acc = {
      bufferView: addView(array, target),
      componentType,
      count: array.length / comps,
      type,
    };
    if (minmax) { acc.min = minmax[0]; acc.max = minmax[1]; }
    accessors.push(acc);
    return accessors.length - 1;
  }

  const gltf = {
    asset: { version: '2.0', generator: 'capri-domain-zero-glb/1.0' },
    scene: 0,
    scenes: [{ nodes: data.nodes.map((_, i) => i) }],
    nodes: [],
    meshes: [],
    materials: [],
    accessors,
    bufferViews: views,
  };

  data.materials.forEach((m) => {
    gltf.materials.push({
      name: m.name,
      pbrMetallicRoughness: {
        baseColorFactor: m.baseColorFactor,
        metallicFactor: m.metallicFactor === undefined ? 1 : m.metallicFactor,
        roughnessFactor: m.roughnessFactor === undefined ? 1 : m.roughnessFactor,
      },
    });
  });

  data.meshes.forEach((mesh) => {
    const prims = mesh.primitives.map((p) => {
      const attributes = {
        POSITION: addAccessor(p.attributes.POSITION, 'VEC3', TARGET_ARRAY, minMax(p.attributes.POSITION)),
      };
      if (p.attributes.NORMAL) {
        attributes.NORMAL = addAccessor(p.attributes.NORMAL, 'VEC3', TARGET_ARRAY);
      }
      const prim = { attributes, indices: addAccessor(p.indices, 'SCALAR', TARGET_ELEMENT) };
      if (p.material !== null && p.material !== undefined) prim.material = p.material;
      return prim;
    });
    gltf.meshes.push({ name: mesh.name, primitives: prims });
  });

  data.nodes.forEach((n) => {
    gltf.nodes.push({
      name: n.name,
      mesh: n.mesh,
      translation: n.position,
      rotation: n.rotation,
      scale: n.scale,
      children: n.children || [],
    });
  });

  const jsonBytes = enc.encode(JSON.stringify(gltf));
  const jsonPad = align4(jsonBytes.length) - jsonBytes.length;
  const binLen = align4(binCursor);
  const bin = new Uint8Array(binLen);
  let o = 0;
  for (const part of binParts) {
    // copy RAW bytes — Uint8Array.set(Float32Array) would convert values;
    // step the cursor with the same 4-byte alignment the views declare
    const raw = part instanceof Uint8Array ? part : new Uint8Array(part.buffer, part.byteOffset, part.byteLength);
    o = align4(o);
    bin.set(raw, o);
    o += part.byteLength;
  }

  const total = 12 + 8 + jsonBytes.length + jsonPad + 8 + binLen;
  const out = new ArrayBuffer(total);
  const dv = new DataView(out);
  dv.setUint32(0, MAGIC, true);
  dv.setUint32(4, 2, true);
  dv.setUint32(8, total, true);

  let off = 12;
  dv.setUint32(off, jsonBytes.length + jsonPad, true);
  dv.setUint32(off + 4, JSON_CHUNK, true);
  new Uint8Array(out, off + 8, jsonBytes.length).set(jsonBytes);
  for (let i = 0; i < jsonPad; i++) new Uint8Array(out, off + 8 + jsonBytes.length + i)[0] = 0x20;
  off += 8 + jsonBytes.length + jsonPad;

  dv.setUint32(off, binLen, true);
  dv.setUint32(off + 4, BIN_CHUNK, true);
  new Uint8Array(out, off + 8, binLen).set(bin);
  return out;
}

// parseGLB(ArrayBuffer) -> the same shape exportGLB accepts.
export function parseGLB(arrayBuffer) {
  const dv = new DataView(arrayBuffer);
  if (dv.getUint32(0, true) !== MAGIC) throw new Error('not a GLB file (bad magic)');
  const version = dv.getUint32(4, true);
  if (version !== 2) throw new Error('unsupported GLB version ' + version);
  const length = dv.getUint32(8, true);

  let off = 12;
  let json = null;
  let bin = null;
  while (off + 8 <= length) {
    const clen = dv.getUint32(off, true);
    const ctype = dv.getUint32(off + 4, true);
    const data = arrayBuffer.slice(off + 8, off + 8 + clen);
    if (ctype === JSON_CHUNK) json = JSON.parse(new TextDecoder().decode(data));
    else if (ctype === BIN_CHUNK) bin = data;
    off += 8 + clen;
  }
  if (!json || !bin) throw new Error('GLB missing JSON or BIN chunk');

  function readAccessor(acc) {
    const view = json.bufferViews[acc.bufferView];
    const u8 = new Uint8Array(bin, view.byteOffset, view.byteLength);
    const comps = typeComponents(acc.type);
    const count = acc.count * comps;
    let arr;
    if (acc.componentType === COMP_FLOAT) arr = new Float32Array(u8.buffer, u8.byteOffset, count);
    else if (acc.componentType === COMP_UINT16) arr = new Uint16Array(u8.buffer, u8.byteOffset, count);
    else arr = new Uint32Array(u8.buffer, u8.byteOffset, count);
    return arr.slice(0, count);
  }

  const materials = json.materials.map((m) => ({
    name: m.name,
    baseColorFactor: m.pbrMetallicRoughness.baseColorFactor,
    metallicFactor: m.pbrMetallicRoughness.metallicFactor,
    roughnessFactor: m.pbrMetallicRoughness.roughnessFactor,
  }));

  const meshes = json.meshes.map((m) => ({
    name: m.name,
    primitives: m.primitives.map((p) => ({
      attributes: {
        POSITION: readAccessor(json.accessors[p.attributes.POSITION]),
        ...(p.attributes.NORMAL ? { NORMAL: readAccessor(json.accessors[p.attributes.NORMAL]) } : {}),
      },
      indices: readAccessor(json.accessors[p.indices]),
      material: p.material === undefined ? null : p.material,
    })),
  }));

  const nodes = json.nodes.map((n) => ({
    name: n.name,
    mesh: n.mesh,
    position: n.translation,
    rotation: n.rotation,
    scale: n.scale,
    children: n.children || [],
  }));

  return { nodes, meshes, materials };
}
