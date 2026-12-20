---
name: capri-gamedev
description: "Game development skills across Godot Unity Unreal Phaser three.js Bevy pygame. Use building games."
license: Apache-2.0
metadata:
  cluster: engineering
  depth: workflow
  version: "2"
---
# capri-gamedev
**When:** building games for/with Hamudi — currently dependency-light browser game first; engine work (Godot/Unity/Unreal/Phaser/three.js/Bevy/pygame) when chosen.
**Workflow:** 1) Router: load right engine skill/docs, pin engine versions, official docs basis — never guess APIs. 2) Core loop first: smallest playable slice, real input/feedback, then content/polish. 3) Playtest evidence: run it, screenshot/record, check fps, mobile width, keyboard/touch. 4) Iterate on feel (timing, difficulty curve) from observed play, not theory.
**Gates/evidence:** playable build verified in browser/engine; performance measured; 'Lantern Dash' is benchmark fixture, not Hamudi's concept — don't confuse.
**Anti-patterns:** engine tourism without shipping; asset-store dependence/license risk; generic template game; paid services without approval.
**Capri:** Hamudi taste gate on visuals; claim/ledger for build sessions; token economy via small slices and targeted docs.
Provenance: adapted pattern from gamedev-skills/awesome-gamedev-agent-skills, Apache-2.0, https://github.com/gamedev-skills/awesome-gamedev-agent-skills. Installed 2026-12-19 from GitHub Trending weekly, rewritten for Capri/Hamudi, no copied text.

## Deepened 2026-12-19 (universe engine + Hamudi learn/copy/improve directive)
- **Simulation games route to capri-simulation-engine first** (N-body, gravity, galaxy/solar, physics engines): units, integrator-by-regime, Barnes-Hut error budget, IC realism, validation suite, mobile WASM. Gamedev owns loop/feel/input; simulation skill owns physics truth.
- **Copy rule:** code only from MIT/BSD/Apache with attribution + provenance, then improve with tests/bench delta. GPL (REBOUND) and unlicensed repos: concepts from papers only / held. Verify license from LICENSE file, never search metadata (all None 2026-12-19).
- **Engine pattern proven:** C17 freestanding core, same file native tests + wasm32, no JS mirror, single-file offline mobile HTML (70KB 3D), touch orbit/pinch/pan, adaptive quality from frame time. Framework (three.js MIT) only when raw WebGL is outgrown.
- **Evidence:** playable + measured (ms/step native+WASM, energy/momentum drift, domain observable like flat rotation curve), screenshot from real positions in files, honest limits stated (exaggerated radii, scaled units, smooth halo).
- **Topic-skill-first** (thumbnail slop lesson): load specialist skill + human references before generating/building; critique artifact not prompt; Hamudi verdicts into feedback log; no improvement claim without comparable inspected iterations/eval.
- Queue: galaxy collision/expansion presets, save/load+inspector, Wisdom-Holman clean-room, WebGPU compute w/ fallback. Detail: capri-simulation-engine/SKILL.md.
