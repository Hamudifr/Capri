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

- Immutable dataclasses for entities, relations, requirements, references, specs and diagnostics.
- Entity-owned attributes, avoiding accidental cross-subject attribute binding.
- Stable requirement ordering by priority, category and ID.
- Validation for duplicate identifiers, missing owners, dangling relations, missing coordinate frames, crop/visibility contradictions, empty requirements, invalid priorities and ambiguous multi-mode rendering.
- Strict compilation rejects errors; non-strict compilation retains diagnostics for inspection.
- Explicit compiler profile labeling. Profiles currently control presentation order only; an evidence label is metadata, not proof of model compatibility.

## Evidence boundary

The unit tests added with this feature are not considered passed until executed in a real test runner. GitHub Actions is the intended verification route. No image generation or visual comparison has been performed by this implementation.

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
