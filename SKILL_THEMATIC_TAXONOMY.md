# Capri Skill Thematic Taxonomy

Ground-truth theme mapping for the always-on skill dispatcher's `routing_audit`.
Each installed skill belongs to one or more mechanism themes by name-keyword
match. This document is the canonical reference for routing-quality audits and
for identifying thin themes that need capture candidates.

## Themes

| Theme | Definition | Keyword roots |
|-------|-----------|---------------|
| **Routing & Selection** | Mechanisms that select, recommend, match, or route skills to tasks. | route, routing, selection, recommend, match, discovery, discover, router |
| **Lifecycle & Evolution** | Mechanisms that capture, evolve, retire, revive, or deprecate skills. | lifecycle, evolution, evolv, retire, revive, deprecation, capture, repair, self-evolving, evolve |
| **Quality & Evaluation** | Mechanisms that score, audit, review, verify, benchmark, or calibrate skill quality. | quality, eval, scoring, score, audit, review, verif, benchmark, measur, calibrat, compliance, linter, tester, grader, checker, health, self-diagnostic |
| **Security & Trust** | Mechanisms that scan, sandbox, scope permissions, or enforce trust boundaries. | security, trust, scan, sandbox, permission, scoped-credential, allowlist, intercept |
| **Portability & Distribution** | Mechanisms that package, register, install, migrate, or version skills. | portab, port-, distribut, registry, marketplace, store, packag, install, migration, cross-platform, symlink, local-first, versioned, semver, manifest, vetting |
| **Composition & Assembly** | Mechanisms that compose, assemble, delegate, or chain multiple skills. | composition, assembly, compos, council, delegation, contract, chained, multi-component, multi-perspective, multi-source, bundle, pack-authoring |
| **Knowledge & Memory** | Mechanisms that ground skills in knowledge, memory, graphs, indexes, or retrieval. | knowledge, memory, graph, index, retrieval, rag, context, documentation, self-documenting, observer-agent, queryable-kg, context-engineering |
| **Distillation & Authoring** | Mechanisms that distill, author, scaffold, or generate skills from source. | distill, authoring, creator, scaffold, cookebook, generation, forge, meta-skill, interview, spec-driven-skill-generation, no-code |
| **State & Runtime** | Mechanisms that manage state, runtime, hooks, injection, or invocation. | state, runtime, intercept, hook, injection, auto-inject, explicit-state, compile-evaluate, resumable, file-based, compressed-voice, dynamic-select, headless-invocation, marker-based |
| **Practice & Proficiency** | Mechanisms that build proficiency via spaced practice, retention, or decay. | practice, proficiency, retention, spaced, decay, ledger-effective, recurring, habit |
| **Methodology & Doctrine** | Mechanisms that apply deterministic methodology, doctrine, or principles. | methodology, doctrine, principle, three-spine, three-mechanism, harness-free, meta-harness, portable-substrate, proportional-work, code-for-mechanics, principle-reframing, output-discipline, deterministic |
| **Human & Person Modeling** | Mechanisms that model a person or persona as a reusable profile. | person, profile, persona, identity, colleague, person-modeling, role-grouped |

## Audit usage

`routing_audit` (probe mode) uses one probe task per theme. A probe is a **hit**
when the router surfaces at least one skill whose name matches the probe's
expected theme. `--history` replays real ledger tasks; a hit means the router
surfaced a skill that was actually used for that task (by name or shared theme).
`--suggest` derives advisory actions:

- **refine_description** — a skill was used for a task but does not route back
  to it (description lacks the task's keywords).
- **theme_route_gap** — a probe theme missed entirely.
- **thin_theme** — a theme has fewer than 5 catalog skills (capture candidate).

## Captured learned skills (capri-learned)

The `capri-learned` bundle holds skills captured from real work, grounded in
GitHub (ECC/Superpowers/Ponytail/Graphify) and Notion (session-start bootstrap)
evidence. Each routes immediately via capture-prior provenance.

| Skill | Theme(s) | Source evidence |
|-------|----------|-----------------|
| `skill-routing-always-on-catalog-select-all-relevant` | Routing & Selection | ECC routing, Ponytail always-active |
| `skill-evolution-capture-route-evaluate-retire-lifecycle` | Lifecycle & Evolution | AgentEvolver, skill-evolution patterns |
| `skill-portability-packaging-registry-install-migration` | Portability & Distribution | mattpocock/skills, vercel-labs/skills |
| `skill-practice-proficiency-spaced-retention-ledger` | Practice & Proficiency | MemSkill, retention patterns |
| `skill-persona-modeling-reusable-profile` | Human & Person Modeling | colleague/person-profile patterns |

## Maintenance

- Keep this file in sync with `_THEME_KEYWORDS` in `skill_dispatcher.py` and
  `SkillDispatcher._THEME_KEYWORDS` in `capri_runtime/skill_dispatcher_patterns.py`.
- When a thin theme is flagged, capture a real skill for it — that is the
  evolution loop closing.
- The audit is read-only: it measures, never modifies. Capture/retire are
  explicit actions driven by ledger evidence.
