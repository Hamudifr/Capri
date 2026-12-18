# DOMAIN ZERO: Character Fidelity and Visual Acceptance Spec

**Status:** production gate / reference specification. No replacement character mesh is approved by this document.
**Date:** 2026-12-13
**Target:** browser-based cinematic Gojo vs Sukuna experience, with Android compatibility retained.

## 1. Reference lock

Use the official anime character pages as the source of truth for design identity, not generated fan art, search thumbnails, or generic anime templates:

- Official Jujutsu Kaisen character gallery, season 1: https://jujutsukaisen.jp/character/index_1st.php
- Official Gojo full-body character art linked from that gallery: https://jujutsukaisen.jp/images/chara_detail4.png
- Official Sukuna character entry is on the same gallery page. Its full-body design image is `https://jujutsukaisen.jp/images/chara_detail5.png` (not `chara_name5_d.png`, which is the character-name graphic). Firecrawl retrieved the image successfully (HTTP 200, image/webp) and its visual caption identifies pink hair, a black scarf and a gray robe. The image itself was not manually displayed in the browser, so detailed costume/marking inspection remains pending.
- Official series staff credits identify MAPPA as the animation studio and list character design, art direction, colour design, CGI production, 3D direction and compositing roles: https://jujutsukaisen.jp/staffcast/index.php

Reference handling:
- Link to official references in production notes. Do not bundle or redistribute copyrighted anime artwork as project textures.
- Capture a private production reference sheet from legally accessible official material during the modelling stage. Record the chosen season/arc and character form.
- Do not use a generated image as the sole source of truth for canonical design.

## 2. Locked character interpretation

Unless the owner later selects a different arc/form, the first fidelity pass targets:
- **Satoru Gojo, adult, blindfolded, black high-collar uniform** as represented by the official full-body reference above.
- **Ryomen Sukuna in the first-season official character design**, using the official full-body reference `chara_detail5.png`: pink hair, black scarf and gray robe. Preserve the canonical facial/body markings from additional official episode/reference material. Do not silently substitute Heian-era four-arm Sukuna or a generic tattooed demon.

This is a form-selection decision, not a claim that the current models meet it.

## 3. Character-specific identity checks

### Gojo
- Tall, lean adult silhouette; long-limbed proportions, not a stocky generic fighter.
- Distinctive pale, spiked hair silhouette with deliberate clump structure.
- Black blindfold with correct coverage and clean fit; do not replace it with generic opaque sunglasses.
- High-collar, dark fitted uniform with accurate collar height, seam placement, closure, folds and silhouette.
- Face must work both blindfolded and in any authored unblindfolded close-up; eye shape and blue iris treatment must be separately modelled, not painted as random glowing dots.
- Hands, fingers, shoes and clothing must remain coherent in close camera shots and extreme combat poses.

### Sukuna (Yuji vessel)
- Preserve the host body's lean athletic silhouette rather than inventing a bulky monster body.
- Pink/pinkish spiked hair with a recognizable outline.
- Canonical black markings must follow a mapped reference across forehead, nose/cheeks, torso and limbs; no arbitrary tribal tattoo pattern.
- Facial expression should convey controlled menace and confidence, not a generic angry expression.
- Outfit must match the selected scene/arc. Do not combine incompatible costume variants.

## 4. Visual language

The target is a polished anime adaptation aesthetic, not photorealism and not a generic AI-art look:
- Clear shape language and silhouette at thumbnail size.
- Intentional facial planes and anime proportions; clean eyelids, brows, nose, mouth and ears.
- Designed hair masses with readable clumps and secondary strands, not dozens of random spikes.
- Controlled cel-shading with deliberate shadow bands, material separation and consistent outline thickness.
- Colour script and lighting must preserve skin, hair and costume readability. Bloom must not erase facial detail.
- Effects must express technique mechanics: Gojo's Blue attracts and compresses, Red repels explosively, Purple combines destructive forces; Sukuna's Dismantle/Cleave read as precise cutting trajectories. Effects must not hide the characters.

## 5. Production pipeline (non-negotiable)

1. Gather front, side, back and three-quarter references for the exact selected forms.
2. Build orthographic proportion sheets and a silhouette-only blockout.
3. Approve head/body proportions and clothing silhouettes before detail.
4. Sculpt/model heads, facial features, hair masses, body, hands, costume and shoes as coherent assets.
5. Retopologize for deformation; UV unwrap and create material masks.
6. Build a rig with tested shoulder, elbow, wrist, hip, knee, ankle, neck and facial controls.
7. Author named actions: idle, anticipation, movement, technique wind-up, release, hit reaction, recovery, landing and domain activation.
8. Render neutral turntables and pose sheets before the battle scene.
9. Integrate GLB assets and validate skeleton, clips, materials, texture maps, scale and transforms in the actual browser runtime.
10. Stage a short cinematic beat before expanding into a full interactive duel.

