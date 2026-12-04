"""Data throughput accelerator patterns core (S581).

Deterministic, stdlib-only model of ECC's `data-throughput-accelerator`
skill: diagnosing and accelerating large data movement (ingestion,
backfill, export, ETL, warehouse loading, manifest catch-up) by isolating
the true bottleneck, benchmarking variants, and codifying the fastest
path with a hard accounting block proving rows and timestamps cohere.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> throughput area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no bottleneck isolation, missing accounting, destructive
  speed, silent file skip, mixed tail and backfill, no codify);
* ``DataThroughputAcceleratorReview`` / ``review_data_throughput_accelerator_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_BOTTLENECK", "AREA_FASTPATH", "AREA_BENCHMARK", "AREA_ACCOUNTING",
    "AREA_GUARDRAILS", "AREA_CODIFY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DataThroughputAcceleratorReview", "review_data_throughput_accelerator_code",
    "format_review",
"data_throughput_accelerator_patterns_bottleneck_isolation_decision", "data_throughput_accelerator_patterns_fast_path_decision", "data_throughput_accelerator_patterns_benchmarking_decision", "data_throughput_accelerator_patterns_accounting_decision", "data_throughput_accelerator_patterns_guardrails_decision", "data_throughput_accelerator_patterns_codify_decision", "data_throughput_accelerator_patterns_anti_no_bottleneck_isolation_decision", "data_throughput_accelerator_patterns_anti_missing_accounting_decision", "data_throughput_accelerator_patterns_anti_destructive_speed_decision", "data_throughput_accelerator_patterns_anti_silent_file_skip_decision", "data_throughput_accelerator_patterns_anti_mixed_tail_backfill_decision", "data_throughput_accelerator_patterns_anti_no_codify_decision", ]

AREA_BOTTLENECK = "bottleneck_isolation"
AREA_FASTPATH = "fast_path"
AREA_BENCHMARK = "benchmarking"
AREA_ACCOUNTING = "accounting"
AREA_GUARDRAILS = "guardrails"
AREA_CODIFY = "codify"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BOTTLENECK: "Bottleneck isolation: separate source extraction, transfer, load, transform, serving freshness, and live tail",
    AREA_FASTPATH: "Fast path: move compute to the data, warehouse-native scans, manifests, partitioning, batching, idempotent writes",
    AREA_BENCHMARK: "Benchmarking: safe catch-up or sample benchmark comparing variants before promotion",
    AREA_ACCOUNTING: "Accounting: hard accounting block proving source, processed, row counts, and timestamp coherence",
    AREA_GUARDRAILS: "Guardrails: no raw deletion, no silent skips, no mixing tail freshness with backfill status",
    AREA_CODIFY: "Codify: promote the fastest correct path to a CLI, scheduled job, workflow, or runbook",
}

IDIOMS: Dict[str, str] = {
    AREA_BOTTLENECK: "Isolate the real bottleneck with measurements before optimizing",
    AREA_FASTPATH: "Move compute to the data and batch small requests and writes",
    AREA_BENCHMARK: "Compare variants on a safe sample benchmark before promoting",
    AREA_ACCOUNTING: "Prove correctness with a hard accounting block, not a speed claim",
    AREA_GUARDRAILS: "Never delete raw data or skip failed files to make a metric look better",
    AREA_CODIFY: "Codify the winning path so the acceleration is repeatable",
}


def _no_bottleneck_isolation(code: str) -> bool:
    return bool(re.search(r"(?i)(pipeline|throughput|backfill|load)", code)) and bool(
        re.search(r"(?i)(optimiz.*without.*measure|no.*bottleneck.*isolation|speed.*without.*profiling)", code)
    ) and not bool(re.search(r"(?i)(bottleneck.*isolated|profiled.*before.*optimizing)", code))


def _missing_accounting(code: str) -> bool:
    return bool(re.search(r"(?i)(pipeline|backfill|complete|done)", code)) and bool(
        re.search(r"(?i)(claim.*complete.*without.*accounting|no.*accounting.*block|counts.*not.*proven)", code)
    ) and not bool(re.search(r"(?i)(accounting.*block.*produced|counts.*verified.*and.*match)", code))


def _destructive_speed(code: str) -> bool:
    return bool(re.search(r"(?i)(raw|delete|speed|metric)", code)) and bool(
        re.search(r"(?i)(delete.*raw.*data|drop.*raw.*to.*look.*faster|remove.*raw.*for.*metric)", code)
    ) and not bool(re.search(r"(?i)(raw.*preserved|raw.*retained)", code))


def _silent_file_skip(code: str) -> bool:
    return bool(re.search(r"(?i)(file|skip|failed|manifest)", code)) and bool(
        re.search(r"(?i)(failed.*file.*skipped.*silently|skip.*failed.*file|file.*failure.*ignored)", code)
    ) and not bool(re.search(r"(?i)(failed.*file.*reported|failure.*logged.*and.*handled)", code))


def _mixed_tail_backfill(code: str) -> bool:
    return bool(re.search(r"(?i)(tail|freshness|backfill|status)", code)) and bool(
        re.search(r"(?i)(tail.*freshness.*mixed.*with.*backfill|backfill.*status.*confused.*tail|tail.*and.*backfill.*conflated)", code)
    ) and not bool(re.search(r"(?i)(tail.*separated.*from.*backfill|backfill.*and.*tail.*tracked.*separately)", code))


def _no_codify(code: str) -> bool:
    return bool(re.search(r"(?i)(path|run|benchmark|codify)", code)) and bool(
        re.search(r"(?i)(path.*never.*codified|benchmark.*not.*codified|fast.*path.*not.*repeatable)", code)
    ) and not bool(re.search(r"(?i)(codified.*into.*a.*job|runbook.*written|cli.*created)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_bottleneck_isolation": "Optimizing a pipeline without isolating and measuring the true bottleneck first",
    "missing_accounting": "Calling a pipeline complete without a hard accounting block proving counts and timestamps",
    "destructive_speed": "Deleting raw data to make a throughput metric look better",
    "silent_file_skip": "Skipping failed files or files silently instead of reporting them",
    "mixed_tail_backfill": "Conflating live-tail freshness with historical backfill status",
    "no_codify": "Benchmarking a faster path but never codifying it into a repeatable job",
}

_ANTI_CHECKS = {
    "no_bottleneck_isolation": _no_bottleneck_isolation,
    "missing_accounting": _missing_accounting,
    "destructive_speed": _destructive_speed,
    "silent_file_skip": _silent_file_skip,
    "mixed_tail_backfill": _mixed_tail_backfill,
    "no_codify": _no_codify,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_BOTTLENECK: ("bottleneck", "isolat", "profile", "extract", "transfer"),
        AREA_FASTPATH: ("fast path", "batch", "partition", "manifest", "idempotent", "warehouse-native"),
        AREA_BENCHMARK: ("benchmark", "variant", "sample", "compare", "catch-up"),
        AREA_ACCOUNTING: ("accounting", "count", "row", "timestamp", "coherence", "verified"),
        AREA_GUARDRAILS: ("guardrail", "protect", "preserve", "evidence", "approval"),
        AREA_CODIFY: ("codify", "runbook", "schedule", "cli", "workflow", "repeatable"),
    }
    for area in (AREA_BOTTLENECK, AREA_FASTPATH, AREA_BENCHMARK,
                 AREA_ACCOUNTING, AREA_GUARDRAILS, AREA_CODIFY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_BOTTLENECK


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BOTTLENECK])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def data_throughput_accelerator_patterns_bottleneck_isolation_decision(ok: bool) -> dict:
    """Decide the bottleneck_isolation decision.

    Grounded in the data_throughput_accelerator_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bottleneck_isolation": bool, "reason": str}``.
    """
    if ok:
        return {"bottleneck_isolation": True, "reason": "Isolate the real bottleneck with measurements before optimizing"}
    return {"bottleneck_isolation": False, "reason": "the bottleneck_isolation idiom is not satisfied"}
def data_throughput_accelerator_patterns_fast_path_decision(ok: bool) -> dict:
    """Decide the fast_path decision.

    Grounded in the data_throughput_accelerator_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fast_path": bool, "reason": str}``.
    """
    if ok:
        return {"fast_path": True, "reason": "Move compute to the data and batch small requests and writes"}
    return {"fast_path": False, "reason": "the fast_path idiom is not satisfied"}
def data_throughput_accelerator_patterns_benchmarking_decision(ok: bool) -> dict:
    """Decide the benchmarking decision.

    Grounded in the data_throughput_accelerator_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"benchmarking": bool, "reason": str}``.
    """
    if ok:
        return {"benchmarking": True, "reason": "Compare variants on a safe sample benchmark before promoting"}
    return {"benchmarking": False, "reason": "the benchmarking idiom is not satisfied"}
def data_throughput_accelerator_patterns_accounting_decision(ok: bool) -> dict:
    """Decide the accounting decision.

    Grounded in the data_throughput_accelerator_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"accounting": bool, "reason": str}``.
    """
    if ok:
        return {"accounting": True, "reason": "Prove correctness with a hard accounting block, not a speed claim"}
    return {"accounting": False, "reason": "the accounting idiom is not satisfied"}
def data_throughput_accelerator_patterns_guardrails_decision(ok: bool) -> dict:
    """Decide the guardrails decision.

    Grounded in the data_throughput_accelerator_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"guardrails": bool, "reason": str}``.
    """
    if ok:
        return {"guardrails": True, "reason": "Never delete raw data or skip failed files to make a metric look better"}
    return {"guardrails": False, "reason": "the guardrails idiom is not satisfied"}
def data_throughput_accelerator_patterns_codify_decision(ok: bool) -> dict:
    """Decide the codify decision.

    Grounded in the data_throughput_accelerator_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"codify": bool, "reason": str}``.
    """
    if ok:
        return {"codify": True, "reason": "Codify the winning path so the acceleration is repeatable"}
    return {"codify": False, "reason": "the codify idiom is not satisfied"}
def data_throughput_accelerator_patterns_anti_no_bottleneck_isolation_decision(clean: bool) -> dict:
    """Decide the data_throughput_accelerator_patterns anti-no_bottleneck_isolation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Optimizing a pipeline without isolating and measuring the true bottleneck first"}
    return {"clean": False, "reason": "anti-pattern present: Optimizing a pipeline without isolating and measuring the true bottleneck first"}
