# Genesis Standard v1

Status: experimental, adoption unproven. A superset of [agentskills.io](https://agentskills.io):
agentskills.io standardizes how a skill is formatted and loaded; Genesis standardizes
how a capability is born, proven, and killed. Every Genesis skill MUST be a
valid Agent Skill. Format is the floor; lifecycle is the proof.

## Lifecycle

Gap → Experiment → Arena → Fitness → Sunset. One experiment at a time per gap,
declared budget before building, no baseline = no experiment.

## Primary metrics (quality-first)
Genesis exists to make the AI better, not cheaper. Primary metrics, in order:
1. **Success rate** on real tasks (failure-inclusive, denominator stated).
2. **Repeat-mistake rate** — same failure class recurring after a recorded lesson; this falling is the core proof.
3. **Verdict trend** — user verdicts over time, failures weighted equally.
4. **pass^k reliability** — all k repeated runs succeed, not one lucky run.
Tokens/cost are a guardrail against waste only. Cost MUST NOT limit reasoning depth on hard tasks; a cheaper worse answer is a regression, not a saving.

### 1. Gap Card
- A skill MUST NOT be created without gap evidence: a repeated failure class, a
  severe failure, measured waste, or an explicit named need.
- The card SHOULD record root-cause class, frequency, severity, workaround cost,
  and why no existing skill could absorb it. Improve existing before creating new.
- "Might be useful" MUST be rejected. Skill count is a cost, never an achievement.

### 2. Experiment
- The candidate MUST be isolated from production routing until promoted.
- Budget (tokens, time, external calls) and stop rule MUST be declared before building.
- Provenance MUST be recorded: source, license read at the collection root, own
  words, attribution. Unlicensed material is held to clean-room concepts.

### 3. Arena
- The candidate MUST be compared against a baseline on a declared measure;
  default is with-skill vs without-skill ablation on the same tasks.
- Fair ablation: same model, prompt, task set, conditions, and budget in both
  arms, or the verdict is void. Case author SHOULD differ from skill author.
- Ceiling rule: both arms perfect means the eval cannot discriminate, not that
  the problem is solved. Refresh cases; keep held-out cases held out.
- Exactly one verdict: promote, refine (one named defect, one more budgeted
  iteration; second failure rejects), reject, or rollback. Waivers MUST be
  labelled waived, unknown numbers MUST be null, thresholds MUST NOT be
  lowered to pass.

### 4. Fitness
- Fitness MUST come from real use only: recorded outcomes, verdict-backed where
  possible. Synthetic or self-graded uses MUST NOT pad coverage.
- A skill with zero real use is unproven however deep it reads, and MUST be
  labelled so. Failures MUST be logged with the same weight as successes;
  every mistake becomes taxonomy + gate + eval, or it will recur.
- Failures MUST carry a root-cause id. Re-observing an already-open defect
  increments its observation count, not the distinct-failure count; resolved
  causes (with the fixing evidence recorded) collapse out of the repeat count
  while history is preserved. A repeat mistake is the same root cause
  recurring after its fix — that recurrence reopens the cause and counts
  double. Resolving a cause MUST NOT award a success or verdict; verdicts
  come from the user, never self-awarded. Pre-schema failures stay visible
  as unclassified, never silently zeroed.

### 5. Sunset
- Every promoted skill SHOULD carry a review date. Drift (model, dependency, or
  re-benchmark regression) opens a new verdict — never automatic promotion,
  deletion, or rollback.
- No use + no measured delta = archive cold, remove from routing, keep evidence
  searchable. Capability count MUST be able to go down.

## Cost guardrail (not a goal)
- Every spawn/task SHOULD declare max tokens and max tool turns up front;
  exceeding budget without verified progress = stop, checkpoint, respawn fresh
  with a minimal state packet.
- Discovery metadata ~100 tokens, body only when routed, references only when
  needed. A skill whose measured saving does not cover its loading + routing
  cost is a net loss and a sunset candidate.
- Compress input and tool output; never reasoning depth on hard tasks.
- Token claims MUST be same-class, failure-inclusive, recorded at spawn, with
  a pre-registered cohort size before any improvement claim.

## Conformance levels
- **L0 Format** — valid Agent Skill: `SKILL.md`, name + description frontmatter,
  name matches directory, body under 500 lines, progressive disclosure.
- **L1 Gap** — L0 + structured gap evidence: a Gap/Failure-evidence section with evidence/baseline/failure content, or a recorded failure cause in fitness data. Keyword discussion earns nothing.
- **L2 Ablation** — L1 + structured Arena/Ablation verdict section recording promote/reject/refine/rollback against a baseline. Mentioning arenas earns nothing; a negated or future arena (never run, not promoted, TODO/eventually) earns nothing, and a rejected verdict is L2 terminal — it MUST NOT progress to L3/L4.
- **L3 Fitness** — L2 with a promoted verdict + real-use fitness record with at least one verdict. Reliability candidates MUST have at least one positive verdict and no unresolved root cause.
- **L4 Reliability-proven** — L3 + >=5 recorded uses, >=80% success, >=2 verdicts with >=1 positive, no unresolved root causes. Verdict-less legacy successes MUST be labelled and never count as reliability evidence. Token cost MAY be recorded; it never gates L4.

A conformance claim MUST state its level and evidence; self-graded levels
without records are L0. Reference checker: `tools/genesis/conformance.py`
(scores a skill directory or repo, prints level distribution with evidence).

## Examples (real verdicts, 2026-12-20/21)
- **G-005 promoted** — stale-surface checker: 8/8 fixtures, 0 false positives,
  caught real drift (skill count 92 vs 96), integrated into the health gate.
- **G-004 rejected** — terse-directive candidate: both arms perfect twice
  (ceiling); simulated evals could not discriminate, candidate not promoted,
  prospective log of natural decisions instead. Rejection is Genesis working.
- **Image-gen v1 (L3)** — Gap Card (memory/AI-reference slop), route candidate
  (classify domain-as-place vs ability-as-technique, real human frame,
  invariants, exclusions, one pilot, atom score), Arena verdicts from the
  user's judged renders, fitness logged with failures included.

## Honesty
This standard is a transferable hypothesis with early verdicts — promotions and
at least one rejection on record — not proven improvement and not adopted
anywhere else yet. It is proven only when success rate and verdicts rise and
repeat failures fall over real tasks while the skill count can go down.
