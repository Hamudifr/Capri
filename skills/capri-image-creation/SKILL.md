---
name: capri-image-creation
description: "ANY image creation editing art direction generate realistic character image identity anchors picture artwork. Router first, then specialist. Not 3D models."
license: own
metadata:
  cluster: design
  depth: full
  version: "2"
---
# capri-image-creation — generate edit image picture artwork, art direction, prompt, critique, iteration, learning
Use when: ANY image creation/editing/art-direction for Hamudi — generate a picture, draw/create artwork, edit a photo/image preserving identity while changing background, realistic/anime/3D/product/poster/social/game art, character consistency, style adaptation, image prompt briefs, visual critique, iterating a render, learning from image feedback. Load BEFORE generating. Specialist skills load after this router: named character -> capri-character-image; thumbnail/discovery -> capri-thumbnail-media; 3D asset/render -> capri-visual-3d-pipeline; page/dashboard visual -> capri-design + capri-anti-slop-design; critique-only -> capri-design-critique.
Not for: finding existing photos (image search), identifying people, diagrams better built deterministically in code/SVG, video (motion skills), screenshots as evidence.

Provenance (2026-12-19, adapted own words, per-pattern, no bulk install):
- Hamudi Notion: Multidisciplinary Design Craft 438ac690-5d26-81d9-9263-cf06dddfdbd5; Visual Production 435ac690-5d26-81bf-9c7a-c65d50a8c819; Photorealistic Prompting 437ac690-5d26-819e-b096-d2b72cf18297. Own material.
- HamzaLY/universal-image-generation, MIT, https://github.com/HamzaLY/universal-image-generation — adopted: classify operation, layered prompt, Delta+Invariants edits, style bible, QA/repair. REJECTED: provider/model routing claims and paid API paths (unverified model names, cost gate); Muse native media only unless Hamudi approves another provider.
- wice2261-ux/atelier-board, MIT, https://github.com/wice2261-ux/atelier-board — adopted pattern only: spatial brief (subject/region/text/accent, z-order, locks, gaze/light/direction arrows), FIX/ADD/MOVE/KEEP/DEL critique diff. REJECTED: installing the app/MCP/ComfyUI dependency.
- djghosh13/geneval + Karine-Huang/T2I-CompBench, MIT — adopted evaluation pattern: atomic checks for presence, count, colour, position, attribute binding, relationships; strict all-constraints pass. No detector install.
- SHI-Labs/ImgEval, Apache-2.0, https://github.com/SHI-Labs/ImgEval — pattern only: separate adherence, quality, preference; never one holistic score. Heavy benchmark stack not installed.
- Held: jack-arturo/skillissue midjourney-iteration (skill declares MIT, repo licence not independently verified; Midjourney login/paid route), RunComfy/fal/Higgsfield/MagicHour and similar paid-API skills, unverified-license prompt packs, bulk skill collections.

## Golden rules (Hamudi corrections, 2026-12-16/18/19)
1. Topic skill + human/official references first. Generating from generic taste = slop. Platform/genre visual language beats universal anime/neon/pretty.
2. Critique the rendered artifact, never the prompt. A successful generation is not brief adherence; score separately (realism can pass while wardrobe/scene drift).
3. One job, one focal read. Name what was removed and why. Distinctive is not automatically good; Hamudi's taste is the judge.
4. Inspect before shipping: full size AND actual use size/crop. Uninspected generation shipped as finished = failure.
5. Iterate smallest high-impact defect, one variable, preserve what worked, keep accepted version retrievable. Restore accepted first after a taste miss.
6. Learn only from evidence: Hamudi feedback + inspected iterations enter memory; hypotheses stay labelled. No improvement claim without >=2 comparable inspected iterations or an eval-set run.
7. Free/native first. No paid provider, credits, LoRA training, face templates, or external upload without Hamudi approval. Copyrighted characters = fan-work within platform rules, no affiliation claim, no ripped assets. Adults presented as adults; no unbriefed sexualisation drift.

