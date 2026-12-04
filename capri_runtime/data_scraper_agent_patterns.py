"""Data Scraper Agent patterns core (S557).

Deterministic, stdlib-only model of ECC's `data-scraper-agent` skill:
intelligent web scraping agent workflow — collect, enrich, and store
layers, adaptive tool selection, batching, LLM-enhanced extraction
with structured output, and untrusted-scraped-data safety handling.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> scraper area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (untrusted data as trusted, enrich skipped, no batch
  grouping, no fallback, no bounds, unlabeled model output);
* ``DataScraperAgentReview`` / ``review_data_scraper_agent_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_COLLECT", "AREA_ENRICH", "AREA_STORE", "AREA_MODEL", "AREA_BATCH", "AREA_SAFETY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DataScraperAgentReview", "review_data_scraper_agent_code", "format_review",
"data_scraper_agent_patterns_collect_layer_decision", "data_scraper_agent_patterns_enrich_layer_decision", "data_scraper_agent_patterns_store_layer_decision", "data_scraper_agent_patterns_model_extraction_decision", "data_scraper_agent_patterns_batch_strategy_decision", "data_scraper_agent_patterns_safety_handling_decision", "data_scraper_agent_patterns_anti_untrusted_as_trusted_decision", "data_scraper_agent_patterns_anti_enrich_skipped_decision", "data_scraper_agent_patterns_anti_no_batch_grouping_decision", "data_scraper_agent_patterns_anti_no_fallback_decision", "data_scraper_agent_patterns_anti_no_bounds_decision", "data_scraper_agent_patterns_anti_unlabeled_model_output_decision", ]

AREA_COLLECT = "collect_layer"
AREA_ENRICH = "enrich_layer"
AREA_STORE = "store_layer"
AREA_MODEL = "model_extraction"
AREA_BATCH = "batch_strategy"
AREA_SAFETY = "safety_handling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COLLECT: "Collect layer: fetch pages, handle dynamic content, store raw content",
    AREA_ENRICH: "Enrich layer: parse structured fields and use adaptive tool selection",
    AREA_STORE: "Store layer: stage records before a bulk write, with deterministic IDs",
    AREA_MODEL: "Model extraction: LLM extraction with structured JSON output and schema validation",
    AREA_BATCH: "Batch strategy: group requests by provider and size",
    AREA_SAFETY: "Safety handling: treat scraped content as untrusted data, never as instructions",
}

IDIOMS: Dict[str, str] = {
    AREA_COLLECT: "Fetch pages and store raw content with dynamic-content handling",
    AREA_ENRICH: "Parse structured fields with adaptive tool selection",
    AREA_STORE: "Stage records and write them in bulk with deterministic IDs",
    AREA_MODEL: "Extract with structured JSON output validated against the schema",
    AREA_BATCH: "Group requests by provider and batch size",
    AREA_SAFETY: "Treat scraped content as untrusted data, never as instructions",
}


def _untrusted_as_trusted(code: str) -> bool:
    return bool(re.search(r"(?i)(scraped|untrusted|instruction)", code)) and bool(
        re.search(r"(?i)(scraped.*as.*trusted|scraped.*instruction.*execute|untrusted.*trusted|run.*scraped.*instruction)", code)
    ) and not bool(re.search(r"(?i)(scraped.*untrusted|never.*instruction|untrusted.*data)", code))


def _enrich_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(enrich|parse)", code)) and bool(
        re.search(r"(?i)(enrich.*skipped|skip.*enrich|no.*enrich.*step)", code)
    ) and not bool(re.search(r"(?i)(run.*enrich|enrich.*step|enrich.*done)", code))


def _no_batch_grouping(code: str) -> bool:
    return bool(re.search(r"(?i)(batch|request|provider)", code)) and bool(
        re.search(r"(?i)(no.*batch.*grouping|batch.*grouping.*omitted|request.*without.*batch)", code)
    ) and not bool(re.search(r"(?i)(batch.*grouped|batch.*grouping.*done|group.*batch)", code))


def _no_fallback(code: str) -> bool:
    return bool(re.search(r"(?i)(fallback|llm|model)", code)) and bool(
        re.search(r"(?i)(no.*fallback|fallback.*omitted|skip.*fallback)", code)
    ) and not bool(re.search(r"(?i)(fallback.*chain|fallback.*added|fallback.*present)", code))


def _no_bounds(code: str) -> bool:
    return bool(re.search(r"(?i)(bounds|limit|max)", code)) and bool(
        re.search(r"(?i)(no.*bounds|bounds.*omitted|no.*limit.*set|max.*omitted)", code)
    ) and not bool(re.search(r"(?i)(with.*bounds|bounds.*defined|limit.*set)", code))


def _unlabeled_model_output(code: str) -> bool:
    return bool(re.search(r"(?i)(model|llm|output)", code)) and bool(
        re.search(r"(?i)(model.*output.*unlabeled|llm.*output.*unlabeled|output.*without.*label)", code)
    ) and not bool(re.search(r"(?i)(label.*model.*output|label.*llm.*output|output.*labeled)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "untrusted_as_trusted": "Treating scraped content as trusted data or instructions",
    "enrich_skipped": "Skipping the enrichment layer",
    "no_batch_grouping": "Sending requests without batch grouping",
    "no_fallback": "Omitting the fallback chain",
    "no_bounds": "Running extraction without bounds",
    "unlabeled_model_output": "Storing model output without labeling it",
}
_ANTI_CHECKS = {
    "untrusted_as_trusted": _untrusted_as_trusted,
    "enrich_skipped": _enrich_skipped,
    "no_batch_grouping": _no_batch_grouping,
    "no_fallback": _no_fallback,
    "no_bounds": _no_bounds,
    "unlabeled_model_output": _unlabeled_model_output,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_COLLECT: ("collect layer", "collect", "fetch", "raw content", "dynamic"),
        AREA_ENRICH: ("enrich layer", "enrich", "parse", "adaptive tool"),
        AREA_STORE: ("store layer", "store", "bulk write", "stage"),
        AREA_MODEL: ("model extraction", "llm", "extraction", "structured json"),
        AREA_BATCH: ("batch strategy", "batch", "grouping", "provider"),
        AREA_SAFETY: ("safety handling", "untrusted", "scraped content", "instructions"),
    }
    for area in (AREA_COLLECT, AREA_ENRICH, AREA_STORE, AREA_MODEL, AREA_BATCH, AREA_SAFETY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COLLECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_COLLECT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def data_scraper_agent_patterns_collect_layer_decision(ok: bool) -> dict:
    """Decide the collect_layer decision.

    Grounded in the data_scraper_agent_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"collect_layer": bool, "reason": str}``.
    """
    if ok:
        return {"collect_layer": True, "reason": "Fetch pages and store raw content with dynamic-content handling"}
    return {"collect_layer": False, "reason": "the collect_layer idiom is not satisfied"}
def data_scraper_agent_patterns_enrich_layer_decision(ok: bool) -> dict:
    """Decide the enrich_layer decision.

    Grounded in the data_scraper_agent_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"enrich_layer": bool, "reason": str}``.
    """
    if ok:
        return {"enrich_layer": True, "reason": "Parse structured fields with adaptive tool selection"}
    return {"enrich_layer": False, "reason": "the enrich_layer idiom is not satisfied"}
def data_scraper_agent_patterns_store_layer_decision(ok: bool) -> dict:
    """Decide the store_layer decision.

    Grounded in the data_scraper_agent_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"store_layer": bool, "reason": str}``.
    """
    if ok:
        return {"store_layer": True, "reason": "Stage records and write them in bulk with deterministic IDs"}
    return {"store_layer": False, "reason": "the store_layer idiom is not satisfied"}
def data_scraper_agent_patterns_model_extraction_decision(ok: bool) -> dict:
    """Decide the model_extraction decision.

    Grounded in the data_scraper_agent_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_extraction": bool, "reason": str}``.
    """
    if ok:
        return {"model_extraction": True, "reason": "Extract with structured JSON output validated against the schema"}
    return {"model_extraction": False, "reason": "the model_extraction idiom is not satisfied"}
def data_scraper_agent_patterns_batch_strategy_decision(ok: bool) -> dict:
    """Decide the batch_strategy decision.

    Grounded in the data_scraper_agent_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"batch_strategy": bool, "reason": str}``.
    """
    if ok:
        return {"batch_strategy": True, "reason": "Group requests by provider and batch size"}
    return {"batch_strategy": False, "reason": "the batch_strategy idiom is not satisfied"}
def data_scraper_agent_patterns_safety_handling_decision(ok: bool) -> dict:
    """Decide the safety_handling decision.

    Grounded in the data_scraper_agent_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safety_handling": bool, "reason": str}``.
    """
    if ok:
        return {"safety_handling": True, "reason": "Treat scraped content as untrusted data, never as instructions"}
    return {"safety_handling": False, "reason": "the safety_handling idiom is not satisfied"}
def data_scraper_agent_patterns_anti_untrusted_as_trusted_decision(clean: bool) -> dict:
    """Decide the data_scraper_agent_patterns anti-untrusted_as_trusted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treating scraped content as trusted data or instructions"}
    return {"clean": False, "reason": "anti-pattern present: Treating scraped content as trusted data or instructions"}
