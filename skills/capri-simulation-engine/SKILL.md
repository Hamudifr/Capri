---
name: capri-simulation-engine
description: "Physics/universe simulations, N-body, galaxy/solar, orbital mechanics, WebGPU/WASM engines."
license: own
metadata:
  cluster: engineering
  depth: full
  version: "2"
---
# capri-simulation-engine — physics universe n-body gravity galaxy orbital simulation wasm webgpu engine
**When:** building/improving physics & universe simulations for Hamudi — N-body gravity, galaxy/solar-system sims, particle/SPH, orbital mechanics, simulation games/engines, WebGPU/WASM compute, realistic universe engine work. Load BEFORE coding a sim; route visuals through capri-image-creation/design, gameplay through capri-gamedev.
**Born:** 2026-12-19, Hamudi directive: "note everything you learn notion and make skill of, look in GitHub and copying their codes that would help you a lot and improve after and much better them." Copy rule below is the license-gated form of that directive.

## Copy / adapt / hold rule (non-negotiable)
- **Copy code only from permissive licenses** (MIT/BSD/Apache-2.0) with attribution + license notice preserved in the file/repo, per-file provenance (repo, commit/path, license). Then improve: our tests, our interface, measured delta vs source.
- **GPL/AGPL (e.g. REBOUND GPLv3): never copy code** into Hamudi's projects. Concepts/algorithms from papers/docs may be reimplemented clean-room; cite the paper, not the GPL source.
- **No license = all rights reserved: held.** Read for understanding of what exists; do not copy code or text. Pattern-level inspiration only, stated as held.
- Paid-API-dependent sims/renderers: held (free/local first).
- Every adoption records: source, license verified from LICENSE file (not search metadata — GitHub search returned license=None for all candidates 2026-12-19; verify by reading LICENSE), what was taken, what was improved, evidence.

## GitHub radar 2026-12-19 (verified licenses)
Adapted (MIT, concepts/patterns, own implementation):
- **angeluriot/Galaxy_simulation** (211★, C++/OpenCL, MIT ©2024 Angel Uriot) — galaxy collision + expanding-universe presets, settings-menu + camera pattern. Adapt: collision preset (two disks, parabolic encounter) + Hubble-expansion mode into our WASM engine; improve: mobile touch + Barnes-Hut CPU (no OpenCL dependency), single-file offline.
- **hyqzz/Solar-Wanderer** (799★, JS, MIT) — 1:1 real-time solar explorer, NASA-data ephemeris pattern. Adapt: real ephemeris initial conditions option; improve: keep N-body live (not just Kepler playback) so perturbations/collisions stay physical.
- **mrdoob/three.js** (MIT) — WebGL scene/camera/controls patterns if rendering outgrows raw WebGL; currently raw WebGL is smaller (70KB single file) — adopt only when postprocessing/shaders justify it.
Held:
- **hannorein/rebound** (1176★, C, **GPLv3**) — best-in-class integrators (WHFast, IAS15, MERCURIUS). Code held; reimplement Wisdom–Holman / adaptive IAS15-style from published papers when planetary accuracy demands it.
- **timokoesters/nbodysim** (512★ Rust), **nuzzles/nbody-wasm-sim** (252★ Rust/WebGPU), **pavelsevecek/OpenSPH** (257★ C++), **pentilm/StellarSolver** (362★ CUDA), **jshor/tycho** (114★ TS) — no LICENSE found at repo root 2026-12-19 → held for copying; WebGPU-compute and SPH directions noted as patterns only.
- **jobovy/galpy** — license file not confirmed in this pass → held until verified (do not assume BSD from memory).

## Our engine state (the thing to improve)
`~/workspace/universe-engine/` — C17 freestanding core, same file native tests + wasm32, no JS physics mirror (browser runs real engine), single-file offline mobile HTML.
- 2D `src/engine.c` quadtree; 3D `src/engine3d.c` **octree Barnes-Hut** (θ slider, 0=exact), leapfrog KDK accel-cached / RK4 / Euler, softening ε, momentum-conserving merging, 1PN relativity toggle (direct only), Plummer dark-halo+bulge external potential, tidal disruption→debris+accretion glow, stellar T∝M^0.505 blackbody colors, adaptive quality (pixel ratio/steps/trails from frame time), touch orbit/pinch/pan + slingshot spawn.
- Presets: Solar (real AU/M☉, G=4π², inclinations, belt, barycentre Sun; radii exaggerated—stated), Binary, Galaxy (exp disk+bulge+halo+SMBH, flat rotation v ratio 1.04 measured), Cluster, Figure-8 exact, Disk, Black hole tidal, Empty.
- Evidence bar already met: 12 native tests (energy drift 2.6e-12 inclined, BH θ=0.7 force err 1.2%, momentum 4.6e-13, Earth 1.002AU@1yr, 1PN precession vs Newtonian ~0, figure-8 return), bench galaxy 1881 bodies 6.95ms native / ~6.3ms WASM. Evidence renders from real WASM positions in `evidence/`, not chat.
- Honest limits: CPU single-thread, max 8192, 1PN test-particle direct-only, smooth halo potential (not live DM), scaled galaxy units, tidal only extended bodies, no save/load/inspector.

