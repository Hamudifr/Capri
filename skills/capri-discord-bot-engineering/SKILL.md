---
name: capri-discord-bot-engineering
description: "Discord bots/API C Concord REST Gateway interactions permissions. Not discord-browser UI chat."
license: own
metadata:
  cluster: engineering
  depth: workflow
  version: "2"
---
# capri-discord-bot-engineering
Use when: Discord bots/API, especially C/Concord REST+Gateway, interactions, permissions, callbacks. Distinct from discord-browser (using Discord UI as Hamudi).
Provenance: adopted 2026-12-19 from Hamudi's Notion "Capri — Discord Bot Engineering (C, Concord, REST & Gateway)" (422ac690-5d26-81d6-9e24-c72076f2f6a2, 41.7k). Own material, condensed; fetch Notion sections for depth.
Rules: evidence hierarchy, no hallucinated API behavior — verify against Discord docs/repo revision; pin Concord revision before relying on its API; REST: rate limits, idempotency, error mapping; Gateway: heartbeat/resume/intents, state consistency; interactions: signature verification, permission checks server-side; C standards: ownership, bounds, Snowflake parsing safely (decimal, overflow-checked); adversarial auth tests; compile+test before claiming; handoff with exact revision/evidence. Bot token = secret, never in memory/logs/chat.
Workflow: gateway intents minimal->command router->rate-limit/backoff->persistence->tests with fake gateway. Gates: token secret vault only, permissions least, no self-bot. Anti: blocking event loop, unhandled reconnect. Done: tests+deploy notes.
Provenance: deepened 2026-12-19 audit, own words.

## Evolution gates (2026-12-19)
Verification: fake-gateway tests (heartbeat/resume/reconnect storm), rate-limit 429 backoff test, permission-denied paths, snowflake overflow cases; compile warnings-as-errors stated. Channel boundary: bot engineering ≠ discord-browser chat; Hamudi style/hearts rules never leak into bot copy. Anti-rationalization: "API probably…"→docs/revision pinned; "token in env file fine"→vault only, never logs/memory.
