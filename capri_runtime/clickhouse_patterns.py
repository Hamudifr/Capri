"""ClickHouse analytics patterns core (S399).

Deterministic, stdlib-only model of ECC's `clickhouse-io` skill: MergeTree
engine selection, query optimization, data insertion, materialized views,
performance monitoring, analytics queries, and data pipelines for
high-performance analytical workloads. The skill ships SQL/TS examples and
prose; the adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the ClickHouse
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (select-all, filter on non-indexed columns, individual
  inserts in a loop, FINAL usage, too many joins, wrong partition key);
* ``ClickHouseReview`` / ``review_clickhouse_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The ClickHouse runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TABLES", "AREA_QUERY", "AREA_INSERT", "AREA_MV",
    "AREA_MONITORING", "AREA_ANALYTICS", "AREA_PIPELINES",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ClickHouseReview", "review_clickhouse_code", "format_review",
"clickhouse_patterns_table_design_decision", "clickhouse_patterns_query_optimization_decision", "clickhouse_patterns_data_insertion_decision", "clickhouse_patterns_materialized_views_decision", "clickhouse_patterns_performance_monitoring_decision", "clickhouse_patterns_analytics_queries_decision", "clickhouse_patterns_data_pipelines_decision", "clickhouse_patterns_anti_select_all_decision", "clickhouse_patterns_anti_non_indexed_filter_decision", "clickhouse_patterns_anti_individual_insert_loop_decision", "clickhouse_patterns_anti_final_usage_decision", "clickhouse_patterns_anti_too_many_joins_decision", "clickhouse_patterns_anti_wrong_partition_key_decision", ]

AREA_TABLES = "table_design"
AREA_QUERY = "query_optimization"
AREA_INSERT = "data_insertion"
AREA_MV = "materialized_views"
AREA_MONITORING = "performance_monitoring"
AREA_ANALYTICS = "analytics_queries"
AREA_PIPELINES = "data_pipelines"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TABLES: "MergeTree/ReplacingMergeTree/AggregatingMergeTree engines, partitioning, ordering key",
    AREA_QUERY: "indexed filtering, aggregations, window functions, quantile",
    AREA_INSERT: "bulk insert, streaming insert, batch vs individual",
    AREA_MV: "materialized views for real-time aggregations, sumState/countState",
    AREA_MONITORING: "system.query_log, table statistics, slow query log",
    AREA_ANALYTICS: "time series, retention, funnel, cohort analysis",
    AREA_PIPELINES: "ETL, CDC, Kafka integration, batch loading",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_TABLES: "Choose the right MergeTree engine, partition by time, and put frequently filtered columns first in ORDER BY",
    AREA_QUERY: "Filter on indexed columns first, use ClickHouse-specific aggregations, and quantile for percentiles",
    AREA_INSERT: "Use bulk/batch inserts and streaming inserts; avoid individual inserts in a loop",
    AREA_MV: "Use materialized views with sumState/countState/uniqState for real-time aggregations and sumMerge/countMerge to query",
    AREA_MONITORING: "Query system.query_log for slow queries and system.parts for table sizes",
    AREA_ANALYTICS: "Use time-series, retention, funnel, and cohort patterns with dateDiff and window functions",
    AREA_PIPELINES: "Use ETL/CDC pipelines with batch loading and Kafka integration",
}

# Anti-pattern -> detection predicate over code text.
def _select_all(code: str) -> bool:
    return bool(re.search(r"SELECT\s+\*", code, re.IGNORECASE))


def _non_indexed_filter(code: str) -> bool:
    # filtering on a LIKE '%...%' (non-indexed) pattern
    return bool(re.search(r"LIKE\s+['\"]%", code, re.IGNORECASE))


def _individual_insert_loop(code: str) -> bool:
    return bool(re.search(r"\bfor\b", code)) and bool(re.search(r"\.insert\s*\(", code))


def _final_usage(code: str) -> bool:
    return bool(re.search(r"\bFINAL\b", code))


def _too_many_joins(code: str) -> bool:
    return len(re.findall(r"\bJOIN\b", code, re.IGNORECASE)) >= 3


def _wrong_partition_key(code: str) -> bool:
    return bool(re.search(r"PARTITION\s+BY\s+(?!toYYYY|toDate|toStartOf|toMonth|toMonday)", code, re.IGNORECASE))


ANTI_PATTERNS: Dict[str, str] = {
    "select_all": "SELECT * instead of specifying columns",
    "non_indexed_filter": "filtering on a non-indexed column with LIKE '%...%'",
    "individual_insert_loop": "individual inserts inside a loop instead of batching",
    "final_usage": "using FINAL to merge data instead of querying the merged table",
    "too_many_joins": "too many JOINs; denormalize for analytics instead",
    "wrong_partition_key": "partition key not based on a time function",
}
_ANTI_CHECKS = {
    "select_all": _select_all,
    "non_indexed_filter": _non_indexed_filter,
    "individual_insert_loop": _individual_insert_loop,
    "final_usage": _final_usage,
    "too_many_joins": _too_many_joins,
    "wrong_partition_key": _wrong_partition_key,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a ClickHouse pattern area.

    Matches keyword signals; defaults to table_design for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_TABLES: ("table design", "mergetree", "replacingmergetree", "aggregatingmergetree", "partition by", "order by", "engine"),
        AREA_QUERY: ("query optimization", "aggregation", "window function", "quantile", "filtering", "select", "order by"),
        AREA_INSERT: ("data insertion", "bulk insert", "batch insert", "streaming insert", "insert", "ingestion"),
        AREA_MV: ("materialized view", "sumstate", "countstate", "uniqstate", "summerge", "countmerge", "real-time aggregation"),
        AREA_MONITORING: ("performance monitoring", "query_log", "system.query_log", "table statistics", "system.parts", "slow query"),
        AREA_ANALYTICS: ("analytics", "time series", "retention", "funnel", "cohort", "datediff", "analytics query"),
        AREA_PIPELINES: ("data pipeline", "etl", "cdc", "change data capture", "kafka", "pipeline", "batch loading"),
    }
    for area in (AREA_TABLES, AREA_MV, AREA_QUERY, AREA_INSERT,
                 AREA_MONITORING, AREA_ANALYTICS, AREA_PIPELINES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TABLES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_TABLES])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented ClickHouse anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def clickhouse_patterns_table_design_decision(ok: bool) -> dict:
    """Decide the table_design decision.

    Grounded in the clickhouse_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"table_design": bool, "reason": str}``.
    """
    if ok:
        return {"table_design": True, "reason": "Choose the right MergeTree engine, partition by time, and put frequently filtered columns first in ORDER BY"}
    return {"table_design": False, "reason": "the table_design idiom is not satisfied"}
def clickhouse_patterns_query_optimization_decision(ok: bool) -> dict:
    """Decide the query_optimization decision.

    Grounded in the clickhouse_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"query_optimization": True, "reason": "Filter on indexed columns first, use ClickHouse-specific aggregations, and quantile for percentiles"}
    return {"query_optimization": False, "reason": "the query_optimization idiom is not satisfied"}
