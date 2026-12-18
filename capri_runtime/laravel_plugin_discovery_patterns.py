"""Deterministic pattern rules for the laravel-plugin-discovery skill (S612).

Adopts the laravel-plugin-discovery ECC skill: finding, evaluating, and
choosing healthy Laravel packages via the LaraPlugins.io MCP server.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SEARCH", "AREA_EVALUATION", "AREA_COMPATIBILITY", "AREA_HEALTH",
    "AREA_VENDOR", "AREA_SELECTION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LaravelPluginDiscoveryReview", "review_laravel_plugin_discovery_code",
    "format_review",
"laravel_plugin_discovery_patterns_search_filters_decision", "laravel_plugin_discovery_patterns_package_evaluation_decision", "laravel_plugin_discovery_patterns_compatibility_check_decision", "laravel_plugin_discovery_patterns_health_assessment_decision", "laravel_plugin_discovery_patterns_vendor_review_decision", "laravel_plugin_discovery_patterns_selection_decision", "laravel_plugin_discovery_patterns_anti_health_unchecked_decision", "laravel_plugin_discovery_patterns_anti_compatibility_ignored_decision", "laravel_plugin_discovery_patterns_anti_vendor_risk_ignored_decision", "laravel_plugin_discovery_patterns_anti_stale_details_decision", "laravel_plugin_discovery_patterns_anti_generic_search_only_decision", "laravel_plugin_discovery_patterns_anti_details_skipped_decision", ]

AREA_SEARCH = "search_filters"
AREA_EVALUATION = "package_evaluation"
AREA_COMPATIBILITY = "compatibility_check"
AREA_HEALTH = "health_assessment"
AREA_VENDOR = "vendor_review"
AREA_SELECTION = "selection"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SEARCH: "Search filters: keyword, health score, vendor, and version filters on SearchPluginTool",
    AREA_EVALUATION: "Package evaluation: pull details and review metrics, readme, and version history",
    AREA_COMPATIBILITY: "Compatibility check: verify Laravel and PHP version support",
    AREA_HEALTH: "Health assessment: check the health score and last-updated indicators",
    AREA_VENDOR: "Vendor review: assess vendor reputation and risk indicators",
    AREA_SELECTION: "Selection: choose the package that best fits the feature with verified health",
}

IDIOMS: Dict[str, str] = {
    AREA_SEARCH: "Search with keyword and version filters instead of unfiltered browsing",
    AREA_EVALUATION: "Pull package details before recommending anything",
    AREA_COMPATIBILITY: "Verify Laravel and PHP compatibility against the project's versions",
    AREA_HEALTH: "Check the health score and last-updated date for every candidate",
    AREA_VENDOR: "Review vendor reputation and risk indicators before choosing",
    AREA_SELECTION: "Choose the healthy, compatible package that fits the feature",
}


def _health_unchecked(code: str) -> bool:
    return bool(re.search(r"(?i)(health|package|score)", code)) and bool(
        re.search(r"(?i)(health.*not.*checked|health.*score.*ignored|no.*health.*check)", code)
    ) and not bool(re.search(r"(?i)(health.*checked|health.*score.*reviewed)", code))


def _compatibility_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(compatib|laravel|php|version)", code)) and bool(
        re.search(r"(?i)(compatib.*ignored|version.*support.*not.*checked|compatib.*skipped)", code)
    ) and not bool(re.search(r"(?i)(compatib.*verified|version.*checked)", code))


def _vendor_risk_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(vendor|reputation|risk)", code)) and bool(
        re.search(r"(?i)(vendor.*risk.*ignored|reputation.*not.*reviewed|vendor.*skipped)", code)
    ) and not bool(re.search(r"(?i)(vendor.*reviewed|reputation.*checked)", code))


def _stale_details(code: str) -> bool:
    return bool(re.search(r"(?i)(detail|update|version)", code)) and bool(
        re.search(r"(?i)(stale.*detail|last.*update.*not.*checked|version.*history.*skipped)", code)
    ) and not bool(re.search(r"(?i)(detail.*fetched|update.*checked)", code))


def _generic_search_only(code: str) -> bool:
    return bool(re.search(r"(?i)(search|filter)", code)) and bool(
        re.search(r"(?i)(generic.*search.*only|no.*filters.*applied|unfiltered.*search.*only)", code)
    ) and not bool(re.search(r"(?i)(filters.*applied|health.*filter.*used)", code))


def _details_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(detail|evaluate|package)", code)) and bool(
        re.search(r"(?i)(details.*skipped|evaluate.*without.*details|package.*chose.*blind)", code)
    ) and not bool(re.search(r"(?i)(details.*reviewed|evaluated.*with.*details)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "health_unchecked": "Package health is not checked before choosing",
    "compatibility_ignored": "Laravel or PHP version compatibility is ignored",
    "vendor_risk_ignored": "Vendor reputation and risk indicators are not reviewed",
    "stale_details": "Package details, last-updated date, or version history are not checked",
    "generic_search_only": "Only an unfiltered generic search is used with no health or version filters",
    "details_skipped": "A package is chosen without pulling its details first",
}

_ANTI_CHECKS = {
    "health_unchecked": _health_unchecked,
    "compatibility_ignored": _compatibility_ignored,
    "vendor_risk_ignored": _vendor_risk_ignored,
    "stale_details": _stale_details,
    "generic_search_only": _generic_search_only,
    "details_skipped": _details_skipped,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SEARCH: ("search", "filter", "keyword"),
        AREA_EVALUATION: ("evaluate", "details", "metrics", "readme"),
        AREA_COMPATIBILITY: ("compatib", "laravel", "php", "version"),
        AREA_HEALTH: ("health", "score", "maintained"),
        AREA_VENDOR: ("vendor", "reputation", "risk"),
        AREA_SELECTION: ("choose", "select", "recommend", "pick"),
    }
    for area in (AREA_SEARCH, AREA_EVALUATION, AREA_COMPATIBILITY,
                 AREA_HEALTH, AREA_VENDOR, AREA_SELECTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SEARCH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SEARCH])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def laravel_plugin_discovery_patterns_search_filters_decision(ok: bool) -> dict:
    """Decide the search_filters decision.

    Grounded in the laravel_plugin_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"search_filters": bool, "reason": str}``.
    """
    if ok:
        return {"search_filters": True, "reason": "Search with keyword and version filters instead of unfiltered browsing"}
    return {"search_filters": False, "reason": "the search_filters idiom is not satisfied"}
def laravel_plugin_discovery_patterns_package_evaluation_decision(ok: bool) -> dict:
    """Decide the package_evaluation decision.

    Grounded in the laravel_plugin_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"package_evaluation": bool, "reason": str}``.
    """
    if ok:
        return {"package_evaluation": True, "reason": "Pull package details before recommending anything"}
    return {"package_evaluation": False, "reason": "the package_evaluation idiom is not satisfied"}
def laravel_plugin_discovery_patterns_compatibility_check_decision(ok: bool) -> dict:
    """Decide the compatibility_check decision.

    Grounded in the laravel_plugin_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compatibility_check": bool, "reason": str}``.
    """
    if ok:
        return {"compatibility_check": True, "reason": "Verify Laravel and PHP compatibility against the project's versions"}
    return {"compatibility_check": False, "reason": "the compatibility_check idiom is not satisfied"}
def laravel_plugin_discovery_patterns_health_assessment_decision(ok: bool) -> dict:
    """Decide the health_assessment decision.

    Grounded in the laravel_plugin_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"health_assessment": bool, "reason": str}``.
    """
    if ok:
        return {"health_assessment": True, "reason": "Check the health score and last-updated date for every candidate"}
    return {"health_assessment": False, "reason": "the health_assessment idiom is not satisfied"}
def laravel_plugin_discovery_patterns_vendor_review_decision(ok: bool) -> dict:
    """Decide the vendor_review decision.

    Grounded in the laravel_plugin_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"vendor_review": bool, "reason": str}``.
    """
    if ok:
        return {"vendor_review": True, "reason": "Review vendor reputation and risk indicators before choosing"}
    return {"vendor_review": False, "reason": "the vendor_review idiom is not satisfied"}
def laravel_plugin_discovery_patterns_selection_decision(ok: bool) -> dict:
    """Decide the selection decision.

    Grounded in the laravel_plugin_discovery_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"selection": bool, "reason": str}``.
    """
    if ok:
        return {"selection": True, "reason": "Choose the healthy, compatible package that fits the feature"}
    return {"selection": False, "reason": "the selection idiom is not satisfied"}
def laravel_plugin_discovery_patterns_anti_health_unchecked_decision(clean: bool) -> dict:
    """Decide the laravel_plugin_discovery_patterns anti-health_unchecked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Package health is not checked before choosing"}
    return {"clean": False, "reason": "anti-pattern present: Package health is not checked before choosing"}
