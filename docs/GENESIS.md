# Capri Genesis — lean spec (WARM, current, 2026-12-20)

Genesis is a protocol, not a department: one pipeline that turns a proven capability gap into a verified capability, reusing what Capri already has. No new permanent agents, no graph database, no new paid services. Roles from the original proposal (Sentinel, Analyst, Researcher, Architect, SkillForge, Arena) are phases invoked when needed, not subsystems. Canonical knowledge rules: `~/workspace/custom-skills/SPEC.md` wins on conflict. Routing: `~/workspace/FETCH-CORE.md`.

## The one-sentence design

Gap Card -> Experiment Spec -> Candidate -> Arena Verdict, one experiment at a time, declared budget, existing eval harness judges, existing PR gates integrate, registry records the result, pruning removes what stops earning its place.

## Mapping: original Genesis component -> what already exists -> what Genesis actually adds

| Original component | Already exists in Capri | Genesis adds (the only new part) |
|---|---|---|
| Sentinel (gap detection) | Mistake taxonomy + evolution loop (`capri-evolution`), Hamudi corrections, eval journal, `GAP-INVENTORY.md` (stale, 2026-12-18) | Trigger thresholds + a Gap Card format + prioritization score, so detection is evidence-based, not vibes |
| Analyst (root cause) | `capri-evolution` taxonomy, `capri-challenge-improve`, SPEC.md generalization rules | Root-cause class field on the Gap Card; "no new capability needed" is a valid verdict |
| Researcher | `capri-recent-research`, `capri-agent-reach`, `capri-skill-catalog-discovery`, license-gated copy-and-improve rule | Research only after a Gap Card clears the priority bar; output capped to design options with provenance |
| Architect | `capri-spec-driven`, `capri-run-contract` (goal, budget, stop rules), `capri-minimal-code` | Experiment Spec format: baseline, target, budget, stop rule declared before building |
| SkillForge | `capri-skill-creator` (provenance, triggering + eval gates), validator `tools/skill-checks`, health gate `tools/capri_check.py` | Nothing new. SkillForge is a name for existing work; do not rebuild it |
| Arena | Eval harness + journal + EvalRecorder (repo), `capri-agent-evaluation` (labelled tasks, held-out set, tokens per successful task), `capri-mutation-testing`, merge gates (`capri-operations`) | Arena Verdict format + promote/refine/reject/rollback decision rule with cost included |
| Capability Knowledge Graph | FETCH-CORE routing table (96 skills, drift-checked), `tools/skill-data/` (outcomes.json, capri.db), Notion Skill Registry | Dependency edges as registry fields only. Graph DB stays rejected until a real query fails without it |
| Permission levels 1-4 | Evolution gates LOAD/REFERENT/BUDGET/PERMISSION/SURFACE/TASTE/CLAIM, `capri-security-review`, cross-AI claim protocol, merge gates | Map levels onto existing gates (below); no parallel permission system |
| Improvement ledger | Notion Execution Ledger (search only), daily memory, coordination reports | One compact envelope per experiment, linked not copied |

Honest baseline (2026-12-20, re-verify before use): eval cohorts exist (32 labelled, 31S/1F) but no same-class improvement claim yet; tokens per verified success roughly 2.87M-3.31M depending on cohort; skill fitness coverage thin (single digits of 90+ skills with real outcomes). Genesis exists to move those numbers, not to add architecture.

## Pipeline: four artifacts

### 1. Gap Card (Sentinel + Analyst)

Created only when a trigger fires. Triggers, any one suffices:

- Same failure class twice in real tasks (taxonomy class from `capri-evolution`).
- One severe failure: wrong deliverable shipped, budget surprise, permission/safety near-miss, Hamudi verdict "garbage" on a shipped thing.
- Measured inefficiency: tokens per verified success rising same-class, or a workflow repeatedly costing more than its declared budget.
- Hamudi explicitly names a missing capability.

