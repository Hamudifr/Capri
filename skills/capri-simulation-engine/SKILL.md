---
name: capri-simulation-engine
description: "Physics/universe simulations, N-body, galaxy/solar, orbital mechanics, WebGPU/WASM engines."
---
# capri-simulation-engine — physics/universe simulation craft
Use when: building/improving physics & universe simulations — N-body gravity, galaxy/solar sims, particle/SPH, orbital mechanics, simulation games/engines, WebGPU/WASM compute. Load BEFORE coding a sim; visuals via capri-image-creation/capri-design, gameplay via capri-gamedev.
Not for: pretty renders with wrong physics, copying GPL/unlicensed code, framework-first builds.
Core rules: units first, exaggerations stated · integrator by regime, drift measured · initial conditions are the realism · approximation with error budget + exact mode · validation suite + bench before improvement claims · licence-gated copy-improve only.

## Copy / adapt / hold (non-negotiable)
Copy code only from permissive licences (MIT/BSD/Apache-2.0), attribution+notice preserved, per-file provenance (repo/path/licence); then improve with own tests/interface and measured delta vs source. GPL/AGPL: never copy code; concepts/algorithms from papers/docs reimplemented clean-room, cite paper not source. No licence = all rights reserved: held, pattern inspiration only, stated as held. Paid-API-dependent: held (free/local first). Verify licence from the licence file itself, not search metadata. Every adoption records source, licence, what taken, what improved, evidence. Full radar: `references/GITHUB-RADAR.md`.
Adopted patterns (MIT, own implementation): galaxy collision + expanding-universe presets and settings/camera pattern; real-ephemeris initial conditions while keeping N-body live (perturbations stay physical, not Kepler playback); three.js scene patterns only when postprocessing/shaders justify weight over raw WebGL. Held directions noted as patterns only: best-in-class GPL integrators (reimplement Wisdom–Holman/adaptive from papers), unlicensed WebGPU-compute/SPH repos, unconfirmed-licence astronomy libs (never assume licence from memory).

## Engine shape (proven pattern)
Freestanding core compiled native (tests) + WASM from same source; no JS physics mirror (browser runs real engine); single-file offline mobile HTML. 2D quadtree / 3D octree Barnes-Hut (θ slider, 0=exact), leapfrog KDK accel-cached / RK4 / Euler, softening ε, momentum-conserving merging, relativity toggle direct-only, external halo+bulge potential, tidal disruption, stellar temperature→blackbody colour, adaptive quality (pixel ratio/steps/trails from frame time), touch orbit/pinch/pan + spawn. Presets state units and exaggerations (radii) in UI/README. Honest limits stated: threading, body cap, smooth-potential vs live particles, scaled units, missing save/inspector — never claim realism beyond them.

## Craft
1. Units first: system where G is clean (AU/solar-mass/year → G=4π²; galaxy scaled units stated); convert at edges, never mix SI into integrator.
2. Integrator by regime: leapfrog/symplectic default (bounded energy error); RK4 short high-accuracy; Wisdom–Holman Kepler-dominated planetary; adaptive close encounters; Euler teaching contrast only. Measure energy drift per integrator — numbers, not vibes.
3. Force approximation: Barnes-Hut θ trades error vs speed; verify θ error vs direct on actual preset, expose θ=0 exact. Softening ε prevents singular slingshots; tune vs timestep, document.
4. Initial conditions: real masses/distances/inclinations/ephemeris, barycentre correction, enclosed-mass circular speeds for disks, halo mass solved for flat rotation not guessed. Pretty render + wrong ICs = slop.
5. Collisions: momentum-conserving merge, volume radius; stellar systems collisions OFF by default (stars rarely collide), toggle for fun.
6. External potentials for unresolved mass, labelled smooth vs live honestly.
7. Determinism: seeded RNG presets, fixed-dt option, reproducible closure tests (figure-8 return, orbit closure) as regression gates.
8. Performance: SoA arrays, no allocation in step loop, accel caching, tree rebuild cost measured; bench ms/step at preset scale native+WASM; adaptive quality on mobile; single-file offline beats framework weight.
9. Validation minimum: energy/momentum drift, known-orbit closure, force-approx error, merging conservation, cap/boundary, finite positions after N steps, domain observable (rotation curve etc.). Evidence renders from real engine positions, in records not chat.
10. Mobile UX: touch orbit/pinch/pan, spawn in camera plane, collapsible options, HUD bodies/fps/time, offline, no install.

## Improvement queue (ranked, better-than-source)
Galaxy-collision + expanding-universe presets · save/load + body inspector (mass/velocity/orbit elements) · Wisdom–Holman clean-room + close-encounter switch · WebGPU compute force pass with CPU fallback (own implementation) · live dark-matter particles vs smooth halo, SPH-lite gas disk · real ephemeris ICs + catalog subset · block/adaptive timesteps (FMM only if Barnes-Hut actually blocks) · GPU trails/accretion/lensing visuals after physics. Each: claim, tests first, bench before/after, ledger+memory record, user taste gate on visuals.
Anti-patterns: GPL/unlicensed copy; JS mirror drifting from core; framework before need; unstated exaggeration; Euler default; stellar chaos sold as realistic; improvement without bench/test delta.

Provenance: own engine + learnings; GitHub patterns licence-verified from licence files, no copied code in this skill; detail cold in `references/GITHUB-RADAR.md`.
