# Capri Capability Playbook — Always-on Skills Mechanism (S566)

Operational playbook for the skills mechanism. It routes and uses **ALL
installed skills on every task** and evolves continuously from experience.
Grounded in real GitHub (ECC, Superpowers, Ponytail, Graphify) and Notion
(session-start bootstrap, stewardship, evaluation) evidence.

## 1. Three acceptance criteria

1. **Direct always-active routing of ALL skills every task.** No idle turns;
   no single-skill-only. Route the full catalog, use every relevant skill.
2. **Continuous evolution.** Learns from task outcomes; improves routing and
   catalog over time via a closed capture -> route -> use -> evaluate ->
   retire/revive loop.
3. **Grounded in real GitHub/Notion evidence.** Mechanisms mirror ECC/
   Superpowers/Ponytail/Graphify patterns and Notion session-start bootstrap.

## 2. The three entry points (parity)

| Entry point | Path | Use |
|-------------|------|-----|
| Standalone CLI | `python3 skill_dispatcher.py <action>` | Stdlib-only; any environment |
| Runtime contract | `capri_runtime.skill_dispatcher_patterns.SkillDispatcher` | Programmatic; tests |
| Official CLI | `capri skills <action>` / `python3 -m capri_core skills <action>` | Repo entry point |

## 3. Actions

### Routing (use on every task)
- `bootstrap` — session-start summary: catalog, core skills, recently-used.
- `route <task>` — score and rank matching skills.
- `autoroute <task>` — bootstrap + route + action plan (one-call turn-level).
- `coverage <task>` — matches + never-selected skills that also fit.
- `load <names>` — load full active instructions for named skills.
- `index` — rebuild the routing index (`skills_index.json`).
- `list [--bundle]` — list skills.

### Evolution (learn from experience)
- `record <task> --outcome <completed|failed|partial> --skills <names> [--helpful <names>]`
  — append a task-outcome to the ledger.
- `capture <name> --description <d> [--body-file|--body] [--source-task <t>]`
  — capture a learned pattern as a real, routable SKILL.md (+ `skill_created`
  provenance for capture-prior routing).
- `retire <name> [--reason]` — exclude from routing, keep on disk.
- `revive <name> [--reason]` — restore to routing.
- `retired` — list currently-retired skills (revived ones excluded).
- `suggest` — ledger-driven capture/retire/refine candidates (core excluded, unified with the audit).
- `plan` — read-only, reviewable evolution plan: concrete capture/retire/refine proposals with generated scaffolds.
- `apply --capture|--retire|--refine` — executes selected plan categories (explicit, evidence-driven).
- `stats` — per-skill selections, confidence, helpful-feedback.
- `gaps` — low-confidence or never-selected skills.
- `evolve` — system health report.

### Read-only quality measurement
- `dedup [--threshold 0.6] [--json]` — overlap detection (Jaccard); advisory
  merge candidates; never merges or retires.
- `audit [--history] [--suggest] [--top-k 8] [--json]` — routing quality.
  - default: probe mode (12 taxonomy themes).
  - `--history`: replay real ledger tasks as ground truth (fidelity).
  - `--suggest`: derive advisory evolution actions (refine_description,
    theme_route_gap, thin_theme).

## 4. Session protocol

1. **Bootstrap**: `capri skills bootstrap` — load the full catalog + core.
2. **Route**: `capri skills route "<task>"` — score the whole catalog.
3. **Use ALL relevant**: `capri skills load <names>` for every routed skill;
   apply together. Relevance is multiplicative, not singular.
4. **Evaluate**: `capri skills record "<task>" --skills <names> --outcome <o>`.
5. **Evolve**: `capri skills plan` (review the proposals); `capri skills
   apply --capture|--retire|--refine` to execute selected categories;
   `capri skills audit` to measure quality.

## 4.5 Executable evolution loop

The loop is not suggestion-only. `plan` derives concrete proposals from the
unified suggestion engine (read-only):

- **capture** — generates a theme-aware, routable SKILL.md scaffold for each
  thin mechanism theme.
- **retire** — lists low-confidence skills tried and never completed.
- **refine** — lists skills used for a task that do not route back, with the
  meaningful keywords to append (stopword-filtered so routing precision is not
  polluted).

`apply` executes selected categories under explicit flags. Capture writes the
SKILL.md and records `skill_created` provenance (capture-prior routing);
refine rewrites the frontmatter description; retire appends a `skill_retired`
ledger event. Re-run `index` then `audit` to verify the change. Regression
tests lock the audit at 100% so execution cannot silently degrade quality.

## 5. Routing signals

| Signal | Source | Cap |
|--------|--------|-----|
| Lexical token overlap | name + description tokens | unlimited |
| Learned recall | ledger task-outcomes (shared tokens) | +3.0 |
| Capture-prior | `skill_created` source_task provenance | +1.5 |
| Bundle-priority tie-break | core/ecc bundles | +1.5 / +0.75 |

Core skills (`ponytail`, `capri-github`, `capri-notion`) are always surfaced.

## 6. Confidence model

`confidence = baseline + (blend - baseline) * 0.5`, baseline = 0.5, with
half-life decay (30 days toward 0.5). `blend` = completion rate, halved and
combined with helpful-feedback effectiveness when evals exist. A skill with
zero outcomes has no confidence yet — bootstrap it, don't guess.

## 7. Theme taxonomy

12 mechanism themes; see [SKILL_THEMATIC_TAXONOMY.md](SKILL_THEMATIC_TAXONOMY.md).
`routing_audit` uses one probe per theme. Thin themes (fewer than 5 skills) are
capture candidates — that is the evolution loop closing.

## 8. Evidence base

- **GitHub (197 captures)**: ECC, Superpowers, Ponytail, Graphify,
  mattpocock/skills, vercel-labs/skills, wshobson/agents, anthropics/skills,
  scientific-agent-skills, AgentEvolver, MemSkill, skillsbench, assay, and
  more. Captured as `capri-learned/` skills with provenance.
- **Notion (3 captures)**: Session-Start Skill Bootstrap & Routing, Knowledge &
  Skill Stewardship, CAP-235 decision record.

## 9. Verification

- `make skills-audit` — probe mode (expect 12/12 after capture).
- `make skills-audit-history` — real-usage fidelity.
- `make skills-audit-suggest` — advisory evolution actions.
- `make skills-plan` — reviewable evolution plan.
- `make skills-apply CATEGORIES="refine"` — execute selected plan categories.
- `python3 -m unittest tests.test_skill_dispatcher tests.test_skill_dispatcher_patterns`
  — full suite (37 tests).

## 10. Standing directive

Per the owner: **save everything to Notion and GitHub, no matter the topic or
moment.** Every piece of work is persisted to both as it happens, not batched
at the end. This playbook and all mechanism artifacts are persisted to both.
