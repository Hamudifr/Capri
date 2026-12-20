---
name: capri-visual-3d-pipeline
description: "2D/3D assets, rigs, animation, Blender glTF, anime toon shading, real-time web/mobile 3D."
license: own
metadata:
  cluster: design
  depth: workflow
  version: "2"
---
# capri-visual-3d-pipeline
Use when: 2D/3D assets, character models, rigs, animation, rendering, anime/toon shading, Blender, glTF/GLB, real-time web/mobile 3D.
Provenance: adopted 2026-12-19 from Hamudi's Notion "Capri — Visual Production & 3D Asset Pipeline" (435ac690-5d26-81bf-9c7a-c65d50a8c819, 158k chars — fetch sections, never whole). Own material, condensed.
Rules: frame deliverable type first (concept/model/rig/animation/render/scene/mobile asset — never substitute); record platform/camera/resolution/aspect/fps/perf budget/format/offline; acceptance criteria before tools (identity, silhouette, proportions, palette, materials, lighting, pose, readability); inspect prior state/versions/references, preserve working behavior; research official docs first; choose representation fitting visual language (full 3D only where shot requires); verify rendered result visually — source creation is not visual QA; state unverified rendering plainly. Image creation/art-direction routes through capri-image-creation first; thumbnail/marketing composition then capri-thumbnail-media; named character then capri-character-image.

## Anime 3D pipeline (2026-12-19)
Routes ranked: 1 procedural WebGL stylized bust (single-file offline), 2 VRoid→VRM1.0 (+Z forward)→Blender VRM addon cleanup→three-vrm MToon, 3 Blender sculpt→retopo→glTF/VRM, 4 image-to-3D reference only. three.js/three-vrm MIT, VRM addon MIT-or-GPL dual, glTF exporter Apache-2.0, VRoid content custom license per-file metadata check. MToon parameters: shadeColor/shift/toony, rim fresnel/lift, outline width mode world vs screen, matcap, emission. Post: bloom, GT tonemap, face SDF shadow, hair highlight bands. Verify turnaround renders before shipping; WebGL-unverified stated when CPU raster only.

## True-3D gate + route table (2026-12-19, Hamudi relief rejection)
Deliverable-type honesty: relief/parallax/displaced portrait = 2.5D, never "3D character" (Hamudi rejected Gojo relief 2026-12-19). If brief says rotatable/3D, geometry must survive profile view (see capri-3d-character V6 rotation QA).
Route decision: licensed VRM/glTF exists+license allows → three-vrm MToon (pixiv/three-vrm MIT https://github.com/pixiv/three-vrm/); no asset, quality matters → VRoid authoring or Blender sculpt→retopo→glTF (exporter Apache-2.0, check per-version); single-file/offline demo → procedural three.js (mrdoob/three.js MIT https://github.com/mrdoob/three.js/), stylized label; image-to-3D → reference/blockout only until retopo+license verified. Patterns adapted own words, no copied code.
Verification: turnaround renders front/3-4/profile/back inspected, perf budget (tris/draw calls/texture MB) stated, format+license metadata recorded per asset, WebGL-unverified stated when only CPU raster. Anti-rationalization: "exported GLB"→rendered it? "MIT library"→asset license is separate, read embedded VRM meta.