Procedural geometry may be used for blockout, environment dressing and VFX. It is not acceptable as a shortcut for the final hero characters.

## 6. Objective acceptance gates

A character is rejected if any critical identity check fails.

**Identity gate**
- Recognizable to a viewer familiar with the anime from front, side, three-quarter and silhouette views.
- Hair, face, costume and markings match the selected form.
- No missing, invented or misplaced signature features.

**Model gate**
- Coherent anatomy and facial construction; no disconnected primitive-looking body parts.
- Clean topology and UVs appropriate to the target camera.
- Rig deformation tested in extreme poses; no obvious joint collapse, clipping or floating clothing.

**Look-development gate**
- Neutral lighting turntable and close-up render both readable.
- Toon shadow bands and outlines remain consistent across skin, hair and cloth.
- Effects disabled: the character must still look finished and recognizable.

**Animation gate**
- Anticipation, acceleration, impact and recovery are distinct.
- Feet do not slide unintentionally; hands and weapons/props do not detach.
- Facial and body motion remain readable at normal playback speed.

**Runtime gate**
- GLB re-import test passes.
- Actual target browser renders without console errors or missing assets.
- Android touch controls and sustained performance are tested on a real device.
- Capture screenshots/video from the real runtime. Code inspection alone is not visual QA.

## 7. Anti-slop review rubric

Reject the render when it shows any of these:
- Generic anime face that could belong to any character.
- Hair made of arbitrary spikes without a designed silhouette.
- Random tattoos or costume details not supported by references.
- Inconsistent anatomy, hands, joints, facial features or perspective.
- Overuse of bloom, particles, grain, chromatic aberration or UI to disguise weak models.
- Texture noise and micro-detail without strong form, lighting or composition.
- A static pose presented as animation, or VFX presented as combat choreography.

Review in this order: silhouette → proportions → face → costume/markings → materials → pose → timing → lighting/composition → effects.

## 8. Current asset status and decision

The previous procedural Gojo/Sukuna GLBs are rejected as final character assets. They may be retained only as disposable blockout/reference for scene scale. They are not to be cosmetically patched and relabelled as production models.

No new character model is approved yet. No Blender executable or production sculpting/rigging environment is available in this runtime. The official Blender 5.3.0 Linux x64 archive (388 MiB) was located, but both official mirror download attempts failed; no executable was installed. Do not replace the rejected assets with generic CC0 anime models and claim character fidelity. Generic CC0 models can be used only for renderer/rig/animation pipeline tests.

The next production step is to establish a usable Blender authoring environment and produce a neutral, side-by-side character proportion/turntable proof. Do not rebuild the arena or add more VFX until both hero character turntables pass the identity gate.

## 9. Free production rig study

A useful free rigging benchmark was verified:
- Blender Studio Rain v4: https://studio.blender.org/characters/rain/v4/
- Direct .blend download: https://studio.blender.org/download-source/files/ec/a3/eca33a5611bd4ac174e6e03c4e5f4c7d-4.blend
- 64.2 MB, Blender 5.2 LTS, CC-BY 4.0, free download.
- Official description confirms IK/FK switching and snapping, stretchy IK for limbs/spine, FK hinge controls, parent switching, layered face controls with corrective shape keys, and no add-ons required.
- Use Rain only as a study/reference rig for control design, deformation and animation workflow. It is not a Gojo/Sukuna character asset and must not be relabelled as one. Attribute it as required by CC-BY if any Rain material is reused.
- Blender Studio Storm is a stronger facial-rig study (shape keys, ribbon guides, lattices, pose library) but its download is subscription-gated; it is excluded under the no-paid constraint.

## 10. Research references

- Official character gallery: https://jujutsukaisen.jp/character/index_1st.php
- Official Gojo full-body character image: https://jujutsukaisen.jp/images/chara_detail4.png
- Official staff and production credits: https://jujutsukaisen.jp/staffcast/index.php
- Blender Studio modelling pipeline: https://studio.blender.org/tools/pipeline-overview/asset-creation/modeling
- Blender Studio rigging guide: https://studio.blender.org/tools/artist-guide/asset-creation/rigging
- Blender glTF 2.0 manual: https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html
- Three.js AnimationMixer: https://threejs.org/docs/#api/en/animation/AnimationMixer