## 1. Brief (write it, even for one-liners)
Fill only what matters, state defaults instead of interrogating Hamudi:
- Job/audience/surface: where seen, at what size, what viewer must feel/know/do in 2 seconds.
- Operation: create | edit | reference-driven | series/consistency | critique. Edits use Delta+Invariants (below).
- Subject + action/story: one sentence. Emotion with visible cause, not stock expression.
- Format: aspect, orientation, resolution, safe zones/copy space, text exact wording or explicitly no text.
- Medium/style: photograph/illustration/3D/flat vector/paint; era, finish, palette (3-4 colours, ratios), what to avoid.
- Must-pass constraints (<=7 atomic): identity anchors, count, colours bound to objects, positions, wardrobe, logo/text, exclusions that protect the brief.
- Unknowns: mark unknown, never fabricate references, turnaround views, product facts, or CTR/performance claims.

## 2. References (roles, not vibes)
2-3 human-made/official references in genre when quality matters. Assign each a role: identity, pose, composition, lighting, palette/material, typography, environment. Extract steal/avoid per role; never copy art/IP wholesale. Reference images passed to the model get named by position+role in the prompt ("first image = identity only, ignore its background"). No reference available = say so, lower confidence, lean on DNA/style bible. Approved Hamudi-accepted outputs become golden references; rejected outputs become negative examples with the defect named.

## 3. DNA / style bible (consistency layer)
For recurring character, product, brand, world, or series, write once and reuse verbatim:
- Identity anchors 5-8 non-negotiable (silhouette, hair/face marks, signature colours/objects, proportions, materials).
- Palette + lighting + lens/render finish + composition habits; typography if any.
- Allowed variations (pose, setting, crop, expression) vs requires-confirmation (identity, outfit, age, logo, palette).
- Golden reference set when available: front, three-quarter, close-up, full/context. Missing view = unknown.
Character detail lives in capri-character-image; this layer is the general contract.

## 4. Composition before decoration
Spatial brief in words: focal subject size/position, secondary subject max, foreground/mid/background depth, horizon, gaze/action direction, light direction, negative space, text zone, crop safety. Lock what must not move. Choose shot scale + camera angle + lens feel deliberately (close/medium/wide; low/eye/high; 35/50/85mm cues for photo). Light is a decision: source, direction, hard/soft, colour temperature, contrast, effect on subject. Colour restraint: dominant/support/accent, genre-appropriate brightness, grayscale value read still works.

## 5. Prompt construction (layered, positive, coherent)
Order: purpose/format -> subject+DNA anchors -> action/relation -> setting -> composition/camera -> light -> medium/style/material -> palette -> exact text (quoted) -> short hard constraints.
- Precise nouns/verbs over stacked adjectives; every layer answers a question the model would otherwise invent.
- Bind attributes explicitly ("red scarf on the left figure, blue hat on the right") — binding, count, and position are known failure classes; simplify compositional load before adding detail. Fewer subjects/constraints done right beats dense prompt soup.
- Positive anchoring carries the brief; exclusions only protect (no text/watermark/extra people when relevant). Coherent cues only — contradictory scene/wardrobe/mood cues cause drift.
- Text: exact wording quoted, <=4 words preferred for discovery surfaces; deterministic overlay in code when spelling/brand precision matters instead of asking the model to draw letters.
- Edits: CHANGE ONLY [delta] / PRESERVE IDENTICALLY [identity, layout, light, palette, background]. Name edge relighting when background changes. One delta per iteration.

## 6. Generation strategy
- Options wanted or direction unclear: 3 meaningfully different concepts (different story/formula/composition, not recolours), contact-sheet compare at use size.
- Direction clear: one strong draft, inspect, repair. Do not farm variants to avoid deciding.
- Series: lock DNA/style bible + golden reference first, vary one axis per image, check set coherence side by side.
- Respect tool limits (max 4 images/request here); state how many not generated if asked for more. Never invent model parameters, seeds, or provider capabilities.

