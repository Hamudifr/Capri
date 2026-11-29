# Capri Intelligence

Status: **an invented, self-improving set of Capri intelligence layers** — skills, a skill forge (something better than skills), a knowledge refinery (improves knowledge), and a memory system (improves memory) — all composing into one loop. Stdlib-only, isolated under `research/`, no execution path, not advice.

This package builds on the `market_intelligence` knowledge base. It invents a stack of layers and unifies them into a single self-improving loop:

```
knowledge ──forge──▶ skills ──predict──▶ memory (episodes)
   ▲                    ▲                      │
   │                    │                      │ feedback
   └─── refinery ◀── consolidate ◀────────────┘
        ▲                    ▲
        │ sync (learned → base) │ policy (govern every answer)
        └──────────────────────────────────────────▶ agent (reason + critique + reflect)
                           identity + attribution (who did what, on every action)
                           ensemble (consensus) ◀─ planner (goal → plan)
```

## What is here

**Skills (`skills.py`)**
- `Skill` — a self-describing, reusable procedure: what it does, when to use it, inputs/outputs, guardrails, and acceptance criteria, each traceable to the knowledge that justifies it.
- `SkillRegistry` — stores, retrieves, and composes skills.

**Something better than skills — the Skill Forge**
- `SkillForge.forge(goal)` — *synthesizes* a skill from the Capri knowledge base. Given a goal, it retrieves the relevant knowledge and assembles a skill whose steps follow the prediction pipeline, whose guardrails are the honesty caveats, and whose acceptance criteria are the validation rules. Every step and rule cites the knowledge that justifies it.
- This is better than hand-written skills because skills are **derived from and traceable to** structured knowledge, not authored by fiat — and they can be re-forged as knowledge grows.
- `SkillEvaluator` makes them **living**: it scores a skill against outcome episodes and revises its confidence and revision history from feedback, so a forged skill improves rather than ossifying.

**Something to improve knowledge — the Knowledge Refinery (`knowledge_refinery.py`)**
- `EvidenceRecord` — a raw piece of evidence (source, timestamp, content, trust tier).
- `KnowledgeRefinery` — ingests evidence, **detects contradictions**, **distills** evidence into knowledge entries, **versions** every change with a rationale, and **compacts** near-duplicates. Knowledge is no longer a hand-frozen document; it is evidence-driven, versioned, and self-improving.
- `to_knowledge_base()` exports refined entries back into the standard `KnowledgeBase`.

**Something to improve memory — the Memory System (`memory.py`)**
- `Episode` — an episodic memory: a context, the prediction made, the outcome, a lesson, and feedback-driven reinforcement.
- `MemoryStore` — stores episodes, records outcomes as **feedback** (correct predictions reinforce, wrong ones decay), **retrieves** by relevance + recency + importance, and **consolidates** episodes into semantic lessons.
- **Insight mining** — `generate_insights()` mines memory for top lessons, recurring mistakes, and confidence trends; `promote_insights()` promotes those patterns into knowledge, closing the memory → knowledge loop at the pattern level.

**Skill workflows (`workflows.py`)**
- `Workflow` / `WorkflowStep` — an ordered composition of forged skills with merged guardrails and acceptance criteria.
- `WorkflowComposer` — composes skills into an ordered, validated workflow; `run()` produces an auditable execution trace and validates that the workflow carries guardrails and acceptance criteria.

**Planning (`planning.py`)**
- `Planner.plan(goal)` — the automatic composer: decomposes a free-form goal into subgoals, forges/selects a skill for each, merges guardrails and criteria, and orders them into a validated `Plan`. `execute()` runs the plan as a workflow.

**Calibration (`calibration.py`)**
- `Calibrator` — the honesty layer for confidence. `fit()` learns the confidence→accuracy relationship from a history of (confidence, correct) outcomes; `calibrate()` re-expresses new confidences so a 0.7 means "about 70% correct". Interpolates across sparse bands. Without data it refuses to claim calibration.