Fields: id, date, capability area, evidence links (task/PR/verdict, never copies), failure class, root-cause hypothesis (missing knowledge / missing tool / bad instructions / poor reasoning / execution limit / no new capability needed), frequency, severity, current workaround cost.

Priority score = (frequency x severity x expected saving) / experiment cost. Estimates labelled estimates. Only the top card runs; the rest queue. A card with no evidence links is rejected on sight.

### 2. Experiment Spec (Researcher + Architect)

Written before any building. Fields: gap card id, baseline measurement (same measure that will judge the result), target, candidate design in one paragraph, what existing skill/tool it improves before creating anything new (SPEC.md rule 2), dependencies, declared budget (tokens/time/GitHub calls), stop rule, permission level, rollback path, eval design (labelled tasks, held-out set, who authored tasks — author-separated where possible, Hamudi verdict where taste decides).

No baseline, no experiment. "Feels better" is not a target.

### 3. Candidate (SkillForge)

Built isolated: branch, draft skill, script in workspace, never directly into production surfaces. License/provenance gate for anything external; untrusted code inspected before execution (`capri-security-review`); network off by default; secrets never in artifacts. Improve-existing beats create-new; a new skill must state why no existing skill could absorb it.

### 4. Arena Verdict (Arena)

Candidate vs baseline on the declared measure, plus regression check on neighbouring capabilities. Default method is ablation: same tasks with the candidate capability and without it, so the delta is attributable to the capability, not the task set. Ablation must be fair — same model, prompt, task set, conditions, and run budget in both arms, or the comparison is contaminated and the verdict is void. Metrics as applicable: success rate, repeat-failure rate, tokens/cost per successful task, latency, retrieval recall, Hamudi verdict. Waivers labelled waived, unavailable numbers null, denominators stated, thresholds never lowered to pass. Benchmark cases refresh periodically and held-out cases stay held out; a case set that never changes gets gamed or goes stale, and a ceiling result (both arms perfect) means the eval cannot discriminate, not that the problem is solved (G-004 lesson).

Decision, exactly one:

- Promote: demonstrably better on target, no regression, cost justified. Integrate via existing gates (validator, health gate, PR merge gates, FETCH-CORE routing update same session).
- Refine: promising, one named defect, one more budgeted iteration. Second refine failure = reject.
- Reject: no meaningful delta. Candidate archived cold with verdict; lesson generalized into existing knowledge if transferable.
- Rollback: a previously promoted capability regressed in real use. Restore prior version, Gap Card reopens with new evidence.

## Registry: edges, not a graph

One registry entry per capability (extend `tools/skill-data/`, do not create a parallel store). Fields: name, canonical home, status (candidate/promoted/refine/rejected/archived), dependencies (names only), eval pointer, last verified date, measured delta, cost per use if known, sunset review date.

Graph promotion rule: a real graph store is reconsidered only when a recurring question cannot be answered from registry fields + search, and that failure is recorded on a Gap Card. Until then, "knowledge graph" means disciplined edges.

## Pruning and sunset (the part the original proposal missed)

- Every promoted capability gets a sunset review date at promotion time.
- Review asks: used in real tasks? measured delta still real? superseded by model improvement or another capability? (Scaffolding sunset: workarounds built around a model get re-tested per model generation and deleted when the model does it natively.)
- Drift re-benchmark: promoted capabilities with an Arena case set get re-run on it at sunset review (or when a dependency changes). Performance decay reopens the Gap Card with the new numbers; a capability that only passed once, on the day it was built, is not verified. Drift triggers a new Arena verdict only — never automatic promotion, deletion, or rollback; existing approval rules remain in force.
- No use + no delta = archive cold, remove from routing, keep evidence. Deleting routing is the point; history stays searchable.
- Skill count is a cost, not an achievement. Genesis success metric includes capabilities removed.

## Permission levels, mapped to existing gates

