"""Benchmark Methodology patterns core (S482).

Deterministic, stdlib-only model of ECC's `benchmark-methodology` skill:
scoring a scoped competitor set into comparable profile cards across
nine weighted dimensions with 1-5 evidence-anchored rubrics and a
tension 2x2 plot. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> methodology area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (composite score, asserted not proven, aesthetic bias,
  recency bias, no calibration, no tension plot, missing evidence);
* ``BenchmarkMethodologyReview`` /
  ``review_benchmark_methodology_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DIMENSIONS", "AREA_RUBRIC", "AREA_TENSION", "AREA_DATA", "AREA_BIAS",
    "AREA_CARD", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BenchmarkMethodologyReview", "review_benchmark_methodology_code",
    "format_review",
]

AREA_DIMENSIONS = "nine_dimensions"
AREA_RUBRIC = "scoring_rubric"
AREA_TENSION = "tension_axes"
AREA_DATA = "data_collection"
AREA_BIAS = "bias_controls"
AREA_CARD = "profile_card"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DIMENSIONS: "Nine weighted dimensions scored per competitor",
    AREA_RUBRIC: "1-5 evidence-anchored rubric with constant level meaning",
    AREA_TENSION: "Strategic tension axes scored separately, never averaged",
    AREA_DATA: "Collecting signals cheapest-first with source per score",
    AREA_BIAS: "Bias controls: no composite, asserted vs proven, calibration",
    AREA_CARD: "Competitor profile card as the atomic report unit",
}

IDIOMS: Dict[str, str] = {
    AREA_DIMENSIONS: "Score each competitor on the same nine weighted dimensions",
    AREA_RUBRIC: "Anchor every score to observable evidence; keep level meaning constant",
    AREA_TENSION: "Score both tension poles separately; plot the 2x2, never average",
    AREA_DATA: "Collect cheapest signal first; record score, justification, and source",
    AREA_BIAS: "Report dimensions separately; downgrade uncorroborated assertions; calibrate",
    AREA_CARD: "Produce one profile card per competitor with dimension scores",
}


def _composite_score(code: str) -> bool:
    return bool(re.search(r"(?i)(composite|blended|weighted.?average|overall.?score)", code)) and bool(
        re.search(r"(?i)(score|dimension|weight)", code)
    ) and not bool(re.search(r"(?i)(no.?composite|report.*separately|dimension.*score)", code))


def _asserted_not_proven(code: str) -> bool:
    return bool(re.search(r"(?i)(asserted|self.?reported|claim|uncorroborated)", code)) and bool(
        re.search(r"(?i)(credibility|evidence)", code)
    ) and not bool(re.search(r"(?i)(proven|corroborated|verifiable|quantified)", code))


def _aesthetic_bias(code: str) -> bool:
    return bool(re.search(r"(?i)(aesthetic|affinity|craft|visual)", code)) and bool(
        re.search(r"(?i)(bias|over.?score|under.?score)", code)
    ) and not bool(re.search(r"(?i)(independently|score.*independent|verify)", code))


def _recency_bias(code: str) -> bool:
    return bool(re.search(r"(?i)(recency|flashy|award|showpiece)", code)) and bool(
        re.search(r"(?i)(bias|depth|credibility)", code)
    ) and not bool(re.search(r"(?i)(verify|directories|clients|commercial)", code))


def _no_calibration(code: str) -> bool:
    return bool(re.search(r"(?i)(calibrate|score|side.?by.?side|outlier)", code)) and bool(
        re.search(r"(?i)(competitor|score)", code)
    ) and bool(re.search(r"(?i)(no|without|missing)\s+(calibrat|side.?by.?side)", code))


def _no_tension_plot(code: str) -> bool:
    return bool(re.search(r"(?i)(tension|plot|2x2|quadrant|white.?space)", code)) and bool(
        re.search(r"(?i)(tension|plot|quadrant)", code)
    ) and not bool(re.search(r"(?i)(plot|2x2|quadrant|both.*pole)", code))


def _missing_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(score|rating|dimension)", code)) and bool(
        re.search(r"(?i)(justification|evidence|source)", code)
    ) and not bool(re.search(r"(?i)(source|justification|evidence|link|screenshot)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "composite_score": "A single weighted composite hides the asymmetry that matters",
    "asserted_not_proven": "Credibility scored on self-reported claims without corroboration",
    "aesthetic_bias": "Craft and credibility not scored independently",
    "recency_bias": "Showpiece work scored without verifying commercial depth",
    "no_calibration": "Scores not calibrated side-by-side across the set",
    "no_tension_plot": "Tension axes not plotted on a 2x2",
    "missing_evidence": "Scores without a source/justification recorded",
}
_ANTI_CHECKS = {
    "composite_score": _composite_score,
    "asserted_not_proven": _asserted_not_proven,
    "aesthetic_bias": _aesthetic_bias,
    "recency_bias": _recency_bias,
    "no_calibration": _no_calibration,
    "no_tension_plot": _no_tension_plot,
    "missing_evidence": _missing_evidence,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DIMENSIONS: ("nine dimensions", "weighted dimensions", "dimension", "positioning"),
        AREA_RUBRIC: ("scoring rubric", "rubric", "1-5", "anchor"),
        AREA_TENSION: ("tension", "tension axes", "2x2", "quadrant"),
        AREA_DATA: ("data collection", "collect data", "signal", "source"),
        AREA_BIAS: ("bias controls", "bias", "calibration"),
        AREA_CARD: ("profile card", "competitor card", "card"),
    }
    for area in (AREA_DIMENSIONS, AREA_RUBRIC, AREA_TENSION, AREA_DATA, AREA_BIAS, AREA_CARD):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DIMENSIONS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DIMENSIONS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class BenchmarkMethodologyReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_benchmark_methodology_code(code: str) -> BenchmarkMethodologyReview:
    area = classify_pattern_area(code)
    return BenchmarkMethodologyReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BenchmarkMethodologyReview) -> str:
    lines = ["# Benchmark Methodology Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
