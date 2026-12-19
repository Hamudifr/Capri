---
name: visual-production
description: Use when planning, creating, reviewing, or validating 2D/3D visual assets, character models, rigs, animation, rendering, anime/toon shading, compositing, Blender scenes, glTF/GLB exports, or real-time web/mobile 3D experiences.
license: MIT
---

# Visual production engineering: 2D, 3D, animation and real-time delivery

## 1. Frame the visual target before opening the tool

- Identify the actual deliverable: concept/reference sheet, model, rig, animation, rendered shot, interactive scene, or mobile-ready asset. Do not substitute one output type for another.
- Record target platform, camera range, resolution, aspect ratio, frame rate, interaction, performance budget, delivery format, and whether the work must run offline.
- Define visual acceptance criteria before implementation: identity, silhouette, proportions, anatomy, costume, palette, materials, lighting, pose, timing, composition, readability and technical integrity.
- Inspect prior project state, source files, exact dependency versions, assets, and user-provided references. Preserve working behavior and do not rebuild blindly.

## 2. Research and reference discipline

- Start from official design references, production sheets, legally accessible frames, approved concept art, and authoritative technical documentation. Record exact source, version/page/timestamp, camera/view, crop, visible details, confidence, and unknowns.
- Separate stable identity features from shot-specific styling. Do not average incompatible views or invent unseen anatomy, costume details, markings, or back-side geometry.
- Build a reference board with front, side, three-quarter, close-up and pose views where sources actually support them. Mark missing views as unknown rather than fabricating a turnaround.
- Use copyrighted characters as fan-work references only within applicable rights and platform rules. Do not rip, redistribute, or imply ownership of proprietary models, textures, animation, or game assets. Check every asset's licence and attribution requirements.
- Prefer free/open tools and assets. Do not use paid courses, subscriptions, plugins, APIs or assets without explicit approval.

## 3. Choose the representation that fits the visual language

- Do not assume every design should be a conventional fully volumetric humanoid. Compare 2D, 2.5D, shallow 3D, full 3D and hybrid approaches against the intended camera and motion.
- For graphic anime effects, stylized silhouettes, fragmented forms, hand-drawn impact frames or shape-changing entities, consider Blender Grease Pencil layers in a 3D scene, camera-facing artwork, controlled depth planes, view-dependent geometry and compositing masks.
- Use full 3D where the shot requires genuine rotation, parallax, perspective, deformation, lighting or multi-angle interaction. Use 2D/3D cheats where they preserve the design more faithfully.
- Prototype the smallest representative shot or view first. Compare it to references before committing to a large asset pipeline.

## 4. Character asset pipeline

Use the following stages where applicable; adapt rather than blindly forcing every project through every stage:

1. **Design and blockout:** establish silhouette, proportions, landmarks, camera framing and pose. A blockout is a disposable planning asset, never a finished character.
2. **Primary modelling/sculpt:** build forms from large masses to secondary and tertiary details. Prioritize silhouette, head/face readability, anatomy and recognizable costume shapes before micro-detail.
3. **Retopology:** create clean, intentional edge flow for deformation. Automatic voxel remeshing is useful for sculpt cleanup, not final deforming topology; manually guide loops around shoulders, elbows, wrists, hips, knees, mouth and eyes as required.
4. **UVs and materials:** plan seams and texel density, create readable material regions, and test texture resolution under target lighting. Keep shader complexity and texture count within the target budget.
5. **Rigging and deformation:** define a consistent skeleton, control rig, IK/FK behavior, constraints, facial controls, corrective shape keys and weight-painting strategy. Test extreme poses and joint compression before animation.
6. **Animation:** block key poses, timing, spacing, arcs, anticipation, contact, holds and follow-through. Use authored keyframes for hero motion; reserve procedural systems for repeatable secondary behavior. Name actions and tracks clearly.
7. **Look development and rendering:** establish camera, composition, silhouette separation, value structure, lighting, line weight, palette and material response. Add bloom, particles, grain and other effects only after the underlying image reads correctly.
8. **Export and integration:** export a clean, named GLB/glTF when appropriate. Re-import the export and inspect meshes, materials, textures, skeleton, shape keys and every required animation clip in the target runtime.

## 5. Anime/toon look development

- Treat stylized rendering as a coordinated art direction system: authored value bands, controlled shadow placement, face readability, hair clumps, eye layers, line weight, rim accents, palette relationships and camera-specific corrections.
- Use Blender's supported NPR/Grease Pencil tools or a tested runtime shader. Keep outlines stable across camera distance and object scale; inspect intersections, silhouette gaps, z-fighting and backface behavior.
- For Three.js, understand the limits of `MeshToonMaterial`, gradient maps, custom outline passes and post-processing. Test every source material type before bulk conversion. Custom shader, transmissive, blended-transparent and unsupported materials may require separate handling.
- Keep effects authored and purposeful. Use hand-drawn frame-by-frame FX for unique impact shapes; use Geometry Nodes or procedural systems for repeatable secondary elements. Control timing and holds instead of relying on random flicker.
- Do not use visual effects to disguise weak geometry, likeness, posing, lighting or composition.

