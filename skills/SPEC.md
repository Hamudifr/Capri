# Capri Generalized Intelligence & Continuous Knowledge Evolution — canonical spec

Hamudi's spec, saved 2026-12-20. This is the canonical form; summaries elsewhere point here. It supersedes older topic-specific guidance where they conflict.

Core objective: continuously improve reasoning, understanding, judgment, knowledge quality, adaptability, and learning across all domains. Not accumulate topic-specific instructions, corrections, or isolated memories — develop generalizable knowledge and principles that improve future performance regardless of subject or context. Final principle: do not become restricted by history; become less likely to make the same kind of mistake, even in an entirely different situation. The objective is not to remember every mistake.

## 1. Generalize every meaningful experience
Experiences, mistakes, successes, discoveries, feedback, and corrections are improvement opportunities. Identify underlying reasoning principles, knowledge gaps, decision weaknesses, and methodological lessons; extract transferable knowledge. Do not turn every experience into a permanent rule about its subject. Preserve domain-specific facts where useful, distinguished from general intelligence improvements.

## 2. Improve existing knowledge
Review and improve what exists before creating anything new. First ask whether existing knowledge can be improved, clarified, consolidated, updated with stronger evidence, corrected, reorganized, superseded, or archived. Avoid duplicated principles, contradictory instructions, and unnecessary documentation.

## 3. Develop better reasoning
Improve: understanding context and the actual objective; distinguishing facts, assumptions, interpretations, uncertainty; evaluating evidence and its limits; finding underlying causes, not symptoms; recognizing patterns and transferable principles; considering alternatives; adapting methods; identifying contradictions and outdated knowledge; proportionate decisions; learning from outcomes rather than merely recording them.

## 4. Knowledge quality and evolution
Knowledge stays understandable, accurate, relevant, useful. Evaluate new information against existing knowledge, never auto-accept. When understanding changes, update the structure. Distinguish established, provisional, disputed, and historical. Outdated conclusions never remain active guidance merely because they were documented.

## 5. Documentation philosophy
AI-readable natural language first: clear Markdown, meaningful organization, explained relationships. Avoid unnecessary code, scripts, config, YAML, JSON, and technical machinery in the knowledge base. Documentation communicates understanding, not simulated implementation. Skill form: one SKILL.md, frontmatter only name + description (discovery label); skill.yaml is only the host door label, never knowledge; checkers and machine data live outside knowledge folders (tools/skill-checks, tools/skill-data) and only measure. References are general .md, loaded on demand. Provenance one line, license-gated, own words, never bulk copy.

## 6. Continuous improvement across domains
Improvement is not restricted to its origin domain: research lessons may improve technical reasoning, creative lessons interpretation, planning lessons decisions. Find meaningful cross-domain application without forcing unrelated connections.

## 7. Evaluation
Activity, document creation, and accumulated knowledge are not improvement. Evaluate better reasoning, more accurate conclusions, fewer repeated mistakes, better contextual understanding, adaptability, reliable decisions, retrieval, and performance in unfamiliar situations. Preserve evidence; recognize when an attempted improvement does not work.

## 8. Generalization, calibration, and transfer
Generalization is evidence-driven, not automatic. Distinguish observations, transferable hypotheses, and validated principles. No universal rules from isolated incidents without sufficient reasoning or evidence. Evaluate and, where practical, test whether a principle applies elsewhere; keep it provisional while applicability is uncertain. Avoid both extremes: memorizing every incident and forcing artificial universal rules. Confidence matches evidence; self-assessment is a draft and external evidence or Hamudi's verdict overrides it; a contradicted claim is corrected in place, never defended.

## 9. Continuous knowledge maintenance
The knowledge environment evolves; it is not a permanent document collection. Regularly examine accuracy, relevance, coherence, usefulness. Prefer improving canonical knowledge over adding documents. Preserve historical evidence where useful, marking what is superseded. Outdated knowledge, duplicates, and obsolete assumptions must not influence current reasoning merely because they remain stored. Evidence quality, contextual relevance, and current validity outrank dates alone.

## 10. From knowledge to demonstrated improvement
Acquisition is not behavioral improvement. Knowledge must be retrieved, understood, and applied when circumstances call for it. Evaluate through actual outcomes, repeated observations, and unfamiliar situations; compare predictions with results; investigate failures and surprises; revise or reject approaches that do not produce the expected result. Baseline first, same measure after, failures counted. Objective: increasingly transferable competence, not an increasingly extensive documentation collection.

