# Fetch map — where to get truth before generating (never model weights alone)
Rule: look and check with real sources — skills, references, research, and your own eyes — before generating.

## Before any image generation
1. Skill search: router capri-image-creation + topic skill (character/thumbnail/design/3d/etc.) + capri-visual-inspection. Read SKILL.md files, not summaries.
2. Project doctrine: fetch the relevant design/visual-production notes via search, section-first, never a whole log or page collection.
3. Reference images: search for official art / primary references, stage candidates, read the staged file to verify the subject, and pass it to generation with its role stated in the prompt. Never pass an unstaged or unverified reference.
4. Facts/lore: search and open primary/wiki sources; summarize in own words; label uncertainty (e.g. manga-only parts).
5. GitHub patterns: license-gated only (MIT/BSD/Apache/CC0 copy+improve with attribution; GPL/non-commercial concepts only). Verify the LICENSE file directly.
6. Research papers: search arXiv for generation/eval methods; adopt concepts, cite in skill provenance. Useful families: iterative VLM-critic refinement, process-driven plan-sketch-inspect-refine, atomic compositional eval (GenEval/T2I-CompBench style).

## After generation
- Eye protocol (capri-visual-inspection): full-size, use-size, region crops, per-figure, reference diff, binary questions, adversarial defect hunt, critic-loop decision.
- Record the outcome, the defect class, and any general rule in the owning skill — the transferable lesson, not a dated log entry.
- Eval: rerun the skill's labelled cases when it changes; record images spent and iterations-to-accept.
