"""SQLAlchemy ORM patterns core (S817).

Deterministic, stdlib-only model of SQLAlchemy, the Python SQL toolkit and
Object Relational Mapper. SQLAlchemy provides an **ORM** built on the
identity map, unit of work, and data mapper patterns; a **session** that
tracks objects and transactions; a relational **query** system (joins,
subqueries, correlation); a **Core** SQL construction and DBAPI layer with
connection pooling and schema metadata; **eager loading** strategies for
related collections; and **migrations** (Alembic) for schema evolution.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the SQLAlchemy
  area a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented SQLAlchemy anti-patterns;
* ``SQLAlchemyReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_DECLARATIVE_MODELS",
    "AREA_SESSION",
    "AREA_QUERIES",
    "AREA_CORE_SQL",
    "AREA_SCHEMA",
    "AREA_EAGER_LOADING",
    "AREA_MIGRATIONS",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_model_kind",
    "select_session_kind",
    "select_query_kind",
    "select_core_kind",
    "select_schema_kind",
    "select_loading_kind",
    "select_migration_kind",
    "detect_anti_pattern",
    "sqlalchemy_declarative_models_decision",
    "sqlalchemy_session_decision",
    "sqlalchemy_queries_decision",
    "sqlalchemy_core_sql_decision",
    "sqlalchemy_schema_decision",
    "sqlalchemy_eager_loading_decision",
    "sqlalchemy_migrations_decision",
    "sqlalchemy_anti_session_scope_leak_decision",
    "sqlalchemy_anti_n_plus_one_loading_decision",
    "sqlalchemy_anti_raw_sql_in_orm_decision",
    "sqlalchemy_anti_unmanaged_transaction_decision",
    "sqlalchemy_anti_unbounded_query_decision",
    "sqlalchemy_anti_orphaned_relation_decision",
    "SQLAlchemyReview",
    "format_review",
    "SQLAlchemyPlan",
    "plan_persistence",
    "format_plan",
]

AREA_DECLARATIVE_MODELS = "declarative_models"
AREA_SESSION = "session"
AREA_QUERIES = "queries"
AREA_CORE_SQL = "core_sql"
AREA_SCHEMA = "schema"
AREA_EAGER_LOADING = "eager_loading"
AREA_MIGRATIONS = "migrations"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DECLARATIVE_MODELS: "Define declarative models with mapped columns and relations",
    AREA_SESSION: "Manage the session, identity map, and unit of work",
    AREA_QUERIES: "Build ORM queries with joins, subqueries, and filters",
    AREA_CORE_SQL: "Use the Core SQL expression and DBAPI layer",
    AREA_SCHEMA: "Model schema metadata, types, and constraints",
    AREA_EAGER_LOADING: "Load related collections with the right strategy",
    AREA_MIGRATIONS: "Evolve the schema with versioned migrations",
}

IDIOMS: Dict[str, str] = {
    AREA_DECLARATIVE_MODELS: "Map the domain with declarative models and explicit relations",
    AREA_SESSION: "Scope the session to a unit of work and close it promptly",
    AREA_QUERIES: "Compose queries in the ORM and filter before loading",
    AREA_CORE_SQL: "Use Core for raw power, ORM for object-level work",
    AREA_SCHEMA: "Declare schema metadata, types, and constraints explicitly",
    AREA_EAGER_LOADING: "Choose eager loading to avoid N+1 without over-fetching",
    AREA_MIGRATIONS: "Generate migrations from model changes and review them",
}

_CLASSIFY_SIGNALS = {
    AREA_DECLARATIVE_MODELS: ("model", "declarative", "mapped column", "mapper", "orm model"),
    AREA_SESSION: ("session", "identity map", "unit of work", "session scope", "session lifecycle"),
    AREA_QUERIES: ("query", "select", "join", "subquery", "orm query", "filter"),
    AREA_CORE_SQL: ("core", "core sql", "dbapi", "connection pool", "sql expression"),
    AREA_SCHEMA: ("schema", "metadata", "column type", "constraint", "table schema"),
    AREA_EAGER_LOADING: ("eager loading", "eager load", "lazy load", "selectin", "joined load", "loading strategy"),
    AREA_MIGRATIONS: ("migration", "alembic", "schema migration", "versioned migration", "migrate"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "session_scope_leak": "a session is not scoped and leaks beyond its unit of work",
    "n_plus_one_loading": "related collections load with an N+1 pattern",
    "raw_sql_in_orm": "raw SQL is used where an ORM query fits",
    "unmanaged_transaction": "a transaction is not committed or rolled back",
    "unbounded_query": "a query runs without a limit and can return everything",
    "orphaned_relation": "a relation lacks a proper foreign key or cascade",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a SQLAlchemy concern into a SQLAlchemy pattern area."""
    c = concern.strip().lower()
    for area in (AREA_DECLARATIVE_MODELS, AREA_SESSION, AREA_QUERIES, AREA_CORE_SQL,
                 AREA_SCHEMA, AREA_EAGER_LOADING, AREA_MIGRATIONS):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_DECLARATIVE_MODELS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a SQLAlchemy area."""
    return IDIOMS.get(area, IDIOMS[AREA_DECLARATIVE_MODELS])


def select_model_kind(kind: str) -> str:
    """Select a model kind (entity/association/view/single)."""
    k = kind.strip().lower()
    if "association" in k or "link" in k or "through" in k:
        return "association"
    if "view" in k or "summary" in k:
        return "view"
    if "single" in k or "one" in k:
        return "single"
    return "entity"


def select_session_kind(kind: str) -> str:
    """Select a session kind (scoped/sessionmaker/orm/local)."""
    k = kind.strip().lower()
    if "scoped" in k or "scope" in k:
        return "scoped"
    if "local" in k:
        return "local"
    if "orm" in k:
        return "orm"
    return "sessionmaker"


def select_query_kind(kind: str) -> str:
    """Select a query kind (select/update/delete/insert)."""
    k = kind.strip().lower()
    if "update" in k:
        return "update"
    if "delete" in k or "remove" in k:
        return "delete"
    if "insert" in k or "add" in k:
        return "insert"
    return "select"


def select_core_kind(kind: str) -> str:
    """Select a Core kind (engine/connection/dialect/type)."""
    k = kind.strip().lower()
    if "engine" in k:
        return "engine"
    if "connection" in k or "pool" in k:
        return "connection"
    if "dialect" in k:
        return "dialect"
    return "type"


def select_schema_kind(kind: str) -> str:
    """Select a schema kind (table/column/index/constraint)."""
    k = kind.strip().lower()
    if "index" in k:
        return "index"
    if "constraint" in k or "check" in k:
        return "constraint"
    if "column" in k or "type" in k:
        return "column"
    return "table"


def select_loading_kind(kind: str) -> str:
    """Select a loading kind (joined/selectin/subquery/lazy)."""
    k = kind.strip().lower()
    if "joined" in k or "join" in k:
        return "joined"
    if "selectin" in k or "select_in" in k:
        return "selectin"
    if "subquery" in k:
        return "subquery"
    return "lazy"


def select_migration_kind(kind: str) -> str:
    """Select a migration kind (autogenerate/manual/data/rollback)."""
    k = kind.strip().lower()
    if "autogen" in k or "auto" in k:
        return "autogenerate"
    if "data" in k:
        return "data"
    if "rollback" in k or "revert" in k:
        return "rollback"
    return "manual"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "session_scope_leak": {
        "affirm": ("session not scoped and leaks", "session leaks beyond its unit of work", "unscoped session", "session scope leak"),
        "guard": ("session scoped", "scoped session", "session bounded to a unit of work", "session closed promptly"),
    },
    "n_plus_one_loading": {
        "affirm": ("n+1 loading pattern", "n plus one loading", "query per related row", "n+1 on related collections"),
        "guard": ("eager loading applied", "loading batched", "selectin used", "joined load used"),
    },
    "raw_sql_in_orm": {
        "affirm": ("raw sql where an orm query fits", "raw sql in orm", "raw sql instead of an orm query", "orm-able sql written raw"),
        "guard": ("orm query used", "query composed in the orm", "orm-native query", "orm query instead of raw"),
    },
    "unmanaged_transaction": {
        "affirm": ("transaction not committed", "unmanaged transaction", "transaction not rolled back", "transaction left open"),
        "guard": ("transaction committed", "transaction managed", "transaction rolled back", "transaction bounded"),
    },
    "unbounded_query": {
        "affirm": ("query without a limit", "unbounded query", "query returns everything", "no limit on the query"),
        "guard": ("query limited", "limit set on the query", "query bounded", "query with a limit"),
    },
    "orphaned_relation": {
        "affirm": ("relation without a foreign key", "orphaned relation", "relation lacks a foreign key", "relation without cascade"),
        "guard": ("relation has a foreign key", "foreign key set", "cascade configured", "relation properly mapped"),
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


def sqlalchemy_declarative_models_decision(ok: bool) -> dict:
    """Decide the declarative_models decision.

    Grounded in the SQLAlchemy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"declarative_models": bool, "reason": str}``.
    """
    if ok:
        return {"declarative_models": True, "reason": "Map the domain with declarative models and explicit relations"}
    return {"declarative_models": False, "reason": "the declarative_models idiom is not satisfied"}


def sqlalchemy_session_decision(ok: bool) -> dict:
    """Decide the session decision.

    Grounded in the SQLAlchemy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"session": bool, "reason": str}``.
    """
    if ok:
        return {"session": True, "reason": "Scope the session to a unit of work and close it promptly"}
    return {"session": False, "reason": "the session idiom is not satisfied"}


def sqlalchemy_queries_decision(ok: bool) -> dict:
    """Decide the queries decision.

    Grounded in the SQLAlchemy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"queries": bool, "reason": str}``.
    """
    if ok:
        return {"queries": True, "reason": "Compose queries in the ORM and filter before loading"}
    return {"queries": False, "reason": "the queries idiom is not satisfied"}


def sqlalchemy_core_sql_decision(ok: bool) -> dict:
    """Decide the core_sql decision.

    Grounded in the SQLAlchemy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"core_sql": bool, "reason": str}``.
    """
    if ok:
        return {"core_sql": True, "reason": "Use Core for raw power, ORM for object-level work"}
    return {"core_sql": False, "reason": "the core_sql idiom is not satisfied"}


def sqlalchemy_schema_decision(ok: bool) -> dict:
    """Decide the schema decision.

    Grounded in the SQLAlchemy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema": bool, "reason": str}``.
    """
    if ok:
        return {"schema": True, "reason": "Declare schema metadata, types, and constraints explicitly"}
    return {"schema": False, "reason": "the schema idiom is not satisfied"}


def sqlalchemy_eager_loading_decision(ok: bool) -> dict:
    """Decide the eager_loading decision.

    Grounded in the SQLAlchemy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"eager_loading": bool, "reason": str}``.
    """
    if ok:
        return {"eager_loading": True, "reason": "Choose eager loading to avoid N+1 without over-fetching"}
    return {"eager_loading": False, "reason": "the eager_loading idiom is not satisfied"}


def sqlalchemy_migrations_decision(ok: bool) -> dict:
    """Decide the migrations decision.

    Grounded in the SQLAlchemy idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"migrations": bool, "reason": str}``.
    """
    if ok:
        return {"migrations": True, "reason": "Generate migrations from model changes and review them"}
    return {"migrations": False, "reason": "the migrations idiom is not satisfied"}


def sqlalchemy_anti_session_scope_leak_decision(clean: bool) -> dict:
    """Decide the sqlalchemy anti-session_scope_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a session is not scoped and leaks beyond its unit of work"}
    return {"clean": False, "reason": "anti-pattern present: a session is not scoped and leaks beyond its unit of work"}


