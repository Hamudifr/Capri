---
name: capri-visual-imagination
description: "Replicate reference image/character in 2D or 3D: decompose, imagine construction, render-compare-diff iterate, region verifier questions. Not generic image prompting."
---
# capri-visual-imagination — replicate reference by construction + diff
Use when: replicating a reference image/character in 2D or 3D, likeness work, hair/face/hand/clothing construction, any visual task where attempts drifted from concept. Load BEFORE building; pair capri-image-creation, capri-character-image (DNA), capri-3d-character (3D).
Not for: generic image prompting without reference, critiquing intention instead of render.
Core rules: decompose → construct → render → diff → one correction; locked regions frozen; binary verifiers over vibes.
Core loop: decompose reference → construction hypothesis (sketch, not photoreal mental photo) → render → inspect ACTUAL render → region diff vs reference → one bounded correction → preserve locked regions → repeat with stopping rule.

## 1. Decompose before generating/building
Global read: crop/camera, silhouette, largest dark/light masses, line of action, head/shoulder/hip tilts, light direction. Layer stack back→front: bg/effects, back hair/clothing, body, front clothing, neck/face, eye-state (covered XOR glowing — decide first, never contradictory), front hair, foreground hand, glow/particles. Region cards (3-5 active; visual capacity limited): shape, landmark position, size ratio, colour/value, occlusion, flow, identity details, forbidden deviations. Lock list: 3-5 identity cues + already-correct regions frozen (partial success never whole-regenerated). Reconstruction test: describe reference so precisely that rebuilding from description exposes gaps; gaps = next observations.

## 2. Imagine as construction
Head = volume + centreline/eye/nose/mouth lines + jaw plane. Hair = 3-5 large masses wrapping cranial volume before strands/clumps. Coverings = band wrapped around head volume (curvature, thickness, tension, knot, occlusion), never flat stripe/torus. Torso/limbs/hand = simple volumes; hand = palm wedge + finger segments, named topology (count, joints, which fingers cross/touch, thumb side). Clothing = cloth over volume, folds from support/tension points. Glow LAST: structure first, glow confined with source+falloff.

## 3. Render-compare-diff
Inspect 3 scales: thumbnail (silhouette/masses), full (proportions/layers), crops (face, hair/covering boundary, hand, collar, eyes). Flip horizontally for asymmetry. Score regions 0-5 with evidence. Diff: Region | Reference | Render | Error type (shape/position/scale/occlusion/colour/count/topology/lighting) | Single correction | Preserve. Largest structural error first; one cause per iteration; localized edit over regeneration when part locked-good. Re-inspect + neighbour regression. Stop: critical regions pass, budget hit, or two iterations trade defects — ship best, name remaining defects.

## 4. Verifier questions (binary, not vibes)
Spec → yes/no: covering continuous wrapped band? hair masses correct vs eye-state? eyes hidden when covered? jaw tapered not round? hand digit count/topology/joints plausible? collar height/opening matches? glow confined? locked region unchanged? Failed question = next edit instruction. Similarity scores alone miss counts/relations/small regions.

## 5. Capacity externalization
External sketchpad (decomposition/cards/scores/diff history persist), chunk 3-5 regions, crop/zoom face/hand, subgoal renders (silhouette→identity→effects), best-of-N only for failing region + verifier selection, critic separation (judge as another artist), episodic failure memory (verdicts verbatim), regression locks, eval set with region scores (`references/EVAL-SET.md`). Improvement claimed only when scores/verdicts improve.

## Mistake-focus gate (mandatory per iteration)
Defect lists existed but multi-region changes traded defects instead of converging. Gate: 1. ONE named defect (region+error type+binary verifier); all else frozen, even if imperfect. 2. Before crop (region, same camera/light/scale) BEFORE editing; after crop same framing; side-by-side = evidence; no crop pair = no improvement claim. 3. Edit touches only defect region; bounded parameters; touching locked region = stop, re-plan as own iteration. 4. Neighbour regression: new defect = revert or failed iteration, not progress. 5. Verify EXPORTED artifact in delivery-renderer logic, not only authoring render. 6. Convergence ledger open/fixed/regressed; ship only when targeted defect passes verifier and no neighbour regressed; two trading iterations = stop, report, ask/close.
Anti-patterns: one-shot imagine-harder; critiquing intention; whole regeneration after partial success; fixing everything at once; vague critique ("face off"); detail before construction; hair as hat; covering as stripe; glow as identity; hand judged at full-image scale; self-critique without binary checks; unbounded iteration; copying research code without licence check; claiming improvement from activity.

Provenance: patterns adapted own words, no copied code — visual-subgoal/self-critique, sketch-not-photo mental imagery, generator/critic/editor/verifier refinement, score-threshold stop, binary verifier questions (papers, concepts only; research/non-commercial weights held), layer decomposition principle (licences unverified), MIT layered-character/landmark patterns, Apache-2.0 hand-landmark topology. Human face-ID methods wrong domain for stylized characters. Full notes cold: `references/RESEARCH.md`.