def data_throughput_accelerator_patterns_anti_missing_accounting_decision(clean: bool) -> dict:
    """Decide the data_throughput_accelerator_patterns anti-missing_accounting decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Calling a pipeline complete without a hard accounting block proving counts and timestamps"}
    return {"clean": False, "reason": "anti-pattern present: Calling a pipeline complete without a hard accounting block proving counts and timestamps"}
def data_throughput_accelerator_patterns_anti_destructive_speed_decision(clean: bool) -> dict:
    """Decide the data_throughput_accelerator_patterns anti-destructive_speed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deleting raw data to make a throughput metric look better"}
    return {"clean": False, "reason": "anti-pattern present: Deleting raw data to make a throughput metric look better"}
def data_throughput_accelerator_patterns_anti_silent_file_skip_decision(clean: bool) -> dict:
    """Decide the data_throughput_accelerator_patterns anti-silent_file_skip decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping failed files or files silently instead of reporting them"}
    return {"clean": False, "reason": "anti-pattern present: Skipping failed files or files silently instead of reporting them"}
def data_throughput_accelerator_patterns_anti_mixed_tail_backfill_decision(clean: bool) -> dict:
    """Decide the data_throughput_accelerator_patterns anti-mixed_tail_backfill decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Conflating live-tail freshness with historical backfill status"}
    return {"clean": False, "reason": "anti-pattern present: Conflating live-tail freshness with historical backfill status"}
def data_throughput_accelerator_patterns_anti_no_codify_decision(clean: bool) -> dict:
    """Decide the data_throughput_accelerator_patterns anti-no_codify decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Benchmarking a faster path but never codifying it into a repeatable job"}
    return {"clean": False, "reason": "anti-pattern present: Benchmarking a faster path but never codifying it into a repeatable job"}


@dataclass(frozen=True)
class DataThroughputAcceleratorReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_data_throughput_accelerator_code(code: str) -> DataThroughputAcceleratorReview:
    area = classify_pattern_area(code)
    return DataThroughputAcceleratorReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: DataThroughputAcceleratorReview) -> str:
    lines = [
        "# Data Throughput Accelerator Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
