# PromptSpec compiler v0.1

PromptSpec is Capri's first executable, deterministic image-brief intermediate representation.

## Scope

This release accepts a structured brief (Python objects or a JSON-compatible mapping), validates its consistency, and renders a readable model-neutral prompt. It does **not** yet parse arbitrary prose, call an image generator, inspect pixels, or claim any generator-specific behavior.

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

A JSON-compatible input can be converted with `prompt_spec_from_dict(payload)`.

## Implemented behavior

- Frozen dataclasses with defensive normalization of nested collection inputs; entity attributes use read-only mappings.
- Entity-owned attributes, avoiding accidental cross-subject attribute binding.
- Stable requirement ordering by priority, category and ID.
- Validation for duplicate IDs across all record types, empty identities/text, missing owners, dangling relations, missing/invalid coordinate frames, crop/visibility contradictions, invalid priorities/categories/visibility targets and ambiguous multi-mode rendering.
- Strict input typing: text cannot masquerade as a sequence, string values are not coerced into booleans, and record collections reject the wrong record type.
- Compiler profiles reject unknown or duplicate section names and defensively freeze their section order.
- Strict compilation rejects errors; non-strict compilation retains diagnostics for inspection.
- Explicit compiler profile labeling. Profiles currently control presentation order only; an evidence label is metadata, not proof of model compatibility.

## Evidence boundary

The focused test module now contains 24 test methods. The original 14-test implementation passed the repository quality workflow and CodeQL on commit `bfb6eec`; the additional 10 adversarial schema/immutability tests and hardening changes are on a later commit and require a fresh exact-head CI run. No image generation or visual comparison has been performed by this implementation.

## Known limitations and next work

1. Natural-language parsing is not implemented. Next, define a constrained extraction interface that preserves exact source spans and returns unresolved ambiguity rather than inventing entities.
2. Contradiction checks are rule-based and intentionally narrow. Expand them only with explicit, testable predicates.
3. The compiler does not yet express detailed camera optics, anatomy, contact mechanics, material models or reference precedence as first-class types.
4. No generator-specific profiles are validated. Add a profile only after matched trials on the exact exposed model/version.
5. No image evaluator exists. Design atomic human-review records first; automated vision assistance must expose uncertainty and never overrule inspected evidence.

## Verification

Run:

```bash
python -m unittest discover -s tests -p 'test_promptspec.py' -v
python -m compileall -q capri_core/promptspec.py tests/test_promptspec.py
python -m pyflakes capri_core/promptspec.py tests/test_promptspec.py
```

The repository's quality workflow runs the full contract suite on Python 3.15.