def sqlalchemy_anti_n_plus_one_loading_decision(clean: bool) -> dict:
    """Decide the sqlalchemy anti-n_plus_one_loading decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: related collections load with an N+1 pattern"}
    return {"clean": False, "reason": "anti-pattern present: related collections load with an N+1 pattern"}


def sqlalchemy_anti_raw_sql_in_orm_decision(clean: bool) -> dict:
    """Decide the sqlalchemy anti-raw_sql_in_orm decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: raw SQL is used where an ORM query fits"}
    return {"clean": False, "reason": "anti-pattern present: raw SQL is used where an ORM query fits"}


def sqlalchemy_anti_unmanaged_transaction_decision(clean: bool) -> dict:
    """Decide the sqlalchemy anti-unmanaged_transaction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a transaction is not committed or rolled back"}
    return {"clean": False, "reason": "anti-pattern present: a transaction is not committed or rolled back"}


def sqlalchemy_anti_unbounded_query_decision(clean: bool) -> dict:
    """Decide the sqlalchemy anti-unbounded_query decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a query runs without a limit and can return everything"}
    return {"clean": False, "reason": "anti-pattern present: a query runs without a limit and can return everything"}


def sqlalchemy_anti_orphaned_relation_decision(clean: bool) -> dict:
    """Decide the sqlalchemy anti-orphaned_relation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a relation lacks a proper foreign key or cascade"}
    return {"clean": False, "reason": "anti-pattern present: a relation lacks a proper foreign key or cascade"}


@dataclass(frozen=True)
class SQLAlchemyReview:
    """A deterministic SQLAlchemy review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: SQLAlchemyReview) -> str:
    """Render the SQLAlchemy review report."""
    lines = ["# SQLAlchemy Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class SQLAlchemyPlan:
    """A deterministic SQLAlchemy plan."""

    concern: str
    area: str
    model_kind: str
    session_kind: str
    query_kind: str
    core_kind: str
    schema_kind: str
    loading_kind: str
    migration_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_persistence(
    concern: str,
    model: str = "",
    session: str = "",
    query: str = "",
    core: str = "",
    schema: str = "",
    loading: str = "",
    migration: str = "",
) -> SQLAlchemyPlan:
    """Compose a deterministic SQLAlchemy plan from the inputs."""
    area = classify_pattern_area(concern)
    model_text = model or concern
    session_text = session or concern
    query_text = query or concern
    core_text = core or concern
    schema_text = schema or concern
    loading_text = loading or concern
    migration_text = migration or concern
    hits = detect_anti_pattern(concern + " " + session + " " + loading)
    return SQLAlchemyPlan(
        concern=concern,
        area=area,
        model_kind=select_model_kind(model_text),
        session_kind=select_session_kind(session_text),
        query_kind=select_query_kind(query_text),
        core_kind=select_core_kind(core_text),
        schema_kind=select_schema_kind(schema_text),
        loading_kind=select_loading_kind(loading_text),
        migration_kind=select_migration_kind(migration_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: SQLAlchemyPlan) -> str:
    """Render the SQLAlchemy plan."""
    lines = ["# SQLAlchemy Persistence Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- model: {plan.model_kind}")
    lines.append(f"- session: {plan.session_kind}")
    lines.append(f"- query: {plan.query_kind}")
    lines.append(f"- core: {plan.core_kind}")
    lines.append(f"- schema: {plan.schema_kind}")
    lines.append(f"- loading: {plan.loading_kind}")
    lines.append(f"- migration: {plan.migration_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
