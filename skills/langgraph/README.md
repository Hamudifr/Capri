# LangGraph — Source Preservation

Verbatim source preserved from [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph)
(MIT License), the low-level orchestration framework for building stateful,
long-running agents.

## What is preserved

- `README-UPSTREAM.md` — the upstream README (core concepts: durable
  execution, human-in-the-loop, comprehensive memory, graph orchestration).
- `state-schema.py` — the core `StateGraph` / state-schema module, including
  the state channel system (the discipline for how state updates are
  aggregated).
- `node-policy.py` — the node definition module, including node policies
  (retry, cache, timeout, error handling).

## What is NOT reproduced

The full LangGraph engine (`libs/langgraph/langgraph/`, the Pregel runtime,
checkpoint savers, store, and prebuilt graphs). The reusable substance is the
**orchestration discipline** — state channels, graph topology, checkpointing,
interrupts, node policies, and memory tiers — which is adapted into the Capri
pattern module `capri_runtime/langgraph_patterns.py` (S759). The engine is
external to the adaptation.

## License

MIT — see the upstream [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph)
repository. This preservation is for attribution and reference; the adapted
pattern module is Capri's own deterministic distillation.
