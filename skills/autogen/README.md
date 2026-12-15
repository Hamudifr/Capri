# AutoGen Source Preservation (S760)

Verbatim preservation of Microsoft AutoGen (CC-BY-4.0 code, per `LICENSE`/`LICENSE-CODE`)
for the **S760 AutoGen pattern deep dive**. Source cloned shallow from
`https://github.com/microsoft/autogen`.

**Upstream:** Microsoft AutoGen — a framework for creating multi-agent AI
applications that act autonomously or work alongside humans. The project is now
**archived**; Microsoft Agent Framework is its successor. The reusable substance
is **multi-agent orchestration**: composable termination conditions, group-chat
topologies, handoff-based routing, and stateful teams.

## Files

| File | Upstream source | What it shows |
|------|-----------------|---------------|
| `termination-base.py` | `autogen_agentchat/base/_termination.py` | `TerminationCondition` ABC; stateful, resetable conditions combinable with `&`/`|` (`AndTerminationCondition`/`OrTerminationCondition`). |
| `terminations.py` | `autogen_agentchat/conditions/_terminations.py` | Concrete termination conditions: StopMessage, MaxMessage, TextMention, Functional, TokenUsage, Handoff, Timeout, External, SourceMatch, TextMessage, FunctionCall. |
| `handoff.py` | `autogen_agentchat/base/_handoff.py` | `Handoff` config: target, description, name, message → a `FunctionTool` for delegating to another agent. |
| `swarm-group-chat.py` | `teams/_group_chat/_swarm_group_chat.py` | Swarm topology: next speaker chosen purely from the last `HandoffMessage`; current-speaker state. |
| `digraph-group-chat.py` | `teams/_group_chat/_graph/_digraph_group_chat.py` | `DiGraph` execution graph: nodes=agents, edges (unconditional/string/callable condition), activation groups (`all`/`any`), entry/final nodes, cycle validation. |
| `README-UPSTREAM.md` | `README.md` | Framework overview, quickstart, multi-agent orchestration. |

## Not reproduced

The event-driven actor runtime (`autogen_core`), the pyautogen 0.2 legacy API,
and the Magentic-One orchestrator internals. The deterministic orchestration
disciplines above are what S760 adapts; the engine is not reproduced.

## License

CC-BY-4.0 (content) / MIT (code). Preserved for reference; not redistributed as
a running system.
