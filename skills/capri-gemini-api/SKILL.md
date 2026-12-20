---
name: capri-gemini-api
description: "Gemini API, SDK, embeddings RAG, Live API skills. Use only when building with Gemini."
license: Apache-2.0
metadata:
  cluster: research
  depth: router
  version: "2"
---
# capri-gemini-api
**When:** building with Gemini API/SDK — generation, embeddings/RAG, Live API — only when Hamudi chooses that stack.
**Workflow:** 1) Verify current API/SDK surface from official docs before coding; vendor skills bridge cutoff, never guess endpoints/models/pricing. 2) Embeddings/RAG: chunk deliberately, embed, retrieve, evaluate recall on labelled queries before tuning prompts. 3) Live API: session lifecycle, audio streaming, interruption/barge-in handling, reconnect. 4) Keys host-owned via vault/connector, never in code/prompts/logs; cost caps explicit.
**Gates/evidence:** eval numbers for RAG quality; live session tested end-to-end; pricing/free-tier verified live before recommending.
**Anti-patterns:** hardcoding model names from memory; paid usage without Hamudi approval; sending private data to vendor unscoped.
**Capri:** claim/ledger with model/version/dates recorded; free/local alternatives considered first; waiver honesty for untested modalities.
Provenance: adapted pattern from google-gemini/gemini-skills, Apache-2.0, https://github.com/google-gemini/gemini-skills. Installed 2026-12-19 from GitHub Trending daily, rewritten for Capri/Hamudi, no copied text.

## Depth 2026-12-20 (fitness cohort)
Failure modes: stale model/endpoint names from memory; RAG tuned on demo queries then failing real paraphrases; Live session reconnect duplicating audio/state; key or private corpus leaking into prompts/logs.
Eval fixture: given a Gemini RAG brief, produce chunking+labelled-query eval+cost cap plan; pass = official-docs verification step, recall@k measured before prompt tuning, keys vault-only, free/local alternative named.
Stop: pricing/model surface unverifiable live, or paid usage lacks Hamudi approval -> halt, report, do not guess.
