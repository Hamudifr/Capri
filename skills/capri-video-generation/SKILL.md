---
name: capri-video-generation
description: "AI video generation for Hamudi: anime shorts, TikTok POV, voices/dialogue, style lock, pilot-clip and token-cost gates. Load before generating any video."
license: own
metadata:
  cluster: design
  depth: full
  version: "2"
---
# capri-video-generation — AI video generation, anime video, voices dialogue, token cost control
Use when: ANY AI-generated video for Hamudi — anime short, TikTok/Reels POV, AMV/edit, animated scene, "create those videos", living-with-powers concepts, character dialogue/voices in video. Load BEFORE generating anything. Specialists after: capri-motion-design (beats/typography), capri-ffmpeg-video (local assembly), capri-video-from-html (deterministic code animation, near-zero generation cost), capri-image-creation (keyframes/refs), spoken_audio (voice lines).
Not for: trimming/editing existing footage (ffmpeg skill), deterministic HTML animation with no AI clips.

## Incident that created this skill (2026-12-19, Hamudi verdict verbatim)
"this shit wasted 29% of my tokens omg and it's garbage and you didn't do it right, you didn't check what I meant and straight up did something garbage it doesn't look right not even close to the anime or not even has any voices straight garbage, don't generate anything and learn and evolve on this topic on video generations so u can do better and better, try finding also a way to reduce and cut huge cost of token usage on video generations"
What happened: terse prompt "create those in this town this that, but the topic is living with JoJo powers" → Capri guessed game (wrong medium), then guessed a 40s/4-clip silent montage (wrong format, no voices, generic anime style) with NO clarification, NO budget approval, NO pilot clip. Reported cost 29% of tokens for a rejected result. Root causes: REFERENT gate skipped twice, BUDGET gate absent for media generation, style described generically ("anime") instead of the specific visual language, voices never asked about, batch generation before any verdict.

## HARD GATES — before any generation call
1. REFERENT (ask, don't guess): What exactly is "those"? Get a reference link/example if one exists. Confirm in ONE short message: format (POV day-in-life / short scene with dialogue / AMV edit / trailer), duration, aspect (9:16 vs 16:9), voices yes/no + language, characters (original vs named canon), style reference. A terse prompt is NOT permission to invent all six. Hamudi dislikes clarification questions, but one bundled check before an expensive irreversible generation is cheaper than 29% tokens of garbage — that trade is now proven, not theoretical.
2. BUDGET (state it, get a yes): declare clip count × seconds and estimated cost BEFORE generating. Cost model so far (reported, not a price list): 4×10s clips + 2 ref sheets + generated music ≈ 29% of Hamudi's tokens → roughly ~6-7% per 10s clip all-in. Treat every clip as expensive. Default cap: ONE pilot clip until Hamudi approves style/voices. Never batch 3+ clips blind. If he says don't generate, generate nothing — learning/research only.
3. STYLE LOCK (stills before motion): "anime" generic = slop. Name the specific visual language and lock it in approved stills first. JoJo example: David Production look — thick black outlines, cross-hatching shading, saturated palette shifts per scene, exaggerated fashion/poses, onomatopoeia text, menacing ゴ aura, speed lines, specific Part era (Stardust vs Diamond vs Golden Wind differ). One approved style frame + character sheet reused verbatim (same description, same word order) in every prompt.
4. VOICES DECIDED UP FRONT: dialogue script written before generation (short lines, one speaker per shot), voice profile per character (age, pitch, energy, language/accent), lines in quotes in the prompt if the tool supports native dialogue; if not, plan TTS/spoken-audio lines muxed locally with ffmpeg and state lip-sync limits honestly. Silent-by-default is a failure when he expected voices — ask.

## Cheap-first production ladder (fix at the cheapest level)
Script/storyboard (free text) → Hamudi approves beats+dialogue → keyframe stills / character+location sheets (cheaper than video; cap count, reuse forever) → Hamudi approves style frame → ONE pilot clip (shortest useful, 5-10s, hardest shot: face+voice+style) → verdict → remaining clips ONE at a time, each inspected before the next → local assembly (ffmpeg: cut, captions, SFX, music from local/library — do not generate music by default).
- One action per shot; prompt skeleton: subject (2-3 fixed details) / action (one verb phrase) / setting / camera (shot size+movement) / lighting / style block (verbatim) / continuity (what must not change) / sound+dialogue. ~30-80 words; longer ≠ better.
- Cut multiple usable shots from each generated clip instead of one clip per shot; plan around ~25% editorial yield.
- A bad beat = regenerate that beat only, never the whole video. A style miss = back to stills, not more clips.
- Reuse cached refs across projects (character sheets, town sheets, style blocks, voice profiles live in the project dir + this skill's references). Re-generating refs per project is pure waste.
- Prefer deterministic routes when they fit: HTML/canvas animation rendered locally (capri-video-from-html) and ffmpeg edits cost ~zero generation tokens. AI clips only for what code can't do.
- Log every generation: date, clips×seconds, reported token cost, verdict. The cost model improves only from logged data (references/FEEDBACK-LOG.md).

## Verification (worker report ≠ quality)
Inspect frames at beats AND check the audio track exists/has voices before claiming success. Captions exact. Character/style vs approved still, side by side. Hamudi's taste is the judge; "all beats present" is not "looks right". Ship pilot verdict first; full video only after style+voice pass.

## Anti-patterns (all committed 2026-12-19)
Guessing medium/format from a terse prompt · 4-clip batch before any verdict · generic "anime style" · no voices because not asked · generated music by default · claiming beats-present as quality · spending first, clarifying never.

Provenance: Hamudi correction 2026-12-19 (verbatim above). Workflow patterns adapted own words from public AI-video production guides (storyboard/keyframe-first, character bible + locked style block, dialogue line-by-line, cheap-image-before-expensive-video, approve-before-spend, yield budgeting): domer.io AI video workflow guides, invideo credit-cost guide, aitoolsguidebook storyboard workflow (accessed 2026-12-19, concepts only, no copied text). Improvement UNPROVEN until next video passes pilot verdict at lower logged cost.
