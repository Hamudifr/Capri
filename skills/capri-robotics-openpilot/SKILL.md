---
name: capri-robotics-openpilot
description: "Robotics driver assistance openpilot concepts, safety validation. Not vehicle modification advice."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-robotics-openpilot
Use when: robotics, driver assistance, openpilot architecture.
Workflow: sensors->perception->planning->control, latency budget, fail-safe, simulation before hardware, logs/replay.
Gates: safety-critical, no on-road modification guidance, authorized testing only.
Provenance: clean-room concept commaai/openpilot trending 2026-12-19, own words, no code copied.
Honest tier: workflow-deepened 2026-12-20, still no real use (fitness unproven). Exclusions/owner: capri-simulation-engine (sim) — safety-critical, no on-road guidance.

## Deepened 2026-12-20 (architecture study only, safety gate unchanged)
1. Map the loop: sensors -> perception -> planning -> control -> actuators; budget latency per stage, total must fit control period with margin.
2. Fail-safe analysis: what happens on sensor dropout, stale frame, planner timeout — degraded mode must be explicit, never silent continuation.
3. Simulation/replay before any hardware: logged-data replay, scenario tests, regression on recorded edge cases.
4. Watchdog + driver/operator override are architecture, not features; any design without them fails review.
5. Logs: time-synced, replayable, versioned with model/config hashes or incidents are undebuggable.
Hard gate: no on-road modification, tuning, or deployment guidance; authorized closed-course/sim only. Concepts clean-room, no code copied.
Eval fixture: given a pipeline diagram missing watchdog/stale-frame handling, pass = flags both before any performance comment.
