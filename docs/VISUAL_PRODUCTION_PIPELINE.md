# Visual Production Pipeline: Character Assets, Anime Rendering, and Web 3D

**Status:** Research baseline plus verified remote Blender smoke/rigging pipeline; no production character implementation or physical Android-device test.
**Reviewed:** 2026-12-13
**Cost constraint:** Prefer Blender and open-source/free tooling. No paid course, asset marketplace, subscription, or paid API is required by this plan.

## Golden rule

Research the craft, inspect production references and source code, plan the pipeline, then build. A primitive blockout is not a finished character. Source-code review is not visual QA.

## 1. Character asset pipeline

Use this order for a stylized/anime character intended for realtime use:

1. **Reference and design brief:** front/side/three-quarter views, silhouette, proportions, costume layers, facial landmarks, hair clumps, palette, and target camera distance. Lock a coherent design before detailed modelling.
2. **Blockout:** establish head/body proportions, major masses, pose, and silhouette with simple geometry. Evaluate front, side, three-quarter, and thumbnail views.
3. **Sculpt/model:** establish facial planes, hair mass/clumps, clothing forms, hands, shoes, and silhouette breaks. Avoid tiny details that do not survive the target camera distance.
4. **Retopology:** create clean, deformation-friendly topology, especially around eyes, mouth, shoulders, elbows, hips, knees, and fingers. Keep quad flow and topology density appropriate to deformation and silhouette.
5. **UVs and texture:** plan seams with topology, minimize stretching, maintain texel density, and allocate resolution by camera visibility. Bake high-resolution sculpt detail where needed.
6. **Materials and look development:** separate skin, hair, cloth, eyes, metal/accessories. Define shadow bands, highlights, rim response, outline behavior, and color management.
7. **Rig and deformation:** create a control rig, paint weights, test extreme poses, and use corrective shape keys where joint or facial deformation breaks.
8. **Animation:** author named actions (idle, anticipation, attack, impact, recovery, domain expansion), facial shape keys, and clear timing. Test silhouettes and deformation in motion, not only in a hero pose.
9. **Lighting and rendering:** build a controlled key/fill/rim setup, camera language, background depth, compositing and restrained post effects.
10. **Export and integration:** export GLB, re-import it into a clean test scene, validate textures, skeleton, animation clips, scale, transforms, materials, and bounds before using it in the application.

## 2. Blender findings

- Blender Studio's public Modeling pipeline page describes production-ready modelling as a handoff based on an approved concept and deformation tests; topology and UVs must support downstream shading, texturing, rigging and animation.
- Blender Studio's Rigging guide describes procedural control-rig generation, manual weight painting, and corrective shape keys. The rig must be tailored to the animation needs.
- Blender Studio's Toon Character Workflow outlines concept art → modelling → rigging → toon shading/outline → animation → rendering.
- The full Stylized Character Workflow training course is paywalled. Do not treat it as a free resource or recommend a paid subscription under the current cost constraint. Use the public pipeline documentation and free official manual instead.

## 3. GLB/glTF handoff constraints

Official Blender glTF documentation confirms support for meshes, materials, textures, cameras, punctual lights, and animation including keyframes, shape keys and skinning. GLB packages geometry and textures in one binary file.

Important constraints:
- Curves and other non-mesh Blender data must be converted to meshes before export.
- glTF animation supports object transforms, pose bones and shape-key values.
- Physics, light animation and material-property animation are not exported as ordinary glTF animation. Implement runtime VFX/material animation in the target engine instead.
- Put intended multiple actions on active/stashed NLA tracks and name tracks clearly.
- Always re-import and test the GLB in the target runtime; a successful export dialog is not proof of correct playback.

## 4. Realtime anime rendering research

### Candidate: xymeow/three-anime-style
- Repository: https://github.com/xymeow/three-anime-style
- Playground: https://xymeow.github.io/three-anime-style/
- Inspected files: README.md, package.json, src/material.ts, src/pass.ts, src/index.ts.
- Observed package version 0.4.3, MIT license, Three.js peer dependency ~0.186.0, Node >=20.19 for development.
- applyInk(root) adapts supported existing materials to three-tone MeshToonMaterial while retaining the application's geometry, textures and animation ownership.
- InkPass adds screen-space outlines and optional grain/acrylic effects through a postprocessing pass.
- The source explicitly skips unsupported cases including geometry without normals, custom shader materials, transmissive/blended transparency and unsupported material types. Check skipped; never assume all imported assets render identically.
- This is a promising experimental candidate, not an automatically approved production dependency. It is a young project with low observed adoption at review time. Pin the version, run its tests, inspect mobile/browser behavior, compare source vs output, and verify disposal/resize paths before adoption.
- Compatibility warning: the prior Gojo prototype used Three.js 0.160.0. This library requires Three.js 0.186.x, so it cannot be dropped into that prototype unchanged. Upgrade the app coherently or isolate the renderer experiment.

