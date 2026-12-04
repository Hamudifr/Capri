"""sqlmodel ORM patterns core (S819).

Deterministic, stdlib-only model of the SQLModel ORM. SQLModel combines
SQLAlchemy and Pydantic: you define **models** as ``SQLModel`` classes,
declare **fields** with ``Field``, express **relationships** between models,
use SQLAlchemy **sessions** and **queries**, get **validation** through
Pydantic, and configure the **engine**.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the sqlmodel area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented sqlmodel anti-patterns;
* ``SqlModelReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_MODELS",
    "AREA_FIELDS",
    "AREA_RELATIONSHIPS",
    "AREA_SESSIONS",
    "AREA_QUERIES",
    "AREA_VALIDATION",
    "AREA_ENGINE",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_model_kind",
    "select_field_kind",
    "select_relation_kind",
    "select_session_kind",
    "select_query_kind",
    "select_validation_kind",
    "select_engine_kind",
    "detect_anti_pattern",
    "sqlmodel_models_decision",
    "sqlmodel_fields_decision",
    "sqlmodel_relationships_decision",
    "sqlmodel_sessions_decision",
    "sqlmodel_queries_decision",
    "sqlmodel_validation_decision",
    "sqlmodel_engine_decision",
    "sqlmodel_anti_missing_pk_decision",
    "sqlmodel_anti_unvalidated_field_decision",
    "sqlmodel_anti_relationship_without_fk_decision",
    "sqlmodel_anti_session_scope_leak_decision",
    "sqlmodel_anti_unbounded_query_decision",
    "sqlmodel_anti_redundant_validator_decision",
    "SqlModelReview",
    "format_review",
    "SqlModelPlan",
    "plan_orm",
    "format_plan",
]

AREA_MODELS = "models"
AREA_FIELDS = "fields"
AREA_RELATIONSHIPS = "relationships"
AREA_SESSIONS = "sessions"
AREA_QUERIES = "queries"
AREA_VALIDATION = "validation"
AREA_ENGINE = "engine_config"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODELS: "Define SQLModel model classes for tables",
    AREA_FIELDS: "Declare model fields with Field metadata",
    AREA_RELATIONSHIPS: "Model relationships between tables",
    AREA_SESSIONS: "Manage sessions and their lifecycle",
    AREA_QUERIES: "Build and run ORM queries",
    AREA_VALIDATION: "Validate data through Pydantic",
    AREA_ENGINE: "Configure the SQLAlchemy engine",
}

IDIOMS: Dict[str, str] = {
    AREA_MODELS: "Model each table as a SQLModel class with a primary key",
    AREA_FIELDS: "Declare fields with explicit Field constraints",
    AREA_RELATIONSHIPS: "Link models with Relationship and foreign keys",
    AREA_SESSIONS: "Scope sessions to the operation that uses them",
    AREA_QUERIES: "Build queries with the ORM and bound them",
    AREA_VALIDATION: "Validate input through the Pydantic layer",
    AREA_ENGINE: "Configure the engine for the database dialect",
}

_CLASSIFY_SIGNALS = {
    AREA_MODELS: ("model", "models", "sqlmodel", "table model", "base model"),
    AREA_FIELDS: ("field", "fields", "model field", "field constraint", "field metadata"),
    AREA_RELATIONSHIPS: ("relationship", "relationships", "foreign key", "relation", "related model"),
    AREA_SESSIONS: ("session", "sessions", "session lifecycle", "session scope", "sessionmaker"),
    AREA_QUERIES: ("query", "queries", "orm query", "select", "run query"),
    AREA_VALIDATION: ("validation", "validate", "pydantic validation", "model validation", "validator"),
    AREA_ENGINE: ("engine", "engine config", "create engine", "database engine", "dialect"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "missing_pk": "a model is defined without a primary key",
    "unvalidated_field": "a model field accepts data without validation",
    "relationship_without_fk": "a relationship is declared without a foreign key",
    "session_scope_leak": "a session is used beyond its intended scope",
    "unbounded_query": "a query is executed without a bound",
    "redundant_validator": "a validator duplicates the field's own check",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a sqlmodel concern into a sqlmodel pattern area."""
    c = concern.strip().lower()
    for area in (AREA_MODELS, AREA_FIELDS, AREA_RELATIONSHIPS, AREA_SESSIONS,
                 AREA_QUERIES, AREA_VALIDATION, AREA_ENGINE):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_MODELS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a sqlmodel area."""
    return IDIOMS.get(area, IDIOMS[AREA_MODELS])


def select_model_kind(kind: str) -> str:
    """Select a model kind (table/view/mixin/base)."""
    k = kind.strip().lower()
    if "view" in k:
        return "view"
    if "mixin" in k:
        return "mixin"
    if "base" in k:
        return "base"
    return "table"


def select_field_kind(kind: str) -> str:
    """Select a field kind (nullable/default/index/unique)."""
    k = kind.strip().lower()
    if "index" in k:
        return "index"
    if "unique" in k:
        return "unique"
    if "default" in k:
        return "default"
    return "nullable"


def select_relation_kind(kind: str) -> str:
    """Select a relation kind (many_to_one/one_to_many/many_to_many)."""
    k = kind.strip().lower()
    if "many_to_many" in k:
        return "many_to_many"
    if "one_to_many" in k or "one-to-many" in k:
        return "one_to_many"
    if "many_to_one" in k or "many-to-one" in k:
        return "many_to_one"
    return "one_to_one"


def select_session_kind(kind: str) -> str:
    """Select a session kind (scoped/context/sessionmaker/per_request)."""
    k = kind.strip().lower()
    if "context" in k or "with" in k:
        return "context"
    if "sessionmaker" in k:
        return "sessionmaker"
    if "per_request" in k:
        return "per_request"
    return "scoped"


def select_query_kind(kind: str) -> str:
    """Select a query kind (select/get/scalar/stream)."""
    k = kind.strip().lower()
    if "get" in k:
        return "get"
    if "scalar" in k:
        return "scalar"
    if "stream" in k:
        return "stream"
    return "select"


def select_validation_kind(kind: str) -> str:
    """Select a validation kind (field/model/before/strict)."""
    k = kind.strip().lower()
    if "model" in k:
        return "model"
    if "before" in k:
        return "before"
    if "strict" in k:
        return "strict"
    return "field"


def select_engine_kind(kind: str) -> str:
    """Select an engine kind (sqlite/postgres/mysql/pool)."""
    k = kind.strip().lower()
    if "postgres" in k or "postgresql" in k:
        return "postgres"
    if "mysql" in k:
        return "mysql"
    if "pool" in k:
        return "pool"
    return "sqlite"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "missing_pk": {
        "affirm": ("model defined without a primary key", "model without a primary key", "no primary key on the model", "primary key missing from the model"),
        "guard": ("model has a primary key", "primary key set on the model", "model with a primary key", "primary key defined"),
    },
    "unvalidated_field": {
        "affirm": ("model field accepts data without validation", "field accepts data unvalidated", "unvalidated model field", "field without validation"),
        "guard": ("field validated", "field has validation", "model field validated", "field with validation"),
    },
    "relationship_without_fk": {
        "affirm": ("relationship declared without a foreign key", "relationship without a foreign key", "relation lacks a foreign key", "relationship has no foreign key"),
        "guard": ("relationship with a foreign key", "foreign key set on the relation", "relationship has a foreign key", "foreign key declared"),
    },
    "session_scope_leak": {
        "affirm": ("session used beyond its intended scope", "session scope leak", "session used beyond scope", "session leaking beyond its scope"),
        "guard": ("session scoped to its operation", "session scope bounded", "session used within scope", "session scoped properly"),
    },
    "unbounded_query": {
        "affirm": ("query executed without a bound", "query without a bound", "unbounded query", "query run without a bound"),
        "guard": ("query bounded", "query executed with a bound", "query limited to a bound", "bounded query"),
    },
    "redundant_validator": {
        "affirm": ("validator duplicates the field's own check", "validator duplicates the field check", "redundant validator", "validator duplicates the field validation"),
        "guard": ("validator distinct from the field", "validator adds behavior", "validator complements the field", "non-redundant validator"),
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


def sqlmodel_models_decision(ok: bool) -> dict:
    """Decide the models decision.

    Grounded in the sqlmodel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"models": bool, "reason": str}``.
    """
    if ok:
        return {"models": True, "reason": "Model each table as a SQLModel class with a primary key"}
    return {"models": False, "reason": "the models idiom is not satisfied"}


def sqlmodel_fields_decision(ok: bool) -> dict:
    """Decide the fields decision.

    Grounded in the sqlmodel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fields": bool, "reason": str}``.
    """
    if ok:
        return {"fields": True, "reason": "Declare fields with explicit Field constraints"}
    return {"fields": False, "reason": "the fields idiom is not satisfied"}


def sqlmodel_relationships_decision(ok: bool) -> dict:
    """Decide the relationships decision.

    Grounded in the sqlmodel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"relationships": bool, "reason": str}``.
    """
    if ok:
        return {"relationships": True, "reason": "Link models with Relationship and foreign keys"}
    return {"relationships": False, "reason": "the relationships idiom is not satisfied"}


def sqlmodel_sessions_decision(ok: bool) -> dict:
    """Decide the sessions decision.

    Grounded in the sqlmodel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sessions": bool, "reason": str}``.
    """
    if ok:
        return {"sessions": True, "reason": "Scope sessions to the operation that uses them"}
    return {"sessions": False, "reason": "the sessions idiom is not satisfied"}


def sqlmodel_queries_decision(ok: bool) -> dict:
    """Decide the queries decision.

    Grounded in the sqlmodel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"queries": bool, "reason": str}``.
    """
    if ok:
        return {"queries": True, "reason": "Build queries with the ORM and bound them"}
    return {"queries": False, "reason": "the queries idiom is not satisfied"}


def sqlmodel_validation_decision(ok: bool) -> dict:
    """Decide the validation decision.

    Grounded in the sqlmodel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validation": bool, "reason": str}``.
    """
    if ok:
        return {"validation": True, "reason": "Validate input through the Pydantic layer"}
    return {"validation": False, "reason": "the validation idiom is not satisfied"}


def sqlmodel_engine_decision(ok: bool) -> dict:
    """Decide the engine decision.

    Grounded in the sqlmodel idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"engine": bool, "reason": str}``.
    """
    if ok:
        return {"engine": True, "reason": "Configure the engine for the database dialect"}
    return {"engine": False, "reason": "the engine idiom is not satisfied"}


def sqlmodel_anti_missing_pk_decision(clean: bool) -> dict:
    """Decide the sqlmodel anti-missing_pk decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a model is defined without a primary key"}
    return {"clean": False, "reason": "anti-pattern present: a model is defined without a primary key"}


