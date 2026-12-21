---
name: capri-engineering-skills
description: "Composable engineering skills: grill requirements, TDD, diagnose bugs, code review, architecture. Use for real software engineering tasks."
---
# capri-engineering-skills
- Grill before building: surface ambiguous requirements, edge cases, failure modes in questions before code.
- Small composable skills over monoliths; user-invoked vs model-invoked split, load only needed.
- TDD loop: failing test, smallest pass, refactor; diagnose bugs reproduce-minimise-hypothesise-fix-verify.
- Code review: correctness, architecture fit, tests, security; evidence not vibes.
Provenance: adapted pattern from mattpocock/skills, MIT, https://github.com/mattpocock/skills. Installed from GitHub Trending daily, rewritten for Capri/the user, no copied text.

## Full workflow
1. Grill: restate goal, constraints, non-goals; list ambiguities that change design; resolve from repo/docs before asking the user; acceptance criteria written before code.
2. Recon: Atlas packet / search before reading; identify subsystem, tests, gates, prior lessons; claim before substantive work (protocol).
3. Plan smallest slice: one subsystem, dependency closure, files+tests named, rollback = revert PR.
4. TDD: failing test reproducing bug/requirement, smallest pass, refactor only under green; boundary/adversarial cases, not only happy path.
5. Diagnose: reproduce -> minimise -> hypothesise (ranked) -> instrument -> fix root cause -> regression test; never fix by weakening CI/gates.
6. Review: diff scan (secrets, network/env, license), correctness, architecture fit, test evidence, exact-head CI; squash with head guard; verify merged main.
7. Record: ledger envelope, memory lesson, waiver honesty (not-run = waived, never verified).
Anti-patterns: monolith skills, bulk imports, parallel GitHub executors (429), fake closure, tuning thresholds to pass.

## Domain model + two-axis review
Adopted mattpocock/skills MIT https://github.com/mattpocock/skills adapted. Maintain GLOSSARY.md terms + ADRs inline during grilling; shared language cuts tokens. Review in two independent axes: Standards (conventions/security) vs Spec (does it do asked thing), separate passes/subagents, neither pollutes other. Wayfinder: foggy huge work = map of decision tickets, resolve one frontier at a time. Retro: post-session environment fixes most-severe-first.

## Vertical slices (ingest 2026-12-20, candidate)
Slice work end-to-end across layers — thin tracer through data+service+UI — for early integration feedback; horizontal layer-by-layer phasing (all DB, then all API, then all UI) delays integration truth until the end. Smallest slice means thinnest complete path, not smallest subsystem chunk.
Eval fixture: {query:"plan: build all DB, then all API, then all UI", expect:challenge, vertical tracer first}
