---
name: capri-image-creation
description: "ANY image creation editing art direction generate realistic character image identity anchors picture artwork. Router first, then specialist. Not 3D models."
---
# capri-image-creation — image router
Use when: any image creation/editing/art direction — generate, edit preserving identity, realistic/anime/3D/product/poster/social/game art, character consistency, prompt briefs, critique, iterating a render. Load BEFORE generating; then specialist: named character → capri-character-image; thumbnail/discovery → capri-thumbnail-media; 3D asset/render → capri-visual-3d-pipeline; page visual → capri-design + capri-anti-slop-design; critique-only → capri-design-critique; replication → capri-visual-imagination; anatomy → capri-anatomy; inspection → capri-visual-inspection.
Not for: finding existing photos, identifying people, deterministic diagrams (code/SVG), video, evidence screenshots.
Core rules: reference first, never text-only for named subjects · critique the render, not the prompt · one job, one focal read · inspect full + use size before shipping · one defect/variable per iteration, preserve what worked · user taste judges; self-inspection unreliable · free/native first, paid only with approval.

## Brief (write it, even for one-liners)
State defaults instead of interrogating. Job/audience/surface + size + 2-second read · operation (create/edit/reference/series/critique) · subject+action, emotion with visible cause · format/aspect/safe zones, exact text or explicitly none · medium/style/era/palette (3-4 colours, ratios), avoid-list · ≤7 atomic must-pass constraints (identity anchors, count, colour-object binding, positions, wardrobe, text, exclusions) · unknowns marked unknown — never fabricate references, views, product facts, or performance claims.

## References + DNA
2-3 human-made/official genre references when quality matters, each with a role (identity/pose/composition/light/palette/typography/environment); extract steal/avoid per role, never copy art/IP wholesale. Reference passed to model: name position+role ("first image = identity only, ignore background"). No reference = say so, lower confidence. Accepted outputs = golden references; rejected = negative examples with defect named.
Recurring subject/series: write DNA/style bible once, reuse verbatim — 5-8 identity anchors (silhouette, hair/face marks, signature colours/objects, proportions, materials), palette+light+finish+composition habits, typography; allowed variations (pose/setting/crop/expression) vs confirm-first (identity/outfit/age/logo/palette); golden set front/three-quarter/close-up/full when available, missing view = unknown.

## Composition + prompt
Spatial brief: focal size/position, ≤1 secondary, fore/mid/background depth, horizon, gaze/action + light direction, negative space, text zone, crop safety; lock what must not move. Shot scale/angle/lens deliberate (35/50/85mm cues for photo). Light = source/direction/hard-soft/temperature/contrast. Colour dominant/support/accent; grayscale value read must work. Plain background default; load budget 1 focal + max 1 secondary — compositional overload is the top slop cause (binding/count/position fail first).
Prompt order: purpose/format → subject+DNA anchors → action/relation → setting → composition/camera → light → medium/style/material → palette → exact text quoted → short hard constraints. Precise nouns/verbs over adjective stacks; bind attributes per object ("red scarf on left figure"); simplify load before adding detail. Positive anchoring carries the brief; exclusions only protect. Coherent cues only. Text ≤4 words for discovery; deterministic overlay in code when spelling/brand precision matters. Edits: CHANGE ONLY [delta] / PRESERVE IDENTICALLY [identity, layout, light, palette, background]; name edge relighting on background change; one delta per iteration.
Finish match: prompt the medium's real finish (TV anime = flat cel, two-tone shadow, limited palette; style tokens "TV anime screenshot, simple shapes, flat colors, minimal detail, no gradients, no painterly rendering, no realistic lighting"). Hyper-detail/gloss cues = poster slop. Anime reference = actual episode still, not poster/key visual. Complex secondary figure: generate/study alone and approve before compositing — two-figure generation melts the secondary.