def laravel_plugin_discovery_patterns_anti_compatibility_ignored_decision(clean: bool) -> dict:
    """Decide the laravel_plugin_discovery_patterns anti-compatibility_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Laravel or PHP version compatibility is ignored"}
    return {"clean": False, "reason": "anti-pattern present: Laravel or PHP version compatibility is ignored"}
def laravel_plugin_discovery_patterns_anti_vendor_risk_ignored_decision(clean: bool) -> dict:
    """Decide the laravel_plugin_discovery_patterns anti-vendor_risk_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Vendor reputation and risk indicators are not reviewed"}
    return {"clean": False, "reason": "anti-pattern present: Vendor reputation and risk indicators are not reviewed"}
def laravel_plugin_discovery_patterns_anti_stale_details_decision(clean: bool) -> dict:
    """Decide the laravel_plugin_discovery_patterns anti-stale_details decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Package details, last-updated date, or version history are not checked"}
    return {"clean": False, "reason": "anti-pattern present: Package details, last-updated date, or version history are not checked"}
def laravel_plugin_discovery_patterns_anti_generic_search_only_decision(clean: bool) -> dict:
    """Decide the laravel_plugin_discovery_patterns anti-generic_search_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Only an unfiltered generic search is used with no health or version filters"}
    return {"clean": False, "reason": "anti-pattern present: Only an unfiltered generic search is used with no health or version filters"}
def laravel_plugin_discovery_patterns_anti_details_skipped_decision(clean: bool) -> dict:
    """Decide the laravel_plugin_discovery_patterns anti-details_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A package is chosen without pulling its details first"}
    return {"clean": False, "reason": "anti-pattern present: A package is chosen without pulling its details first"}


@dataclass(frozen=True)
class LaravelPluginDiscoveryReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_laravel_plugin_discovery_code(code: str) -> LaravelPluginDiscoveryReview:
    area = classify_pattern_area(code)
    return LaravelPluginDiscoveryReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: LaravelPluginDiscoveryReview) -> str:
    lines = [
        "# Laravel Plugin Discovery Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
