---
name: capri-thumbnail-media
description: "Thumbnails Roblox/YouTube/game discovery, posters, social visuals. Load image-creation first, inspect tiny."
license: own
metadata:
  cluster: design
  depth: full
  version: "2"
---
# capri-thumbnail-media — roblox youtube thumbnail poster discovery
Use when: thumbnails (Roblox/YouTube/game discovery), posters, social visuals, game marketing art, image generation briefs, media art direction. Load capri-image-creation FIRST (general system), then this thumbnail specialist BEFORE generating — 2026-12-19 failure: generated Roblox thumbnail without loading Notion design skill, Hamudi judged it slop.
Provenance: adopted 2026-12-19 from Hamudi's own Notion enabled skill "Capri — Multidisciplinary Design Craft & Art Direction" (438ac690-5d26-81d9-9263-cf06dddfdbd5, 24.5k chars) + Visual Production (435ac690-5d26-81bf-9c7a-c65d50a8c819). Own workspace material, condensed/adapted, no external license. Full doctrine stays in Notion; this is the local trigger+procedure.

## Golden rule (Hamudi feedback, twice: 2026-12-16 and 2026-12-19)
Human-made reference first. Generic AI promotional art = slop. Specific platform visual language beats universal anime/neon look. Critique the rendered artifact, not the prompt.

## Roblox thumbnail spec
- 16:9, ideally 1920x1080. Essential content away from bottom metadata area.
- Cartoonish, recognizably Roblox-like: chunky block-proportioned toy characters, readable silhouettes, exaggerated pose/expression, playful staging, saturated but controlled colour. NOT realistic anime key art.
- ONE strong focal character, clear title, few compact callouts max. Game fantasy + title read immediately at discovery (tiny) size.
- Truthful: don't promise features the game lacks, don't claim affiliation, IP as inspiration only.

## Procedure
1. Brief: platform, audience, genre, one fantasy/emotion, exact title text (<=4 words preferred).
2. References: 2-3 real human-made thumbnails in genre; extract composition/proportion/density, note steal/avoid. No reference = say so, lower confidence.
3. Compose: focal character huge, one threat/action, title zone reserved, background supports not competes. Name what was removed and why.
4. Generate/render draft. Inspect actual render full size AND shrunk to ~320px wide: focal clarity, silhouette, title legibility, crop safety, contrast, anatomy/geometry, text spelling.
5. Score 1-5: brief fidelity, first-glance hierarchy, composition, typography, colour restraint, distinctiveness, platform fit. Don't average away a critical failure.
6. Iterate smallest high-impact defect first; compare variants at target size; keep accepted version retrievable; Hamudi taste is judge.
7. Record feedback + what changed in Notion design page / ledger. No improvement claim without >=2 comparable inspected iterations.

## Anti-slop scan (fail = redesign)
Cluttered city/neon overload, multiple competing characters, generic gradient/glow pile, tiny unreadable text, stock shocked-face with no story, prompt-length as substitute for art direction, uninspected generation shipped as finished.

## Evidence upgrade 2026-12-19 — top Roblox games + measured thumbnail studies
Top by 2026 playtime/peak (Roblox Replay reporting): Brookhaven RP, Steal An Egg, 99 Nights in the Forest, Blox Fruits, Adopt Me!; peak Steal An Egg 14M+, Steal a Brainrot 13M+. Current chart leaders also Anime Pixel Legends, Murder Mystery 2. Copy the *new hits'* visual language, not old giants': giants sell on name/logo, breakthrough games show the verb.

