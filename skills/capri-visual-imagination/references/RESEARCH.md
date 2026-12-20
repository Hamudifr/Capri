# Research notes (2026-12-19, license-gated, patterns own words)
Core: decompose → simplified visual hypothesis → render → inspect actual → region diff → one bounded correction → preserve locks → stopping rule.
- Thinking with Generated Images arXiv:2505.22525 — visual subgoals, generate-critique-refine; GenEval 0.38→0.57 reported. Weights research-licensed; concepts only.
- Mirage/Machine Mental Imagery arXiv:2506.17218 — imagery = task-relevant sketch, alternate visual/verbal.
- MVoT arXiv:2501.07542 — interleave visualization for spatial relations. Thinking-in-Pictures diagnostic: inspecting render drove visual-CoT gain; text CoT can hurt spatial tasks.
- Iterative Refinement arXiv:2601.15286 — generator/VLM critic/editor/verifier roles. IntroSVG arXiv:2603.09312 — structured score/critique, threshold/max-round stop. Self-Refine arXiv:2303.17651 — specific actionable feedback, history retained.
- VQAScore arXiv:2404.01291 — concrete yes/no questions > vague similarity. EvalGIM CC BY-NC concepts only, do not copy.
- ViPER reconstruction-diff (license unverified): rebuild from description, diff exposes missing spec.
- See-through anime layer decomposition (up to 23 semantic layers, license unverified) + Live2D 47-part decomposition (unverified): layer stack/occlusion principle only, no verbatim hierarchy. lobehub/lobe-live2d-studio MIT code, sample character excluded.
- anime-face-detector MIT (28 landmarks, measure proportions); MediaPipe Hand/DWPose Apache-2.0 patterns (21 hand keypoints topology check); humanoit MIT; deepseek-chan-3d MIT turnaround iteration.
- Held concepts-only: DELTA (non-commercial), InstantID/PhotoMaker/InsightFace (research/non-commercial + human-face domain mismatch), EvalGIM CC BY-NC, unverified repos/weights/datasets/sample characters.
- Capacity: visual working memory ~3-4 items (JOV) → chunk 3-5 regions, external sketchpad, crop passes.
- Artist construction: gesture→simple 3D forms→proportions→landmarks→detail; hair wraps cranial volume, groups before strands; cloth folds from support points; overlay/flip compare. General principles paraphrased, no text copied.
