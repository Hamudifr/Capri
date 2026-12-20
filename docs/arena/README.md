# Arena compression — everything, by topic, in main (2026-12-20)

Hamudi directive: end the arena branch sprawl (token eater), compress
everything into files in main by subject/topic, as much as possible.

## What this is / is not (honest)
- **Is:** a complete compressed archive of all **458 remote heads** (name +
  exact SHA) grouped by topic prefix in `topics/`, plus the verified
  disposition of the arena corpus below. Any branch can be resurrected from
  its SHA while the object remains reachable.
- **Is not:** a bulk import of arena file content. That was already done
  properly, subsystem by subsystem, and the remainder is not importable
  honestly: unlicensed vendor material and templated filler (below).
  Importing 5,683 files to "save" them would re-create the token eater
  inside main. Compression = manifest + disposition, not copies.
- **Warning before deletion:** once branches are deleted, unreachable
  objects can eventually be garbage-collected by GitHub; SHA resurrection
  is then no longer guaranteed. Delete only after this archive is on main,
  and only the 454 non-keep branches. Keep: `main` + open-PR heads
  #332 `arena/0fc404eb-capri`, #342 `fix/full-suite-regressions-2026-12-15`,
  #428 `feat/capri20-eval-usage-accounting-20261219` (until those PRs close).

## Topic files
| Topic | Branches |
|---|---:|
| [fix](topics/fix.md) | 130 |
| [feat](topics/feat.md) | 88 |
| [misc](topics/misc.md) | 52 |
| [docs](topics/docs.md) | 46 |
| [research](topics/research.md) | 39 |
| [distill](topics/distill.md) | 34 |
| [feature](topics/feature.md) | 31 |
| [capri](topics/capri.md) | 24 |
| [root](topics/root.md) | 14 |
| **Total** | **458** |

Most common subject keywords across branch names: feat (88), docs (46), notion (45), research (43), distill (39), capri (36), memory (36), pvnp (36), feature (31), host (27), arena (23), audit (23), worker (23), nexus (21), strategy (19), runtime (19), evidence (19), main (14), sqlite (13), approval (13), context (13), session (13), task (13), validation (13), rest (13), atlas (12), quantum (12), checkpoint (11), security (11), current (11).

## Arena corpus disposition (verified 2026-12-19/20, prior slices)
Arena tree 6,080 files vs main ~535 at inventory: 304 identical, 93
differing, 138 main-only, **5,683 arena-only** =
- vendor skills 3,675 — provenance audit: 79 collections, only 4 LICENSE
  files (subpath-scoped), zero collection-root; AGPL/Elastic/CC-BY/
  proprietary red flags. **Held: none landable as-is**, per-skill license
  gate only. Local skills (94, validator-clean) already cover the named gaps.
- `*_patterns.py` 438 — templated vendor-topic pattern reviews (bucket E),
  not novel subsystems. Held.
- orphan tests 811 — tests for unlanded subsystems; import only with a
  landed subsystem. Held.
- non-pattern modules 324 — novelty audit: 202 nominal, 151 S-numbered
  domain filler, 78 `*_security` modeling held low-value; the **41-module
  non-filler shortlist was extracted and landed** (distill PRs through
  #460; bucket-B exhausted).
- research/abyss/cosmos 257, side subsystems 102, misc 76 — research dumps
  and superseded experiments; conclusions already distilled into docs/ and
  the Atlas. Held.

## Already extracted into main (the useful part)
Trust/host composition, agent network (#324 closed), eval harness/journal/
recording host, Atlas + routing, quantum control, memory retrieval,
background sync, and the arena shortlist modules (coverage_audit,
change_impact, config_gc/health, recursive_decision_ledger,
conformal_calibration, verification_loop, skill_comply, strategic_compact,
delivery_gate, memory_retrieval, error_handling, fact_extraction,
forecasting, event_transmission, positioning_analysis,
cost_aware_llm_pipeline, agent_comparison, ai_regression_testing,
weighted_scorecard, deep_research_synthesis, …). Tracker #332/#342 stay
honest: never merge as-is; close only with this disposition cited.

## End plan (optimized)
1. This archive lands on main (PR). 2. Delete the 454 non-keep branches
   from the manifest (browser/API bulk; no connector delete tool).
3. Verify `git ls-remote` = 4 heads. 4. Close #332/#342 citing this file,
   then delete their heads too → `main` + #428 head only.
5. Score honesty: ending arena removes sprawl; it does not fake 90/100.
   Remaining gates: visual verdict, real Hamudi tasks, longitudinal proof.
