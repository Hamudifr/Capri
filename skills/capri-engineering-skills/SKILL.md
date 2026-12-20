---
name: capri-engineering-skills
description: "Composable engineering skills: grill requirements, TDD, diagnose bugs, code review, architecture. Use for real software engineering tasks."
license: MIT
metadata:
  cluster: engineering
  depth: workflow
  version: "2"
---
# capri-engineering-skills
- Grill before building: surface ambiguous requirements, edge cases, failure modes in questions before code.
- Small composable skills over monoliths; user-invoked vs model-invoked split, load only needed.
- TDD loop: failing test, smallest pass, refactor; diagnose bugs reproduce-minimise-hypothesise-fix-verify.
- Code review: correctness, architecture fit, tests, security; evidence not vibes.
Provenance: adapted pattern from mattpocock/skills, MIT, https://github.com/mattpocock/skills. Installed 2026-12-19 from GitHub Trending daily, rewritten for Capri/Hamudi, no copied text.

## Full workflow
1. Grill: restate goal, constraints, non-goals; list ambiguities that change design; resolve from repo/docs before asking Hamudi; acceptance criteria written before code.
2. Recon: Atlas packet / search before reading; identify subsystem, tests, gates, prior lessons; claim before substantive work (protocol).
3. Plan smallest slice: one subsystem, dependency closure, files+tests named, rollback = revert PR.
4. TDD: failing test reproducing bug/requirement, smallest pass, refactor only under green; boundary/adversarial cases, not only happy path.
5. Diagnose: reproduce -> minimise -> hypothesise (ranked) -> instrument -> fix root cause -> regression test; never fix by weakening CI/gates.
6. Review: diff scan (secrets, network/env, license), correctness, architecture fit, test evidence, exact-head CI; squash with head guard; verify merged main.
7. Record: ledger envelope, memory lesson, waiver honesty (not-run = waived, never verified).
Anti-patterns: monolith skills, bulk imports, parallel GitHub executors (429), fake closure, tuning thresholds to pass.

## Domain model + two-axis review (2026-12-19)
Adopted mattpocock/skills MIT https://github.com/mattpocock/skills adapted. Maintain GLOSSARY.md terms + ADRs inline during grilling; shared language cuts tokens. Review in two independent axes: Standards (conventions/security) vs Spec (does it do asked thing), separate passes/subagents, neither pollutes other. Wayfinder: foggy huge work = map of decision tickets, resolve one frontier at a time. Retro: post-session environment fixes most-severe-first.
