---
name: capri-chatbot-platforms
description: "LangBot chat platform bots Discord Slack Telegram workflow agents. Not Discord style."
---
# capri-chatbot-platforms
Use when: multi-platform chat bots, LangBot, workflow agent in chats.
Workflow: platform adapter, identity/permissions, workflow routing, knowledge/plugins, rate limits, audit log.
Gates: the user Discord rules, no unsolicited chat, secrets in vault.
Provenance: clean-room concept langbot-app/LangBot trending , own words.

## Depth (real use: Discord bot + Confluence)
Owner/exclusions: owner for multi-platform bot architecture; NOT capri-discord-bot-engineering (C/Concord implementation), NOT messaging skill (sending as the user).
Workflow: 1) Adapter per platform, one core. 2) Identity: bot transparent, never impersonate the user. 3) Permissions least-privilege, channel allowlist, rate-limit + backoff. 4) Audit log every send; reports in Muse chat, chat only in channel. 5) Style scoped per channel (Discord mix != Muse voice; no hearts in Discord).
Anti-patterns: unsolicited chat; style leakage across channels; secrets in code/memory (vault only); GIF/search assumptions in narrow layout.
Verification: test message readback, permission probe, stop-on-the user-word honored.

## Depth (fitness cohort2)
Failure modes: adapter drift per platform (test each surface, not core only); permission scope creep after first success; audit log gaps = unverifiable sends.
Eval fixture: given a new platform, produce adapter+allowlist+audit plan; pass = transparent identity, least-privilege scopes named, stop-word honored, no style leakage.
Stop: the user says stop, or platform requires impersonation/unsolicited chat -> halt, report.
