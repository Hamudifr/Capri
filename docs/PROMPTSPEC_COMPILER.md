# PromptSpec compiler v0.2

PromptSpec is Capri's first executable, deterministic image-brief intermediate representation.

## Scope

This release accepts typed Python objects, JSON-compatible mappings, and a deliberately narrow line-oriented brief grammar. It validates structure and renders a readable model-neutral prompt. It does **not** claim general natural-language understanding, call an image generator, inspect pixels, or infer missing facts.

## Minimal use

```python
from capri_core.promptspec import Entity, PromptSpec, Relation, Requirement, compile_prompt

brief = PromptSpec(
    entities=(
        Entity("lead", "Mira", {"hair": "violet", "coat": "black"}),
        Entity("friend", "Noah", {"hair": "white"}),
    ),
    relations=(Relation("r1", "left_of", "lead", "friend", frame="camera"),),
    requirements=(
        Requirement("pose-1", "Mira turns her shoulders toward Noah.",
                    priority="P0", owner="lead", category="pose"),
    ),
    shot_size="full body",
    crop_includes=("both subjects' feet", "ground contact"),
    style_modes=("cel-shaded anime",),
)
result = compile_prompt(brief)
print(result.text)
print(result.issues)
```

A JSON-compatible input can be converted with `prompt_spec_from_dict(payload)`. The constrained text grammar can be parsed with `parse_brief(text)`; its result contains a `PromptSpec` plus verbatim unresolved lines and line numbers. Unknown prose is not guessed into entities or requirements.

## Implemented behavior

- Frozen dataclasses with defensive normalization of nested collection inputs; entity attributes use read-only mappings.
- Entity-owned attributes, avoiding accidental cross-subject attribute binding.
- Stable requirement ordering by priority, category and ID.
- Validation for duplicate IDs across all record types, empty identities/text, missing owners, dangling/self-relations, missing/invalid coordinate frames, normalized crop/visibility contradictions, invalid priorities/categories/visibility targets and ambiguous multi-mode rendering.
- Strict input typing: text cannot masquerade as a sequence, unordered iterables are rejected to preserve deterministic output, string values are not coerced into booleans, and record collections reject the wrong record type.
- Compiler profiles reject unknown or duplicate section names and defensively freeze their section order.
- `parse_brief` recognizes explicit `entity`, `relation`, `requirement`, `reference`, `shot_size`, `include`, `exclude`, `style`, `environment`, `lighting` and `allow_hybrid_style` directives. Parsed entity, relation, requirement and reference records retain source-line provenance. Malformed, duplicate-singleton and unknown lines remain visible in `unresolved` with their original text and source line.
- `evaluate_visual_checks` validates one human-authored observation per requirement, refuses invalid source specifications, reports missing/unknown/duplicate checks and flags missing or partial/fail/unobservable P0 requirements. It does not inspect image pixels or invent visual evidence.
- `ExtractionProposal` is a trust-boundary container for candidate entities, relations, requirements and references. Every candidate must cite exact character offsets and a verbatim quote from the original brief; confidence is optional and advisory; ambiguity is retained explicitly. Candidate decisions remain proposed until a caller records review. This data model does not authenticate reviewers or promote candidates into canonical PromptSpec records.
- Strict compilation rejects errors; non-strict compilation retains diagnostics for inspection.
- Explicit compiler profile labeling. Profiles currently control presentation order only; an evidence label is metadata, not proof of model compatibility.

## Evidence boundary

The focused test module now contains 47 test methods, including adversarial schema/immutability tests, determinism checks, contradiction checks, constrained-parser tests and visual-evaluation completeness checks. The original 14-test implementation passed the repository quality workflow and CodeQL on commit `bfb6eec`; later hardening/parser commits require a fresh exact-head CI run. No image generation or visual comparison has been performed by this implementation.

## Known limitations and next work

1. General natural-language parsing is not implemented. The current line grammar is intentionally explicit. The new extraction proposal schema is only a typed handoff contract, not an extractor. Any future extraction layer must preserve exact source spans and return unresolved ambiguity rather than inventing entities. Requirements should be atomic and independently verifiable.
2. Contradiction checks are rule-based and intentionally narrow. Expand them only with explicit, testable predicates.
3. The compiler does not yet express detailed camera optics, anatomy, contact mechanics, material models or reference precedence as first-class types.
4. No generator-specific profiles are validated. Add a profile only after matched trials on the exact exposed model/version.
5. No automated image evaluator exists. The current evaluation contract is human-in-the-loop only; automated vision assistance must expose uncertainty and never overrule inspected evidence.

## Verification

Run:

```bash
python -m unittest discover -s tests -p 'test_promptspec.py' -v
python -m compileall -q capri_core/promptspec.py tests/test_promptspec.py
python -m pyflakes capri_core/promptspec.py tests/test_promptspec.py
```

The repository's quality workflow runs the full contract suite on Python 3.15.
