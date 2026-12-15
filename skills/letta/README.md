# Letta Source Preservation (S761)

Verbatim preservation of Letta (Apache-2.0) for the **S761 Letta pattern deep
dive**. Source cloned shallow from `https://github.com/letta-ai/letta-code`
(the active Letta source; the original `letta-ai/letta` repo now holds only
meta files and points to `letta-code` for the harness, App Server, and
MemFS).

**Upstream:** Letta (f.k.a. MemGPT) — build stateful agents with memory that
can learn and improve over time. The reusable substance is the **memory
architecture**: a tiered, self-editing context store with progressive
disclosure, backed by git, with hard constraint validation.

## Files

| File | Upstream source | What it shows |
|------|-----------------|---------------|
| `memfs-architecture.md` | `src/agent/prompts/letta_root_memfs.md` | The MemFS v2 root-first design: recall memory (message history), core memory (in-context root Markdown compiled into the system prompt), deferred memory (indexed child directories), skills (procedural memory), shared memory (cross-agent git repos). |
| `memory-constraints.ts` | `src/memory-constraints.ts` | The constraint validator: `maxCoreMemoryCharacters`, `maxFileCharacters` (+ per-glob overrides), `maxDepth`, `readOnlyFiles`; depth/size/core-budget enforcement over the memory tree. |
| `maintaining-core-memory.md` | `skills/builtin/letta/maintaining-core-memory/SKILL.md` | Core memory as the editable system prompt: frontmatter contract, prompt compilation, revision-not-append discipline, size ceilings. |
| `maintaining-deferred-memory.md` | `skills/builtin/letta/maintaining-deferred-memory/SKILL.md` | Deferred memory: `MEMORY.md` index chain, progressive disclosure, analysis-not-logs, commit provenance. |
| `managing-shared-memory.md` | `skills/builtin/letta/managing-shared-memory/SKILL.md` | Shared memory: git repos attached to multiple agents, projection roots, cross-agent guard, rebase-on-collision. |
| `initializing-memory.md` | `skills/builtin/letta/initializing-memory/SKILL.md` | Memory initialization principles: core memory as program, progressive disclosure, no duplicate context, generalize-don't-memorize, budget (~10% of context window). |
| `README-UPSTREAM.md` | `README.md` | Framework overview. |

## Not reproduced

The TypeScript harness, the App Server, channels, the MCP layer, and the
runtime. The deterministic memory disciplines above are what S761 adapts; the
engine is not reproduced.

## License

Apache-2.0. Preserved for reference; not redistributed as a running system.