def clickhouse_patterns_data_insertion_decision(ok: bool) -> dict:
    """Decide the data_insertion decision.

    Grounded in the clickhouse_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_insertion": bool, "reason": str}``.
    """
    if ok:
        return {"data_insertion": True, "reason": "Use bulk/batch inserts and streaming inserts; avoid individual inserts in a loop"}
    return {"data_insertion": False, "reason": "the data_insertion idiom is not satisfied"}
def clickhouse_patterns_materialized_views_decision(ok: bool) -> dict:
    """Decide the materialized_views decision.

    Grounded in the clickhouse_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"materialized_views": bool, "reason": str}``.
    """
    if ok:
        return {"materialized_views": True, "reason": "Use materialized views with sumState/countState/uniqState for real-time aggregations and sumMerge/countMerge to query"}
    return {"materialized_views": False, "reason": "the materialized_views idiom is not satisfied"}
def clickhouse_patterns_performance_monitoring_decision(ok: bool) -> dict:
    """Decide the performance_monitoring decision.

    Grounded in the clickhouse_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance_monitoring": bool, "reason": str}``.
    """
    if ok:
        return {"performance_monitoring": True, "reason": "Query system.query_log for slow queries and system.parts for table sizes"}
    return {"performance_monitoring": False, "reason": "the performance_monitoring idiom is not satisfied"}
def clickhouse_patterns_analytics_queries_decision(ok: bool) -> dict:
    """Decide the analytics_queries decision.

    Grounded in the clickhouse_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"analytics_queries": bool, "reason": str}``.
    """
    if ok:
        return {"analytics_queries": True, "reason": "Use time-series, retention, funnel, and cohort patterns with dateDiff and window functions"}
    return {"analytics_queries": False, "reason": "the analytics_queries idiom is not satisfied"}
def clickhouse_patterns_data_pipelines_decision(ok: bool) -> dict:
    """Decide the data_pipelines decision.

    Grounded in the clickhouse_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_pipelines": bool, "reason": str}``.
    """
    if ok:
        return {"data_pipelines": True, "reason": "Use ETL/CDC pipelines with batch loading and Kafka integration"}
    return {"data_pipelines": False, "reason": "the data_pipelines idiom is not satisfied"}
def clickhouse_patterns_anti_select_all_decision(clean: bool) -> dict:
    """Decide the clickhouse_patterns anti-select_all decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SELECT * instead of specifying columns"}
    return {"clean": False, "reason": "anti-pattern present: SELECT * instead of specifying columns"}
def clickhouse_patterns_anti_non_indexed_filter_decision(clean: bool) -> dict:
    """Decide the clickhouse_patterns anti-non_indexed_filter decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: filtering on a non-indexed column with LIKE '%...%'"}
    return {"clean": False, "reason": "anti-pattern present: filtering on a non-indexed column with LIKE '%...%'"}
def clickhouse_patterns_anti_individual_insert_loop_decision(clean: bool) -> dict:
    """Decide the clickhouse_patterns anti-individual_insert_loop decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: individual inserts inside a loop instead of batching"}
    return {"clean": False, "reason": "anti-pattern present: individual inserts inside a loop instead of batching"}
def clickhouse_patterns_anti_final_usage_decision(clean: bool) -> dict:
    """Decide the clickhouse_patterns anti-final_usage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using FINAL to merge data instead of querying the merged table"}
    return {"clean": False, "reason": "anti-pattern present: using FINAL to merge data instead of querying the merged table"}
def clickhouse_patterns_anti_too_many_joins_decision(clean: bool) -> dict:
    """Decide the clickhouse_patterns anti-too_many_joins decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: too many JOINs; denormalize for analytics instead"}
    return {"clean": False, "reason": "anti-pattern present: too many JOINs; denormalize for analytics instead"}
def clickhouse_patterns_anti_wrong_partition_key_decision(clean: bool) -> dict:
    """Decide the clickhouse_patterns anti-wrong_partition_key decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: partition key not based on a time function"}
    return {"clean": False, "reason": "anti-pattern present: partition key not based on a time function"}


@dataclass(frozen=True)
class ClickHouseReview:
    """A deterministic ClickHouse code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_clickhouse_code(code: str) -> ClickHouseReview:
    """Review ClickHouse code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return ClickHouseReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ClickHouseReview) -> str:
    """Render the ClickHouse code review report."""
    lines = ["# ClickHouse Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
