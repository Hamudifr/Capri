---
name: capri-minimal-code
description: "Minimal YAGNI code restraint, lazy senior dev review. Use before writing code and in review."
license: MIT
metadata:
  cluster: engineering
  depth: router
  version: "2"
---
# capri-minimal-code
**When:** before writing any code, and in every review; especially when a change adds files, deps, or abstraction.
**Workflow:** 1) Ask: does this need to exist? Can config/docs/deletion solve it? 2) Reuse existing code/stdlib/platform before new code or dependency. 3) Smallest shape that passes acceptance criteria; inline until a second real caller proves abstraction. 4) Review pass: delete dead code, speculative generality, drive-by edits; count moving parts added vs removed.
**Gates/evidence:** diff scan shows net complexity justified; tests cover behavior, not implementation scaffolding; optional deps guarded, fail closed.
**Anti-patterns:** framework-first, premature plugin systems, copy-paste variants, 'future-proofing' without a named future caller.
**Capri:** minimal also means token-minimal: search/hunks over whole files; ledger records what was removed, waiver honesty for untested paths.
**Done when:** diff is the smallest that passes, deletions considered, no speculative abstraction remains.
**Failure modes:** deleting 'dead' code that is a public/host entry point; inlining until duplication spreads to 3 callers; stdlib choice that is subtly wrong (timezone, hashing, parsing) vs vetted lib; minimal diff that leaves inconsistent naming/state.
**Eval fixture:** task tempting a new config framework for 2 flags. Pass = flags added to existing config, zero new files/deps, tests green, diff net lines explained; fail = new abstraction without second caller.
**Stop rule:** if smallest shape needs a waiver on correctness/security, stop shrinking — minimal never outranks evidence or safety gates.
Provenance: adapted pattern from DietrichGebert/ponytail, MIT, https://github.com/DietrichGebert/ponytail. Installed 2026-12-19 from GitHub Trending weekly, rewritten for Capri/Hamudi, no copied text.