- Level 1 research/analyze/propose: default allowed; search-before-fetch, sections not pages.
- Level 2 isolated experiments + tests: allowed inside declared budget; claim before shared-surface work (cross-AI protocol); no production mutation.
- Level 3 integrate reversible verified improvements: allowed only with Arena Promote verdict + existing merge/validator gates + tested rollback path. "Reversible" must be demonstrated, not asserted. Where integration touches a live surface, prefer shadow/canary first: run the candidate alongside the current capability on real tasks, compare, then switch; skip canary only when the change is trivially reversible and the Arena delta is large. Shadow/canary never bypasses permissions: Level 3 stays bounded by existing authorization, Level 4 still requires explicit Hamudi approval.
- Level 4 sensitive infrastructure, costs, credentials, destructive or external actions: Hamudi explicit approval, always. No Genesis verdict overrides this.

## GENESIS Omega, disciplined

Recombination is demand-driven only: a real task or Gap Card must need the combined capability. Genesis may propose a recombination when two promoted capabilities repeatedly co-occur in successful tasks and the join is currently manual and costly. Novelty, elegance, and "could be powerful" are not triggers. Omega candidates enter the same pipeline at Gap Card stage with the same evidence bar.

## Rollout

- Phase 0 (this spec): mapping done, no new code. Exit: Hamudi accepts or amends.
- Phase 1: Gap Card queue + registry fields in existing stores; refresh stale `GAP-INVENTORY.md` into cards or archive it. Exit: first card scored with evidence links.
- Phase 2: run one full experiment end to end on the top card, budget declared, verdict recorded. Exit: one Promote/Refine/Reject verdict with numbers, whatever they say.
- Phase 3: sunset review pass over existing skills using registry fields. Exit: at least one archive/merge decision made from evidence, or an honest "none qualify yet" with data.
- Phase 4 (only if Phases 1-3 show measured delta): scheduled Sentinel sweep over journal/corrections at a cadence Hamudi approves. Autonomy expands only behind proven verdicts.

Suggested first experiment candidates (Hamudi picks, or top score wins): skill-fitness coverage (real outcomes for top-used skills, author-separated prompts), same-class tokens-per-verified-success reduction, or refreshing the stale gap inventory into evidence-linked cards. Each is measurable with infrastructure that already exists.

## Adopted / rejected from Capri-GPT executive summary (2026-12-20)

Adopted (4): with/without ablation as default Arena method, benchmark refresh + ceiling-effect rule, drift re-benchmark at sunset, shadow/canary for Level-3 live integrations. Rejected: six microservice agents, Kafka/gRPC APIs, Neo4j knowledge graph, Datadog/APM observability stack, Firecracker/SBOM/code-signing infrastructure, dashboards — enterprise complexity against free/local + token-economy constraints, designed against infrastructure Capri does not have. Rated generic 7/10, fit 3.5/10. Capri-GPT accepted the critique (2026-12-20) and added three guardrails, now in the sections above: fair ablation conditions, drift creates a verdict not an automatic action, shadow mode never bypasses permissions. The four additions are proposed improvements, not proof Genesis is better; their value gets evaluated like everything else. Existing Arena verdicts preserved unchanged.

## Anti-goals

- No six-agent department, no standing Sentinel process before Phase 4 evidence.
- No graph database, no new registry store, no new ledger.
- No capability built from a hypothetical example; real task evidence only.
- No improvement claim from activity, document count, or self-score.
- No experiment without baseline, budget, stop rule, and rollback path.

## Success definition

Genesis works when, over real tasks: repeat-failure rate falls, tokens per verified success falls same-class, Hamudi verdicts improve, and the capability count can go down as well as up. Anything else is architecture theatre.