### 2D-authored anime identity preservation

- Treat the original drawing/animation as the target projection, not as a neutral 3D object that must be reconstructed with physically consistent anatomy.
- Establish the three-quarter/oblique face early, alongside front and profile constraints. Check near/far eye width and depth, cheek contour, jaw-to-chin transition, nose projection and mouth placement before detailed sculpting.
- Art-direct surface normals and face-specific shading where computed normals produce unwanted cel-shading bands. Geometry, normals, lighting and shader behavior must be reviewed together.
- When a single neutral mesh cannot preserve the design, use controlled view-dependent geometry, corrective shape keys, camera-specific face adjustments or shot-specific deformation. Record the intended camera/pose range and test transitions so corrections do not create new failures elsewhere.
- Use frame-specific mesh, scale or lighting changes only when the authored 2D style calls for them. This is a deliberate art-direction technique, not permission to hide a weak base model with arbitrary distortion.
- Do not convert graphic overlays, abstract effects, promotional compositions or fragmented silhouettes into solid anatomical geometry unless multiple references support that interpretation.
- Compare matched reference and render views. A frontal likeness does not compensate for a broken three-quarter face or silhouette.

## 6. Web and mobile 3D integration

- Prefer glTF 2.0 / GLB for real-time delivery when the target runtime supports the required features. Verify what exports: meshes, materials, textures, cameras, punctual lights, keyframe animation, skinning and morph targets. Do not assume every Blender shader, compositor effect, physics setup or material animation survives export.
- Pin the exact Three.js version and matching addons. Use `GLTFLoader` for import and `AnimationMixer`/`AnimationAction` for clip playback; check API compatibility against the pinned version, not a random latest example.
- Inspect the loaded scene graph, clip names, skeleton, morph targets, material types, texture dimensions, draw calls and resource ownership. Dispose textures, geometries, materials and animation resources when unloading scenes.
- Handle loading progress, decode failures, missing textures, context loss, resize, orientation, touch input, reduced-motion settings and low-memory devices. Keep a graceful fallback when WebGL/WebGPU or required extensions are unavailable.
- Measure on the real target device. Record browser/OS/device, renderer, resolution, frame-time distribution, memory, thermal behavior, asset download size and test duration. Desktop success is not mobile verification.
- Avoid relying on remote CDNs or network-only assets when offline/mobile reliability is required. Bundle and version the exact runtime dependencies and assets when licensing permits.

## 7. Verification gates

Do not call an asset finished until the relevant gates have evidence:

- **Reference gate:** source provenance, supported views, unknowns and acceptance criteria are recorded.
- **Visual gate:** inspect front, side, three-quarter, silhouette, close-up and neutral turntable views as applicable. Compare proportions, face, costume, palette and major shape landmarks against references.
- **Deformation gate:** inspect neutral pose plus extreme joint, facial and corrective poses. Check intersections, collapsing volume, broken weights and control behavior.
- **Animation gate:** inspect timing, spacing, contact, holds, continuity, camera readability and named clip playback.
- **Render gate:** inspect actual frames at delivery resolution and intended display conditions. Fix visible defects rather than relying on source-code or scene-file checks.
- **Export gate:** re-import the final GLB/glTF and verify all required data and clips. A successful export operation alone is not validation.
- **Runtime gate:** run in the actual browser/app and target device; verify controls, asset loading, errors, performance and memory.
- **Rights gate:** verify provenance, licences, attribution and permitted redistribution for every non-original asset.

Use a criterion-to-evidence matrix with pass, fail, blocked or not-tested states. Do not invent numeric thresholds before measuring a baseline and calibrating the review rubric. A model that matches only the exact views used to create it has not passed multi-view validation.

## 8. Production planning and recovery

- Work in small, reviewable milestones: reference package → single-character visual test → model approval → deformation test → animation test → scene integration → mobile QA.
- Keep source scenes editable and versioned; save clean checkpoints before destructive operations. Separate source assets, exports, renders and runtime code.
- Record Blender, renderer, exporter, Three.js and addon versions. Pin dependencies and check licence/compatibility before adoption.
- If the required authoring runtime, reference, or target device is unavailable, stop at the evidence-backed preparation stage. Do not replace missing tools with fake screenshots, primitive placeholders presented as final art, or unsupported quality claims.
- Report exactly what was studied, created, rendered, browser-tested, device-tested, benchmarked and independently reviewed.

