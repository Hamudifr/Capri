---
name: capri-recent-research
description: "Research last 30 days across Reddit X YouTube HN web with grounded synthesis. Use current-topic research."
license: MIT
metadata:
  cluster: research
  depth: router
  version: "2"
---
# capri-recent-research
**When:** 'what's happening lately' research — last-30-days across Reddit/X/YouTube/HN/web — or any fast-moving topic for Hamudi.
**Workflow:** 1) Frame sub-questions + date window; dedup against ledger/memory first. 2) Multi-source sweep, search-before-fetch, smallest high-signal set; date every claim. 3) Social sources are signals not proof: cross-check primary sources, counterarguments, source-dependence (same origin ≠ corroboration). 4) Synthesize verified/reported/inferred/unverified with confidence; iterate until resolved or bounded.
**Gates/evidence:** citations with dates/links; stale results labeled; 429/block = hard stop for that provider.
**Anti-patterns:** one-pass research; engagement-as-truth; undated claims; fetching whole threads/ledger into context.
**Capri:** claim before substantive research, compact ledger envelope with links not copies; token economy; no paid research tools without approval.
**Done when:** sub-questions resolved or bounded, with dates, confidence, and counterarguments.
**Failure modes:** recency window filled with SEO/social echo of one origin; old claims re-dated by reposts; engagement ranked as credibility; sweep expands until context is the bottleneck.
**Eval fixture:** one fast-moving question with a known primary source — pass iff synthesis dates every claim, separates verified/reported/inferred, names at least one counterargument or source-dependence, and cites the primary source over social echo.
**Stop rule:** sources converge on one origin or primary evidence is paywalled/blocked = bound the answer honestly and stop; 429/block is a hard stop for that provider, no endpoint switching.
Provenance: adapted pattern from mvanhorn/last30days-skill, MIT, https://github.com/mvanhorn/last30days-skill. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.
