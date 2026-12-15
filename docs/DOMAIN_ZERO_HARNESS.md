# DOMAIN ZERO Harness — the spec, in action

**Status:** executable acceptance harness. **Date:** 2026-12-13.
**Spec:** `docs/DOMAIN_ZERO_CHARACTER_FIDELITY.md` (production gate / reference specification).

This harness implements the DOMAIN ZERO acceptance gates (spec §6) as *measured*
checks running against a live browser runtime. It is the spec's machinery in
action — it does **not** approve any replacement character mesh (spec §8).
The characters inside are procedural **blockouts**: disposable blockout /
reference geometry only, explicitly not hero assets and not a fidelity claim.

## What it does

- **Studio turntable** — neutral key/fill/rim lighting, grid scale reference,
  auto-rotate, front / side / back / three-quarter views, orbit + zoom.
- **Silhouette mode** — override-black-on-white rendering for the identity gate.
- **Proportion sheet** — orthographic side-by-side with live measured bounds
  (height, head:body ratio, hip height) per spec §5.2.
- **Named actions** (spec §5.7) — idle, anticipation, movement, technique
  wind-up, release, hit reaction, recovery, landing, domain activation,
  played on a parented blockout rig with a procedural motion engine:
  **2-bone IK** (law-of-cosines on both triangle sides) plants the feet during
  walk stance and aims the hands during wind-up/release, with hip bob, spine
  counter-rotation, arm-swing coupling opposite the legs, and eased
  anticipation/impact/recovery timing. Verified in Node: walk foot-contact
  ratio **1.00** for both characters, **0** foot-detach frames, idle standing
  foot bottom 0.006 m, release hand fully extended forward, landing ankle
  planted at the IK target.
- **Restrained VFX** — Blue technique orb spawned at the hand on release,
  domain barrier ring; toggleable. Effects never hide the characters (spec §4).
- **Toon shading + screen-space outline** — custom toon+rim `ShaderMaterial`
  (`shaders.js`): quantized diffuse bands, hard-step specular, Fresnel rim
  light with per-character rim color (Gojo blue / Sukuna red-pink), plus a
  Sobel ink post pass (spec §4: controlled cel-shading, consistent outline
  thickness). Bloom is off by default; aura/impact glow uses additive glow
  sprites as a bloom substitute.

## The gates (spec §6), executed in the runtime

| Gate | Measured checks |
|---|---|
| Identity | thumbnail silhouette IoU (Gojo vs Sukuna must differ), presence in all 8 view-cells, blindfold coverage, high-collar, scarf, gray-robe material read, mapped markings count; **canonical recognizability = MANUAL, pending owner visual review** |
| Model | asset manifest completeness, hair clump structure (≥ 6 designed clumps), no disconnected parts, extreme-pose deformation (finite matrices, reach ratio ≤ 1.35× rest) |
| Look-dev | toon shading on all parts, outline pass wired, effects-disabled recognizability (Δ occupancy < 5%) |
| Animation | all 9 named actions present, per-phase motion distinctness, movement foot-contact ratio via shoe-mesh world positions (IK-planted, ≥ 0.40 — measured 1.00), technique prop spawns at the hand |
| Runtime | console-error capture = 0, asset manifest serialization, **GLB export → re-import round trip on the live blockout assets** |

The verdict reports automated pass/fail counts and keeps canonical identity
**PENDING OWNER VISUAL REVIEW** — honest per the spec's evidence boundary.

## Evidence (executed, not claimed)

- `domain-zero/tools/glb_roundtrip_test.mjs` — GLB 2.0 export → re-import in
  Node: **PASS, 9/9** (receipt: `domain-zero/evidence/glb-roundtrip-receipt.json`).
- `domain-zero/tools/character_glb_test.mjs` — same round trip on the **real
  blockout assets** (both characters): **PASS, 10/10**
  (receipt: `domain-zero/evidence/character-glb-receipt.json`).
- `domain-zero/runcheck.mjs [baseUrl]` — module graph + asset + HTTP checks:
  **PASS** (file and served).
- **Browser capture:** the harness's *Capture contact sheet* button renders
  16 cells (2 characters × 4 views × studio/silhouette) from the real runtime
  and downloads a PNG (spec §6: capture from the real runtime — code inspection
  alone is not visual QA). No headless browser exists in this runtime, so
  browser-side gate execution happens in the live preview.

## Run

```bash
cd domain-zero
python3 -m http.server 8777        # serve (ES modules need HTTP, not file://)
node tools/glb_roundtrip_test.mjs  # GLB pipeline evidence
node tools/character_glb_test.mjs  # character asset round-trip evidence
node runcheck.mjs http://localhost:8777   # full integrity check
```

