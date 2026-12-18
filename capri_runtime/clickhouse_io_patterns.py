"""ClickHouse IO patterns core (S573).

Deterministic, stdlib-only model of ECC's `clickhouse-io` skill:
ClickHouse analytics — schema design (partitioning, ordering keys,
data types), bulk inserts, materialized views, query optimization,
performance monitoring, and ETL/CDC pipeline patterns. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> clickhouse area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (select star, final used, small frequent inserts,
  wrong partition key, no ordering key, too many joins);
* ``ClickhouseIoReview`` / ``review_clickhouse_io_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCHEMA", "AREA_INSERT", "AREA_MV", "AREA_QUERY", "AREA_MONITOR", "AREA_PIPELINE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ClickhouseIoReview", "review_clickhouse_io_code", "format_review",
"clickhouse_io_patterns_schema_design_decision", "clickhouse_io_patterns_insert_patterns_decision", "clickhouse_io_patterns_materialized_views_decision", "clickhouse_io_patterns_query_optimization_decision", "clickhouse_io_patterns_performance_monitoring_decision", "clickhouse_io_patterns_etl_cdc_pipelines_decision", "clickhouse_io_patterns_anti_select_star_decision", "clickhouse_io_patterns_anti_final_used_decision", "clickhouse_io_patterns_anti_small_frequent_inserts_decision", "clickhouse_io_patterns_anti_wrong_partition_key_decision", "clickhouse_io_patterns_anti_no_ordering_key_decision", "clickhouse_io_patterns_anti_too_many_joins_decision", ]

AREA_SCHEMA = "schema_design"
AREA_INSERT = "insert_patterns"
AREA_MV = "materialized_views"
AREA_QUERY = "query_optimization"
AREA_MONITOR = "performance_monitoring"
AREA_PIPELINE = "etl_cdc_pipelines"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCHEMA: "Schema design: partitioning by time, ordering key, smallest data types, LowCardinality",
    AREA_INSERT: "Insert patterns: bulk inserts with JSONEachRow, streaming inserts, batching",
    AREA_MV: "Materialized views: real-time aggregations with State/Merge functions",
    AREA_QUERY: "Query optimization: explicit columns, denormalize instead of join, no FINAL",
    AREA_MONITOR: "Performance monitoring: system.query_log, table stats, merge and disk checks",
    AREA_PIPELINE: "ETL/CDC pipelines: extract-transform-load and change data capture patterns",
}

IDIOMS: Dict[str, str] = {
    AREA_SCHEMA: "Design tables around query patterns with time partitioning and a tuned ordering key",
    AREA_INSERT: "Batch inserts instead of small frequent writes",
    AREA_MV: "Pre-aggregate with materialized views and query the merged view",
    AREA_QUERY: "Specify columns, denormalize for analytics, merge before querying instead of FINAL",
    AREA_MONITOR: "Watch query logs, table sizes, merges, and disk usage",
    AREA_PIPELINE: "Stream CDC changes in and batch ETL loads",
}


def _select_star(code: str) -> bool:
    return bool(re.search(r"(?i)(select\s+\*|query)", code)) and bool(
        re.search(r"(?i)(select\s+\*.*used|select.*star.*kept|select\s+\*.*instead.*columns)", code)
    ) and not bool(re.search(r"(?i)(columns.*specified|explicit.*columns)", code))


def _final_used(code: str) -> bool:
    return bool(re.search(r"(?i)(final|merge)", code)) and bool(
        re.search(r"(?i)(final.*used.*query|query.*with.*final|final.*instead.*merge)", code)
    ) and not bool(re.search(r"(?i)(merge.*before.*query|data.*merged.*first)", code))


def _small_frequent_inserts(code: str) -> bool:
    return bool(re.search(r"(?i)(insert|write)", code)) and bool(
        re.search(r"(?i)(small.*frequent.*inserts|insert.*one.*row.*at.*time|frequent.*small.*writes)", code)
    ) and not bool(re.search(r"(?i)(batch.*insert|bulk.*insert|streaming.*insert)", code))


def _wrong_partition_key(code: str) -> bool:
    return bool(re.search(r"(?i)(partition|date|time)", code)) and bool(
        re.search(r"(?i)(partition.*by.*low.*cardinality|partition.*wrong.*key|partition.*by.*id|no.*time.*partition)", code)
    ) and not bool(re.search(r"(?i)(partition.*by.*date|partition.*by.*time|month.*partition)", code))


def _no_ordering_key(code: str) -> bool:
    return bool(re.search(r"(?i)(order.?by|ordering|key)", code)) and bool(
        re.search(r"(?i)(no.*ordering.*key|ordering.*key.*missing|order.*by.*skipped)", code)
    ) and not bool(re.search(r"(?i)(ordering.*key.*set.*and.*verified|order.*by.*defined.*and.*used)", code))


def _too_many_joins(code: str) -> bool:
    return bool(re.search(r"(?i)(join|joins)", code)) and bool(
        re.search(r"(?i)(too.*many.*joins|join.*heavy.*analytics|many.*joins.*instead.*denormalize)", code)
    ) and not bool(re.search(r"(?i)(denormalize|join.*minimized)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "select_star": "Using SELECT * instead of specifying columns",
    "final_used": "Using FINAL in queries instead of merging data beforehand",
    "small_frequent_inserts": "Writing small frequent inserts instead of batching",
    "wrong_partition_key": "Partitioning by a low-cardinality or wrong key instead of time",
    "no_ordering_key": "Omitting the ordering key that governs sort and compression",
    "too_many_joins": "Using too many JOINs instead of denormalizing for analytics",
}
_ANTI_CHECKS = {
    "select_star": _select_star,
    "final_used": _final_used,
    "small_frequent_inserts": _small_frequent_inserts,
    "wrong_partition_key": _wrong_partition_key,
    "no_ordering_key": _no_ordering_key,
    "too_many_joins": _too_many_joins,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SCHEMA: ("schema", "partition", "ordering key", "data type", "lowcardinality"),
        AREA_INSERT: ("insert", "bulk", "streaming", "jsoneachrow", "batch"),
        AREA_MV: ("materialized", "view", "aggregation", "sumstate"),
        AREA_QUERY: ("query", "optimization", "select", "join", "denormalize"),
        AREA_MONITOR: ("monitor", "query_log", "system.query", "table stats", "merges"),
        AREA_PIPELINE: ("etl", "cdc", "pipeline", "extract", "transform", "load"),
    }
    for area in (AREA_SCHEMA, AREA_INSERT, AREA_MV, AREA_QUERY, AREA_MONITOR, AREA_PIPELINE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCHEMA


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCHEMA])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def clickhouse_io_patterns_schema_design_decision(ok: bool) -> dict:
    """Decide the schema_design decision.

    Grounded in the clickhouse_io_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema_design": bool, "reason": str}``.
    """
    if ok:
        return {"schema_design": True, "reason": "Design tables around query patterns with time partitioning and a tuned ordering key"}
    return {"schema_design": False, "reason": "the schema_design idiom is not satisfied"}
def clickhouse_io_patterns_insert_patterns_decision(ok: bool) -> dict:
    """Decide the insert_patterns decision.

    Grounded in the clickhouse_io_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"insert_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"insert_patterns": True, "reason": "Batch inserts instead of small frequent writes"}
    return {"insert_patterns": False, "reason": "the insert_patterns idiom is not satisfied"}
