---
name: capri-context-compression
description: "Compress tool outputs logs files RAG chunks before LLM, token reduction. Use token economy."
license: Apache-2.0
metadata:
  cluster: research
  depth: router
  version: "2"
---
# capri-context-compression
- Compress deterministically, preserve answers, measure savings and accuracy.
- Smallest high-signal context, observation masking, delta retrieval.
Provenance: adapted pattern from headroomlabs-ai/headroom, Apache-2.0, https://github.com/headroomlabs-ai/headroom. Installed 2026-12-19 from GitHub Trending daily/weekly, rewritten for Capri/Hamudi, no copied text.

## Full workflow
1. Measure first: tokens in, task type, what must survive (ids, numbers, decisions, errors verbatim).
2. Deterministic compression before model summarisation: dedupe, strip boilerplate, head/tail with middle elision marked, table-ify repeated records, delta-only retrieval.
3. Observation masking: keep tool result ids + conclusions, drop raw payloads once extracted; search-before-fetch, sections/hunks not whole pages; never fetch Execution Ledger whole.
4. Preserve answers: compression must keep exact identifiers, SHAs, amounts, dates; lossy summary labelled lossy with source pointer.
5. Verify: answer questions from compressed context vs original on fixtures; measure savings AND accuracy; reject compression that drops needed facts.
6. Budgets per task type, cache-stable append-only prefix, compaction at boundaries; tokens per successful task is the metric.
Anti-patterns: summarising evidence away, compressing secrets into logs, claiming savings without accuracy check.

## Failure modes
- Identifiers/numbers summarised away: verbatim-preserve list checked before/after.
- Savings claimed, accuracy unmeasured: reject until fixture answers match original.
## Eval fixture
Pass: compressed context answers id/number/decision questions identically, savings measured. Fail: any exact value altered.
## Stop rule
Context already under budget -> no compression, avoid lossy risk.
DE triggers: kontext komprimieren, token sparen, zusammenfassung verlustfrei.
