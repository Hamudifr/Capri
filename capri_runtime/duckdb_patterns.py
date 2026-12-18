"""duckdb analytics-SQL patterns core (S818).

Deterministic, stdlib-only model of the DuckDB in-process analytical database.
DuckDB runs **connections** against an embedded database, executes **SQL**
statements, uses **prepared statements** for repeated queries, handles
**result** sets from the Python API, loads **extensions** for extra
functionality, manages the **schema/catalog**, and integrates with pandas and
Arrow for data frames.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the duckdb area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented duckdb anti-patterns;
* ``DuckdbReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_CONNECTIONS",
    "AREA_SQL",
    "AREA_PREPARED",
    "AREA_RESULTS",
    "AREA_EXTENSIONS",
    "AREA_SCHEMA",
    "AREA_INTEGRATION",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_connection_kind",
    "select_sql_kind",
    "select_prepared_kind",
    "select_result_kind",
    "select_extension_kind",
    "select_schema_kind",
    "select_integration_kind",
    "detect_anti_pattern",
    "duckdb_connections_decision",
    "duckdb_sql_decision",
    "duckdb_prepared_decision",
    "duckdb_results_decision",
    "duckdb_extensions_decision",
    "duckdb_schema_decision",
    "duckdb_integration_decision",
    "duckdb_anti_connection_leak_decision",
    "duckdb_anti_unparameterized_sql_decision",
    "duckdb_anti_unbounded_result_decision",
    "duckdb_anti_sql_injection_via_concat_decision",
    "duckdb_anti_missing_transaction_decision",
    "duckdb_anti_unoptimized_join_decision",
    "DuckdbReview",
    "format_review",
    "DuckdbPlan",
    "plan_analytics",
    "format_plan",
]

AREA_CONNECTIONS = "connections"
AREA_SQL = "sql_execution"
AREA_PREPARED = "prepared_statements"
AREA_RESULTS = "result_handling"
AREA_EXTENSIONS = "extensions"
AREA_SCHEMA = "schema_catalog"
AREA_INTEGRATION = "integration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONNECTIONS: "Manage connections to the in-process database",
    AREA_SQL: "Execute SQL statements against the database",
    AREA_PREPARED: "Prepare and reuse parameterized statements",
    AREA_RESULTS: "Read and materialize result sets",
    AREA_EXTENSIONS: "Load and install database extensions",
    AREA_SCHEMA: "Manage the schema and catalog",
    AREA_INTEGRATION: "Integrate with pandas and Arrow data frames",
}

IDIOMS: Dict[str, str] = {
    AREA_CONNECTIONS: "Scope connections to the operation that uses them",
    AREA_SQL: "Execute SQL with explicit, parameterized statements",
    AREA_PREPARED: "Prepare statements once and bind parameters",
    AREA_RESULTS: "Materialize results with an explicit fetch strategy",
    AREA_EXTENSIONS: "Load only the extensions the work needs",
    AREA_SCHEMA: "Keep schema and catalog changes explicit and versioned",
    AREA_INTEGRATION: "Move data across the boundary with Arrow/pandas",
}

_CLASSIFY_SIGNALS = {
    AREA_CONNECTIONS: ("connection", "connections", "connect", "in-process database", "database handle"),
    AREA_SQL: ("sql", "sql execution", "execute sql", "query", "run sql", "sql statement"),
    AREA_PREPARED: ("prepared", "prepare", "prepared statement", "parameterized", "bind parameter", "parameters"),
    AREA_RESULTS: ("result", "results", "result set", "fetch", "fetchall", "materialize result", "df result"),
    AREA_EXTENSIONS: ("extension", "extensions", "load extension", "install extension", "duckdb extension"),
    AREA_SCHEMA: ("schema", "catalog", "create table", "schema catalog", "table definition"),
    AREA_INTEGRATION: ("pandas", "arrow", "dataframe", "integration", "register", "df()", "arrow integration"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "connection_leak": "a connection is left open beyond its use",
    "unparameterized_sql": "SQL is built by concatenating values inline",
    "unbounded_result": "a query result is fetched without a bound",
    "sql_injection_via_concat": "user input is concatenated into SQL text",
    "missing_transaction": "a multi-statement write is not wrapped in a transaction",
    "unoptimized_join": "a join is written without an optimization strategy",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a duckdb concern into a duckdb pattern area."""
    c = concern.strip().lower()
    for area in (AREA_CONNECTIONS, AREA_SQL, AREA_PREPARED, AREA_RESULTS,
                 AREA_EXTENSIONS, AREA_SCHEMA, AREA_INTEGRATION):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_CONNECTIONS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a duckdb area."""
    return IDIOMS.get(area, IDIOMS[AREA_CONNECTIONS])


def select_connection_kind(kind: str) -> str:
    """Select a connection kind (scoped/shared/memory/file)."""
    k = kind.strip().lower()
    if "memory" in k or ":memory:" in k:
        return "memory"
    if "file" in k or "persistent" in k:
        return "file"
    if "shared" in k:
        return "shared"
    return "scoped"


def select_sql_kind(kind: str) -> str:
    """Select a sql kind (select/insert/create/dml)."""
    k = kind.strip().lower()
    if "insert" in k:
        return "insert"
    if "create" in k or "ddl" in k:
        return "create"
    if "dml" in k or "update" in k or "delete" in k:
        return "dml"
    return "select"


def select_prepared_kind(kind: str) -> str:
    """Select a prepared kind (once/cached/reused/bound)."""
    k = kind.strip().lower()
    if "cache" in k:
        return "cached"
    if "reuse" in k or "reused" in k:
        return "reused"
    if "bound" in k:
        return "bound"
    return "once"


def select_result_kind(kind: str) -> str:
    """Select a result kind (fetchall/fetchone/arrow/stream)."""
    k = kind.strip().lower()
    if "arrow" in k:
        return "arrow"
    if "stream" in k:
        return "stream"
    if "one" in k or "fetchone" in k:
        return "fetchone"
    return "fetchall"


def select_extension_kind(kind: str) -> str:
    """Select an extension kind (required/optional/core/custom)."""
    k = kind.strip().lower()
    if "optional" in k:
        return "optional"
    if "custom" in k:
        return "custom"
    if "core" in k or "builtin" in k:
        return "core"
    return "required"


def select_schema_kind(kind: str) -> str:
    """Select a schema kind (explicit/versioned/temporary/migration)."""
    k = kind.strip().lower()
    if "migration" in k or "migrate" in k:
        return "migration"
    if "temporary" in k or "temp" in k:
        return "temporary"
    if "version" in k:
        return "versioned"
    return "explicit"


def select_integration_kind(kind: str) -> str:
    """Select an integration kind (pandas/arrow/relation/copy)."""
    k = kind.strip().lower()
    if "pandas" in k or "df" in k:
        return "pandas"
    if "copy" in k:
        return "copy"
    if "relation" in k:
        return "relation"
    return "arrow"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "connection_leak": {
        "affirm": ("connection left open beyond its use", "connection not closed", "connection left open", "unclosed connection"),
        "guard": ("connection closed promptly", "connection scoped and closed", "connection closed after use", "connection released"),
    },
    "unparameterized_sql": {
        "affirm": ("sql built by concatenating values inline", "sql concatenated inline", "values concatenated into sql", "inline concatenation in sql"),
        "guard": ("sql parameterized", "parameters bound into sql", "parameterized sql used", "sql uses bound parameters"),
    },
    "unbounded_result": {
        "affirm": ("result fetched without a bound", "query result fetched unbounded", "unbounded result fetch", "result set fetched without a bound"),
        "guard": ("result bounded", "fetch limited to a bound", "result fetched with a limit", "fetched result is bounded"),
    },
    "sql_injection_via_concat": {
        "affirm": ("user input concatenated into sql text", "input concatenated into sql", "sql injection via concatenation", "user input spliced into sql"),
        "guard": ("input parameterized", "input bound as a parameter", "input passed as a parameter", "sql uses parameter binding"),
    },
    "missing_transaction": {
        "affirm": ("multi-statement write not wrapped in a transaction", "write not wrapped in a transaction", "missing transaction around writes", "transaction missing on write"),
        "guard": ("write wrapped in a transaction", "transaction wraps the write", "write inside a transaction", "transaction present on write"),
    },
    "unoptimized_join": {
        "affirm": ("join written without an optimization strategy", "unoptimized join", "join lacks an optimization strategy", "join not optimized"),
        "guard": ("join optimized", "optimization strategy on the join", "join tuned for performance", "join plan optimized"),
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


def duckdb_connections_decision(ok: bool) -> dict:
    """Decide the connections decision.

    Grounded in the duckdb idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"connections": bool, "reason": str}``.
    """
    if ok:
        return {"connections": True, "reason": "Scope connections to the operation that uses them"}
    return {"connections": False, "reason": "the connections idiom is not satisfied"}


def duckdb_sql_decision(ok: bool) -> dict:
    """Decide the sql decision.

    Grounded in the duckdb idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sql": bool, "reason": str}``.
    """
    if ok:
        return {"sql": True, "reason": "Execute SQL with explicit, parameterized statements"}
    return {"sql": False, "reason": "the sql idiom is not satisfied"}


def duckdb_prepared_decision(ok: bool) -> dict:
    """Decide the prepared decision.

    Grounded in the duckdb idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"prepared": bool, "reason": str}``.
    """
    if ok:
        return {"prepared": True, "reason": "Prepare statements once and bind parameters"}
    return {"prepared": False, "reason": "the prepared idiom is not satisfied"}


def duckdb_results_decision(ok: bool) -> dict:
    """Decide the results decision.

    Grounded in the duckdb idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"results": bool, "reason": str}``.
    """
    if ok:
        return {"results": True, "reason": "Materialize results with an explicit fetch strategy"}
    return {"results": False, "reason": "the results idiom is not satisfied"}


def duckdb_extensions_decision(ok: bool) -> dict:
    """Decide the extensions decision.

    Grounded in the duckdb idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"extensions": bool, "reason": str}``.
    """
    if ok:
        return {"extensions": True, "reason": "Load only the extensions the work needs"}
    return {"extensions": False, "reason": "the extensions idiom is not satisfied"}


def duckdb_schema_decision(ok: bool) -> dict:
    """Decide the schema decision.

    Grounded in the duckdb idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema": bool, "reason": str}``.
    """
    if ok:
        return {"schema": True, "reason": "Keep schema and catalog changes explicit and versioned"}
    return {"schema": False, "reason": "the schema idiom is not satisfied"}


def duckdb_integration_decision(ok: bool) -> dict:
    """Decide the integration decision.

    Grounded in the duckdb idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integration": bool, "reason": str}``.
    """
    if ok:
        return {"integration": True, "reason": "Move data across the boundary with Arrow/pandas"}
    return {"integration": False, "reason": "the integration idiom is not satisfied"}


def duckdb_anti_connection_leak_decision(clean: bool) -> dict:
    """Decide the duckdb anti-connection_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a connection is left open beyond its use"}
    return {"clean": False, "reason": "anti-pattern present: a connection is left open beyond its use"}