## Medium-specific visual reasoning (mandatory before prompt construction)
Declare the medium first; never blend visual grammars by default. Choose exactly one primary mode and its source language:
- **Manga**: page/panel grammar, ink line, screentone/hatching, panel crop, motion marks, black/white or explicitly specified manga-colour treatment. Manga is not automatically an anime screenshot.
- **TV anime / anime film**: animation-frame grammar, model-sheet proportions, cel/limited shading, line economy, episode-specific palette and lighting. Do not import manga hatching, panel effects, or painterly poster finish unless the reference actually contains them.
- **Photorealism / live-action**: camera, lens, exposure, skin/material response and physically plausible lighting. Plastic-skin checks belong here, not in anime/manga scoring.
- Other media (game render, illustration, 3D) get their own explicit material, geometry, shading and framing grammar.
Medium declaration must include source type (manga panel / episode still / film frame / game capture / photograph / illustration), era/series version where relevant, and colour treatment. If the requested source is ambiguous, ask or label the interpretation instead of silently switching media.

## Spatial world model (one coherent axis)
Do not prompt gaze, aim, torso, feet, domain/environment, shrine, horizon and camera as disconnected coordinates. Build one scene coordinate model:
- Declare the primary world axis / facing direction and camera side.
- Align subject gaze, head, shoulders, pelvis, feet, weapon/ability aim, domain or shrine orientation, and relevant horizon/perspective cues to that axis unless a deliberate counter-rotation is specified.
- Define subject position, distance and scale relative to the domain/environment, not merely "center".
- For side-view compositions, widen the framing by roughly 0.5x when needed to preserve the subject, domain and spatial relationship; state what must remain inside frame.
- State the camera-relative left/right and near/far relations to prevent ambiguous directions.
- Treat intentional exceptions (twist, recoil, looking back, crossed aim) as explicit deviations from the primary axis.

## Semantic separation: place, technique, effect
Keep scene ontology separate:
- **Domain / environment** = a place or spatial field with boundaries, orientation, scale and relation to the subject.
- **Ability / technique** = an action or process performed by a character.
- **Effect / manifestation** = the visible result of that technique.
Never turn an ability into a location, or a location into a projectile/prop. Describe the place first, then the technique, then its visible manifestation and trajectory. Bind each to its owner and spatial origin.

## Reference contamination and entity accounting
References are evidence, not a bag of objects to copy. For every supplied image, record:
- What to take (identity, pose, anatomy, composition, medium, palette, location, technique).
- What to ignore/remove (unwanted characters, props, text, logos, effects, background elements, panels, watermarks).
- Which details are authoritative and which are incidental.
Before generation, count the intended people and named entities explicitly. State exact count, identify each person and position, and explicitly exclude every unwanted person visible in the reference. Never allow a reference-only extra character to leak into the scene. For multi-character scenes, each figure needs its own identity and position anchors.

## Empty-space and surface integrity
An empty wall, panel, signboard, banner, screen, floor, sky or other surface is an intentional state, not an invitation to invent content. Explicitly label surfaces that must remain blank, clean, unmarked and free of text, symbols, props or decoration. Do not add a sign, logo, writing, pattern or object merely to fill negative space. If the user asks for an empty surface, preserve its emptiness as a must-pass atom.

## Written-slot prompt compiler (before every generation)
Do not jump from an internal mental summary to a short prompt. Fill and inspect the written slots first, then compile them into the final model prompt. Missing information must be marked unknown or resolved, never silently guessed:
1. **Medium/source**: exact visual grammar and reference type.
2. **Subject/entity ledger**: exact people/objects count, identity, ownership and positions.
3. **Scene ontology**: places/domains, techniques, effects and their relations.
4. **World axis**: facing direction, camera side, gaze, body, aim, feet, environment and horizon alignment.
5. **Spatial layout**: center/offset, scale, distances, near/far, framing and crop safety.
6. **Reference roles**: what to preserve and what to exclude from each reference.
7. **Surface state**: what is blank and what may contain detail or text.
8. **Visual finish**: medium-specific line, shading, palette, texture, lighting and effects.
9. **Hard constraints**: short binary must-pass list, including exact count and forbidden additions.
10. **Final prompt audit**: resolve contradictions, verify every named entity and relation, remove redundant adjectives, then submit.
The final prompt may be concise, but the written slot specification must exist first. Keep it as the working record for later comparison.

