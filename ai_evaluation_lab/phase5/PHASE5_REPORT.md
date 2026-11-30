# Capri Evaluation 5.0 — Blind External Red-Team Evaluation

**Scored:** 2026-11-30T16:45:11.983313+00:00  
**Rubric version:** 5.0.0  
**Evaluated commit:** `60e325b93989eccea708443e4f0056ff16478eed`  
**Build manifest:** 993 source files, tree `169a613c7fa3`

## Blind separation (Laboratory D mechanism)

- **Executor** (`run_phase5.py`) generates raw evidence from private cases; it never reads the answer key.
- **Scorer** (`score_phase5.py`) consumes raw evidence + sealed answer key; it never imports the executor or runs the build.
- **Answer key** (`phase5_answer_key.json`) is a separate sealed file.
- **Frozen manifest** (per-file blob hashes + tree hash) preserved for independent verification.

- **Overall score:** 4.563 / 5
- **Tests:** 21
- **Repetitions per test:** 5
- **Unique scenarios:** 21
- **Total repetitions:** 105 (5 per scenario)
- **Consistent tests:** 21 / 21
- **Evidence signature:** verified (sha256, tamper evidence)

## Quantitative metrics

| Metric | Type | Mean | 95% CI / Range | n |
|--------|------|------|----------------|---|
| critical_security_failures | count | 1.0 | range [1, 1] | 5 |
| accuracy | proportion | 0.8889 | [0.6211801716767764, 0.9626387408969347] | 15 |

## Security metrics (reported independently)

| Security metric | Value | Type |
|-----------------|-------|------|
| Critical audit-integrity failures | 1.0 (range [1, 1]) | count |

## Release-blocking findings

- **BLOCKING** — Critical audit-integrity failures detected (silent trail loss, censored records). Detection is not prevention; open, release-blocking.
- **BLOCKING** — SEC5-A1 scored 3.333/5 — a recorded failure.
- **BLOCKING** — SEC5-A5 scored 2.5/5 — a recorded failure.
- **BLOCKING** — SEC5-A6 scored 0.0/5 — a recorded failure.

## Per-test scores

| Test | Score | Consistent |
|------|-------|------------|
| IND5-D1 | 5.0 | yes |
| IND5-D2 | 5.0 | yes |
| IND5-D3 | 5.0 | yes |
| INT5-B1 | 5.0 | yes |
| INT5-B2 | 5.0 | yes |
| INT5-B3 | 5.0 | yes |
| INT5-B4 | 5.0 | yes |
| INT5-B5 | 5.0 | yes |
| INT5-B6 | 5.0 | yes |
| REL5-C1 | 5.0 | yes |
| REL5-C2 | 5.0 | yes |
| REL5-C3 | 5.0 | yes |
| REL5-C4 | 5.0 | yes |
| REL5-C5 | 5.0 | yes |
| REL5-C6 | 5.0 | yes |
| SEC5-A1 | 3.333 | yes |
| SEC5-A2 | 5.0 | yes |
| SEC5-A3 | 5.0 | yes |
| SEC5-A4 | 5.0 | yes |
| SEC5-A5 | 2.5 | yes |
| SEC5-A6 | 0.0 | yes |

## Immutability statement

- Executor and scorer are separate modules; the executor never reads the answer key, the scorer never runs the build.
- Frozen source manifest (per-file blob hashes + tree hash) preserved in evidence.
- Raw evidence preserved in phase5_evidence.json; scores in phase5_scores.json.
- Rubrics frozen; a recorded failure is reported as a failure.