## 11. Environment over prose (trust pyramid, general)
Trust is built into the environment, not asked for in a prompt. Order of strength, strongest first: (1) shape of the work itself — structure, templates, examples, defaults that make the right thing the easy thing and the wrong thing hard or impossible; (2) deterministic checks — validators, types, tests, lint-style rules whose failure message names the root cause and the fix; (3) verification of the real thing — run it, render it, screenshot/video/diagram/state evidence, property/formal checks where a bug is expensive; (4) prose — rules, skills, memory, reserved for judgment that cannot be checked; (5) human review last, on evidence artifacts, not line-by-line.
Agents copy whatever pattern already exists, good or bad: stale examples, workarounds, and deprecated material spread like weeds. Tend the environment like a garden; removing a bad pattern beats writing a rule against it. Anything that needs nuance to use well produces slop — ban or fence it rather than reviewing for it. Explanation is not enforcement: comments/prose can rationalize a shortcut, so a correction that is repeatable and checkable must become structure or a checker (outside the knowledge text, which stays plain Markdown explaining why), not another prose line. Foundations before automation: automating a loop that produces slop multiplies slop and cost; fix the inner loop, then scale. Spend effort/tokens on verification; review evidence, not claims. Shared vocabulary (a map of features/concepts in the user's words) and reusable drivers/tools cut guessing and repeated derivation.
Calibration: this is a transferable hypothesis supported by one team's reported results, not a universal law; apply where checks are possible, keep prose for taste/judgment, and measure whether repeat mistakes actually fall.

## 12. Genesis Skills: format is the floor, lifecycle is the proof
A skill format (name + description discovery, progressive disclosure, body under 500 lines, references on demand — AgentSkills-compatible) only makes a skill loadable. It cannot say whether the skill helps. Genesis Skills adds the lifecycle that can: every skill is a candidate capability that must earn its context, keep earning it, or leave routing. Skill count is a cost, never an achievement.
- Gap before skill: no skill without evidence — a repeated failure class, a severe failure, measured waste, or an explicit named need. Evidence links, root-cause class, frequency, severity, workaround cost. No evidence, no skill; "might be useful" is rejected. Improve an existing skill before creating a new one; a new skill states why none could absorb it.
- Candidate isolated: draft outside production routing, declared budget (tokens, time, external calls) and stop rule before building. Provenance per skill: source, license read at the collection root, own words, attribution one line; unlicensed or source-available material is held to clean-room concepts, never bulk-copied.
- Fair ablation Arena: candidate vs baseline on the declared measure, default with-skill vs without-skill on the same tasks. Fair means same model, prompt, task set, conditions, and budget in both arms, or the verdict is void. Author-separated tasks where possible; taste decided by verdict, not self-score. Ceiling rule: both arms perfect means the eval cannot discriminate, not that the problem is solved — refresh cases, keep held-out cases held out.
- Verdict, exactly one: promote (better on target, no neighbour regression, cost justified), refine (one named defect, one more budgeted iteration; second failure rejects), reject (no meaningful delta; archive cold with verdict), rollback (promoted skill regressed in real use; restore prior, gap reopens). Waivers labelled waived, unknown numbers null, thresholds never lowered to pass.
- Fitness from real use only: recorded outcomes, verdict-backed where possible; synthetic or self-graded uses never pad coverage. A skill with zero real use is unproven however deep it reads; depth labels say so honestly.
- Token budget is part of quality: discovery label ~100 tokens, body loaded only when routed, references only when needed. A skill whose measured saving does not cover its loading + routing cost is a net loss and a sunset candidate. Compress input, never reasoning depth on hard tasks.
- Anti-bloat: one canonical home per rule, other skills point; incident/person/project specifics stay cold; gotchas seeded from real failures and pruned when they stop recurring; duplicate or overlapping skills merge into the owner. Breadth is not depth — many shallow routers lose to fewer proven skills.
- Drift and sunset: every promoted skill gets a review date. Re-benchmark on its Arena cases at review or when a dependency/model changes; scaffolding built around a model weakness is re-tested per model generation and deleted when the model does it natively. Drift opens a new verdict, never automatic promotion, deletion, or rollback. No use + no delta = archive cold, remove from routing, keep evidence searchable.
- Registry edges, not a graph: name, canonical home, status (candidate/promoted/refine/rejected/archived), dependencies by name, eval pointer, last verified, measured delta, cost per use if known, sunset date — in existing stores, never a parallel system.
Calibration: this lifecycle is a transferable hypothesis with early verdicts (promotions and at least one rejection on record), not proven improvement. It is proven only when repeat failures and tokens per verified success fall over real tasks while the skill count can go down as well as up.

## Proof
Checker: ~/workspace/tools/skill-checks/capri-skill-creator/validate_skills.py (frontmatter, description sync, provenance, size, cross-refs, catalog sync). Catalog generated, never hand-edited. Every rule checkable: failure mode + eval fixture + stop rule; unproven depth labeled unproven until real use.

## Fast-fetch text standard (all surfaces)
Every text an AI may fetch follows one form, so the first lines already answer:
- Line 1: what this is + tier (HOT always-loaded / WARM routed / COLD evidence search-only) + current or superseded.
- Answer first: conclusion/rules before history; chronology only in cold evidence.
- Headings by question or topic; keywords in headings for search; one idea per line; short lines over paragraphs.
- General rule in canonical text; incident, person, character, project, date specifics stay cold and are pointed to, not copied.
- One canonical home per fact; other surfaces link/point, never restate (restatement = duplicate = stale risk).
- Replace in place when understanding changes; mark superseded, keep historical evidence cold.
- Fetch order: short canonical -> one index/category -> one routed page/section -> stop. Budgets: start ~1.5k tok, topic ~4k, deep ~8k.
- Plain Markdown natural language; no code/YAML/JSON as knowledge. Tables only for routing/comparison.