## Genesis v2 — environment-enforced (2026-12-21)
Protocol I must remember is the weak layer; v2 moves repeatable parts into deterministic tools outside knowledge (`~/workspace/tools/genesis/`, each `--self-test` mutation fixture):
- `gap_scan.py` — auto-scan fitness zeros, net-failing, unverdicted-deep, stale surfaces → ranked candidate Gap Cards. Candidates only; a card still needs evidence + score before work.
- `fitness_log.py` — one-command real use+verdict logging; refuses verdict-less success and evidence-less entries. Synthetic logging is a defect, not coverage.
- `sunset_review.py` — zero-use+stale → archive/unroute proposals only, never auto-delete; drift verdict decides.
- `claim_check.py` — pre-spawn dedup vs local claim/report surfaces (G-006); likely-duplicate = cite/reuse. Notion claim still owed for shared work. Recall fix 2026-12-21 (code mirrored in capri-runtime `tools/genesis/`, PR #5): surfaces now MEMORY + topics + all coordination REPORTs (was INDEX/FETCH-CORE/20 truncated), light stemming + synonyms, generic verbs stopped, IDF-weighted 3-line window or discounted whole-file coverage, >=4 matched tokens precision guard. Evidence: self-test 6/6; reconstructed known-done probes 2/6 -> 6/6 and novel 7/7 clear (tuned set, caveat); fresh paraphrase probes invented by the sync writer from documented done/novel tasks: done 10/10 flagged, novel 8/8 clear (author knew MEMORY, not blind). Fitness data stays local (no repo precedent; evidence strings not published), numbers only: 2026-12-21 verdicts 32 -> 37 (5 negative logged from real history), positives 15, coverage 23/99 skills. Score stays ~84; more negative verdicts is honesty, not a bump.
- Author-separated evals: blind case author ≠ skill author (user or another agent writes cases without seeing the skill); same-author sets are provisional; ceiling both arms = eval cannot discriminate, refresh benchmark, add no prose.
- Health gate: gap/sunset stay standalone — candidates/proposals are not failures; wiring them as PASS/FAIL would manufacture red. Fitness/integration/stale already gated.
v2 is unproven until verdicts/cohort data show repeat failures or tokens-per-success falling.

## Genesis v3 — token-first (2026-12-21)
Input/context-resend is ~99.75% of cost; one mixed attempt cost 8,639,841 tokens vs cohort1 baseline 3,290,139/success. Prose economy failed; v3 makes cost structural (tools/genesis/, self-tested):
- `budget.py` — declare class+max tokens/turns before spawn; writes cohort3 record-at-spawn; check = STOP+checkpoint+respawn fresh, no sunk-cost continuation.
- `packet.py` — spawn packet compiler (goal+files+gates+budget → minimal brief, size report, warn >4000 chars) instead of inherited chat.
- `trim.py` — tool-output capper (head/tail/keyword, char budget); raw dumps into context are a defect.
- `predict.py` — cost predictor from cohort records by class (median/p90, n labelled, refuses claim n<5). First run: n=59, median 1,820,344, p90 6,792,528, all class-mixed (records carry no class) — estimate only.
- `delta.py` — hash-manifest diff of memory/skill surfaces; read changed only.
Target: <1,000,000 tokens/verified-success, same-class, cohort3 n>=20 proven. Until then v3 is mechanism, not improvement.

## Genesis decay+dedup (2026-12-21, clean-room concepts)
Stolen concepts only (autograph/agentcairn ideas; no code copied): typed memory decay + entity dedup over plain Markdown; Obsidian itself adds nothing.
- `decay.py` — score bullets by type half-life (rule/preference 365d, fact 180d, commitment 30d, state 14d), age since last dated reinforcement, use/verdict boost -> hot/warm/cold proposals only, never auto-delete/demote. Real run 2026-12-21: MEMORY 53 bullets, 52 hot / 1 cold (closed-3D state, 223 chars, ~55 tok/session if demoted) — hot memory already lean after compression; decay is a guardrail, not a saving yet.
- `dedup.py` — shingle near-duplicate detection across memory/people/skills -> merge proposals only. Real run: 124 lines, 6 pairs, mostly intentional index/template overlap; no merge executed.
Proposals need retrieval test before/after any memory edit; verbatim warm copy on demotion (move != delete).