def clickhouse_io_patterns_materialized_views_decision(ok: bool) -> dict:
    """Decide the materialized_views decision.

    Grounded in the clickhouse_io_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"materialized_views": bool, "reason": str}``.
    """
    if ok:
        return {"materialized_views": True, "reason": "Pre-aggregate with materialized views and query the merged view"}
    return {"materialized_views": False, "reason": "the materialized_views idiom is not satisfied"}
def clickhouse_io_patterns_query_optimization_decision(ok: bool) -> dict:
    """Decide the query_optimization decision.

    Grounded in the clickhouse_io_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"query_optimization": True, "reason": "Specify columns, denormalize for analytics, merge before querying instead of FINAL"}
    return {"query_optimization": False, "reason": "the query_optimization idiom is not satisfied"}
def clickhouse_io_patterns_performance_monitoring_decision(ok: bool) -> dict:
    """Decide the performance_monitoring decision.

    Grounded in the clickhouse_io_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance_monitoring": bool, "reason": str}``.
    """
    if ok:
        return {"performance_monitoring": True, "reason": "Watch query logs, table sizes, merges, and disk usage"}
    return {"performance_monitoring": False, "reason": "the performance_monitoring idiom is not satisfied"}
def clickhouse_io_patterns_etl_cdc_pipelines_decision(ok: bool) -> dict:
    """Decide the etl_cdc_pipelines decision.

    Grounded in the clickhouse_io_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"etl_cdc_pipelines": bool, "reason": str}``.
    """
    if ok:
        return {"etl_cdc_pipelines": True, "reason": "Stream CDC changes in and batch ETL loads"}
    return {"etl_cdc_pipelines": False, "reason": "the etl_cdc_pipelines idiom is not satisfied"}
def clickhouse_io_patterns_anti_select_star_decision(clean: bool) -> dict:
    """Decide the clickhouse_io_patterns anti-select_star decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using SELECT * instead of specifying columns"}
    return {"clean": False, "reason": "anti-pattern present: Using SELECT * instead of specifying columns"}
def clickhouse_io_patterns_anti_final_used_decision(clean: bool) -> dict:
    """Decide the clickhouse_io_patterns anti-final_used decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using FINAL in queries instead of merging data beforehand"}
    return {"clean": False, "reason": "anti-pattern present: Using FINAL in queries instead of merging data beforehand"}
def clickhouse_io_patterns_anti_small_frequent_inserts_decision(clean: bool) -> dict:
    """Decide the clickhouse_io_patterns anti-small_frequent_inserts decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Writing small frequent inserts instead of batching"}
    return {"clean": False, "reason": "anti-pattern present: Writing small frequent inserts instead of batching"}
def clickhouse_io_patterns_anti_wrong_partition_key_decision(clean: bool) -> dict:
    """Decide the clickhouse_io_patterns anti-wrong_partition_key decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Partitioning by a low-cardinality or wrong key instead of time"}
    return {"clean": False, "reason": "anti-pattern present: Partitioning by a low-cardinality or wrong key instead of time"}
def clickhouse_io_patterns_anti_no_ordering_key_decision(clean: bool) -> dict:
    """Decide the clickhouse_io_patterns anti-no_ordering_key decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the ordering key that governs sort and compression"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the ordering key that governs sort and compression"}
def clickhouse_io_patterns_anti_too_many_joins_decision(clean: bool) -> dict:
    """Decide the clickhouse_io_patterns anti-too_many_joins decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using too many JOINs instead of denormalizing for analytics"}
    return {"clean": False, "reason": "anti-pattern present: Using too many JOINs instead of denormalizing for analytics"}


@dataclass(frozen=True)
class ClickhouseIoReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_clickhouse_io_code(code: str) -> ClickhouseIoReview:
    area = classify_pattern_area(code)
    return ClickhouseIoReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ClickhouseIoReview) -> str:
    lines = ["# ClickHouse IO Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
