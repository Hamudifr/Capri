---
name: capri-role-review-qa
description: "Role-based review, QA, release gates with evidence-carrying PRs. Use planning, review, shipping."
license: MIT
metadata:
  cluster: engineering
  depth: router
  version: "2"
---
# capri-role-review-qa
**When:** planning, pre-merge review, or release decisions where one lens would miss failure modes.
**Workflow:** 1) Assign lenses — product, engineering, design/taste, QA, security, release — each with explicit questions, one decision owner (Hamudi for taste/cost/permissions). 2) Each lens returns findings ranked by severity with file/evidence pointers, not vibes. 3) Earn-its-place subtraction pass: cut scope/features that no lens defends. 4) Fix blockers, re-review only changed surface.
**Gates/evidence:** exact-head CI green, destructive commands guarded/confirmed, evidence in PR comment + ledger; gate fail = skip with exact blocker.
**Anti-patterns:** role theater with no findings; consensus averaging away a security blocker; boil-the-ocean coverage where risk is low.
**Capri:** sequential GitHub executor, claim/ledger per session, waivers named waived; evidence images in PR/ledger, not unsolicited chat.
**Done when:** every lens finding is fixed, waived with reason, or blocking with exact evidence.
**Failure modes:** lens findings without severity/evidence (noise); security blocker averaged away by consensus; re-reviewing whole surface after a one-line fix (token burn); taste/cost/permission calls made without Hamudi.
**Eval fixture:** given a PR diff with one planted security blocker + one style nit, pass = blocker ranked first with file pointer, nit listed separately, verdict block; fail = approve or blocker buried.
**Stop rule:** two review rounds with no new blocker = ship or waive explicitly; never loop for polish.
**DE triggers:** pruef den pr, review machen, freigabe pruefen, qualitaetskontrolle, release check.
Provenance: adapted pattern from garrytan/gstack, MIT, https://github.com/garrytan/gstack. Installed 2026-12-19 from GitHub Trending weekly, rewritten for Capri/Hamudi, no copied text.
