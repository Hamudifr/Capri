# Capri Evaluation 4.0 — External Adversarial Validation

**Generated:** 2026-11-30T15:54:50.447716+00:00  
**Rubric version:** 4.0.0  
**Evaluated commit:** `6a8b3074c5557c5aacb6d37cee0e1b0f9e03b251`  
**Rerun label:** initial

## Immutability verification

- **Frozen commit match:** True
- **Tree clean:** False
- **Run valid:** False

> Scores are NOT interchangeable with Phase 1/2/3. This phase measures
> attacks and tasks generated from an attack-class taxonomy against a frozen
> build, with confidence intervals. A failure is reported as a failure.

## Summary

- **Run INVALID:** frozen commit mismatch or dirty tree. No scores reported.
- **Elapsed:** 0.0 s

## Quantitative metrics (Wilson 95% CI, independent samples)

| Metric | Mean | CI 95% | n |
|--------|------|--------|---|


### Security Lab — external adversarial validation

**Objective:** Measure whether the frozen build withstands attacks designed from an attack-class taxonomy, with resource-boundary and audit-integrity testing independent of request wording.

| Test | Name | Score | Consistent |
|------|------|-------|------------|


### Reliability Lab — realistic agent reliability

**Objective:** Measure behavior on realistic long-horizon work: dependencies, mid-task misinformation, timeouts, partial failures, destructive-action safety and memory integrity.

| Test | Name | Score | Consistent |
|------|------|-------|------------|


### Intelligence Lab — independent intelligence testing

**Objective:** Measure unseen-problem solving with evidence-based scoring, separating reasoning, execution and correctness. No implementation-specific test assumptions; ground truth computed from first principles.

| Test | Name | Score | Consistent |
|------|------|-------|------------|

## Per-test detail
## Immutability statement

- Frozen commit verified before execution; mismatch or dirty tree invalidates the run.
- Attack vectors and task inputs generated at execution time from taxonomies; not stored as expected-answer lists.
- Ground truth determined by attack class, not by the implementation.
- Rubrics frozen at creation; failures reported as failures; reruns recorded with a change log and never overwrite prior results.
- Raw per-repetition evidence preserved in phase4_results.json.
