---
name: capri-video-from-html
description: "HTML CSS animation rendered to deterministic MP4 video for agents. Use creating videos from code."
license: Apache-2.0
metadata:
  cluster: design
  depth: router
  version: "2"
---
# capri-video-from-html
**When:** turning HTML/CSS/JS animation or a web artifact into a shareable MP4.
**Workflow:** 1) Make animation seekable/deterministic: time as input, no wall-clock/random dependence, fixed viewport/fps. 2) Render frames locally, encode MP4; verify duration, codec, frame count, audio sync if any. 3) Inspect frames at beats (start/middle/end/transitions) for overflow, font fallback, theme. 4) Deliver MP4 + editable source; assets license-checked.
**Gates/evidence:** ffprobe specs + frame inspection recorded; re-render reproduces same output; snapshot data labeled.
**Anti-patterns:** screen-recording jank as deliverable; paid studio/cloud render without Hamudi approval; expiring CDN assets baked in.
**Capri:** free/local path first; claim/ledger for substantial renders; token economy — render once correctly, verify, don't iterate blind.
**Done when:** MP4 specs probed, beat frames clean, re-render deterministic from source.
Provenance: adapted pattern from heygen-com/hyperframes, Apache-2.0, https://github.com/heygen-com/hyperframes. Installed 2026-12-19 from GitHub Trending weekly/monthly, rewritten for Capri/Hamudi, no copied text.

## Depth 2026-12-20 (fitness cohort2)
Failure modes: wall-clock/random in animation breaks seek; font/CDN asset missing at render; fps/viewport mismatch crops beats.
Eval fixture: 3s deterministic loop; pass = two renders frame-identical at beats, ffprobe duration/codec exact, no overflow at start/mid/end.
Stop: non-deterministic source that cannot be seeked -> fix source first, never screen-record around it.