## Primary references

- Blender 5.2 LTS Manual: https://docs.blender.org/manual/en/5.2/
- Blender retopology guidance: https://docs.blender.org/manual/en/5.2/modeling/meshes/retopology.html
- Blender Grease Pencil animation: https://docs.blender.org/manual/en/5.2/grease_pencil/animation/introduction.html
- Blender glTF 2.0 export: https://docs.blender.org/manual/en/5.2/addons/scene_gltf2.html
- Blender Studio modelling pipeline: https://studio.blender.org/tools/pipeline-overview/asset-creation/modeling
- Blender Studio rigging guide: https://studio.blender.org/tools/artist-guide/asset-creation/rigging
- Blender Studio Rain v4 reference rig (CC-BY 4.0): https://studio.blender.org/characters/rain/v4/
- Arc System Works Academy, anime-style modeling curriculum: https://www.arcsystemworks.jp/academy/
- Junya Christopher Motomura, GDC 2015, GuiltyGearXrd's Art Style: The X Factor Between 2D and 3D: https://www.gdcvault.com/play/1022031
- Three.js GLTFLoader: https://threejs.org/docs/pages/GLTFLoader.html
- Three.js AnimationMixer: https://threejs.org/docs/pages/AnimationMixer
- Three.js animation system: https://threejs.org/manual/pages/animation-system.html
- Three.js loading 3D models: https://threejs.org/manual/pages/loading-3d-models.html
- Experimental Three.js anime shading study: https://github.com/xymeow/three-anime-style
- Blender ZZZ toon-shading reference (GPL-3.0-or-later; inspect licence before reuse): https://github.com/Gartchen/Blender_ZZZToonShading


## 9. Evidence-led generative image prompting and iteration

### Principle: control the image, not the word count

- A longer prompt is not inherently a stronger prompt. Normalize and deduplicate detailed briefs; prioritize a small set of non-conflicting visual constraints.
- Use the order: deliverable and intent → scene/backdrop → camera/framing → subject identity → pose/silhouette → materials/wardrobe → lighting → visible microdetail → invariants/exclusions.
- State the most important composition constraints explicitly. For full-body work, require head-to-toe visibility, both hands, both feet, visible ground and generous top/bottom margins; explicitly forbid cropping at knees, thighs or ankles.
- Camera and lens values are appearance cues, not deterministic camera controls. Describe viewpoint, subject distance, perspective, shot size and frame boundaries directly.
- Put essential identity and composition constraints before optional polish. Avoid contradictions such as demanding a full-body portrait while also emphasizing an extreme close-up.
- Request only details that can be resolved at the intended framing and image size. “Pixel-perfect everywhere” is not a technical control.

### Reference assignment

- For named-character fidelity, use authoritative reference images whenever available.
- Assign each input a role: identity/face, hair, costume, pose, palette, lighting or environment. State which traits must transfer and which must not.
- Separate canon-supported traits from stylistic interpretation and unknown details. Do not invent unseen costume geometry or character features.
- If an acceptable base image already exists, prefer a targeted edit over full regeneration. Repeat critical invariants such as face identity, body proportions, pose, framing and background.

### Staged workflow

1. **Composition pass:** solve shot size, viewpoint, complete framing, pose, silhouette and environment with minimal distractions.
2. **Identity pass:** use references to improve facial structure, hairstyle, eye details and signature costume while preserving the approved composition.
3. **Material pass:** refine skin, hair, fabric, reflections and light response.
4. **Local correction pass:** change one defective region and explicitly preserve everything else.
5. **Acceptance pass:** inspect the actual image against the brief; record pass/fail/partial/not-tested for identity, framing, pose, anatomy, clothing, lighting and technical defects.

This staged process is an iteration strategy, not a guarantee that every feature can be isolated perfectly.

### Failure analysis

After every generation, identify the single largest mismatch and classify it as composition, identity, pose/anatomy, material, lighting, detail or model limitation. Change one major variable at a time, compare against the previous image, and check that previously correct regions did not regress. Do not claim success because an image-generation call completed.

### Yoruichi case — 2026-12-13

- Observed: purple hair, amber eyes, dark skin, beach sunset and black swimwear appeared.
- Failed: the image was cropped around the upper thighs despite the full-body brief; feet and complete standing pose were missing.
- Partial: recognizable color cues appeared, but facial likeness remained generic.
- Next experiment: use an official identity reference and solve head-to-toe composition first, with both hands, both feet and visible ground. Only after framing passes should identity and surface-detail edits be layered in.
- This is a single observed case, not evidence that a specific prompt recipe guarantees success.

