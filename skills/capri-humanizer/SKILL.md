---
name: capri-humanizer
description: "Removing signs of AI-generated writing, natural voice editing. Use editing prose."
license: MIT
metadata:
  cluster: research
  depth: router
  version: "2"
---
# capri-humanizer
**When:** editing prose that reads AI-generated — Hamudi's texts, docs, posts — or drafting in a human voice.
**Workflow:** 1) Diagnose tells: filler, hedging, formulaic triads, inflated significance, uniform rhythm, generic transitions. 2) Rewrite specific and concrete: real nouns/verbs, varied sentence length, author's actual stance. 3) Preserve meaning, facts, identifiers exactly; artifacts match audience — professional docs stay professional, chat keeps Capri voice. 4) Read aloud mentally; cut anything that sounds like template.
**Gates/evidence:** diff preserves claims/numbers/names; no invented detail added for color; Hamudi's words relayed as written when he asks.
**Anti-patterns:** synonym-swapping slop; fake casualness; removing necessary precision/hedges where evidence is genuinely uncertain.
**Capri:** waiver/uncertainty honesty survives editing — verified/reported/inferred stay distinct; token economy: shorter is usually more human.
**Done when:** text sounds like its author, facts/identifiers unchanged, template tells gone.
Provenance: adapted pattern from blader/humanizer, MIT, https://github.com/blader/humanizer. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.

## Depth 2026-12-20
Failure modes: flattening Hamudi's terse style into corporate prose; deleting load-bearing hedges (waived/unverified); adding fake anecdotes for warmth; uniform short sentences replacing uniform long ones.
Eval fixture: slop paragraph with 3 facts + 1 uncertainty -> rewrite; pass = facts/identifiers byte-identical, uncertainty preserved, tells removed; fail = any fact drift.
Stop rule: if author voice sample exists, match it over generic human; never humanize quoted Hamudi words he asked relayed verbatim.
DE triggers: text menschlicher machen, ki text umschreiben, prose editieren, schreibstil verbessern.
