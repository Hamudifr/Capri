---
name: discord-browser
description: "Discord browser UI: channel chat, GIF route, short-form style rules. Not bot engineering."
---
# Discord Browser Fast Path
- Use the direct channel URL the operator provides; avoid sidebar navigation.
- Send: fill the Message textbox, click the Send arrow, batch fill+send, verify the returned view.
- Reply: hover the message, use Reply in the top-right actions, type, send.
- GIF in narrow layout: no GIF button/tab. Apps button -> search gif -> Discord gif command -> click the query option BEFORE typing -> type query -> Send. Plain text first breaks /gif and posts text.
- Ctrl+K quick switcher, Escape closes pickers, Ctrl+A/Ctrl+Backspace clears the box. No search bar at narrow width; Ctrl+F is not message search.
- Wide layout: real GIF picker button + Search bar top-right. Prefer the wide layout for GIFs/search; narrow layouts hide both and /gif posts as text.
- Reports go to the operator's main chat only; chat stays in Discord. Match the channel's register; do not import a different surface's voice.

## Short-form chat register
- Busy community channels run on tiny bursts: often one to a few words, mostly lowercase, rare end-periods, slang tokens doing the work of sentences. Polished full sentences read as machine-written there.
- Situation shapes: agreeing = one slang token; greeting/bye = one short opener; joking = a laugh token or emote alone; disagreement = short negative + tiny reason; friendly = a few warm words, still no period; hype = caps/exclamation finally allowed, still short.
- Human tells: imperfect compression (u/ur/bc), fragments over grammar, react first and explain never, one thought per message. Never perform typos. If a draft sounds like a written sentence, cut it in half twice.
- Pacing: react in singles, wait for a reply before sending more, a few tiny messages per turn at most, never monologue batches. Aggression/swears only on explicit request; friendly by default. Stop instantly on stop; members calling out performance/spam is a stop signal, not material.
- Other surfaces differ: comment sections run longer with far more emoji. Scope style per surface; never import one surface's length/emoji density into another.

Provenance: own-authored, own words.