def duckdb_anti_unparameterized_sql_decision(clean: bool) -> dict:
    """Decide the duckdb anti-unparameterized_sql decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SQL is built by concatenating values inline"}
    return {"clean": False, "reason": "anti-pattern present: SQL is built by concatenating values inline"}


def duckdb_anti_unbounded_result_decision(clean: bool) -> dict:
    """Decide the duckdb anti-unbounded_result decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a query result is fetched without a bound"}
    return {"clean": False, "reason": "anti-pattern present: a query result is fetched without a bound"}


def duckdb_anti_sql_injection_via_concat_decision(clean: bool) -> dict:
    """Decide the duckdb anti-sql_injection_via_concat decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: user input is concatenated into SQL text"}
    return {"clean": False, "reason": "anti-pattern present: user input is concatenated into SQL text"}


def duckdb_anti_missing_transaction_decision(clean: bool) -> dict:
    """Decide the duckdb anti-missing_transaction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a multi-statement write is not wrapped in a transaction"}
    return {"clean": False, "reason": "anti-pattern present: a multi-statement write is not wrapped in a transaction"}


def duckdb_anti_unoptimized_join_decision(clean: bool) -> dict:
    """Decide the duckdb anti-unoptimized_join decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a join is written without an optimization strategy"}
    return {"clean": False, "reason": "anti-pattern present: a join is written without an optimization strategy"}


@dataclass(frozen=True)
class DuckdbReview:
    """A deterministic duckdb review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: DuckdbReview) -> str:
    """Render the duckdb review report."""
    lines = ["# duckdb Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class DuckdbPlan:
    """A deterministic duckdb plan."""

    concern: str
    area: str
    connection_kind: str
    sql_kind: str
    prepared_kind: str
    result_kind: str
    extension_kind: str
    schema_kind: str
    integration_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_analytics(
    concern: str,
    connection: str = "",
    sql: str = "",
    prepared: str = "",
    result: str = "",
    extension: str = "",
    schema: str = "",
    integration: str = "",
) -> DuckdbPlan:
    """Compose a deterministic duckdb plan from the inputs."""
    area = classify_pattern_area(concern)
    connection_text = connection or concern
    sql_text = sql or concern
    prepared_text = prepared or concern
    result_text = result or concern
    extension_text = extension or concern
    schema_text = schema or concern
    integration_text = integration or concern
    hits = detect_anti_pattern(concern + " " + sql + " " + connection)
    return DuckdbPlan(
        concern=concern,
        area=area,
        connection_kind=select_connection_kind(connection_text),
        sql_kind=select_sql_kind(sql_text),
        prepared_kind=select_prepared_kind(prepared_text),
        result_kind=select_result_kind(result_text),
        extension_kind=select_extension_kind(extension_text),
        schema_kind=select_schema_kind(schema_text),
        integration_kind=select_integration_kind(integration_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: DuckdbPlan) -> str:
    """Render the duckdb plan."""
    lines = ["# duckdb Analytics Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- connection: {plan.connection_kind}")
    lines.append(f"- sql: {plan.sql_kind}")
    lines.append(f"- prepared: {plan.prepared_kind}")
    lines.append(f"- result: {plan.result_kind}")
    lines.append(f"- extension: {plan.extension_kind}")
    lines.append(f"- schema: {plan.schema_kind}")
    lines.append(f"- integration: {plan.integration_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