**Skill simulation (`simulation.py`)**
- `SkillSimulator.simulate(skill)` — backtests a skill against the episodic memory it created: accuracy, mean confidence, calibration gap, and per-scenario reliability (grouped by episode tags). `recommend()` ranks skills by simulated reliability. Skills with no memory history are not trusted at full weight.

**The skill ensemble (`ensemble.py`)**
- `SkillEnsemble.predict(goal)` — the top of the skill hierarchy: forges several candidate skills, scores each by simulated reliability, and blends them into a **consensus** prediction whose confidence is discounted by member disagreement. `build_consensus_skill()` assembles the members into a single meta-skill — one skill that carries the combined procedure and provenance of the ensemble.

**Claim verification (`claims.py`) — the counter**
- `Claim` — a statement asserted by the system, with the knowledge entries cited as its evidence and the subject tags it is *about*.
- `ClaimVerifier.verify(claim)` — checks, against the actual knowledge base, whether the cited evidence genuinely supports the claim. A claim citing no evidence is `unsupported`; evidence that does not cover the claim's subject is `unsupported`; a claim that overstates certainty on thin support is `overconfident`; only a fully grounded, appropriately calibrated claim is `verified`. It returns a suggested confidence that is **never higher** than the claim's own — verification only constrains.
- This is the direct counter to overclaiming/hallucination: you cannot make a claim that cites nothing, and you cannot be more confident than your evidence supports.

**Self-correction (`selfcorrect.py`) — counter, then improve**
- `SelfCorrector.reason_checked(goal)` — wraps the agent: reason → verify the answer's claims → **correct** (lower confidence to the evidence's support, attach an explicit correction note) if any claim is unsupported/partial/overconfident.
- `learn()` — turns every recorded correction into a durable knowledge rule, so a repeated overclaim becomes a guardrail rather than a repeated mistake. Verification counters the error; the correction feeds back into knowledge so the system is less likely to repeat it.

**The agent council (`council.py`) — beat a single agent**
- `AgentCouncil.deliberate(goal)` — several complementary roles (analyst, skeptic, risk) reason on the same goal, **cross-criticize** each other's claims, and a judge synthesizes a `CouncilVerdict`. Each role's vote is weighted by how well its claim survived review; confidence is discounted by disagreement and by how many claims were criticized. Adversarial review makes a single biased answer harder to slip through.

**The system improver (`improver.py`) — improve everything at once**
- `SystemImprover.improve()` — the autonomous controller that runs the full self-improvement cycle in one pass: consolidate memory → promote insights → calibrate → backtest and revise skills → learn corrections, and returns an `ImprovementReport` with the delta and current `health()`. This is the "overcome everything" unification — the whole system advances together and the improvement is inspectable.

**The audit log (`audit.py`) — provenance**
- `AuditLog.record(kind, detail, **data)` — an append-only, queryable log of every system action (forge, predict, verify, correct, deliberate, improve, …). Each `AuditEvent` is immutable with a monotonic sequence, so the system's behavior is inspectable and traceable rather than a black box.

**The state store (`state.py`) — durable improvement**
- `StateStore.capture(core)` / `restore(core, state)` — serializes the whole system (skills, refined knowledge, memory, calibration, corrections, counters) to a JSON-serializable `CapriState` and rebuilds a live core from it. `save()`/`load()` handle files. Improvement that happened in one run endures into the next.

**The runner (`runner.py`) — drive everything at once**
- `CapriRunner.run(goal)` — the top-level orchestrator: deliberate (council or agent) → verify and correct → plan (optional) → improve (optional), with every step recorded in the audit log, returning a `GoalRun`. This is the single "overcome everything" entry point that drives the entire pipeline.

**The policy engine (`policy.py`) — govern every answer**
- `PolicyEngine` — a proactive governance layer of explicit, configurable rules that every answer must satisfy *before* it is released. Default policies enforce the system's honesty rules: a confidence cap, no certainty, required caveats, and required grounding.
- `enforce(answer)` evaluates the answer against every policy, reports the violations it broke, and caps its confidence to the limit. Adding a governance rule is a one-liner, so honesty is a matter of policy rather than a side effect of a heuristic.

