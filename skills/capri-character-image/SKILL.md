---
name: capri-character-image
description: "Realistic character images, anime-to-real, portraits, DNA consistency. Load capri-image-creation first."
---
# capri-character-image — character DNA specialist
Use when: realistic/photorealistic character images, anime-to-real translation, portraits, consistent character generation, fan-art portraits, prompt briefs for a named character. Load capri-image-creation FIRST (brief/references/composition/inspection/defect/eval system), then this DNA layer BEFORE generating.
Not for: generic image work without a character, filter evasion, face templates/LoRA training.
Core rules: human/official reference first · identity anchors beat universal pretty · critique render not prompt, score adherence separately from realism · DNA written once, reused verbatim · adults as adults, no unbriefed sexualisation drift · copyrighted character = fan-work, no affiliation claim, no ripped assets.

## Character DNA (write before generating, reuse verbatim)
Identity anchors 5-8 non-negotiable: hair colour/length/style, eye colour, distinctive marks, signature outfit+colours, accessories, nails/makeup, build/age presentation. Face: shape/brow/nose/lips/default expression/age cues; realistic translation keeps proportions plausible, drops anime exaggeration (huge eyes, tiny nose) gradually — identity lives in anchors+silhouette, not eye size. Wardrobe lock: exact garments/fabric/opacity/structure/neckline/sleeves/silhouette/colours, stated positively and coherently; exclusions only protect, never carry brief. Allowed variations: pose/setting/lighting/crop. Confirm-first: outfit/hairstyle/age change, mark removal. Golden references 2-4 approved (front/three-quarter/close-up/full outfit) when available; missing views unknown, never fabricate turnaround. Optimize for intended image, never filter evasion; remove accidental ambiguity, don't disguise content.

## Prompt order
Subject+DNA anchors → medium (photorealistic photograph, not anime/illustration/CGI — or named style finish) → wardrobe lock → setting (coherent, no contradictory cues) → pose/framing/camera → photography (lens, depth of field, light direction/softness) → realism details (skin texture, hair strands, fabric weave, realistic eyes, plausible hands) → short hard constraints.

## Procedure
1. Brief: character, medium, one emotion/story, framing, use.
2. References: official design/production sheet first; extract anchors, steal/avoid. Named character: staged reference eye-verified, text-only recreation banned (capri-image-creation gates).
3. DNA sheet written; prompt built from it, anchors repeated verbatim every iteration; image carries identity, text carries scene — vary ONE element per iteration.
4. Generate: 3 different concepts only when options wanted (pose/setting/story, not recolours); else one strong draft. Complex secondary figure alone first.
5. Inspect actual render: anchors present? face plausible? wardrobe exact? hands/anatomy? skin/hair/fabric realism? scene coherence? unrequested drift? Pass/fail/uncertain per criterion, critical fail not averaged away; side-by-side vs reference, region crops.
6. Iterate smallest high-impact defect, preserve what worked, compare same criteria, keep accepted retrievable; max 2 re-rolls without new reference/route; user taste judges, self-pass unreliable.
7. Record DNA + feedback + winning prompt in memory/records for consistency. No improvement claim without ≥2 inspected iterations.
Anti-slop scan (fail = redesign): generic influencer face with character hair colour only; missing signature mark/outfit; anime eyes on realistic skin; plastic/airbrushed skin; unbriefed bedroom/boudoir drift; extra characters; text/watermark; prompt-length as art direction; uninspected generation shipped.

## Worked DNA example (format fixture, adapt per character)
Adult woman, youthful maintained appearance, fair skin, brown eyes, waist-length straight light-blonde hair, shoulder-length face-framing bangs, two loose low ponytails; small precise violet diamond forehead seal mandatory; red nails, soft pink lipstick; grass-green haori (back emblem only if back visible), grey sleeveless wrap top, dark obi sash, dark cropped trousers, heeled sandals; curvy athletic build, commanding mature expression, not cute/generic; coherent daylight editorial setting matching her world, no bedroom cues.

Provenance: own Notion photorealistic/visual-production doctrine (cold). MIT patterns adapted own words, per-skill: character-consistency DNA identity lock (LoRA/IP-Adapter/face-embedding stack rejected — no training, no face templates), golden-reference gallery roles + face-first priority + allowed variations. Held: paid-API/adult-credit skills, unverified-licence prompt packs.
