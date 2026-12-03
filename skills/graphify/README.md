# Graphify (preserved source)

Verbatim copy of the original Graphify skill source from
[`Graphify-Labs/graphify`](https://github.com/Graphify-Labs/graphify) (Apache-2.0),
preserved here as full source documentation, mirroring the `skills/ecc/` and
`skills/ponytail/` convention.

- `SKILL.md` — the `/graphify` orchestration prompt: the build pipeline
  (detect → extract → build → cluster → analyze → report → export), the
  three-tier provenance discipline (EXTRACTED / INFERRED / AMBIGUOUS), the
  Honesty Rules, the integrity gates, and the query/path/explain flows.
- `references/` — the sidecar docs the skill loads on demand:
  - `extraction-spec.md` — the subagent extraction prompt (confidence
    rubric, edge-direction rules, node-ID determinism, coverage reporting).
  - `query.md` — BFS/DFS traversal, constrained query expansion, the
    bypass check, save-result feedback, work memory.
  - `update.md` — incremental re-extraction, replace-on-re-extract,
    prune-only-deleted, graph diff.
  - `exports.md`, `add-watch.md`, `github-and-merge.md`, `hooks.md`,
    `transcribe.md` — the flag-gated flows.

The distilled, queryable Capri pattern module is
`capri_runtime/graphify_patterns.py` (S755), generated from this source.
The Python engine (`graphify/`, 110 files) is **not** reproduced here —
only the skill/prompt source, which is the reusable substance.

## Attribution

Graphify is Apache-2.0. The original repo is a large executable tool
(tree-sitter AST parsing, NetworkX graphs, Leiden communities, an MCP
server, a hosted cloud product). Only the skill/prompt source is
preserved here; the engine, the plugin scaffolding, and the commercial
layer are not.