def sqlmodel_anti_unvalidated_field_decision(clean: bool) -> dict:
    """Decide the sqlmodel anti-unvalidated_field decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a model field accepts data without validation"}
    return {"clean": False, "reason": "anti-pattern present: a model field accepts data without validation"}


def sqlmodel_anti_relationship_without_fk_decision(clean: bool) -> dict:
    """Decide the sqlmodel anti-relationship_without_fk decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a relationship is declared without a foreign key"}
    return {"clean": False, "reason": "anti-pattern present: a relationship is declared without a foreign key"}


def sqlmodel_anti_session_scope_leak_decision(clean: bool) -> dict:
    """Decide the sqlmodel anti-session_scope_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a session is used beyond its intended scope"}
    return {"clean": False, "reason": "anti-pattern present: a session is used beyond its intended scope"}


def sqlmodel_anti_unbounded_query_decision(clean: bool) -> dict:
    """Decide the sqlmodel anti-unbounded_query decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a query is executed without a bound"}
    return {"clean": False, "reason": "anti-pattern present: a query is executed without a bound"}


def sqlmodel_anti_redundant_validator_decision(clean: bool) -> dict:
    """Decide the sqlmodel anti-redundant_validator decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a validator duplicates the field's own check"}
    return {"clean": False, "reason": "anti-pattern present: a validator duplicates the field's own check"}


@dataclass(frozen=True)
class SqlModelReview:
    """A deterministic sqlmodel review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: SqlModelReview) -> str:
    """Render the sqlmodel review report."""
    lines = ["# sqlmodel Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class SqlModelPlan:
    """A deterministic sqlmodel plan."""

    concern: str
    area: str
    model_kind: str
    field_kind: str
    relation_kind: str
    session_kind: str
    query_kind: str
    validation_kind: str
    engine_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_orm(
    concern: str,
    model: str = "",
    field: str = "",
    relation: str = "",
    session: str = "",
    query: str = "",
    validation: str = "",
    engine: str = "",
) -> SqlModelPlan:
    """Compose a deterministic sqlmodel plan from the inputs."""
    area = classify_pattern_area(concern)
    model_text = model or concern
    field_text = field or concern
    relation_text = relation or concern
    session_text = session or concern
    query_text = query or concern
    validation_text = validation or concern
    engine_text = engine or concern
    hits = detect_anti_pattern(concern + " " + field + " " + model)
    return SqlModelPlan(
        concern=concern,
        area=area,
        model_kind=select_model_kind(model_text),
        field_kind=select_field_kind(field_text),
        relation_kind=select_relation_kind(relation_text),
        session_kind=select_session_kind(session_text),
        query_kind=select_query_kind(query_text),
        validation_kind=select_validation_kind(validation_text),
        engine_kind=select_engine_kind(engine_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: SqlModelPlan) -> str:
    """Render the sqlmodel plan."""
    lines = ["# sqlmodel ORM Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- model: {plan.model_kind}")
    lines.append(f"- field: {plan.field_kind}")
    lines.append(f"- relation: {plan.relation_kind}")
    lines.append(f"- session: {plan.session_kind}")
    lines.append(f"- query: {plan.query_kind}")
    lines.append(f"- validation: {plan.validation_kind}")
    lines.append(f"- engine: {plan.engine_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
