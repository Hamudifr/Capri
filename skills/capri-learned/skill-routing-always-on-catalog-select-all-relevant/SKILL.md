---
name: skill-routing-always-on-catalog-select-all-relevant
description: Use when Capri must route every task against the FULL installed skill catalog before acting — never idle, never stop at the first match. Lexical + learned-recall + capture-prior scoring, always-on core skills, use ALL relevant skills together. context indexing knowledge memory retrieve assemble complex compose council multiple cause code debug failing fix root
---

# Always-On Catalog Routing

Route EVERY task against the FULL installed skill catalog before acting. Never
idle to a single skill and never stop at the first match.

## Workflow

1. **Bootstrap**: at session start, list all installed skills and the always-on
   core skills (ponytail, capri-github, capri-notion). Core skills are active
   for every task by default.
2. **Route the task**: tokenize the task description and score every skill in
   the catalog by lexical overlap, learned recall (ledger task-outcomes), and
   capture-prior provenance. Route the top matches, not just the best one.
3. **Select ALL relevant**: a task frequently needs multiple skills working
   together (composition). Load the full active instructions for every routed
   skill and use them together.
4. **Never idle**: if no skill matches well, still apply the core skills and
   state which catalog skills were considered and why none fit.
5. **Record the outcome**: append a task-outcome to the usage ledger so routing
   learns from experience.

## Principles

- Relevance is multiplicative, not singular: one skill solves one slice.
- The catalog is the unit of intelligence, not any single skill.
- Route by signals, not by habit: token overlap + recall + capture-prior.
- If two skills cover the same slice, use both for coverage, then dedupe.