**The knowledge sync (`knowledge_sync.py`) — close the loop**
- `KnowledgeSync.sync()` — merges refined, learned knowledge back into the base knowledge base (skipping duplicates) and **re-forges** every registered skill so its knowledge citations include what the system has learned. The re-forged skills preserve their living state (revision history, evaluation confidence) while adopting the refreshed body, so the knowledge improvement actually reaches the skills that use it.

**Identity (`identity.py`) — name every contributor**
- `AgentIdentity` — a stable id, display name, role, kind (llm/agent/role/system) and traits for one contributor. `ContributorRegistry` registers and resolves them; ids are deterministic (crc32), so re-registering a name is idempotent and identity is stable across the whole system.
- `CapriPersona` / `DEFAULT_CAPRI_PERSONA` — the Capri personality: a named, attributable identity with a consistent voice and an honesty stance. `style_guidelines()` shape the agent's answers; the stance is never traded away for a more confident line.

**Attribution (`attribution.py`) — kill the provenance hallucination**
- The failure this removes: several LLMs / Capri instances act on the same system with no identity, so none knows what the others did — and one Capri can believe *it* produced another Capri's work. `AttributionRecord` is one immutable action stamped with the acting identity; `AttributionLog` is an append-only, queryable record with `who_did_what(target)`, `by_actor`, `by_action` and `contributors()`. `AttributionRecorder` binds an identity to the log.
- This is separate from the audit log: the audit log records *that* something happened; the attribution log records *who* did it. Every forge, predict, revise, reason, deliberative and consolidation action is attributed, and the identity registry + attribution log are persisted by the state store — so provenance endures across runs and no contributor can mistake another's work for its own.

**The Capri Agent (`reasoning.py`)**
- `CapriAgent` — drives the whole loop end to end. `reason(goal)` retrieves knowledge, forges/selects a skill, produces a structured, caveated, capped `AgentAnswer` grounded in the knowledge, applies the policy engine's governance caps, signs the answer with its `actor` identity and the Capri persona voice, and stores the prediction as an episode. `reason(..., with_critique=True)` self-critiques the answer and only lowers confidence toward honesty. `critique()` exposes the transparency check (strengths, weaknesses, flags). `reflect(episode)` records feedback, revises the exact skill the episode was produced with (episodes now carry their `skill_id`, so reflection links outcomes to the precise skill), and promotes memory insights into knowledge — every outcome improves the system.

**The unified core (`core.py`)**
- `CapriIntelligenceCore` composes all layers into one loop, and exposes `.agent`, `.ensemble`, `.planner`, `.simulator`, `.calibrator`, `.verifier`, `.corrector`, `.council`, `.improver`, `.audit`, `.runner`, `.state`, `.policy`, `.sync`, `.identity`, `.persona`, and `.attribution` (each lazily wired to itself). Forge skills from knowledge, predict (store episodes), record feedback, consolidate memory into knowledge, calibrate confidence, backtest skills, plan goals, combine skills into a consensus, verify claims, self-correct, deliberate across named roles, run the full improvement cycle, govern every answer with policy, sync learned knowledge back into the skills, name and attribute every contributor, audit every action, drive the whole pipeline from one goal, and persist the entire system — all layers improve over time.

## Running it

```bash
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.core
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.skills
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.knowledge_refinery
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.memory
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.workflows
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.planning
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.calibration
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.simulation
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.ensemble
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.claims
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.selfcorrect
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.council
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.improver
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.audit
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.state
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.runner
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.policy
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.knowledge_sync
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.identity
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.attribution
```

## Verification

The repository supports Python 3.15.x. The whole package uses only the standard library. Contract tests cover every layer (`tests/test_capri_intelligence.py`) and run offline via `python -m unittest discover -s tests`. The repository's full quality workflow is the authoritative verification gate.

## Honesty

These are transparent, knowledge-grounded reasoning layers over structured research knowledge. They are not trained models, not a reliable forecast engine, and not financial advice. Nobody reliably predicts stocks.
