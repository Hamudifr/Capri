---
name: capri-visual-inspection
description: "Eyes protocol for visual work: look, region-crop, per-figure checks, reference diff, binary questions, critic loop before shipping."
---
# capri-visual-inspection — eyes, look check verify render, region crop, reference compare, defect hunt
Use when: ANY visual deliverable before shipping — generated image, 3D render, thumbnail, dashboard, video still. Load with capri-image-creation / capri-visual-imagination. the user directive : "being better at looking and having eyes, noting your mistakes and finding a fix... not just trusting texts and model weights."

## The eye protocol (never skip, never trust prompt/memory)
1. LOOK at the actual artifact full-size (muse.read the image). A successful generation call proves a file exists, nothing about quality.
2. LOOK at use-size: shrink mentally/via crop to phone/thumbnail; focal read in 2 seconds or fail.
3. REGION PASS: crop/zoom each region separately (face, hands, secondary figure, text/signage, edges/corners, background). Use ImageMagick/ffmpeg crops to files and read them when detail matters. Whole-image glance misses melted secondary figures (the character v2 Stand), gibberish kanji (the character), broken fingers (the character).
4. PER-FIGURE PASS: every figure/object gets own atomic check — silhouette readable? head separated from shoulders? eyes only where eyes belong? limbs count/merge? identity anchors present and correct color bound to correct object?
5. REFERENCE DIFF: place render vs staged reference side by side (mentally or composite file); list differences region by region. Reference is ground truth; memory/text description is not.
6. BINARY QUESTIONS only: "Is the star skin-colored? yes/no" beats "looks good". Uncertain = fail until zoomed.
7. ADVERSARIAL PASS: assume slop; hunt the three worst defects before the user has to. Name them in delivery even when shipping.
8. CRITIC LOOP decision (research-backed): STOP (all must-pass pass) / CONTINUE (one defect, edit/regenerate smallest change) / BACKTRACK (previous version better, restore) / RESTART (composition fundamentally wrong, simplify load). Never blind re-roll same prompt.
9. LOG: verdict + dominant defect + general rule into feedback log same session. Mistake without recorded general rule = will repeat.

## Known failure classes (check every time)
Attribute binding swaps (color on wrong object), count errors (fingers/eyes/limbs), spatial merge (figures melting into background/each other), identity drift (generic face, wrong outfit colors), text gibberish, over-render gloss (hyper-detail/hatching/saturation = AI poster slop vs flat cel/clean design), clutter load (too many subjects/props/typography), edge artifacts, uncanny face (narrow/goofy grin), secondary-figure neglect.

## Research basis / Provenance (concepts, own words; no code copied)
- Iterative refinement with VLM critic beats parallel sampling for compositional prompts (+16.9% all-correct ConceptMix, +13.8% T2I-CompBench spatial): generate → critic compares vs target → targeted edit → verifier scores; actions STOP/BACKTRACK/RESTART/CONTINUE. (Jaiswal et al., arXiv:2601.15286)
- Process-driven Plan→Sketch→Inspect→Refine interleaving catches spatial/attribute conflicts mid-generation. (Zhang et al., arXiv:2604.04746)
- GenEval / T2I-CompBench: atomic checks for binding, count, position, relations; spatial relations hardest. Score atoms, never holistic vibe.

## Calibration addendum
Self-pass ≠ the user pass. Inspection must produce side-by-side reference composite + region crops + atom scores; absent that, verdict is "uninspected draft". Two rejects same class = stop, system fix, new reference/route, no re-roll.
