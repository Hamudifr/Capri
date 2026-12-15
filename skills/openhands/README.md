# OpenHands Source Preservation (S763)

Verbatim preservation of All-Hands-AI/OpenHands (MIT) for the **S763 OpenHands
pattern deep dive**. Source cloned shallow from
`https://github.com/All-Hands-AI/OpenHands`.

**Upstream:** OpenHands Agent Canvas — the self-hosted developer control center
for coding agents and automations. It runs the OpenHands agent and any ACP-
compatible agent (Claude Code, Codex, Gemini, Pi, OpenCode) across local,
remote, and cloud backends. The reusable substance is **control-center
orchestration**: backend/runtime selection, the conversation model,
scheduled/event automations, ACP agent selection, sandbox/security, and
per-backend agent/model profiles.

> Note: the repo is the Agent Canvas React/TypeScript frontend. The agent
> engine (Python SDK, Agent Server, agents/tools) lives in
> `OpenHands/software-agent-sdk`. The disciplines preserved here are the
> control-center orchestration disciplines visible in the Canvas repo.

## Files

| File | Upstream source | What it shows |
|------|-----------------|---------------|
| `architecture.md` | `docs/architecture.md` | System boundaries, runtime services, frontend modules, runtime modes, security posture. |
| `acp-agents.md` | `docs/ACP_AGENTS.md` | ACP agents: driving Claude Code/Codex/Gemini/Pi/OpenCode over JSON-RPC on stdio; per-backend agent choice. |
| `repo-notes.md` | `AGENTS.md` | Repository ownership split, the Agent Server contract → TS client → Canvas dependency direction, verification gates. |
| `backend-types.ts` | `src/api/backend-registry/types.ts` | `BackendKind` (local/cloud) and the backend shape. |
| `automation-service.ts` | `src/api/automation-service/automation-service.api.ts` | Automations: cron + event (webhook) triggers, schedules, enable/disable, run history. |
| `conversation-types.ts` | `src/api/conversation-service/agent-server-conversation-service.types.ts` | Conversation model: `agent_type` (default/plan), sandbox status, conversation lifecycle, secrets scope. |
| `README-UPSTREAM.md` | `README.md` | Framework overview. |

## Not reproduced

The React UI components, hooks, and stores, and the Python agent engine in
the software-agent-sdk. The deterministic control-center disciplines above
are what S763 adapts; the engine is not reproduced.

## License

MIT. Preserved for reference; not redistributed as a running system.
