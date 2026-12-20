# Fetch map — where Capri gets truth before generating (never model weights alone)
Hamudi directive 2026-12-19: use browser to look/check, skills that show where to fetch from Notion, research papers, eyes.

## Before any image generation
1. Skill search: router capri-image-creation + topic skill (character/thumbnail/design/3d/jojo/etc.) + capri-visual-inspection. Read SKILL.md files, not summaries.
2. Notion doctrine (Hamudi's own, fetch via Notion connector search/fetch, snapshot-first, never whole ledger):
   - Multidisciplinary Design Craft 438ac690-5d26-81d9-9263-cf06dddfdbd5
   - Visual Production 435ac690-5d26-81bf-9c7a-c65d50a8c819
   - Photorealistic Prompting 437ac690-5d26-819e-b096-d2b72cf18297
   - HOT CORE index 43bac690-5d26-81c5-bd07-e7e750111996 → Snapshot v5 → topic channel → ledger search (append verdicts batched)
3. Reference images: /opt/hatch/bin/image-search "<character> official art" → stage candidate_ref → muse.read staged file to verify subject → pass path in media.image_gen images[] with role stated in prompt. Never curl-download reference for generation; never pass unstaged.
4. Facts/lore: browser.search + open primary/wiki sources; summarize own words; label uncertainty (e.g. manga-only parts).
5. GitHub patterns: license-gated only (MIT/BSD/Apache/CC0 copy+improve with attribution; GPL/non-commercial concepts only). Verify LICENSE file directly.
6. Research papers: arXiv search for generation/eval methods; adopt concepts, cite in skill provenance. Current: iterative VLM-critic refinement (2601.15286), process-driven plan-sketch-inspect-refine (2604.04746), GenEval/T2I-CompBench atomic eval.

## After generation
- Eye protocol (capri-visual-inspection): full-size, use-size, region crops, per-figure, reference diff, binary questions, adversarial defect hunt, critic-loop decision.
- Log verdict/defect/general rule: references/FEEDBACK-LOG.md + MISTAKE-TAXONOMY.md + memory; Notion ledger batched.
- Eval: references/EVAL-SET.md cases rerun when skill changes; images spent + iterations-to-accept recorded.
