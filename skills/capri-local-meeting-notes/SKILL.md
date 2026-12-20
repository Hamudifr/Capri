---
name: capri-local-meeting-notes
description: "Local-first private meeting notes, on-device transcription, SQLite search, BYOK summarization without bots. Not cloud meeting bots."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-local-meeting-notes
Use when: private meeting notes, local transcription, searchable recordings, no-bot meeting capture, BYOK summaries.
Workflow: 1) Consent + jurisdiction check before recording. 2) Local capture/transcribe first, cloud only explicit opt-in per meeting. 3) Store transcript+audio local SQLite/files, FTS search, speaker labels editable. 4) Summary = decisions/actions/owners/dates with transcript citations, uncertainty marked. 5) Retention/delete controls, export Markdown.
Gates: transcript spot-check vs audio, action items have owner+date or marked unowned, no silent upload, secrets redacted in summaries.
Anti-patterns: bot joins uninvited, summary without citations, cloud default for private content.
Provenance: pattern adapted fastrepl/anarlog MIT https://github.com/fastrepl/anarlog trending 2026-12-19; own words.

## Depth 2026-12-20 (workflow-deepened, fitness unproven — no real meeting yet)
Failure modes: diarization merges speakers (label uncertain, never guess names); summary invents owner/date (require citation span or mark unowned); recording without consent (hard stop, jurisdiction check first).
Eval fixture: 10-min synthetic two-speaker clip -> transcript WER spot-check 3 spans, decisions/actions extraction vs ground truth, redaction check on planted secret string. Pass = all planted actions found with citations, secret absent from summary.
Stop rule: if local transcription quality < usable after 2 engines, report and ask before any cloud route.
