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
]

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
