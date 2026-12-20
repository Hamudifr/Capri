---
name: capri-parametric-human
description: "Parametric human head/body models, GNM-style coefficients, fitting photos to 3D heads, avatar likeness. Not procedural primitive sculpting."
license: own
metadata:
  cluster: image
  depth: router
  version: "2"
---
# capri-parametric-human
Use when: realistic/anime head likeness, parametric human models, fitting reference photos to a 3D head, expression/pose coefficients, avatar identity. Pair capri-3d-character + capri-visual-imagination (mistake-focus gate).
Workflow: 1) Reference set front/profile/three-quarter, landmark ratios recorded. 2) Start from licensed parametric base (coefficients = shape/expression/pose), never primitives. 3) Fit coarse-to-fine: skull proportions, jaw/cheek, eye spacing/slant, nose/mouth, hair as separate masses. 4) One defect per iteration, before/after crop same framing, neighbour regression check. 5) Export glTF/VRM, verify in delivery renderer per-primitive, size budget for phone.
Gates: rotation QA profile occlusion; likeness scored region 0-5 vs reference; two defect-trading iterations = stop/report. License per base model/weights read before use; sample-model conditions are not CC0.
Anti-patterns: relief sold as 3D, broad multi-region edits, authoring render as delivery evidence, unlicensed character rips.
Provenance: pattern adapted google/GNM Apache-2.0 https://github.com/google/GNM trending 2026-12-19; own words, no code copied.

## Depth 2026-12-20 (fitness cohort2)
Failure modes: coefficient fit matches front, breaks profile; hair mass hides skull error; expression coefficients distort identity.
Eval fixture: fit from front+profile refs; pass = region scores recorded, profile occlusion checked, export loads in delivery renderer under phone size budget.
Stop: two defect-trading iterations or unlicensed base -> stop/report, no variant churn. Closed topics stay closed until Hamudi reopens.
