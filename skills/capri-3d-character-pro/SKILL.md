---
name: capri-3d-character-pro
description: "Professional 3D character modeling, rigging, animation QA in Blender/three.js. Use building 3D characters; not 2D image generation."
license: own
metadata:
  cluster: design
  depth: workflow
  version: "2"
---
# Capri 3D Character Pro
Provenance MIT: codepawl/creator-generalist, matinsizen/ai-3d-animator-skill (cloned ~/workspace/research/repos/). Read source SKILL.md files before building: creator-generalist model-characters/3d-generalist/rig-characters/animate-characters/build-minecraft-model-from-image; ai-3d-animator SKILL.md+examples human.
Gates: reference turnaround front/side/back + design locks first; silhouette before detail; joint hierarchy hips-knees-ankles torso-shoulders-elbows; QA render screenshot eye-inspect vs reference before delivery; honest garbage verdict; Hamudi taste final.

Owner/exclusions: owns 3D character build/rig/animate QA. capri-3d-world-design owns towns/scenes, capri-3d-character owns the earlier viewer/toon route, capri-art-director owns final visual judgment, capri-anatomy owns joint/pose correctness. Not for 2D image generation (capri-image-creation).
Workflow: (1) lock reference turnaround (front/side/back) + proportions/palette before modeling; (2) silhouette/blockout first, eye-check vs reference; (3) joint hierarchy hips-knees-ankles, torso-shoulders-elbows, test extreme poses for candy-wrapper/penetration; (4) one pilot render, inspect, single-variable fixes; (5) declare render/clip budget before batch renders (media = budget surface).
Verification: QA render screenshot inspected against reference (silhouette, joints, hands/feet, palette) before delivery; state what was not checked. Honest tier: structure only — installed 2026-12-19, first Star Platinum v3 example judged garbage; capability unproven, deepen only on real use with verdict logged.
Lessons 2026-12-20 arrow: AgX washes gold -> Standard view transform; boolean cut real holes never fake discs; rotate via parent empty never per-object; silhouette heart-blade not oval; flat blade needs bevel+facet.
Hard-surface workflow (research 2026-12-20): Reference→Blockout→Primary→Panel breaks→Boolean cuts→Bevel pass→Weighted normals→Materials. Apply scale before modifiers, bevel AFTER boolean, cutters extend past surface, bevel width 0.5-2% part size, QA every pass.
