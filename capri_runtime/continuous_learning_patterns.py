"""Continuous Learning (v1) patterns core (S503).

Deterministic, stdlib-only model of ECC's `continuous-learning` skill:
the legacy v1 stop-hook session evaluator that extracts reusable
patterns from Claude Code sessions into `~/.claude/skills/learned/`.
Deprecated in favor of `continuous-learning-v2`; the skill itself
routes new installs to v2. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> learning area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (invoking deprecated v1, missing threshold, auto-approve
  without consent, unbounded extraction, hook loop, stale learned skills);
* ``ContinuousLearningReview`` / ``review_continuous_learning_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_EVAL", "AREA_DETECTION", "AREA_EXTRACTION", "AREA_HOOK", "AREA_CONFIG",
    "AREA_DELIVERY", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContinuousLearningReview", "review_continuous_learning_code",
    "format_review",
]

AREA_EVAL = "session_evaluation"
AREA_DETECTION = "pattern_detection"
AREA_EXTRACTION = "skill_extraction"
AREA_HOOK = "hook_setup"
AREA_CONFIG = "threshold_config"
AREA_DELIVERY = "delivery_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_EVAL: "Session evaluation: check the message threshold before extracting",
    AREA_DETECTION: "Pattern detection: error resolution, corrections, workarounds",
    AREA_EXTRACTION: "Skill extraction: save useful patterns to the learned-skills path",
    AREA_HOOK: "Hook setup: Stop hook registered via the plugin hooks",
    AREA_CONFIG: "Threshold config: min session length, extraction threshold, patterns",
    AREA_DELIVERY: "Delivery gate: opt-in nudge delivery with once-per-session protection",
}

IDIOMS: Dict[str, str] = {
    AREA_EVAL: "Check the session message threshold before extracting anything",
    AREA_DETECTION: "Detect the five pattern types; ignore one-time fixes and typos",
    AREA_EXTRACTION: "Save extracted patterns to the learned-skills path only",
    AREA_HOOK: "Register the Stop hook through the plugin hooks, never a bare shell",
    AREA_CONFIG: "Set min session length and extraction threshold explicitly",
    AREA_DELIVERY: "Deliver the nudge only when opt-in and every delivery gate passes",
}


def _deprecated_v1(code: str) -> bool:
    return bool(re.search(r"(?i)(continuous.?learning|session.?evaluat|pattern.?extract)", code)) and bool(
        re.search(r"(?i)(v1|stop.?hook|legacy|deprecated)", code)
    ) and not bool(re.search(r"(?i)(v2|instinct|continuous.?learning.?v2)", code))


def _missing_threshold(code: str) -> bool:
    return bool(re.search(r"(?i)(extract|session)", code)) and bool(
        re.search(r"(?i)(no.?threshold|without.*threshold|missing.*threshold)", code)
    ) and not bool(re.search(r"(?i)(min.?session.length|extraction.threshold|set.*threshold|explicit.*threshold)", code))


def _auto_approve(code: str) -> bool:
    return bool(re.search(r"(?i)(extract|save|learn)", code)) and bool(
        re.search(r"(?i)(auto.?approve|automatic.?approval)", code)
    ) and not bool(re.search(r"(?i)(obtained.*consent|explicit.*consent|user.*consent.*given|user.*approval.*obtained)", code))


def _unbounded_extraction(code: str) -> bool:
    return bool(re.search(r"(?i)(extract|save)", code)) and bool(
        re.search(r"(?i)(every|all|unbounded|no.?limit)", code)
    ) and not bool(re.search(r"(?i)(with.*threshold|filter.*applied|filtering.*applied|ignore.?patterns.*set)", code))


def _hook_loop(code: str) -> bool:
    return bool(re.search(r"(?i)(stop.?hook|hook)", code)) and bool(
        re.search(r"(?i)(loop|re.?fire|recursion)", code)
    ) and not bool(re.search(r"(?i)(once.?per.?session|stop_hook_active|marker)", code))


def _stale_learned(code: str) -> bool:
    return bool(re.search(r"(?i)(learned.?skill|learned/)", code)) and bool(
        re.search(r"(?i)(stale|old|outdated|unchanged)", code)
    ) and not bool(re.search(r"(?i)(review|curate|refresh|update)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "deprecated_v1": "Invoking deprecated v1 instead of routing to continuous-learning-v2",
    "missing_threshold": "Extraction without a session/threshold gate",
    "auto_approve": "Auto-approving learned patterns without user consent",
    "unbounded_extraction": "Extracting every session with no filtering",
    "hook_loop": "Stop hook that re-fires without once-per-session protection",
    "stale_learned": "Learned skills left stale without review",
}
_ANTI_CHECKS = {
    "deprecated_v1": _deprecated_v1,
    "missing_threshold": _missing_threshold,
    "auto_approve": _auto_approve,
    "unbounded_extraction": _unbounded_extraction,
    "hook_loop": _hook_loop,
    "stale_learned": _stale_learned,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_EVAL: ("session evaluation", "message threshold", "session threshold"),
        AREA_DETECTION: ("pattern detection", "pattern types", "error resolution"),
        AREA_EXTRACTION: ("skill extraction", "extract", "learned skills path"),
        AREA_HOOK: ("hook setup", "stop hook", "hook registration"),
        AREA_CONFIG: ("threshold config", "config", "min session length", "extraction threshold"),
        AREA_DELIVERY: ("delivery gate", "delivery", "nudge", "opt-in"),
    }
    for area in (AREA_CONFIG, AREA_EVAL, AREA_DETECTION, AREA_EXTRACTION, AREA_HOOK, AREA_DELIVERY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_EVAL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_EVAL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ContinuousLearningReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_continuous_learning_code(code: str) -> ContinuousLearningReview:
    area = classify_pattern_area(code)
    return ContinuousLearningReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ContinuousLearningReview) -> str:
    lines = ["# Continuous Learning Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
