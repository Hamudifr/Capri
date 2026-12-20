---
name: capri-codebase-graph
description: "Codebase knowledge graph, local deterministic AST parsing, queryable edges. Use navigating large repos."
license: Apache-2.0
metadata:
  cluster: engineering
  depth: router
  version: "2"
---
# capri-codebase-graph
- Local deterministic parsing, every edge explained, no vector store required.
- Model backends off by default, explicit host opt-in; pin installs, read hooks.
- Atlas packet first for Capri repo, graph for questions Atlas cannot answer.
Provenance: adapted pattern from Graphify-Labs/graphify, Apache-2.0, https://github.com/Graphify-Labs/graphify. Installed 2026-12-19 from GitHub Trending weekly/monthly, rewritten for Capri/Hamudi, no copied text.

## Full workflow
1. Atlas first for Capri repo: packet '<task>' --budget 8000; graph only for questions Atlas cannot answer (callers, impact radius, cycles).
2. Build graph locally/deterministically: AST parse, nodes=files/symbols, edges=imports/calls/inheritance/tests; every edge explainable with source location; no vector store required.
3. Model/embedding backends off by default, explicit host opt-in; pin installs, read hooks before running third-party indexers.
4. Query patterns: who calls X, what breaks if Y changes, subsystem boundary crossings, dead code candidates, test coverage per node.
5. Validate graph vs grep/ground truth on sampled edges; stale graph = decoherence, regenerate and date it.
6. Feed results into context packet: ranked files + why, token cost per file, lessons attached.
Limits: dynamic dispatch/reflection edges incomplete; state confidence per edge type.

## Failure modes
- Stale graph trusted: regenerate, date it, sample edges vs grep.
- Dynamic edges missing: state confidence, never claim dead code from graph alone.
## Eval fixture
Pass: "who calls X" answered with file:line edges verified by grep sample. Fail: graph answer with no source locations.
## Stop rule
Atlas packet answers it -> stop, no graph build.
DE triggers: wer ruft auf, auswirkungsradius, abhaengigkeiten graf.