**Original reference-research boundary:** the official character page and Gojo full-body image were opened. Sukuna's correct full-body detail image was fetched successfully (HTTP 200, image/webp) and machine-captioned, but not manually displayed; detailed marking placement remains unverified. Rain v4 metadata and license were inspected, but its source file was not downloaded. Subsequent base-mesh and Rigify evidence is recorded below. No Gojo/Sukuna character model is claimed.


## 11. CC0 production base mesh selected and audited

**Source:** Blender Studio and community contributors, [Human Base Meshes v1.4.1](https://www.blender.org/download/demo-files/), CC0-1.0. Official bundle SHA-256: `811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515`.

The read-only Blender 5.2.5 audit completed in GitHub Actions run [49096420720](https://github.com/Hamudifr/Capri/actions/runs/49096420720), artifact `16668068985`.

| Asset | Verified structure | Decision |
|---|---|---|
| `GEO-body_male_stylized` | 12,502 vertices, 12,500 quads, closed manifold, UVMap, full body/head with separate eyes | Selected full-body base; broad/muscular proportions must be reshaped |
| `GEO-head_stylized` | 4,118 vertices, 4,134 quads, closed manifold | Separate head alternative; do not stack onto the already complete body head |
| `Head - Generic Topology` | 318 vertices, 316 quads, ten shape keys including `Toon_MALE` | Useful facial topology/shape reference |
| `Head - Planar` | 318 vertices, 316 quads, Multires level 5 | Sculpting reference |

The bundle contains 382 mesh objects and 25 cameras, but no armature. The body/head collections are alternatives and asset-library examples, not a single assembled character. Seven preview renders were generated and inspected. Stale drivers referencing absent `mask_legs` / `mask_arms` modifiers are removed only from the derived working copy.

## 12. Rigify base-rig validation

A reproducible Blender 5.2.5 LTS headless pipeline now generates a working rig from the CC0 stylized male body:

- Rigify was enabled through Blender preferences so its preference class registers correctly.
- Human metarig: 159 bones, scaled by 0.908245 to the base body's measured height.
- Generated rig: 706 total bones, 160 deform bones, 220 animator controls.
- Automatic weighting: all 12,502 body vertices have assigned vertex groups; the armature modifier targets the generated rig and is enabled for viewport/render.
- Main head deform bone: `DEF-spine.006`; both eye objects are parented to it.
- The test probes controls and axes by measuring the evaluated mesh, rather than assuming that keyframes imply deformation. The selected control was `hand_ik.R`, rotation axis Z, 0.6 radians. The resulting keyed pose moved 1,654 vertices, with 0.3212 m maximum displacement and 0.0211 m mean displacement.
- Neutral and posed renders were inspected and visibly differ.
- GLB round-trip: 3 meshes, 1 skin, 1 animation, 160 joints and 160 rotation channels.
- Verified run: [49096420720](https://github.com/Hamudifr/Capri/actions/runs/49096420720), artifact `16668068985`. The artifact contains the editable `.blend`, mobile-compatible `.glb`, report and renders.

This is a verified **generic rigged base**, not a Gojo/Sukuna character. The model still has no character-specific hair, blindfold, costume, facial markings or fight animation.

## 13. Gojo implementation gate

1. Use `GEO-body_male_stylized` as the current full-body base, then slim the torso/shoulders and lengthen the silhouette toward Gojo's lean adult proportions. Do not retain the generic broad/muscular shape by default.
2. Build the white hair as a scalp cap plus authored tapered clumps with controlled silhouette; no loose cone primitives or random spikes.
3. Build the black blindfold as a surface-conforming band around the eye region, parented to the head rig.
4. Build the dark high-collar uniform as a fitted garment shell with a readable collar and clean seams; preserve body deformation and avoid z-fighting.
5. Develop skin, hair, fabric and outline treatment with controlled anime shading. Keep the GLB/mobile material path compatible with the Three.js viewer.
6. Produce front, side, three-quarter and neutral turntable renders. Compare silhouette, head proportions, hair mass, blindfold placement, collar and palette against the official Gojo reference. Fix visible mismatches before calling the model accepted.
7. Only after Gojo passes the visual gate should the second character and arena/fight choreography proceed.

Do not claim 1:1 likeness from a single front view. Unknown back/side details remain unknown until supported by official reference frames.
