"""Pydantic validation patterns core (S817).

Deterministic, stdlib-only model of the Pydantic data-validation library.
Pydantic validates data using Python type hints: you define **models**
(``BaseModel``) with typed **fields**, run **validation** through
validators and the core engine, **serialize** to/from dicts and JSON,
generate **JSON schemas**, configure behavior with **config**, declare
rich **types**, and load settings with **pydantic-settings**.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Pydantic area
  a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Pydantic anti-patterns;
* ``PydanticReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_MODELS",
    "AREA_VALIDATION",
    "AREA_SERIALIZATION",
    "AREA_SCHEMA",
    "AREA_CONFIG",
    "AREA_TYPES",
    "AREA_SETTINGS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_model_kind",
    "select_validator_kind",
    "select_serializer_kind",
    "select_schema_kind",
    "select_config_kind",
    "select_type_kind",
    "select_settings_kind",
    "detect_anti_pattern",
    "pydantic_models_decision",
    "pydantic_validation_decision",
    "pydantic_serialization_decision",
    "pydantic_schema_decision",
    "pydantic_config_decision",
    "pydantic_types_decision",
    "pydantic_settings_decision",
    "pydantic_anti_model_without_validator_decision",
    "pydantic_anti_mutable_default_decision",
    "pydantic_anti_unvalidated_input_decision",
    "pydantic_anti_loose_strict_mode_decision",
    "pydantic_anti_schema_without_description_decision",
    "pydantic_anti_redundant_validator_decision",
    "PydanticReview",
    "format_review",
    "PydanticPlan",
    "plan_validation",
    "format_plan",
]

AREA_MODELS = "models"
AREA_VALIDATION = "validation"
AREA_SERIALIZATION = "serialization"
AREA_SCHEMA = "schema"
AREA_CONFIG = "config"
AREA_TYPES = "types"
AREA_SETTINGS = "settings"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODELS: "Define BaseModel models with typed fields and defaults",
    AREA_VALIDATION: "Validate input through validators and the core engine",
    AREA_SERIALIZATION: "Serialize models to and from dicts and JSON",
    AREA_SCHEMA: "Generate JSON schemas from models",
    AREA_CONFIG: "Configure model behavior with model_config",
    AREA_TYPES: "Declare rich constrained types with Annotated",
    AREA_SETTINGS: "Load settings from environment with pydantic-settings",
}

IDIOMS: Dict[str, str] = {
    AREA_MODELS: "Model the data with typed fields and explicit defaults",
    AREA_VALIDATION: "Validate at the boundary with validators and strict modes",
    AREA_SERIALIZATION: "Serialize with explicit modes and aliases",
    AREA_SCHEMA: "Generate schemas and document fields with descriptions",
    AREA_CONFIG: "Set model_config for extra, strict, and serialization behavior",
    AREA_TYPES: "Compose constrained types with Annotated metadata",
    AREA_SETTINGS: "Load settings from the environment with validation",
}

_CLASSIFY_SIGNALS = {
    AREA_MODELS: ("model", "basemodel", "model field", "field", "dataclass model"),
    AREA_VALIDATION: ("validation", "validator", "validate", "field_validator", "model_validator"),
    AREA_SERIALIZATION: ("serialization", "serialize", "to_dict", "model_dump", "json serialization"),
    AREA_SCHEMA: ("schema", "json schema", "model_json_schema", "schema generation"),
    AREA_CONFIG: ("config", "model_config", "configdict", "model configuration"),
    AREA_TYPES: ("type", "annotated", "constrained type", "type annotation", "custom type"),
    AREA_SETTINGS: ("settings", "pydantic-settings", "basesettings", "environment settings"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "model_without_validator": "a model field has no validation on the boundary",
    "mutable_default": "a model field uses a mutable default value",
    "unvalidated_input": "input is accepted without validation",
    "loose_strict_mode": "strict mode is off where strict validation is needed",
    "schema_without_description": "a schema field has no description",
    "redundant_validator": "a validator duplicates the type's own validation",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Pydantic concern into a Pydantic pattern area."""
    c = concern.strip().lower()
    for area in (AREA_MODELS, AREA_VALIDATION, AREA_SERIALIZATION, AREA_SCHEMA,
                 AREA_CONFIG, AREA_TYPES, AREA_SETTINGS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_MODELS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Pydantic area."""
    return IDIOMS.get(area, IDIOMS[AREA_MODELS])


def select_model_kind(kind: str) -> str:
    """Select a model kind (data/domain/request/response)."""
    k = kind.strip().lower()
    if "domain" in k or "entity" in k:
        return "domain"
    if "request" in k or "input" in k:
        return "request"
    if "response" in k or "output" in k:
        return "response"
    return "data"


def select_validator_kind(kind: str) -> str:
    """Select a validator kind (field/model/root/before)."""
    k = kind.strip().lower()
    if "model" in k:
        return "model"
    if "root" in k:
        return "root"
    if "before" in k:
        return "before"
    return "field"


def select_serializer_kind(kind: str) -> str:
    """Select a serializer kind (dict/json/python/typed)."""
    k = kind.strip().lower()
    if "json" in k:
        return "json"
    if "python" in k:
        return "python"
    if "typed" in k:
        return "typed"
    return "dict"


def select_schema_kind(kind: str) -> str:
    """Select a schema kind (output/input/full/draft)."""
    k = kind.strip().lower()
    if "input" in k:
        return "input"
    if "draft" in k or "jsonschema" in k:
        return "draft"
    if "full" in k:
        return "full"
    return "output"


def select_config_kind(kind: str) -> str:
    """Select a config kind (strict/extra/frozen/alias)."""
    k = kind.strip().lower()
    if "strict" in k:
        return "strict"
    if "extra" in k:
        return "extra"
    if "frozen" in k or "immutable" in k:
        return "frozen"
    return "alias"


def select_type_kind(kind: str) -> str:
    """Select a type kind (constrained/enum/custom/union)."""
    k = kind.strip().lower()
    if "enum" in k or "choice" in k:
        return "enum"
    if "union" in k or "optional" in k:
        return "union"
    if "custom" in k:
        return "custom"
    return "constrained"


def select_settings_kind(kind: str) -> str:
    """Select a settings kind (env/dotenv/secret/nested)."""
    k = kind.strip().lower()
    if "dotenv" in k or "file" in k:
        return "dotenv"
    if "secret" in k:
        return "secret"
    if "nested" in k:
        return "nested"
    return "env"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "model_without_validator": {
        "affirm": ("model field without validation", "field without a validator", "no validation on the boundary", "model field no validation"),
        "guard": ("field has a validator", "validation on the field", "validator set on field", "field validated"),
    },
    "mutable_default": {
        "affirm": ("mutable default on a field", "field with a mutable default", "mutable default value", "mutable default in model"),
        "guard": ("default is immutable", "immutable default", "default_factory used", "field default immutable"),
    },
    "unvalidated_input": {
        "affirm": ("input accepted without validation", "unvalidated input", "input not validated", "raw input accepted"),
        "guard": ("input validated", "input checked", "input validated on entry", "input validated by model"),
    },
    "loose_strict_mode": {
        "affirm": ("strict mode off", "loose strict mode", "strict validation not enabled", "strict mode disabled"),
        "guard": ("strict mode on", "strict mode enabled", "strict validation enabled", "strict mode set"),
    },
    "schema_without_description": {
        "affirm": ("schema field without a description", "schema without description", "field has no description", "schema field no description"),
        "guard": ("field has a description", "description set on field", "schema field described", "description present"),
    },
    "redundant_validator": {
        "affirm": ("validator duplicates the type", "redundant validator", "validator repeats type validation", "validator duplicates validation"),
        "guard": ("validator non-redundant", "validator adds behavior", "validator complements the type", "validator distinct"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def pydantic_models_decision(ok: bool) -> dict:
    """Decide the models decision.

    Grounded in the Pydantic idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"models": bool, "reason": str}``.
    """
    if ok:
        return {"models": True, "reason": "Model the data with typed fields and explicit defaults"}
    return {"models": False, "reason": "the models idiom is not satisfied"}


def pydantic_validation_decision(ok: bool) -> dict:
    """Decide the validation decision.

    Grounded in the Pydantic idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validation": bool, "reason": str}``.
    """
    if ok:
        return {"validation": True, "reason": "Validate at the boundary with validators and strict modes"}
    return {"validation": False, "reason": "the validation idiom is not satisfied"}


def pydantic_serialization_decision(ok: bool) -> dict:
    """Decide the serialization decision.

    Grounded in the Pydantic idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"serialization": bool, "reason": str}``.
    """
    if ok:
        return {"serialization": True, "reason": "Serialize with explicit modes and aliases"}
    return {"serialization": False, "reason": "the serialization idiom is not satisfied"}


def pydantic_schema_decision(ok: bool) -> dict:
    """Decide the schema decision.

    Grounded in the Pydantic idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema": bool, "reason": str}``.
    """
    if ok:
        return {"schema": True, "reason": "Generate schemas and document fields with descriptions"}
    return {"schema": False, "reason": "the schema idiom is not satisfied"}


def pydantic_config_decision(ok: bool) -> dict:
    """Decide the config decision.

    Grounded in the Pydantic idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"config": bool, "reason": str}``.
    """
    if ok:
        return {"config": True, "reason": "Set model_config for extra, strict, and serialization behavior"}
    return {"config": False, "reason": "the config idiom is not satisfied"}


def pydantic_types_decision(ok: bool) -> dict:
    """Decide the types decision.

    Grounded in the Pydantic idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"types": bool, "reason": str}``.
    """
    if ok:
        return {"types": True, "reason": "Compose constrained types with Annotated metadata"}
    return {"types": False, "reason": "the types idiom is not satisfied"}


def pydantic_settings_decision(ok: bool) -> dict:
    """Decide the settings decision.

    Grounded in the Pydantic idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"settings": bool, "reason": str}``.
    """
    if ok:
        return {"settings": True, "reason": "Load settings from the environment with validation"}
    return {"settings": False, "reason": "the settings idiom is not satisfied"}


def pydantic_anti_model_without_validator_decision(clean: bool) -> dict:
    """Decide the pydantic anti-model_without_validator decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a model field has no validation on the boundary"}
    return {"clean": False, "reason": "anti-pattern present: a model field has no validation on the boundary"}


