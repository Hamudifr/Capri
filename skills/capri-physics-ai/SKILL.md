---
name: capri-physics-ai
description: "PhysicsNeMo physics simulation machine learning PDE surrogate solver. Ersatzmodell Stroemungsgleichungen. Not generic ML."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-physics-ai
Use when: physics simulation, PDE surrogate, PhysicsNeMo.
Workflow: define PDE/BCs, baseline solver, dataset, surrogate train, conservation/residual checks, speedup vs accuracy bench.
Gates: no accuracy claim without held-out solver comparison.
Provenance: clean-room concept NVIDIA/physicsnemo trending 2026-12-19, own words.

## Depth 2026-12-19 (real use: Universe Engine)
Owner/exclusions: owner for PDE/surrogate accuracy; NOT capri-simulation-engine (N-body/game sim build), NOT capri-quantum-control (skill routing).
Workflow: 1) State PDE, BCs, units, regime. 2) Baseline solver first (analytic/direct), conservation + energy drift measured. 3) Surrogate only vs held-out solver cases, residual + conservation error reported together. 4) Speedup claim = same accuracy, same hardware, wall-clock incl. preprocessing.
Anti-patterns: pretty render as physics proof; training-set accuracy; scaled units unstated; halo/smoothing hidden.
Verification: drift numbers, held-out error, bench table; limits stated (single-thread, body cap, approximations).

## Depth 2026-12-20 (held-out routing failure)
Failure modes: surrogate extrapolates outside regime; conservation drift hidden by low pointwise error; speedup measured at lower accuracy. Eval fixture: held-out solver cases report residual, conservation error, wall-clock at matched accuracy. Stop: no baseline solver or unstated units/BCs = no accuracy claim.