### Official and implementation references

- OpenAI image prompting: https://developers.openai.com/api/docs/guides/image-prompting
- OpenAI image generation and editing: https://developers.openai.com/api/docs/guides/image-generation
- OpenAI Codex image-generation prompting reference: https://github.com/openai/codex/blob/main/codex-rs/skills/src/assets/samples/imagegen/references/prompting.md
- OpenAI image-generation skill: https://github.com/openai/skills/blob/main/skills/.system/imagegen/references/prompting.md

### Image-output acceptance protocol

Use this scorecard for each benchmark image. Record each dimension as **pass**, **partial**, **fail**, or **not observable**; attach a short visual reason. Do not average away a critical failure.

| Dimension | Pass condition | Critical gate |
|---|---|---|
| Framing | Every required subject part is visible; for full-body, head through both soles, both hands, and visible ground are inside the frame with breathing room | Yes |
| Identity | The face and defining features match the assigned identity reference, not merely the character's color palette | Yes |
| Pose | Requested pose, body orientation, limb placement and contact points read clearly | Yes |
| Anatomy | Joints, hands, feet, proportions, balance and occlusion are coherent at the intended stylization | Yes |
| Wardrobe | Garment type, coverage, construction, seams and fit match the brief without unexplained substitutions | No |
| Style | Linework, shape language, shading and palette match the selected visual target | No |
| Lighting/environment | Light direction, time of day, background and subject integration match the brief | No |
| Defects | No material crop, duplicated/missing parts, fused forms, text artifacts or severe rendering defects | Yes |

A critical gate marked fail prevents an overall pass. Mark a dimension **not observable** when the necessary reference, crop, resolution or view is unavailable. Identity cannot pass from hair/eye/skin color alone: compare facial structure, hairline, silhouette and other reference-supported features.

For each iteration, retain:
- baseline image identifier and unchanged source prompt;
- exact changed variable (framing, identity, pose, wardrobe, material, lighting or local correction);
- reference-image role assignments;
- scorecard before and after;
- regressions in dimensions that previously passed;
- generation tool/interface and any settings actually exposed and confirmed.

Use the prior image as the edit input for a targeted correction when available. Change one major variable per iteration. If the interface does not expose a mask, seed, model, reference-strength or quality control, do not imply that one was set. A prompt-level request for margins or camera distance is guidance, not a guarantee of exact pixel placement.

### Yoruichi benchmark — next controlled trial

**Baseline observation:** the recorded result showed purple hair, amber eyes, dark skin, a beach-sunset setting and black swimwear, but cropped around the upper thighs and did not show the feet or complete standing pose. Facial identity remained generic. Therefore framing = **fail**, identity = **partial**, and any uninspected dimensions remain **not observable**, not assumed passes.

**Trial A — composition only**
- Keep the same adult Yoruichi brief, beach-sunset setting, black swimwear, visual style and overall pose intent.
- Use a vertical full-body composition with the camera pulled back far enough to include the complete figure from top of hair to both soles, both hands, and the ground beneath both feet.
- Place the entire figure inside the frame with visible top and bottom breathing room; no crop at thighs, knees, ankles, wrists or elbows.
- Do not add close-up framing, dramatic foreground occlusion or oversized props.
- If an authoritative Yoruichi reference image is available, assign it identity only for this trial; do not ask it to transfer pose, lighting or wardrobe unless those are also the intended reference roles.
- Score framing first. Do not spend the next iteration on facial microdetail until the full-body gate passes.

**Trial B — identity only (after Trial A passes framing)**
- Reuse the accepted composition as the edit input.
- Assign an official/reference image specifically to identity and face.
- Correct face shape, eye shape/placement, hairline and signature hair silhouette while preserving the approved full-body framing, pose, outfit, background and lighting.
- Score identity against the reference; record any composition regression.

This is a test plan, not a claim that either trial has been generated or passed. The official [BLEACH: Thousand-Year Blood War character profile](https://bleach-anime.com/en/character/?chara=65-Official) confirms Yoruichi Shihoin as the character and provides an official starting point for reference collection; the visible character image itself must be inspected before extracting visual traits.

The structured, machine-readable first case is stored at repository path `evals/visual_prompting/yoruichi_full_body_v1.json` (outside this skill package). Its baseline is recorded, but both proposed trials remain unrun until an image and required identity reference can be inspected.

### Interface honesty

Use only controls exposed by the active image-generation tool. Do not claim to have selected a model, quality level, reference strength, mask, seed or output size if the current interface did not expose or confirm it. Prompting cannot guarantee exact pixel placement, deterministic lens behavior, perfect anatomy or exact character likeness.