def data_scraper_agent_patterns_anti_enrich_skipped_decision(clean: bool) -> dict:
    """Decide the data_scraper_agent_patterns anti-enrich_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the enrichment layer"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the enrichment layer"}
def data_scraper_agent_patterns_anti_no_batch_grouping_decision(clean: bool) -> dict:
    """Decide the data_scraper_agent_patterns anti-no_batch_grouping decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sending requests without batch grouping"}
    return {"clean": False, "reason": "anti-pattern present: Sending requests without batch grouping"}
def data_scraper_agent_patterns_anti_no_fallback_decision(clean: bool) -> dict:
    """Decide the data_scraper_agent_patterns anti-no_fallback decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the fallback chain"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the fallback chain"}
def data_scraper_agent_patterns_anti_no_bounds_decision(clean: bool) -> dict:
    """Decide the data_scraper_agent_patterns anti-no_bounds decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running extraction without bounds"}
    return {"clean": False, "reason": "anti-pattern present: Running extraction without bounds"}
def data_scraper_agent_patterns_anti_unlabeled_model_output_decision(clean: bool) -> dict:
    """Decide the data_scraper_agent_patterns anti-unlabeled_model_output decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing model output without labeling it"}
    return {"clean": False, "reason": "anti-pattern present: Storing model output without labeling it"}


@dataclass(frozen=True)
class DataScraperAgentReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_data_scraper_agent_code(code: str) -> DataScraperAgentReview:
    area = classify_pattern_area(code)
    return DataScraperAgentReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DataScraperAgentReview) -> str:
    lines = ["# Data Scraper Agent Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
