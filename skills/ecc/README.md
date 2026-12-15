# ECC Skill Sources

Verbatim source documentation for the **ECC** (Every Claude Command?) skill
collection — the full set of 328 skill directories, each containing a
`SKILL.md` plus supporting `references/`, `examples/`, `templates/`, and
`scripts/` files.

These sources were originally extracted to `/tmp/ecc/skills/` during the ECC
skill adoption work and are preserved here so the complete documentation is
durable in the repository (not left only in `/tmp`, which may not persist
across sessions).

## Relationship to the pattern modules

The **distilled, executable form** of these skills lives as structured
pattern modules in [`capri_runtime/`](../capri_runtime/) — one
`<slug>_patterns.py` per adopted skill, each with:

- 6 pattern areas, 6 idioms, 6 anti-patterns, and 6 classify signals
- `classify_pattern_area()` — classify a concern into a pattern area
- `select_idiom()` — pick the recommended technique for an area
- `detect_anti_pattern()` — flag documented anti-patterns in a snippet
- `review_<slug>_code()` + `format_review()` — render a deterministic review

Each module also has a test suite in [`tests/`](../tests/)
(`test_<slug>_patterns.py`).

**The SKILL.md files here are the full source documentation** — the modules
in `capri_runtime/` are a structured distillation of the decision-relevant
patterns and anti-patterns, not a verbatim copy. Use this directory when you
need the complete prose, code examples, and edge cases for a skill; use the
pattern modules when you need queryable classification/review logic.

## Adoption status

All 328 ECC skills were processed across 21 batches (S657–S753). The 78 skills
adopted as pattern modules are listed in
[`docs/CAPABILITIES.md`](../docs/CAPABILITIES.md) (one section per skill, with
its SID). The remaining skills are preserved here as source documentation.

## Layout

```
skills/ecc/
├── <skill-slug>/
│   ├── SKILL.md          # the skill's main documentation
│   ├── references/       # supporting reference docs
│   ├── examples/         # example outputs / code
│   ├── templates/        # templates
│   └── scripts/          # helper scripts (where present)
├── ...
└── (328 skill directories total)
```