## 7. Inspection & scoring (atomic, no averaging away failure)
Inspect actual render full size + shrunk to use size (thumbnail 320/168px, icon 150px, mobile width) + crop/safe-zone + grayscale when contrast matters. Score each must-pass atomic constraint pass/fail/uncertain:
- Adherence: subject/identity anchors, count, attribute binding, spatial relations, wardrobe/product/logo, exact text spelling, exclusions.
- Craft: focal hierarchy first glance, silhouette, anatomy/geometry/hands, perspective, light/shadow coherence, material/skin/hair realism for medium, colour restraint, edge/crop safety.
- Fit: platform/genre language, audience, truthfulness (doesn't promise what product/game lacks), distinctiveness vs generic template, Hamudi taste.
Critical fail (identity, text, anatomy, truthfulness, unbriefed drift) = not shippable regardless of pretty. Name dominant defect + confidence; uncertain stays uncertain. For high-stakes, unprimed second-eyes critique: fresh reviewer, no expected defect disclosed, concrete visible defects only.

## 8. Defect taxonomy -> repair move
- Identity drift / generic face: strengthen DNA anchors verbatim, golden reference role, simplify pose/setting load.
- Attribute swap / colour bleed: restate binding per object, reduce subjects, separate subjects spatially, deterministic recolour/overlay if exact.
- Count/extra limbs/people: reduce crowd/overlap, explicit count + spacing, crop/framing change; edit-remove only with invariants.
- Anatomy/hands: simpler pose, hands hidden/occupied naturally, wider shot; never ship plausible-at-thumbnail but broken at full size when full size is the use.
- Composition clutter / weak focal: remove secondary elements, enlarge focal, plain background, one mark/callout max.
- Light/material plastic: name source+direction+softness, material weave/grain/pores appropriate to medium, reduce glow/gradient pile.
- Text gibberish: fewer words, larger zone, deterministic overlay; check spelling letter by letter.
- Scene/wardrobe drift: coherent positive anchors, remove contradictory cues, restate setting+wardrobe lock.
- Style slop (generic neon/anime/influencer/template): return to genre references, specific palette/proportions, remove universal pretty cues.
Repair as diff: FIX / ADD / MOVE / KEEP / DEL against the brief, one variable, compare same atomic checks. Stop when must-pass all pass and weakest craft item is acceptable to Hamudi, or after agreed iteration budget with honest remaining defect stated. Blind re-rolls without diagnosis are banned.

## 9. Feedback memory & adaptation (how Capri evolves)
After any Hamudi verdict (good/slop/better/worse) or 2+ iterations, record compactly in references/FEEDBACK-LOG.md + Notion ledger for substantial work:
date, surface/genre, brief one-liner, references used, winning/losing prompt delta, atomic scores, dominant defect, Hamudi words verbatim, rule extracted, confidence (verified/reported/inferred), validity (where rule applies / does not).
- Promote to skill rule only after it changed an outcome or Hamudi corrected it; single anecdote = hypothesis with trigger tag.
- Golden references: accepted outputs indexed by genre+DNA; rejected indexed by defect. Retrieve before generating similar work.
- Style adaptation: adapt to Hamudi/genre/platform evidence, never chase novelty; when taste miss, restore accepted, change one variable, retest.
- Cap active rules; merge/revise/invalidate superseded rules with date+successor, never silent-delete history.

## 10. Eval set (proof, not claims)
references/EVAL-SET.md holds labelled cases across character, thumbnail, product, poster/text, edit-preservation, series consistency, spatial/count/binding, style adaptation. Run subset when skill/model changes: same briefs, atomic pass rate, critical fails, iterations-to-accept, Hamudi verdict when available. Compare before/after; judge outside editable surface where possible. Report tokens/images spent per accepted image. A skill change without eval or changed outcome is a hypothesis.

## Delivery
Show image(s) as deliverable; brief verdict: what passes, known defect, what changed from last version. Evidence/comparisons in records, not unsolicited dumps. Save substantial work to Notion ledger + local memory per capri-operations; claim before batch work.

## HARD GATES v2 (2026-12-19, Hamudi: "still slop... save mistakes and fix overall image generation, use browser to look and check, not trusting texts and model weights")
1. FETCH-FIRST GATE: no generation call until (a) router+topic+inspection skills read, (b) reference image staged via image-search and verified by eye for any named character/genre/style, (c) facts checked via browser/Notion fetch map (references/FETCH-MAP.md). Text-only generation for named subjects is banned.
2. LOAD BUDGET: 1 focal + max 1 secondary figure, plain background default, no decorative prop/typography clutter. Compositional overload is the top slop cause (research: multi-object/attribute/spatial prompts fail binding/count/position).
3. FINISH MATCH: prompt the medium's real finish (TV anime = flat cel, two-tone shadow, limited palette, selective hatching). Hyper-detail/saturation/gloss cues = AI poster slop.
4. CRITIC LOOP (Plan→Sketch→Inspect→Refine): after each render run capri-visual-inspection eye protocol; decide STOP/CONTINUE one-defect edit/BACKTRACK restore/RESTART simplify. Known critical defect never presented as finished.
5. MISTAKE→GENERAL RULE: every Hamudi verdict/defect logged same session in FEEDBACK-LOG + MISTAKE-TAXONOMY class + gate/eval update. Fixing one image without fixing the system is failure.
6. EVIDENCE: improvement claimed only from eval reruns + Hamudi verdicts + iterations-to-accept trend. Writing rules ≠ being better.

## HARD GATES v3 (2026-12-19, DIO -10 calibration failure)
1. CALIBRATION: Capri self-inspection is UNRELIABLE for taste/design likeness. Hamudi verdict overrides any self-pass. Present renders as drafts with defects, never "pass" claims, until his verdict pattern proves calibration.
2. SCREENSHOT REFERENCE: for anime style, stage an actual anime episode still (not poster/key visual) and match its simplicity: simple flat shapes, minimal detail, flat color no gradients, limited shading. Poster references cause painterly over-render.
3. SINGLE-SUBJECT FIRST: complex secondary figure (Stand/mecha/creature) generated/studied ALONE and approved before compositing with focal. Two-figure generation repeatedly melts the secondary.
4. STOP RULE: 2 consecutive Hamudi rejects in same class = STOP generating, fix system, ask for his example/reference or change route (edit accepted image, deterministic composite, vector/code). Re-roll budget max 2 per brief without new reference/route.
5. SIDE-BY-SIDE DIFF: composite render+reference one file, region crops, score atoms against reference, not memory. If diff cannot be shown, inspection did not happen.
6. STYLE TOKENS: "TV anime screenshot, simple shapes, flat colors, minimal detail, no gradients, no painterly rendering, no realistic lighting" — detail words are banned for anime stills.

## HARD GATES v4 — deep research (2026-12-19, Hamudi begged)
Research: ~50% generated human images contain anatomy distortion (Distortion-5K); taxonomy proliferation/absence/deformation/fusion. HumanRefiner: detect→pose skeleton→coarse global fix→local inpaint. HandCraft: mask+depth parametric hand restore. VLM critic iterative refinement +16.9% ConceptMix, +13.8% spatial; actions STOP/CONTINUE/BACKTRACK/RESTART, one correction at a time. Character consistency: lock character sheet+style block+reference, vary ONE element, invariants verbatim every prompt, image carries identity text carries scene.
PROTOCOL: (1) Load capri-anatomy BEFORE prompt. (2) Prompt = invariants verbatim + style block + ONE scene variable + full anatomy chain (pelvis front, knee=toe, limb/digit count, head present) + negative anatomy list. (3) Generate. (4) Full-figure regression inspection vs taxonomy 4 classes + anatomy checklist + side-by-side ref, region crops. (5) Critic decision STOP/CONTINUE one-defect/BACKTRACK/RESTART; edit = redraw risk, regression mandatory, if edit trades defect BACKTRACK to previous best. (6) Max 2 edits then restart fresh with corrected prompt, never chain edits. (7) Hamudi verdict = ground truth, log every score.
## REFERENCE-OR-NOTHING (2026-12-19 Hamudi: "you always need reference images of everything you wanna recreate")
No generation recreating anything named/known without staged reference image(s) eye-verified first. Text-only recreation banned, no exceptions for "simple" subjects.
## RELEVANCE GATE (2026-12-19 Morioh filler failure)
Every generation must tie to Hamudi's stated topic/deliverable. No filler variations, no unrelated pretty images to pad a batch. Before generating ask: does this serve topic X? If not, don't generate. Batch items each map to topic aspect.
## REFERENCE QUALITY GATE (2026-12-19 Josuke neon poster)
Reference must match target finish: natural = episode still/design sheet, reject neon VFX posters/fanart/glossy key visual. Eye-verify reference BEFORE generation; slop reference = slop output.
## HONESTY RULE (2026-12-19 Hamudi: "please always be honest")
Judge own output as harshly as Hamudi would. Garbage = say garbage, name why, no "workable/closer" softening, no checklist-pass = design-pass. Self-critique before he asks.