Measured patterns (ClipClip, 905 chart games, 6 Nov 2026; correlation among winners, NOT causal CTR proof — Roblox publishes no per-game CTR):
- 72% show character/creature; 46% expressive face (60% Up-and-Coming; busiest quarter 51% vs quietest 29%).
- 57% no words besides logo; 29% 1-3 words; only 14% 4+. Busiest: 62% no words. Default: 0-3 words, top half, never bottom strip (player count covers it; new hits 15% bottom words vs 48% most-visited).
- Logo on only 23% of 2026 biggest new / 19% Up-and-Coming vs 53% old giants. Show what players DO, not logo.
- 66% polished posed 3D scene (83% new hits), 17% plain screenshot — but scene must be the real game: mismatched art ranks lower and bounce counts against play-through.
- Bacon/noob = "you" avatar on 25% chart, 34% Up-and-Coming. Use default-avatar-as-player when no mascot equity.
- Median brightness 48%, blue/orange dominant 60%; genre light: Obby 57%, Party 55%, Simulation 51%, RPG 37.5%, Survival 27%. Match genre, not universal neon.
- Marks players read: glowing prize+rarity, red "!" danger, "?" / silhouette secret, white "+1" pops, NOOB vs PRO / LEVEL 1→999 progression, first-person hands = you doing it, "YOU"+arrow role. One mark max.
- 88% keep 2+ thumbnails; personalization 2-5 active, genuinely different motivations, Roblox-reported +8.5% avg qualified play-through (up to +50%), later +12% avg. Judge plays/play-through + bounce, never clicks alone (same CTR, 18x plays example).

RoAutomation 555 charting games (lasted vs faded): fewer words (39% vs 30% no text; huge lettering 30% vs 40%), expressive face (no-expression 30% vs 38%), median TWO focal subjects, genre-dependent brightness/glow. No difference: polished render, arrows/circles, glowing prize — table stakes, not edge.

## Formula bank (pick one, name it in brief)
1. Verb+Prize+Reaction: player avatar mid-action, oversized prize, one emotion. Default.
2. Heist: stealing/carrying prize while guardian wakes — threat behind, escape direction clear.
3. Twist visible: impossible/secret thing revealed ("?" silhouette opened).
4. Reaction close: face reacting to in-scene threat (not stock shock; cause visible in frame).
5. Progression: NOOB vs PRO / LEVEL 1→999 split, same character both sides.
6. First-person hands: tool/action POV, prize ahead.
Anti-formulas: logo poster, lobby shot, feature collage, city/neon backdrop with no verb, text wall, copied competitor tile.

## Adopted GitHub patterns (adapted own words, license-gated, 2026-12-19)
- ArnavPuri/designskills (MIT, https://github.com/ArnavPuri/designskills): explore→contact-sheet→commit; self-check spelling/contrast/crop/safe-zone before showing; thumbnail reads at 168px; exact export size; brand context saved once. REJECTED here: paid model keys pipeline — use Muse media + deterministic overlay.
- social-media-skills/skills thumbnail-design (MIT, https://github.com/social-media-skills/skills): promise-not-poster; thumbnail shows / title tells, never repeat; CLICK adapted: Clarify promise, Lead one focal, Invoke emotion, Contrast+concise text (60-30-10, B&W test), Keep testing 3 meaningfully different concepts one variable; never fabricate CTR.
- RZ-Logic/clean-thumbnail-skill (MIT): start from real image/capture; deterministic local text rendering instead of asking image model to draw letters — spelling/spacing/revisions controllable. For Roblox: staged Studio capture or generated scene WITHOUT text, then overlay exact title in code when precision matters.
Held: Higgsfield/MagicHour/SamurAIGPT/muapi/eachlabs/inference.sh skills (MIT text but paid API/credits dependency — pattern noted, not installed); awesome-genmedia/HycJack/hauntinghd (license unverified in check — not adopted); bulk 29/106-skill installs rejected, per-skill only.

## Upgraded procedure v2
1. One-sentence promise: who does what, gets what. Title tells, thumbnail shows.
2. References: 2-3 current genre chart tiles + note formula each uses; steal structure, never art/IP.
3. Generate 3 meaningfully different concepts (different formula/motivation, not recolors) when Hamudi wants options; contact-sheet compare at 320px AND 168px, beside genre tiles if possible.
4. Text: 0-3 words top, deterministic overlay preferred; B&W/grayscale contrast test; bottom strip empty.
5. Score + anti-slop scan; smallest high-impact defect first; keep winner retrievable.
6. If real game: 2-5 active for personalization, keep winner, wait 7 days/update between rounds, judge qualified play-through.
Icon companion: square >=512, test 150x150, one subject, 0-2 words, same palette as thumbnail.
