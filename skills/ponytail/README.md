# Ponytail (preserved source)

Verbatim copy of the original Ponytail prompt source from
[`DietrichGebert/ponytail`](https://github.com/DietrichGebert/ponytail) (MIT),
preserved here as full source documentation, mirroring the
`skills/ecc/` convention.

- `SKILL.md` — the full Ponytail skill prompt: the 6-rung decision ladder
  (need-to-exist → already-in-codebase → stdlib/platform → installed dep →
  one line → minimum), the never-cut safeguards, the `shortcut:` comment
  convention, and the lite/full/ultra levels.
- `AGENTS.md` — the compact version of the same rules, for agents that read
  `AGENTS.md` at session start.

The distilled, queryable Capri pattern module is
`capri_runtime/ponytail_patterns.py` (S754), generated from this source.

## Attribution

Ponytail is MIT-licensed. The original repo ships a plugin scaffolding layer
(20 harness agents, npm distribution, a Claude-Code "band" UI) that is *not*
reproduced here — only the core prompt, which is the reusable substance.
