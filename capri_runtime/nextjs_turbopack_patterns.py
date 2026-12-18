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
"nextjs_turbopack_patterns_bundler_selection_decision", "nextjs_turbopack_patterns_file_system_caching_decision", "nextjs_turbopack_patterns_dev_startup_hmr_decision", "nextjs_turbopack_patterns_bundle_analysis_decision", "nextjs_turbopack_patterns_middleware_file_naming_decision", "nextjs_turbopack_patterns_anti_flag_proxy_as_misnamed_decision", "nextjs_turbopack_patterns_anti_disabling_turbopack_unnecessarily_decision", "nextjs_turbopack_patterns_anti_clearing_cache_unnecessarily_decision", "nextjs_turbopack_patterns_anti_flagging_middleware_ts_in_next16_decision", "nextjs_turbopack_patterns_anti_webpack_in_dev_without_reason_decision", "nextjs_turbopack_patterns_anti_wrong_version_turbopack_flag_decision", "nextjs_turbopack_patterns_area_classify_decision", ]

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


def nextjs_turbopack_patterns_bundler_selection_decision(ok: bool) -> dict:
    """Decide the bundler_selection decision.

    Grounded in the nextjs_turbopack_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bundler_selection": bool, "reason": str}``.
    """
    if ok:
        return {"bundler_selection": True, "reason": "Use Turbopack (the default) for day-to-day dev; webpack only on a Turbopack bug or webpack-only plugin"}
    return {"bundler_selection": False, "reason": "the bundler_selection idiom is not satisfied"}
def nextjs_turbopack_patterns_file_system_caching_decision(ok: bool) -> dict:
    """Decide the file_system_caching decision.

    Grounded in the nextjs_turbopack_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"file_system_caching": bool, "reason": str}``.
    """
    if ok:
        return {"file_system_caching": True, "reason": "Rely on file-system caching under .next; avoid clearing it unnecessarily"}
    return {"file_system_caching": False, "reason": "the file_system_caching idiom is not satisfied"}
def nextjs_turbopack_patterns_dev_startup_hmr_decision(ok: bool) -> dict:
    """Decide the dev_startup_hmr decision.

    Grounded in the nextjs_turbopack_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dev_startup_hmr": bool, "reason": str}``.
    """
    if ok:
        return {"dev_startup_hmr": True, "reason": "Stay on a recent Next.js 16.x for stable Turbopack startup and hot updates"}
    return {"dev_startup_hmr": False, "reason": "the dev_startup_hmr idiom is not satisfied"}
def nextjs_turbopack_patterns_bundle_analysis_decision(ok: bool) -> dict:
    """Decide the bundle_analysis decision.

    Grounded in the nextjs_turbopack_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bundle_analysis": bool, "reason": str}``.
    """
    if ok:
        return {"bundle_analysis": True, "reason": "Use the official Bundle Analyzer for your version to trim code-splitting and heavy deps"}
    return {"bundle_analysis": False, "reason": "the bundle_analysis idiom is not satisfied"}
def nextjs_turbopack_patterns_middleware_file_naming_decision(ok: bool) -> dict:
    """Decide the middleware_file_naming decision.

    Grounded in the nextjs_turbopack_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"middleware_file_naming": bool, "reason": str}``.
    """
    if ok:
        return {"middleware_file_naming": True, "reason": "Use proxy.ts on Next.js 16+ and middleware.ts pre-Next.js 16"}
    return {"middleware_file_naming": False, "reason": "the middleware_file_naming idiom is not satisfied"}
def nextjs_turbopack_patterns_anti_flag_proxy_as_misnamed_decision(clean: bool) -> dict:
    """Decide the nextjs_turbopack_patterns anti-flag_proxy_as_misnamed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: flagging proxy.ts as a misnamed or missing middleware file in Next.js 16"}
    return {"clean": False, "reason": "anti-pattern present: flagging proxy.ts as a misnamed or missing middleware file in Next.js 16"}
def nextjs_turbopack_patterns_anti_disabling_turbopack_unnecessarily_decision(clean: bool) -> dict:
    """Decide the nextjs_turbopack_patterns anti-disabling_turbopack_unnecessarily decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: disabling Turbopack without a bug or webpack-only plugin justification"}
    return {"clean": False, "reason": "anti-pattern present: disabling Turbopack without a bug or webpack-only plugin justification"}
def nextjs_turbopack_patterns_anti_clearing_cache_unnecessarily_decision(clean: bool) -> dict:
    """Decide the nextjs_turbopack_patterns anti-clearing_cache_unnecessarily decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: clearing the .next cache without a corruption or staleness reason"}
    return {"clean": False, "reason": "anti-pattern present: clearing the .next cache without a corruption or staleness reason"}
def nextjs_turbopack_patterns_anti_flagging_middleware_ts_in_next16_decision(clean: bool) -> dict:
    """Decide the nextjs_turbopack_patterns anti-flagging_middleware_ts_in_next16 decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: recommending middleware.ts in a Next.js 16+ project"}
    return {"clean": False, "reason": "anti-pattern present: recommending middleware.ts in a Next.js 16+ project"}
def nextjs_turbopack_patterns_anti_webpack_in_dev_without_reason_decision(clean: bool) -> dict:
    """Decide the nextjs_turbopack_patterns anti-webpack_in_dev_without_reason decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using webpack in dev without a documented reason"}
    return {"clean": False, "reason": "anti-pattern present: using webpack in dev without a documented reason"}
def nextjs_turbopack_patterns_anti_wrong_version_turbopack_flag_decision(clean: bool) -> dict:
    """Decide the nextjs_turbopack_patterns anti-wrong_version_turbopack_flag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: disabling Turbopack while on a recent Next.js 16+ that defaults to it"}
    return {"clean": False, "reason": "anti-pattern present: disabling Turbopack while on a recent Next.js 16+ that defaults to it"}
def nextjs_turbopack_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the nextjs_turbopack_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}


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