def pydantic_anti_mutable_default_decision(clean: bool) -> dict:
    """Decide the pydantic anti-mutable_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a model field uses a mutable default value"}
    return {"clean": False, "reason": "anti-pattern present: a model field uses a mutable default value"}


def pydantic_anti_unvalidated_input_decision(clean: bool) -> dict:
    """Decide the pydantic anti-unvalidated_input decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: input is accepted without validation"}
    return {"clean": False, "reason": "anti-pattern present: input is accepted without validation"}


def pydantic_anti_loose_strict_mode_decision(clean: bool) -> dict:
    """Decide the pydantic anti-loose_strict_mode decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: strict mode is off where strict validation is needed"}
    return {"clean": False, "reason": "anti-pattern present: strict mode is off where strict validation is needed"}


def pydantic_anti_schema_without_description_decision(clean: bool) -> dict:
    """Decide the pydantic anti-schema_without_description decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a schema field has no description"}
    return {"clean": False, "reason": "anti-pattern present: a schema field has no description"}


def pydantic_anti_redundant_validator_decision(clean: bool) -> dict:
    """Decide the pydantic anti-redundant_validator decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a validator duplicates the type's own validation"}
    return {"clean": False, "reason": "anti-pattern present: a validator duplicates the type's own validation"}


@dataclass(frozen=True)
class PydanticReview:
    """A deterministic Pydantic review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: PydanticReview) -> str:
    """Render the Pydantic review report."""
    lines = ["# Pydantic Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class PydanticPlan:
    """A deterministic Pydantic plan."""

    concern: str
    area: str
    model_kind: str
    validator_kind: str
    serializer_kind: str
    schema_kind: str
    config_kind: str
    type_kind: str
    settings_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_validation(
    concern: str,
    model: str = "",
    validator: str = "",
    serializer: str = "",
    schema: str = "",
    config: str = "",
    type_kind: str = "",
    settings: str = "",
) -> PydanticPlan:
    """Compose a deterministic Pydantic plan from the inputs."""
    area = classify_pattern_area(concern)
    model_text = model or concern
    validator_text = validator or concern
    serializer_text = serializer or concern
    schema_text = schema or concern
    config_text = config or concern
    type_text = type_kind or concern
    settings_text = settings or concern
    hits = detect_anti_pattern(concern + " " + validator + " " + config)
    return PydanticPlan(
        concern=concern,
        area=area,
        model_kind=select_model_kind(model_text),
        validator_kind=select_validator_kind(validator_text),
        serializer_kind=select_serializer_kind(serializer_text),
        schema_kind=select_schema_kind(schema_text),
        config_kind=select_config_kind(config_text),
        type_kind=select_type_kind(type_text),
        settings_kind=select_settings_kind(settings_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: PydanticPlan) -> str:
    """Render the Pydantic plan."""
    lines = ["# Pydantic Validation Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- model: {plan.model_kind}")
    lines.append(f"- validator: {plan.validator_kind}")
    lines.append(f"- serializer: {plan.serializer_kind}")
    lines.append(f"- schema: {plan.schema_kind}")
    lines.append(f"- config: {plan.config_kind}")
    lines.append(f"- type: {plan.type_kind}")
    lines.append(f"- settings: {plan.settings_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
