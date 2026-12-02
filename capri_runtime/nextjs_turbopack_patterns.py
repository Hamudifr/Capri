"""Next.js and Turbopack patterns core (S422).

Deterministic, stdlib-only model of ECC's `nextjs-turbopack` skill:
Next.js 16+ and Turbopack guidance (incremental Rust bundling,
file-system caching, dev startup and HMR, bundler tradeoffs, and the
middleware.ts -> proxy.ts filename change). The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the area a
  concern belongs to (bundler selection, file-system caching, dev
  startup/HMR, bundle analysis, middleware file naming);
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for
  an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> detect documented
  anti-patterns (flagging proxy.ts as misnamed, disabling Turbopack
  unnecessarily, clearing the cache unnecessarily, flagging middleware.ts
  in Next.js 16, using webpack in dev without justification);
* ``NextjsTurbopackReview`` / ``review_nextjs_turbopack(text)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_BUNDLER", "AREA_CACHING", "AREA_DEV_HMR", "AREA_BUNDLE_ANALYSIS",
    "AREA_FILE_NAMING", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NextjsTurbopackReview", "review_nextjs_turbopack", "format_review",
]

AREA_BUNDLER = "bundler_selection"
AREA_CACHING = "file_system_caching"
AREA_DEV_HMR = "dev_startup_hmr"
AREA_BUNDLE_ANALYSIS = "bundle_analysis"
AREA_FILE_NAMING = "middleware_file_naming"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BUNDLER: "choosing Turbopack (default) vs webpack for dev",
    AREA_CACHING: "file-system caching under .next across restarts",
    AREA_DEV_HMR: "dev startup and hot module replacement speed",
    AREA_BUNDLE_ANALYSIS: "Bundle Analyzer for code-splitting and dependencies",
    AREA_FILE_NAMING: "middleware.ts vs proxy.ts filename by Next.js version",
}

IDIOMS: Dict[str, str] = {
    AREA_BUNDLER: "Use Turbopack (the default) for day-to-day dev; webpack only on a Turbopack bug or webpack-only plugin",
    AREA_CACHING: "Rely on file-system caching under .next; avoid clearing it unnecessarily",
    AREA_DEV_HMR: "Stay on a recent Next.js 16.x for stable Turbopack startup and hot updates",
    AREA_BUNDLE_ANALYSIS: "Use the official Bundle Analyzer for your version to trim code-splitting and heavy deps",
    AREA_FILE_NAMING: "Use proxy.ts on Next.js 16+ and middleware.ts pre-Next.js 16",
}


def _flag_proxy_as_misnamed(text: str) -> bool:
    return bool(re.search(r"(?i)(misname|missing|wrong|invalid|rename|should be)\b[^\n]*middleware\.ts", text)) and bool(
        re.search(r"(?i)proxy\.ts", text)
    )


def _disabling_turbopack_unnecessarily(text: str) -> bool:
    return bool(re.search(r"(?i)--(no-)?turbopack|--webpack", text)) and not bool(
        re.search(r"(?i)(bug|webpack-only|plugin|not supported|justification)", text)
    )


def _clearing_cache_unnecessarily(text: str) -> bool:
    return bool(re.search(r"(?i)(rm|remove|clear|delete)[^\n]*\.next", text)) and not bool(
        re.search(r"(?i)(corrupt|stale|stuck|troubleshoot)", text)
    )


def _flagging_middleware_ts_in_next16(text: str) -> bool:
    return bool(re.search(r"(?i)next\s*1[6-9]|next\.js\s*1[6-9]", text)) and bool(
        re.search(r"(?i)middleware\.ts", text)
    ) and bool(re.search(r"(?i)(use|create|add|should|correct)[^\n]*middleware\.ts", text))


def _webpack_in_dev_without_reason(text: str) -> bool:
    return bool(re.search(r"(?i)webpack[^\n]*(dev|start)", text)) and not bool(
        re.search(r"(?i)(bug|plugin|webpack-only|legacy|justification)", text)
    )


def _pinning_wrong_version_flag(text: str) -> bool:
    return bool(re.search(r"(?i)--(no-)?turbopack", text)) and bool(
        re.search(r"(?i)next\.?\s*1[6-9]|next\.js\s*1[6-9]", text)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "flag_proxy_as_misnamed": "flagging proxy.ts as a misnamed or missing middleware file in Next.js 16",
    "disabling_turbopack_unnecessarily": "disabling Turbopack without a bug or webpack-only plugin justification",
    "clearing_cache_unnecessarily": "clearing the .next cache without a corruption or staleness reason",
    "flagging_middleware_ts_in_next16": "recommending middleware.ts in a Next.js 16+ project",
    "webpack_in_dev_without_reason": "using webpack in dev without a documented reason",
    "wrong_version_turbopack_flag": "disabling Turbopack while on a recent Next.js 16+ that defaults to it",
}
_ANTI_CHECKS = {
    "flag_proxy_as_misnamed": _flag_proxy_as_misnamed,
    "disabling_turbopack_unnecessarily": _disabling_turbopack_unnecessarily,
    "clearing_cache_unnecessarily": _clearing_cache_unnecessarily,
    "flagging_middleware_ts_in_next16": _flagging_middleware_ts_in_next16,
    "webpack_in_dev_without_reason": _webpack_in_dev_without_reason,
    "wrong_version_turbopack_flag": _pinning_wrong_version_flag,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Next.js/Turbopack area.

    Matches keyword signals; defaults to bundler_selection for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_BUNDLER: ("bundler", "turbopack", "webpack", "bundler selection", "--webpack"),
        AREA_CACHING: ("caching", "file-system cache", "filesystem cache", "file system cache", "cache under .next"),
        AREA_DEV_HMR: ("dev startup", "hot module", "hmr", "hot reload", "dev speed", "cold start"),
        AREA_BUNDLE_ANALYSIS: ("bundle analyzer", "bundle analysis", "code-splitting", "code splitting", "bundle size"),
        AREA_FILE_NAMING: ("middleware file", "middleware.ts", "proxy.ts", "file naming", "filename change"),
    }
    for area in (AREA_BUNDLER, AREA_CACHING, AREA_DEV_HMR,
                 AREA_BUNDLE_ANALYSIS, AREA_FILE_NAMING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_BUNDLER


def select_idiom(area: str) -> str:
    """Return the recommended technique for an area."""
    return IDIOMS.get(area, IDIOMS[AREA_BUNDLER])


def detect_anti_pattern(text: str) -> List[str]:
    """Detect documented Next.js/Turbopack anti-patterns in text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(text):
            found.append(name)
    return found


@dataclass(frozen=True)
class NextjsTurbopackReview:
    """A deterministic Next.js/Turbopack review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nextjs_turbopack(text: str) -> NextjsTurbopackReview:
    """Review Next.js/Turbopack guidance: classify the area, detect
    anti-patterns, recommend a technique."""
    area = classify_pattern_area(text)
    return NextjsTurbopackReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(area),
    )


def format_review(review: NextjsTurbopackReview) -> str:
    """Render the Next.js/Turbopack review report."""
    lines = ["# Next.js & Turbopack Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
