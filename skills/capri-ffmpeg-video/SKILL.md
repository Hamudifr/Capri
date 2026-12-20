---
name: capri-ffmpeg-video
description: "Local FFmpeg video editing for coding agents, machine-readable contract. Use video processing."
license: MIT
metadata:
  cluster: design
  depth: router
  version: "2"
---
# capri-ffmpeg-video
**When:** any local video/audio processing — trim, transcode, filters, concat, thumbnails, loudness.
**Workflow:** 1) Probe first (ffprobe): streams, codecs, duration, fps, audio layout; never guess. 2) Deterministic filter graph, explicit codecs/bitrates, stream-copy when re-encode unneeded. 3) Render to new file, never overwrite source; verify output duration/codec/frames + spot-check frames/audio. 4) Record exact command for reproducibility.
**Gates/evidence:** probe before/after compared; file plays, specs match intent; failures reported with ffmpeg error, not retried blindly.
**Anti-patterns:** uploading to online converters; lossy re-encodes by default; silent audio/video desync; huge outputs without size check.
**Capri:** local free path, no upload without Hamudi approval; ledger entry for substantial media work; preserve originals (preservation-first).
**Done when:** output probed and spot-checked; original preserved; command recorded.
Provenance: adapted pattern from kajisho5/ffmpeg-skill, MIT, https://github.com/kajisho5/ffmpeg-skill. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.

## Depth 2026-12-20 (fitness cohort2)
Failure modes: stream-copy with incompatible timestamps; concat demuxer codec mismatch; loudness normalize clips peaks.
Eval fixture: trim+concat two clips; pass = probe before/after, duration sums, A/V sync spot-checked, original untouched, command recorded.
Stop: output specs mismatch intent twice -> re-probe and report error verbatim, no blind retries.
