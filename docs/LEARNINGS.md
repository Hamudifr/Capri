# Capri — Engineering Learnings Log

Durable, actionable lessons from the Capri roadmap work (S20–S27), maintained
as a standing artifact. Each entry: what happened, root cause, the correction,
and the rule to carry forward.

## LL-01 — Memory IDs must be re-verified against the source, not trusted from summary

**What happened:** The Notion Ledger block ID was stored in session memory as
`40eac690-d26-8196-827a-e1c5fa49cc6d` (one `5` dropped from the third group).
`append_block_children` rejected it with an invalid-UUID error on the S27 log.
**Root cause:** Copy error during an earlier transcription; the malformed ID
looked plausible and was never re-checked against a live lookup.
**Correction:** Re-searched Notion for the page, recovered the true ID
`40eac690-5d26-8196-827a-e1c5fa49cc6d`, and logged successfully.
**Rule:** Before any Notion write, confirm the target block/page ID from a live
`search` or `get_block` result, never from a remembered string. UUIDs are
opaque — a near-miss is indistinguishable from the real one in memory.

## LL-02 — Test counts drift in memory; record counts from the runner, not estimates

**What happened:** S27 was recorded in memory as "22 tests"; the runner
reported 20 (the count was written down before the final test file settled).
**Root cause:** Planning-time estimate conflated with the verified count.
**Rule:** After running a suite, capture the exact `Ran N tests` figure from
the output and store that as the source of truth. Estimates are fine for
planning; never for the record.

## LL-03 — Tests cannot see dead code; run a linter before commit

**What happened:** `metrics.py` shipped with an unused local `ts` and the test
file imported `MetricSnapshot` without using it. Both were caught by
`python3 -m pyflakes` before commit; the 20 tests passed regardless.
**Root cause:** Tests verify behavior, not hygiene. Unused variables/imports
are invisible to behavioral assertions.
**Rule:** Always run `pyflakes` (or equivalent) on new/changed modules before
committing. Cheap, catches a whole class of noise tests don't.

## LL-04 — Don't ship speculative flexibility that no caller uses

**What happened:** `MetricsCollector.record()` initially accepted an optional
`at=` clock-override parameter that no internal caller exercised.
**Root cause:** "Someone might want to backdate a sample" — speculative
generality added before any use.
**Correction:** Removed `at` (and the now-dead `ts`); the constructor's
injected `clock` already covers determinism.
**Rule:** YAGNI at the API surface. If an optional parameter has no caller in
the current design and no test, drop it rather than keeping it "for the
future." Flexibility that isn't exercised is untested flexibility.

## LL-05 — Distinguish declared-runtime range from target policy before editing docs

**What happened:** `requirements.txt` carried a comment
`requires-python (>=3.15,<3.16)` that contradicted `pyproject.toml`
(`>=3.11,<3.16`).
**Root cause:** Two sources of truth for the same constraint that drifted;
the target/CI policy (3.15) was mistaken for the install floor.
**Correction:** Corrected the comment to match `pyproject.toml` and added a
note distinguishing the declared install range (3.11+) from the target/CI
policy (3.15).
**Rule:** When two files state a version constraint, diff them and treat the
authoritative build config (`pyproject.toml`) as the source. Annotate the
distinction between "declared support" and "target policy" so it doesn't
regress.

## LL-06 — Target the failing layer; don't re-run the whole suite for known environmental faults

**What happened:** The full suite (2971 tests) yields 7 FAIL + 112 ERROR, all
environmental (sandbox is Python 3.11.2 + SQLite 3.40.1; the code targets
3.15 / SQLite ≥3.41). Re-running it each turn wastes time and produces noise.
**Root cause:** `SQLiteSessionStore.__init__` raises `ValidationError` below
SQLite 3.41, and the Doctor gate requires Python 3.15.
**Rule:** Once a failure class is proven environmental, run the targeted
module subset that exercises the new work instead of the full suite. Record the
root cause once (see `docs/ENVIRONMENT.md`) and don't re-diagnose it.

## LL-07 — `__init__.py` wiring anchors are multi-line; grep before replace

**What happened:** Import blocks and `__all__` lists in `capri_runtime/__init__.py`
are formatted multi-line; a naive single-line anchor replacement fails.
**Rule:** Always `grep` the actual surrounding text before wiring a new module
into `__init__.py`, and verify the export via an import check afterwards.

## LL-08 — "No same-named test file" is NOT a reliable coverage signal

**What happened:** A working note listed `host`, `idempotency`,
`notion_knowledge_graph`, `orchestration`, `sqlite_backup` as "untested
capri_runtime modules (no dedicated test)" because each lacks a
`tests/test_<module>.py` file. On verification, **every one is covered**:
`idempotency` via `test_tool_idempotency.py` (17 tests), `host` via
`test_host_gateway.py` (5 tests), `notion_knowledge_graph` via
`test_knowledge_graph.py`, `orchestration` across 14 test files (each
constructing `ToolOrchestrator` directly), and `sqlite_backup` was the only
one with zero direct coverage.
**Root cause:** Coverage is established by integration/behavior test files
that import and exercise a module without naming it in the filename. The
filename-matching heuristic silently produces false negatives.
**Rule:** To assess coverage, search for imports/constructions of the module
(and its public symbols) across `tests/`, not for a same-named test file.
This motivated building a coverage-audit tool (S29) that does the search
mechanically so the false-untested list cannot recur.

## LL-09 — Generic symbol names cause coverage false positives

**What happened:** Running the S29 audit over `capri_core` reported
`capri_core.__main__` as "covered" by 143 test files — but only because its
public symbol `main` is a generic name that appears in countless test files,
not because those files exercise the Doctor CLI. A module whose only
distinctive symbols are generic names could be falsely reported as covered.
**Root cause:** The audit matches any public symbol by whole word. Names like
`main`, `run`, `load` are too common to be a coverage signal on their own.
**Correction:** Exclude an explicit set of overly generic symbol names from
symbol-based matching; a module is covered by a generic symbol only if the
dotted import path is also present. Documented and tested.
**Rule:** A coverage signal must be distinctive. When matching symbols, treat
generic names as weak evidence and require the module's dotted import path for
generic-named symbols.

## LL-10 — Identical inline logic drifts into subtle, integrity-breaking divergence

**What happened:** Eight Capri integrity modules each reimplemented the same
canonical JSON serialization
(``json.dumps(..., ensure_ascii=False, sort_keys=True, separators=(",", ":"),
allow_nan=False)``) but with undocumented divergences: differing return types
(``bytes`` vs ``str``), differing error handling (wrapped vs raw), and — the
real defect — ``provenance.py`` serializing scalars via ``str(value)`` so
``True`` became ``"True"`` instead of canonical ``"true"``. Two modules hashing
the "same" payload could therefore produce different digests, silently breaking
cross-module integrity.
**Root cause:** The logic looked identical at a glance, so no one compared the
edge cases. Copy-paste of a "simple" serialization let scalar handling and
error contracts drift independently across modules that must agree.
**Correction:** Built a single shared ``capri_core.canonical_json`` primitive
(S31) as the canonical reference, with a dedicated ``CanonicalJsonError`` and
explicit scalar handling. The divergence is fixed at the reference; per-module
adoption is a deliberate, test-verified follow-up (not a blind bulk replace,
since error-type contracts differ per module).
**Rule:** When N modules implement the same non-trivial logic, the logic belongs
in one shared, tested primitive — and "identical" must be verified at the edge
cases (scalars, error types, return types), not just the happy path.