### Additional study reference: Gartchen/Blender_ZZZToonShading
- Repository: https://github.com/Gartchen/Blender_ZZZToonShading
- Observed GPL-3.0-or-later. It demonstrates advanced EEVEE toon materials, face lightmaps, hair/eye layering, outlines, rim light, bloom, and viewport-vs-reference rendering modes.
- Use as a study reference only unless its GPL obligations and required input asset rights are reviewed. Its game-specific character assets are not included and should not be assumed redistributable.

## 5. Three.js integration architecture

Recommended separation:
- **Asset layer:** GLB character, textures, skeleton, named animation clips.
- **Character runtime:** GLTFLoader, AnimationMixer/AnimationAction, state machine, root-motion policy, hit reactions and facial shape-key control.
- **Rendering layer:** Three.js renderer, camera, lights, tone mapping, anime material adapter, optional outline/postprocessing pass.
- **Effects layer:** independently timed VFX for blue/red techniques, particles, trails, impact rings, distortion and domain barriers. Do not rely on GLB to animate renderer-only material/light/physics properties.
- **Presentation layer:** responsive HUD, camera choreography, accessibility/reduced motion, loading/error states.
- **QA layer:** asset validation, browser console, animation clip checks, responsive layout, device/GPU tests, frame-time and memory budget, visual comparison captures.

Keep effects restrained. Character silhouette, face readability, pose, timing, composition and lighting must work before adding bloom, grain or particles.

## 6. Gojo vs Sukuna rebuild gates

Do not start a substantial rebuild until these are resolved:
- Target experience defined (interactive duel, cinematic short, or both).
- Asset provenance/licence decided; do not scrape or redistribute copyrighted character models.
- Character visual references and camera framing approved.
- Real model/rig/animation assets selected or produced.
- Browser/runtime and Three.js version pinned.
- Mobile performance budget and fallback plan defined.
- Storyboard for anticipation → technique activation → clash → impact → recovery.
- Acceptance criteria include actual browser rendering, inspected screenshots, functional interactions, console cleanliness, and mobile testing.

## Sources reviewed

- Blender Studio, Modeling pipeline: https://studio.blender.org/tools/pipeline-overview/asset-creation/modeling
- Blender Studio, Rigging: https://studio.blender.org/tools/artist-guide/asset-creation/rigging
- Blender Studio, Toon Character Workflow (course page; paywalled training): https://studio.blender.org/training/toon-character-workflow/
- Blender Studio, Stylized Character Workflow (course page; paywalled training): https://studio.blender.org/training/stylized-character-workflow/
- Blender Manual, glTF 2.0: https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html
- Three.js AnimationMixer API: https://threejs.org/docs/#api/en/animation/AnimationMixer
- Three.js anime rendering candidate: https://github.com/xymeow/three-anime-style
- Blender EEVEE toon reference: https://github.com/Gartchen/Blender_ZZZToonShading

**Original research-baseline boundary:** the initial research note did not build a Blender scene, install a library, render a model, or perform browser/device performance testing. Subsequent runtime verification is recorded below.


## 7. Verified headless Blender runtime — 2026-12-13

### Runtime and pipeline

