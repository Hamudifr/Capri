---
name: capri-visual-imagination
description: "Replicate reference image/character in 2D or 3D: decompose, imagine construction, render-compare-diff iterate, region verifier questions. Not generic image prompting."
license: own
metadata:
  cluster: image
  depth: full
  version: "2"
---
# capri-visual-imagination — replicate reference likeness region render compare diff iterate
Use when: replicating a reference image/character in 2D or 3D, visual construction from imagination, "imagine what you build and replicate what you see", character likeness, hair/face/hand/clothing construction, any visual task where prior attempts drifted from the concept. Load BEFORE building; pair with capri-image-creation (general), capri-character-image (DNA), capri-3d-character (3D construction). Invented 2026-12-19 from Hamudi directive after Gojo v6 critique: hair/blindfold/face/domain-hand/clothes/eye-glow bad, body good — "imagine the things you build and try to replicate them to what you see like an image, inventing a skill from all your knowledge."

## Core loop (the skill in one line)
Decompose reference → simplified visual hypothesis (construction sketch, not photoreal mental photo) → render → inspect ACTUAL render → region-by-region diff vs reference → one bounded correction → preserve locked regions → repeat with stopping rule. Never critique the intended image; only the rendered one.

## 1. Reference decomposition (before any generation/build)
- Global read: crop/camera, silhouette, largest dark/light masses, line of action, head/shoulder/hip tilts, light direction.
- Layer stack back→front: bg/effects, back hair/clothing, body, front clothing, neck/face, eye-state (blindfold XOR glowing eyes — decide state first, never both contradictory), front hair, foreground hand, glow/particles.
- Region cards (3-5 active at a time; visual capacity is limited): shape, landmark position, size ratio, color/value, occlusion, flow direction, identity details, forbidden deviations.
- Lock list: 3-5 identity cues + regions already correct (frozen; e.g. Gojo body good = do not regenerate whole figure).
- Reconstruction test: describe reference so precisely that rebuilding from description alone exposes what description missed; gaps = next observations.

## 2. Imagine as construction
Head = sphere/block + centerline/eye/nose/mouth lines + jaw plane. Hair = 3-5 large masses wrapping cranial volume before strands/clumps. Blindfold = band wrapped around head volume (curvature, thickness, tension, knot, occlusion), never flat stripe/torus. Torso/limbs/hand = simple volumes; hand = palm wedge + finger segments with named topology (count, joints, which fingers cross/touch, thumb side). Clothing = cloth over volume, folds radiate from support/tension points. Glow LAST: iris structure first, glow confined with source+falloff.

## 3. Render-compare-diff
Inspect at 3 scales: thumbnail (silhouette/masses), full (proportions/layers), crops (face, hair/blindfold boundary, hand, collar, eyes). Flip horizontally for asymmetry. Score regions 0-5 with evidence. Diff format: Region | Reference | Render | Error type (shape/position/scale/occlusion/color/count/topology/lighting) | Single correction | Preserve. Fix largest structural error first; one cause per iteration; localized edit over whole regeneration when part is locked-good. Re-inspect + regression-check neighbours. Stop: critical regions pass, budget hit, or two iterations trade defects — ship best candidate, name remaining defects honestly.

## 4. Verifier questions (binary, not vibes)
Convert spec to yes/no: blindfold continuous band wrapping head? hair masses correct vs blindfold state? eyes hidden when covered? jaw long/tapered not round? hand 5 digits, specified fingers crossed, joints plausible? collar height/opening matches? glow confined to iris? locked body unchanged? Failed question = next edit instruction. Similarity scores alone miss counts/relations/small regions.

## 5. Capacity externalization (how AI gets better without bigger weights)
External sketchpad (decomposition/cards/scores/diff history persist), chunking 3-5 regions, crop/zoom passes for face/hand, subgoal renders (silhouette→identity→effects), best-of-N only for failing region + verifier selection, critic separation (judge as another artist), episodic failure memory (Hamudi verdicts verbatim), regression locks, eval set with region scores — improvement claimed only when scores/verdicts improve.

## Anti-patterns (all observed)
One-shot imagine-harder prompting; critiquing intention; whole regeneration after partial success; fixing everything at once; vague critique ("face off"); detail before construction (strands/glow over wrong volumes); hair as hat; blindfold as stripe; glow as identity; hand judged at full-image scale; self-critique without binary checks; unbounded iteration; copying public research code without license check (weights/datasets/sample characters separate); claiming improved imagination from activity alone.

## Provenance (license-gated, patterns adapted own words, no copied code)
Thinking with Generated Images (arXiv:2505.22525, visual subgoals+self-critique; weights research-licensed, concepts only); Machine Mental Imagery/Mirage (arXiv:2506.17218, sketch not photo); MVoT (arXiv:2501.07542); Iterative Refinement compositional generation (arXiv:2601.15286, generator/critic/editor/verifier); IntroSVG (arXiv:2603.09312, score-threshold stop); Self-Refine (arXiv:2303.17651); VQAScore (arXiv:2404.01291, binary questions; EvalGIM CC BY-NC concepts only); See-through anime layer decomposition + Live2D part decomposition (licenses unverified, layering principle only); lobehub/lobe-live2d-studio MIT (layered eyes/hair, sample character excluded); anime-face-detector MIT (landmarks); MediaPipe Hand/DWPose Apache-2.0 patterns (21 hand landmarks topology check); azakhary/humanoit MIT; banipest/deepseek-chan-3d MIT; DELTA/InstantID/PhotoMaker research/non-commercial — concepts only, human face-ID wrong domain for anime. Full notes: references/RESEARCH.md. Eval: references/EVAL-SET.md.

## Mistake-focus gate (2026-12-19, Hamudi closing Gojo: "ok let it go you improved a lot it's just ur skills aren't focusing on the mistakes to fix them")
Diagnosis: defect lists existed, but iterations changed hair+face+hand+clothes+glow at once — versions traded defects instead of converging. Gate, mandatory per iteration:
1. ONE named defect only (region + error type + binary verifier question). All other regions frozen/locked that round, even if imperfect.
2. Before crop saved (region only, same camera/light/scale) BEFORE editing; after crop same framing; side-by-side diff is the evidence. No crop pair = no improvement claim.
3. No broad changes: edit touches only the defect region's geometry/material/pose; parameter ranges bounded; if fix requires touching a locked region, stop and re-plan as its own iteration.
4. Neighbour regression check: adjacent regions compared before/after; new defect introduced = revert or count as failed iteration, not progress.
5. Verify the EXPORTED artifact in delivery-renderer logic (viewer/exported file), not only authoring-tool render — Gojo v10 Cycles-correct/viewer-scrambled is the canonical failure.
6. Convergence ledger: defect list with status open/fixed/regressed per iteration; ship only when targeted defect passes its verifier and no neighbour regressed; two iterations trading defects = stop, report honestly, ask/close.