## Simulation craft (general, transferable)
1. **Units first.** Pick unit system where G is clean (AU/M☉/yr → G=4π²; galaxy scaled units stated). Never mix SI into the integrator; convert at edges. State every exaggeration (radii) in UI/README.
2. **Integrator by regime:** leapfrog/symplectic default (bounded energy error); RK4 for short high-accuracy; Wisdom–Holman for Kepler-dominated planetary; adaptive (IAS15-style) for close encounters; Euler only as teaching contrast. Measure energy drift per integrator — numbers, not vibes (ours: Euler 3.7e-4 / leapfrog 3.3e-7 / RK4 8.9e-10, 2D).
3. **Force approximation with error budget:** Barnes-Hut θ trades force error vs speed; verify θ error vs direct on the actual preset (ours 1.2% @θ=0.7 BH) and expose θ=0 exact mode. Softening ε prevents singular slingshots; tune vs timestep, document.
4. **Initial conditions are the realism.** Real masses/distances/inclinations/ephemeris, barycentre correction, enclosed-mass circular speeds for disks, flat-rotation halo mass solved not guessed. A pretty render with wrong ICs is slop.
5. **Collisions:** momentum-conserving merge, volume radius; stellar systems default collisions OFF (stars rarely collide) — physical honesty over chaos, toggle for fun.
6. **External potentials** (halo/bulge) for unresolved mass; label smooth-potential vs live particles honestly.
7. **Determinism:** seeded RNG presets, fixed dt option, reproducible tests (figure-8 period return, orbit closure) as regression gates.
8. **Performance:** SoA arrays, no allocation in step loop, accel caching in leapfrog, octree rebuild cost measured; bench ms/step at preset scale native + WASM; adaptive quality from frame time on mobile; single-file offline beats framework weight.
9. **Validation suite minimum:** energy/momentum drift, known-orbit closure, force-approx error, merging conservation, cap/boundary, finite positions after N steps, rotation-curve or domain observable. Screenshot evidence from real positions.
10. **Mobile UX:** touch orbit/pinch/pan, spawn in camera plane, options panel collapsible, HUD bodies/fps/time, works offline, no install.

## Improvement queue (ranked, better-than-source)
1. Galaxy-collision + expanding-universe presets (adapted MIT Galaxy_simulation concept, our octree/mobile) — visible wow, cheap.
2. Save/load state + body inspector (tap body: mass/velocity/orbit elements) — most-requested sim UX, enables experiments.
3. Wisdom–Holman symplectic Kepler integrator clean-room from papers (REBOUND-class accuracy without GPL code) + close-encounter switch.
4. WebGPU compute force pass with CPU fallback (pattern noted from held repos; own implementation) — 10–50× bodies if device supports, adaptive.
5. Live dark-matter particles option vs smooth halo; SPH-lite gas disk (pressure + cooling toy) — realism jump, own code.
6. Real ephemeris ICs (MIT Solar-Wanderer pattern) + asteroid/comet catalog subset.
7. Block/adaptive timesteps; FMM only if Barnes-Hut error/speed actually blocks.
8. Trails as GPU line strips, accretion disk shader, lensing postprocess — visual, after physics queue.
Each: claim, tests first, bench before/after, Notion ledger + memory, Hamudi taste gate on visuals.

## Anti-patterns
Copying GPL/unlicensed code; JS physics mirror drifting from native core; framework-first (three.js before need); pretty render wrong physics; claiming realism with exaggerated radii/units unstated; Euler default; collisions-on stellar chaos as "realistic"; improvement claims without bench/test delta; evidence images unsolicited in chat.

Provenance: own engine + learnings 2026-12-19; GitHub patterns above license-verified from LICENSE files that date; no copied code in this skill. Full audit: references/GITHUB-RADAR.md.