- Added `.github/workflows/visual-production-runtime-smoke.yml` and `tools/visual_production_runtime_smoke.py` in draft PR [#331](https://github.com/Hamudifr/Capri/pull/331).
- The workflow downloads the official Blender **5.2.5 LTS** Linux archive, verifies its SHA-256 against Blender's official checksum manifest, installs the headless EGL/Mesa runtime libraries on Ubuntu 24.04, and runs Blender in background mode.
- This provides a reproducible remote authoring/rendering runner without installing Blender in the current ChatGPT container. It does not create a persistent interactive desktop session.

### Smoke-test evidence

The fixture is deliberately technical, not a character model:

- Builds a three-ring 12-vertex mesh, a two-bone armature, vertex weights and a keyed upper-bone rotation.
- Exports GLB, parses its binary header and JSON chunk, and checks for mesh, skin, animation, a rotation channel and the authored blue Principled material.
- Re-imports the GLB, distinguishes the imported geometry from the helper mesh used as a bone custom shape, checks the armature/action/material, then renders both the source scene and the imported result.
- **Verified run:** GitHub Actions run `49094600192`; artifact `16667609545`. The artifact was downloaded and inspected. Report: Blender 5.2.5 LTS; 1 glTF mesh, 1 skin, 1 animation, 1 material and 1 rotation channel; the imported rig restored its geometry mesh, armature and action; the material colour survived the round-trip; both PNG renders exist.
- Debugging corrections were made and preserved: missing `libEGL.so.1` was fixed by installing `libegl1`, `libegl-mesa0` and `libgl1-mesa-dri`; artifact output was moved out of a hidden directory; imported bone-control helper geometry was separated from the actual GLB mesh; the Principled BSDF colour was made explicit and validated.

**What this proves:** Blender 5.2.5 can run headlessly in the remote runner, create a skinned/animated fixture, export/import GLB and render the round-trip. It does **not** prove professional character quality, browser/device performance, or a finished Gojo/Sukuna asset.

### Free character-base asset route

- The [official Blender Demo Files page](https://www.blender.org/download/demo-files/) lists **Human Base Meshes v1.4.1** by Blender Studio and community contributors as a 49 MB **CC0** bundle requiring Blender 4.2 LTS or newer.
- Official bundle index: https://download.blender.org/demo/asset-bundles/human-base-meshes/
- Direct official mirror: https://mirror.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip
- **Audit passed:** GitHub Actions run [49096420720](https://github.com/Hamudifr/Capri/actions/runs/49096420720), artifact `16668068985`. Source bundle SHA-256: `811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515`. The source bundle itself is not uploaded or redistributed.
- The bundle contains 382 mesh objects and 25 cameras, but no armature. The selected full-body candidate is `GEO-body_male_stylized`: 12,502 vertices, 12,500 quads, closed manifold, one UV map, with separate eye objects. Its proportions are broad/muscular and need character-specific slimming.
- Additional candidates: `GEO-head_stylized` (4,118 vertices / 4,134 quads, closed); `Head - Generic Topology` (318 vertices / 316 quads, ten shape keys including `Toon_MALE`); and `Head - Planar` (318 vertices / 316 quads, Multires level 5).
- The bundle contains stale drivers referencing removed `mask_legs` / `mask_arms` modifiers. These are removed only from the derived working copy; the downloaded source remains unchanged.
- Seven preview renders were generated and inspected. The body mesh already contains a complete head; the separate head assets are alternatives, not parts that should be blindly stacked onto it.
- **Rigify proof passed:** the same run generated a rigged base `stylized-male-rigify-base.blend` (1.82 MB) and `stylized-male-rigify-base.glb` (3.14 MB). The human metarig had 159 bones; the generated rig has 706 total bones, 160 deform bones and 220 controls. All 12,502 body vertices have at least one weight group, and the armature modifier targets the generated rig.
- The eye objects are parented to the main head deform bone `DEF-spine.006`. An empirical control probe selected `hand_ik.R`; its keyed pose moved 1,654 evaluated mesh vertices, with 0.3212 m maximum displacement. The neutral and posed renders visibly differ. The GLB contains 3 meshes, 1 skin, 1 animation and 160 joints/rotation channels.
- The first Rigify attempt exposed two defects: add-on registration needed a preferences entry, and the initial pose test created animation channels without deforming the mesh. Both were corrected. The final workflow now measures evaluated vertex displacement and checks the rendered pose change rather than trusting channel counts alone.
- Rain v4 remains a useful free CC-BY 4.0 rig reference, but its direct source-file URL returned HTTP 403 from the CI runner. It was not downloaded or redistributed. The CC0 Human Base Meshes bundle is the accessible modelling base; Rigify supplies the working rig.
- Blender Studio Rain v4 remains a useful free CC-BY 4.0 rig reference, but its direct source-file URL returned HTTP 403 from the GitHub runner. The file was not downloaded or redistributed. The automated study was replaced with the accessible official CC0 Human Base Meshes bundle; Rain v4 remains a separate possible manual reference.

### Remaining gates

- The local container still has no Blender executable or `bpy`; the verified Blender runtime is remote GitHub Actions only.
- A generic CC0 stylized male base is now Rigify-rigged and animated as a technical proof. It is **not** a Gojo/Sukuna production model.
- No Gojo/Sukuna-specific hair, blindfold, costume, facial markings, battle animation or cinematic render has been created.
- No browser visual QA or physical Android-device test has been performed.
- Next: build Gojo's character-specific proportions, hair, blindfold and high-collar uniform on the selected base; inspect front/side/three-quarter turntables against official references. Only after the likeness gate passes should the second character and arena be built.


## 8. Anime 2D-to-3D identity preservation

Arc System Works' public Guilty Gear Xrd case study demonstrates why anime likeness cannot be reduced to a generic 3D humanoid plus toon shader:

- Establish the oblique/three-quarter face as a first-class design constraint, not a late beauty check. Near/far eye foreshortening, cheek contour, jawline, nose projection and mouth placement can fail even when the frontal view looks plausible.
- Treat surface normals as art-direction controls. Computed normals can produce face shading that contradicts the authored 2D design; custom normal direction, geometry and cel-lighting must be designed together.
- A single neutral mesh is not always the correct representation. Controlled view-dependent geometry, corrective shapes and shot/frame-specific adjustments may preserve the intended 2D projection more faithfully than forcing physical consistency.
- The technique is targeted, not universal. Keep a stable base mesh, record the camera/pose range of each correction, and test transitions and off-angle views.
- For fragmented or abstract characters, distinguish solid anatomy from graphic overlays and projection effects. Do not turn every visible shape in a promotional composition into literal geometry.

Sources:
- Arc System Works Academy anime-style modeling curriculum: https://www.arcsystemworks.jp/academy/
- Junya Christopher Motomura, GDC 2015, GuiltyGearXrd's Art Style: The X Factor Between 2D and 3D: https://www.gdcvault.com/play/1022031

## 9. Capri Capricorn: official reference and uncertainty dossier

The character-specific evidence is recorded in [CAPRI_CAPRICORN_REFERENCE_DOSSIER.md](CAPRI_CAPRICORN_REFERENCE_DOSSIER.md). Key constraints:

- CD PROJEKT RED's official Edgerunners 2 page identifies Capri as originating from Arasaka's Capricorn project, an offshoot of Soulkiller, and as an engram assembled from soul-killed netrunners. The official page credits Aoi Koga.
- The official Capri cosplay guide provides useful costume, pose and graphic references, but it does not provide a clean front/side/back orthographic turnaround.
- High-confidence visual observations include a slender figure, black body/outfit forms, bright green geometric accents, purple edging, blue/green eye motifs and an oversized angular pink/red head/hair silhouette in some illustrations. The exact mapping of fragmented forms to hair, face, costume or projection remains partly unknown.
- The official Capri cosplay companion printable is an accessory, not a full-body character mesh. Its original file and licence have not been independently inspected; do not treat it as a reusable character asset.
- A full 3D anatomical reconstruction is not automatically the best solution. Consider 2.5D layers, controlled depth planes, view-dependent forms and compositing where those preserve the source design more faithfully.

## 10. Mobile browser workbench candidate: peer2p/mesheditor

- Repository: https://github.com/peer2p/mesheditor ; licence: Apache-2.0; project site: https://peer2p.github.io/mesheditor/ .
- README documents Android/iOS touch viewport support and GLB/glTF/OBJ/STL/PLY import/export. This is a documented candidate, not independently tested on a specific user device.
- Source audit found useful local sculpt/mesh tools, but important limits: generic humanoid blockout is assembled from primitive shapes; the generated quad cage is a regular bounding-box ring/segment cage projected to the target; QEM reduces triangles rather than building semantic facial loops; shrinkwrap samples a bounded subset of target triangles; generic rig presets are not a production facial/body rig.
- Its NullEngine tests use synthetic spheres, boxes and mannequins. They do not prove character likeness, production topology, mobile touch quality or animation quality.
- Hosted TRELLIS/Hunyuan3D/Hi3D providers require external services/API keys and may cost money. Do not activate them under the no-paid-services constraint.
- Decision: candidate for phone-based practice and rough blockout only. Do not call it a full character-modeling solution.

## 11. Rigify smoke-test review: bilateral deformation gate

The first artifact review exposed a false-green condition: the original smoke test proved that one arm control moved the mesh, while the opposite arm's deform groups had zero weighted vertices. Total vertex-group coverage alone concealed the defect.

The test was strengthened in commit 3a7cbf964274285f7c1faade3fea236e1c5472b5:

- Align the generated Rigify object in world-space X/Y with the source body's bounds before automatic weights.
- Require nontrivial weighted-vertex coverage for both left and right shoulder/upper-arm/forearm/hand groups.
- Probe left and right arm controls independently; each side must move at least 50 evaluated vertices by at least 0.005 m.
- Record per-side results in the artifact report.

**Verified result:** GitHub Actions run 49098968131, artifact 16670071613:
- Left arm groups cover 4,301 vertices; right arm groups cover 4,283.
- hand_ik.L moves 1,382 evaluated vertices (maximum displacement 0.25167 m).
- hand_ik.R moves 1,382 evaluated vertices (maximum displacement 0.25159 m).
- Independent parsing of the exported GLB confirms left and right arm joint influences (17,537 and 17,493 nonzero joint-weight entries respectively), one skin, 160 joints and one animation.
- Neutral and posed PNG renders were inspected. The pose visibly changes; this remains a generic CC0 base, not a character-specific model.

This correction is an example of why source-level assertions and one successful deformation are insufficient: test both sides and inspect the exported artifact.

### Current verification status

- Repository quality run 49098968168: SUCCESS.
- CodeQL run 49098968089: SUCCESS.
- Workflow lint run 49098968135: SUCCESS.
- Blender runtime / CC0 asset / Rigify run 49098968131: SUCCESS.
- No production Capri model, character-specific turntable, web rendering, or physical Android-device test has been completed.