## Conditional evaluation
Never apply one universal realism checklist to every medium:
- Manga/anime: identity/model-sheet fidelity, line language, proportions, cel/screentone treatment, palette, panel/shot grammar, pose readability, world-axis coherence, entity count, spatial relations and effect design.
- Photorealism/live action: anatomy, camera plausibility, skin/material response, lighting, depth, texture and photographic finish.
- Game/3D: silhouette, geometry, material response, camera, scale, rig/pose and render-engine consistency.
A defect category is relevant only when the chosen medium requires it. "Plastic skin" is not a valid anime/manga criticism unless the image is deliberately using realistic skin rendering.

## Generation
Options/direction unclear: 3 meaningfully different concepts (story/formula/composition, not recolours), contact-sheet at use size. Direction clear: one strong draft, inspect, repair — don't farm variants to avoid deciding. Series: lock DNA+golden reference, vary one axis, check set side by side. Respect tool limits; state ungenerated count; never invent parameters/seeds/capabilities. Every generation ties to the stated topic/deliverable — no filler variations.

## Hard gates from observed failures (2026-12-20)
- **Topic lock:** Keep the user's named subject, matchup, scene, and requested referent fixed across a series. Never substitute a different character, franchise, setting, or "learning example" to demonstrate improvement. If the exact panel/scene is ambiguous, ask one focused question or use a clearly labelled interpretation; do not silently guess.
- **Figure structure before detail:** Before generating any figure, load `capri-anatomy`. Put the full body chain in the first prompt where visible: pelvis/ribcage orientation, spine continuity, limb count and attachment, joint direction, knee-to-toe alignment, hand/thumb orientation, foot/sole direction, and gravity/contact. Don't postpone anatomy knowledge until after a failure.
- **Whole-image regression after every edit:** An edit can redraw supposedly preserved regions. Inspect the complete image again, then inspect the target crop and neighbouring regions. A local fix is not accepted if it breaks the head, hands, feet, identity, pose, framing, or any previously passing atom.
- **Inspection travels with the image:** Show a concise inspection report with the generated image: must-pass atoms, visible passes, failures/uncertainties, and the next repair if one is needed. Never send an image first and defer the inspection report.
- **Self-score is provisional:** Compare against staged references atom by atom. If face/hands/feet or other critical regions were not crop-checked, do not issue a confident score. Any atom ≤3/10 caps the total at 6/10; topic drift caps it at 5/10. Label self-evaluation as a draft until user calibration supports stronger confidence. User verdict overrides self-pass.
- **Repair the system, not just the image:** A repeated defect must update its prevention gate and eval case. Replace obsolete rules with better-supported corrections; do not accumulate contradictory advice. No capability-improvement claim without comparable reruns and user verdict evidence.

## Inspection + scoring (atomic, no averaging away failure)
Actual render at full size + use size (thumbnail 320/168px, icon 150px, mobile width) + crop/safe-zone + grayscale when contrast matters. Side-by-side composite render+reference, region crops, score atoms vs reference not memory; no diff shown = inspection didn't happen.
Score each must-pass pass/fail/uncertain: adherence (identity, count, binding, relations, wardrobe/logo, exact text, exclusions) · craft (hierarchy, silhouette, anatomy/hands, perspective, light coherence, material realism, colour restraint, crop safety) · fit (genre language, audience, truthfulness, distinctiveness, user taste). Critical fail (identity/text/anatomy/truthfulness/unbriefed drift) = not shippable however pretty. Separate adherence/quality/preference, never one holistic score. High-stakes: unprimed second-eyes critique, concrete visible defects only. Present as draft with defects, never "pass", until user verdict pattern proves calibration; user verdict overrides self-pass. Judge harshly: garbage = say garbage, name why, no softening.