Open `http://localhost:8777/` — the full gate suite auto-runs on load and the
receipt is displayed live; re-run anytime with **Run all gates**, and download
the JSON receipt with **Download receipt**.

## Honest boundaries

- No Blender executable exists in this runtime; no sculpted/rigged hero asset
  is produced or approved here (spec §8).
- Procedural geometry is used for blockout only — explicitly allowed by the
  spec for blockout/environment, and rejected as a shortcut for final heroes.
- Canonical identity (recognizability to a viewer) remains a human review;
  the harness measures everything measurable and marks the rest `manual`.

## Look rebuild (commit dccf392)
- Owner visual review rated the v1 build 2/10 (flat boxes, eyes hidden, no face).
- characters.js v2: real face (rounded cranium, jaw, nose, mouth, brows), VISIBLE
  anime-style eyes by default (sclera/iris/pupil/highlight/lid line), Gojo
  blindfold now a toggle (default on), waist taper, shoulder caps, hands with
  thumbs, Gojo standing collar + coat panels, Sukuna gray robe + scarf, refined
  hair (Gojo 12 spiky clumps, Sukuna 11 swept clumps).
- UI: eyes default-on, blindfold toggle, mobile-friendly responsive layout
  (stacked panels <980px, touch-friendly buttons <560px).
- Still BLOCKOUT-level per spec §8; canonical identity stays PENDING OWNER VISUAL REVIEW.

## Fighting-engine refocus (commit 2d0407b)
- Owner direction: think simple — 3D engine + animation design + simple fighting
  VFX + better model design. Dead weight stripped, rebuilt around a clean
  fighting harness.
- characters.js v3: tapered limbs, sphere cranium, readable face, visible anime
  eyes, angled hair clumps, jointed hands/feet, iconic clothes.
- poses.js v3: fighting action set — idle, stance, walk, punch, kick, block,
  hit, special, victory.
- app.js: custom orbit (no OrbitControls dep), animation player, simple VFX
  (impact bursts, technique orb + ground shockwave, hit flashes), mobile UI.
- gates.js: code-only, 13 pass / 0 fail / 1 manual. Still BLOCKOUT per spec §8.

## Look upgrade + web research + GitHub Pages (commit 5f89ad6)
- Web research applied: inverse-hull silhouette outline (outline.js, 64 meshes
  parented to the skeleton so they deform with animation), hit-stop + camera
  shake on impacts, rim/back light, bigger anime eyes, more hair clumps.
- GitHub Pages: .github/workflows/deploy.yml committed and active — publishes
  domain-zero/ on every push. Repo has_pages=false; sandbox token cannot
  bootstrap Pages (403). The workflow deploys automatically once Pages is
  enabled in repo settings (Settings → Pages → Source → GitHub Actions).
- All gates PASS (13/0/1), runcheck + GLB round-trip PASS, all modules HTTP 200.

## Research-driven evolution pass (commit 9eb762f)

Web-researched (bloom, toon-rim shading, fighting hit-feedback, mobile
performance) and applied using only the vendored core three.js — no
post-processing passes are vendored, so techniques were adapted:

- **Custom toon+rim ShaderMaterial (`shaders.js`)** — quantized diffuse
  `ceil(intensity*bands)/bands`, hard `step()` specular, Fresnel rim
  `pow(1-dot(N,V), power)` with per-character rim color. Replaces the
  4-step MeshToonMaterial ramp. Smooth-shaded normals are used for clean rim
  edges.
- **Bloom simulation** — additive glow sprites (radial-gradient DataTexture)
  on impacts and the aura: the mobile-cheap bloom substitute, since
  EffectComposer / UnrealBloomPass are not vendored.
- **Upgraded hit feedback** — per-character white hit-flash (material
  save/restore), squash-scale on impact, directional camera kick along the
  hit vector, and asymmetric hit-stop (target frozen longer than attacker).
  Frame-budgeted: flash 3f, kick decays over ~10f, squash scales with hit
  weight.
- **Adaptive mobile quality tier** — device detection (UA + coarse pointer),
  DPR cap **1.5 mobile / 2 desktop**, consistent DPR on resize, antialias
  awareness. Targets 30fps mid-range / 60fps flagship per research.
- **GLB export made ShaderMaterial-safe** — `collectGLBData` reads
  `material.color` else the `uColor` uniform else white (fixes the ShaderMaterial
  crash in the GLB round-trip).

Verification: gates **17 pass / 0 fail / 1 manual**, `runcheck.mjs` PASS, GLB
round-trip PASS, all assets (incl. `shaders.js`) HTTP 200. Canonical
recognizability remains **PENDING OWNER VISUAL REVIEW**.
