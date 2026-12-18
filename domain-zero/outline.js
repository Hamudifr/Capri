// outline.js — inverse-hull silhouette outline for the DOMAIN ZERO harness.
// Technique (per three.js shader research): duplicate each mesh, push vertices
// out along their normals, render back-faces only in a dark color. The hull is
// parented to the same rig so it deforms with the animation instead of
// staying in the bind pose. This does the heavy lifting of the cel look on
// low-poly geometry — the toon ramp provides the banding, the outline provides
// the silhouette readability.
import * as THREE from './vendor/three.module.js';

const outlineMat = new THREE.MeshBasicMaterial({
  color: 0x08080c,
  side: THREE.BackSide,
  polygonOffset: true,
  polygonOffsetFactor: 1.2,
  polygonOffsetUnits: 1,
});

// createOutlineHull builds a back-face inverted-hull group from a character rig.
// It clones every mesh's geometry, expands along normals, and attaches each
// clone to the same parent as the original so it follows the skeleton.
// Returns { group, meshes } — meshes are parented to the rig joints (for
// correct deformation); the group is a handle for lifecycle management.
export function createOutlineHull(rig) {
  const hull = new THREE.Group();
  hull.name = 'outline-hull';
  const meshes = [];
  const expand = 0.022; // distance the outline sits outside the surface

  rig.group.traverse((o) => {
    if (!o.isMesh || !o.geometry) return;
    const geo = o.geometry.clone();
    if (!geo.attributes.normal) {
      geo.computeVertexNormals();
    }
    const pos = geo.attributes.position;
    const nor = geo.attributes.normal;
    const v = new THREE.Vector3();
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(nor, i);
      pos.setXYZ(
        i,
        pos.getX(i) + v.x * expand,
        pos.getY(i) + v.y * expand,
        pos.getZ(i) + v.z * expand
      );
    }
    geo.computeBoundingSphere();
    const mesh = new THREE.Mesh(geo, outlineMat);
    mesh.name = 'outline-' + (o.name || 'mesh');
    mesh.position.copy(o.position);
    mesh.rotation.copy(o.rotation);
    mesh.scale.copy(o.scale);
    // parent the outline clone to the SAME parent as the original so it
    // shares the skeleton transform and deforms identically
    if (o.parent) {
      o.parent.add(mesh);
    } else {
      hull.add(mesh);
    }
    meshes.push(mesh);
  });

  return { group: hull, meshes };
}

// disposeOutlineHull frees the cloned geometries
export function disposeOutlineHull(hull) {
  hull.traverse((o) => {
    if (o.isMesh && o.geometry) o.geometry.dispose();
  });
}