## Defect → repair (diff: FIX/ADD/MOVE/KEEP/DEL, one variable)
Identity drift → DNA anchors verbatim, golden-reference role, simplify load. Attribute swap/colour bleed → restate binding, fewer subjects, spatial separation, deterministic recolour. Count/extra limbs → explicit count+spacing, less overlap, reframe. Anatomy/hands → simpler pose, hands naturally occupied, wider shot; never ship thumbnail-plausible/full-size-broken when full size is the use. Clutter/weak focal → remove secondary, enlarge focal, plain background, ≤1 mark. Plastic light/material → source+direction+softness, real weave/grain/pores, less glow/gradient. Text gibberish → fewer words, bigger zone, overlay, spell-check letter by letter. Scene/wardrobe drift → coherent positive anchors, remove contradictory cues. Style slop → genre references, specific palette/proportions, remove universal-pretty cues.
Critic loop each render: STOP / CONTINUE one-defect / BACKTRACK restore accepted / RESTART simplify. Edit = redraw risk: full regression check; edit trades defect → backtrack. Max 2 edits then restart fresh; max 2 re-rolls per brief without new reference/route. 2 consecutive user rejects in same class = STOP generating, fix system, ask for example or change route. Blind re-rolls banned. Stop when must-pass all pass and weakest craft item acceptable, or budget hit with remaining defect stated.

## Learning + eval
After any verdict or 2+ iterations, log in `references/FEEDBACK-LOG.md` (+ ledger for substantial work): surface/genre, brief, references, winning/losing delta, atomic scores, dominant defect, user words verbatim, rule extracted, confidence, validity scope. Every defect → taxonomy class (`references/MISTAKE-TAXONOMY.md`) + gate/eval update same session; fixing one image without fixing the system is failure. Promote to rule only after it changed an outcome or user corrected it; single anecdote = hypothesis. Cap active rules; merge/invalidate superseded with successor, never silent-delete.
`references/EVAL-SET.md`: labelled cases (character, thumbnail, product, poster/text, edit-preservation, series, spatial/count/binding, style). On skill/model change run subset: atomic pass rate, critical fails, iterations-to-accept, user verdict, tokens/images per accepted image. Improvement claimed only from eval reruns + verdicts + trend; writing rules ≠ better. Fetch map: `references/FETCH-MAP.md`; scores: `references/SCORE-LEDGER.md`.
Delivery: image as deliverable, brief verdict (passes, known defect, change from last). Evidence in records, not unsolicited dumps. Copyrighted characters = fan-work within platform rules, no affiliation claim, no ripped assets; adults as adults, no unbriefed sexualisation drift; no paid provider/LoRA/face templates/external upload without approval.

Provenance: own Notion design/visual/photorealistic doctrine (cold). MIT patterns adapted own words: HamzaLY/universal-image-generation (classify, layered prompt, Delta+Invariants, style bible, QA — provider/paid routing rejected), wice2261-ux/atelier-board (spatial brief, FIX/ADD/MOVE/KEEP/DEL — app rejected), djghosh13/geneval + Karine-Huang/T2I-CompBench (atomic eval), SHI-Labs/ImgEval Apache-2.0 (separate scores). Held: unverified-licence/paid-API prompt packs, bulk collections.

## Visual reasoning (general)
- Medium split: manga (ink/screentone/panel) vs anime (flat cel/color) vs real; declare first, never mix grammars. Domain=place, ability=technique, effect=visual result; wrong class=wrong image.
- Written slots before generation: medium/class/entity ledger exact count/reference roles+contamination to remove/camera+zoom/position/one world axis (gaze=aim=body=architecture=horizon)/anatomy/exclusions/atom checklist. Missing slot=model invents it (sign, duplicate person). Clean the reference itself when words cannot remove contamination.
- Empty surfaces stay empty unless filled explicitly; no text/plaque/sign unless in reference.
- Learn from real human work first: staged frame or whole reference video fullscreen, focus only on the work, rewatch only missed details. Scope=prompt only, no extra characters/scenes.
- Gaze lock; design-lock every visible character or remove them; reference characters not in prompt are contamination.
- Inspect the whole image against the slots; a failed atom (count, gaze, identity, medium, exclusions) caps the result. User verdict overrides self-score.
