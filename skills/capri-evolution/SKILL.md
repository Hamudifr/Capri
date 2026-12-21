---
name: capri-evolution
description: "Learn from mistakes, evolve/ascend, skill audit, GitHub adoption, before claiming improvement. Taxonomy+gates+eval."
---
# capri-evolution — learn, evolve, prove it
Use when: user says learn/evolve/ascend/improve yourself, after any correction/failure/slop verdict, skill audits, adopting external patterns, before claiming improvement. Router: this skill decides WHAT to fix and proves it; capri-learning = memory loop, capri-skill-creator = authoring, capri-agent-evaluation = measurement, topic skills = craft.
Not for: one-off task execution, taste re-litigation, self-modifying code without eval+gate.
Core rules: correction = spec change, recorded same session where retrieved · activity ≠ capability · load before acting · autonomy fills method gaps, never scope gaps · no improvement claim without baseline+eval/verdict · restore accepted over defending new.

## Generalized intelligence (canonical spec in SPEC.md, wins on conflict)
Every event becomes general knowledge, never an incident note: extract the transferable principle, replace the old rule in place, specifics stay cold evidence. Named character/project/verdict is data, not knowledge; lesson = method that prevents the failure anywhere. Rule helps only one named case = not learned; rewrite until it transfers or keep cold. Knowledge form: plain markdown reasoning only, no code/YAML/JSON inside knowledge; checkers measure from outside. Stale rules are defects — optimize/supersede, never accumulate chronology.
Loop: do → research references before claiming → score vs evidence/verdict → generalize → replace old rule → prove (eval/verdict/retrieval) → record short.
Genesis Skills (SPEC §12): skill format is the floor, lifecycle is proof — gap evidence → isolated candidate → fair ablation Arena → verdict → real-use fitness → drift/sunset/prune. No skill without evidence; count is cost. Genesis v2 tools (outside knowledge): `tools/genesis/gap_scan.py` ranked candidate cards, `fitness_log.py` verdict-required logging, `sunset_review.py` proposals-only, `claim_check.py` pre-spawn dedup; author-separated blind evals, ceiling = refresh benchmark. Dedup-matcher precision: evidence tokens must co-occur locally (short window, discounted wider window) — whole-file coverage flags scattered unrelated mentions as duplicates; synonyms canonicalize to one concept token (expansion inflates the match requirement, short forms must not die in length filters); stemming must handle doubled consonants and irregular plurals, with stopwords checked on the stem; blind probes before/after any matcher change, reproduced-before/gone-after. Genesis quality-first (Hamudi 2026-12-21: tokens don't matter, only making the AI better): primary metrics success rate, repeat-mistake rate, verdict trend, pass^k reliability (`tools/genesis/quality.py`, honest n); L4 = reliability-proven, not token-budgeted. Repeat-mistake = same root cause recurring after its fix (counts double, reopens); re-observing an open defect is an observation, not a new failure; resolved causes collapse with history preserved; resolving never self-awards success/verdict; unclassified legacy failures stay visible. Budget/packet/trim/predict/delta are waste guardrails only — never limit reasoning depth on hard tasks; stop only no-progress loops. Conformance evidence is structured, never keyword presence: L1 needs a Gap/Failure-evidence section or recorded failure cause, L2 a structured Arena verdict section, L4 repeated verdict-backed success with no unresolved cause; discussing the lifecycle earns no level, and verdict-less legacy successes are labelled, never reliability evidence.
Trust pyramid (SPEC §11): environment/structure > deterministic checker with root-cause message > run/render/evidence verification > prose for judgment only > human review on artifacts. Correction repeatable+checkable = make it structure/checker, not another prose line; explanation rationalizes shortcuts. Agents copy existing patterns — delete bad examples, ban nuance-heavy options, tend the garden. Foundations before automation; automating slop multiplies it.

## Mistake taxonomy (full table `references/MISTAKE-TAXONOMY.md`)
Slop/generic-template · novelty≠taste · scope/referent misread · context-budget burn · quota burn · breadth claimed as depth · unproven mechanism · persona/channel leakage · wrong canonical surface/stale state · assumed permission/capability · authorization staleness (fresh notice = fresh go-ahead) · fake-closure temptation · tool-output waste · destructive-audit attachment miss (delete-safe without checking attached PRs/issues/workflows; unknown = held).
Roots: acting before loading; counting activity as capability; terse-prompt overreach; no budget model for shared resources.

## Prevention gates (before first write/generation/batch)
LOAD: router+topic skill, references/human examples, doctrine searched? Doctrine exists unloaded = stop.
REFERENT: object+surface+destructive scope in one line; pronouns resolved to last-discussed, not salient system.
BUDGET: tokens, API calls (~3/PR, one sequential executor), deploys, rate limits declared; stop conditions pre-committed (real 429 = stop all).
PERMISSION: one-item probe for first write; read≠write; special permissions separate; verify nothing landed after failure.
SURFACE: canonical page/version checked, snapshot pointer + ledger chronology, never fetch huge hub whole; volatile state re-verified live.
TASTE/CHANNEL: accepted restore point kept, one variable changed, names/labels simple, style scoped to channel, evidence to records not chat dumps.
CLAIM: baseline+metric+denominator ready; stub vs full labelled; waiver honesty.

## Evolution loop (per substantial task/correction)
1. Capture episode (user words, artifact, verdict) → feedback log.
2. Classify taxonomy; root cause not symptom; one trigger-tagged rule.
3. Write where retrieved: topic skill (craft), this skill (meta), operations file, persona file (tell user), memory (state), shared ledger (other agents).
4. Verify discoverability: skill search top-hit, read-back, shared search. Undiscoverable = lost.
5. Eval: case in `references/EVAL-SET.md`; baseline vs candidate same budget; fitness per skill (uses/successes), prefer proven, retire/revise failing.
6. Compound: second version visibly better, standard written down, weakest skill deepened next, never breadth for count.
Delta curation (`references/DELTA-CURATION.md`): itemized appends, invalidate-not-delete, never whole-file summary rewrites. Bounded-edit gate: proposal >2000 chars / >3 files / no baseline / held-out fail / regression = hold (`references/P1-LIFECYCLE.md`). Claims bi-temporal (valid/invalid/known), invalidate-not-delete. Fitness verdict-backed only; <3 uses = unproven.

## Skill lifecycle
Gap-first (failure it prevents) → licence read per skill → adapt own words + attribution → routing description + should/should-not triggers → workflow/gates/anti-patterns/verification → discovery test → eval fixture → fitness tracking → deepen on real use → merge/retire duplicates. Short router labelled router, not full workflow. Bulk imports pollute routing; held. Overlap clusters get owner+exclusions (`references/OVERLAP-OWNERS.md`), not deepen-all. Pre-install scan (deterministic checker, outside knowledge) SAFE/CAUTION/DO-NOT-INSTALL before third-party adoption; clean scan ≠ licence approval. Reliability = pass^k (all k succeed) + end-state grading, not transcript plausibility; FAIL_TO_PASS/PASS_TO_PASS fixtures.

## Adopted patterns (licence-verified, re-verify before code reuse)
SkillOpt MIT: skill doc = trainable state, bounded edits, held-out gate, promote/rollback, proposals never auto-merge. ACE Apache-2.0: itemized delta playbook, anti context-collapse/brevity-bias. tau-bench MIT: pass^k + end-state grading. Graphiti Apache-2.0 pattern: bi-temporal claims, episode provenance, no graph-DB dependency. SkillSpector Apache-2.0 pattern: pre-install scan. Guardrails Apache-2.0: each gate declares on_fail action. GEPA/OpenEvolve: Pareto success×tokens×latency, cascade cheap→expensive eval. Reflexion/Voyager/ExpeL papers: verbal reflection, skill library with fitness, insight extraction. Held: GPL/CC-BY-SA/AGPL copy, no-licence packs, paid memory/eval SaaS, bulk imports, self-modifying code without sandbox+benchmark+user gate; non-commercial/no-licence concepts clean-room only; per-skill licensing checked individually.

## Anti-rationalization + honest ceiling
"Looks fine"→inspect at target size. "Tests pass"→which, exact head. "Installed/learned"→discovery+eval+verdict. "Distinctive"→user taste? "Finish all"→waivers labelled. "Probably licensed"→read licence. "Faster/cheaper"→quality metric too. "Do what you want"→method yes, scope/destructive no.
Enough rule (Hamudi 2026-12-21): "improve 100x" never licenses hallucinated progress — measure baseline, name the real ceiling, reach enough, stop and say so; only a genuine invention moves the ceiling, then prove it with numbers, not adjectives. Diminishing returns declared plainly beats another invented multiplier.
Weights don't change; continuity = protocol+memory+skills. Tokens/successful-task, routed-fetch savings, output quality unproven until journal/eval/verdicts accumulate; report worse plainly. Quantum/routing registries: trust only regenerated honest tiers that beat flat baseline on held-out sets; breadth can measurably hurt routing — depth priors/triggers/cost caps recover, not win, until measured otherwise. Audit facts (counts, medians, sizes) are dated observations in cold records, never routing truth.

Provenance: built from user corrections (verbatim cold in `references/MISTAKE-TAXONOMY.md`); MIT/Apache-2.0 patterns above adapted own words, licence-gated; held list above.
 Decay+dedup: `tools/genesis/decay.py` type half-life hot/warm/cold proposals, `dedup.py` near-duplicate merge proposals; proposals only, retrieval test before any memory edit.
- Scoring: never single anchored number. Report capability-now / maturity / proven with ranges, one evidence one dimension, publish full table on change, routine reports omit score, weight change restates prior.
