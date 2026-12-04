"""Deterministic pattern rules for the token-card skill (S648).

Adopts the token-card ECC skill: rendering a token-usage stat card from
local coding-agent session logs and committing it into the repository as
a file, with a deliberately pinned tool version and a dry-run preview.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_RENDER", "AREA_PIN", "AREA_CONFIG", "AREA_DRYRUN",
    "AREA_REPORT", "AREA_PRIVACY",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TokenCardReview", "review_token_card_code", "format_review",
"token_card_patterns_card_render_decision", "token_card_patterns_pinned_version_decision", "token_card_patterns_configure_step_decision", "token_card_patterns_dry_run_preview_decision", "token_card_patterns_report_offer_decision", "token_card_patterns_privacy_boundary_decision", "token_card_patterns_anti_unpinned_latest_decision", "token_card_patterns_anti_download_without_confirm_decision", "token_card_patterns_anti_dry_run_writes_config_decision", "token_card_patterns_anti_placeholder_in_flags_decision", "token_card_patterns_anti_readme_edited_unasked_decision", "token_card_patterns_anti_publish_without_optin_decision", ]

AREA_RENDER = "card_render"
AREA_PIN = "pinned_version"
AREA_CONFIG = "configure_step"
AREA_DRYRUN = "dry_run_preview"
AREA_REPORT = "report_offer"
AREA_PRIVACY = "privacy_boundary"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RENDER: "Card render: produce an SVG card with tokens, cost, streak, and the per-agent split",
    AREA_PIN: "Pinned version: pin the tool to an exact version and raise the pin knowingly",
    AREA_CONFIG: "Configure step: run init to detect agents and record the config unless this is a dry run",
    AREA_DRYRUN: "Dry-run preview: print what would be written and touch nothing on disk",
    AREA_REPORT: "Report and offer: print the figures and the path, and offer the README snippet",
    AREA_PRIVACY: "Privacy boundary: the tool reads local logs locally and transmits nothing to any server",
}

IDIOMS: Dict[str, str] = {
    AREA_RENDER: "Render the SVG card with tokens, cost, streak, and the per-agent split",
    AREA_PIN: "Pin the tool to an exact version and raise the pin knowingly",
    AREA_CONFIG: "Run init to detect agents and record the config unless this is a dry run",
    AREA_DRYRUN: "Preview with dry-run, printing what would be written and touching nothing",
    AREA_REPORT: "Report the figures and path, and offer the README snippet only when asked",
    AREA_PRIVACY: "Keep reads local: the tool reads session logs locally and transmits nothing",
}


def _unpinned_latest(code: str) -> bool:
    return bool(re.search(r"(?i)(version|pin|latest)", code)) and bool(
        re.search(r"(?i)(latest.*used.*instead.*of.*pin|unpinned.*version.*used|latest.*resolved.*without.*pin)", code)
    ) and not bool(re.search(r"(?i)(pinned.*version|exact.*version.*pinned)", code))


def _download_without_confirm(code: str) -> bool:
    return bool(re.search(r"(?i)(download|npx|first.?run)", code)) and bool(
        re.search(r"(?i)(download.*without.*confirmation|first.*download.*without.*asking|npx.*without.*confirm)", code)
    ) and not bool(re.search(r"(?i)(confirm.*before.*download|explicit.*confirmation)", code))


def _dry_run_writes_config(code: str) -> bool:
    return bool(re.search(r"(?i)(dry.?run|config)", code)) and bool(
        re.search(r"(?i)(dry.?run.*writes.*config|dry.?run.*creates.*config|preview.*writes.*config)", code)
    ) and not bool(re.search(r"(?i)(dry.?run.*skips.*config|dry.?run.*touches.*nothing)", code))


def _placeholder_in_flags(code: str) -> bool:
    return bool(re.search(r"(?i)(flag|placeholder|argument)", code)) and bool(
        re.search(r"(?i)(placeholder.*in.*flags|bracketed.*placeholder.*passed|placeholder.*reaches.*cli)", code)
    ) and not bool(re.search(r"(?i)(only.*requested.*flags|flag.*spelled.*exactly)", code))


def _readme_edited_unasked(code: str) -> bool:
    return bool(re.search(r"(?i)(readme|edit)", code)) and bool(
        re.search(r"(?i)(readme.*edited.*without.*being.*asked|readme.*modified.*unasked|edit.*without.*request)", code)
    ) and not bool(re.search(r"(?i)(offer.*to.*add|only.*when.*asked)", code))


def _publish_without_optin(code: str) -> bool:
    return bool(re.search(r"(?i)(publish|leaderboard|opt.?in)", code)) and bool(
        re.search(r"(?i)(publish.*without.*opt.?in|publish.*without.*explicit.*request|leaderboard.*posted.*unasked)", code)
    ) and not bool(re.search(r"(?i)(publish.*only.*when.*asked|explicit.*opt.?in)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unpinned_latest": "The tool runs at @latest instead of a deliberately pinned exact version",
    "download_without_confirm": "The first remote download runs without explicit user confirmation",
    "dry_run_writes_config": "A dry-run preview writes the config file instead of touching nothing",
    "placeholder_in_flags": "A placeholder is copied into the command flags instead of spelling them exactly",
    "readme_edited_unasked": "The README is edited without being asked",
    "publish_without_optin": "The card is published to the leaderboard without explicit opt-in",
}

_ANTI_CHECKS = {
    "unpinned_latest": _unpinned_latest,
    "download_without_confirm": _download_without_confirm,
    "dry_run_writes_config": _dry_run_writes_config,
    "placeholder_in_flags": _placeholder_in_flags,
    "readme_edited_unasked": _readme_edited_unasked,
    "publish_without_optin": _publish_without_optin,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RENDER: ("render", "card", "svg", "figures"),
        AREA_PIN: ("pin", "version", "exact"),
        AREA_CONFIG: ("config", "init", "detect"),
        AREA_DRYRUN: ("dry.run", "preview"),
        AREA_REPORT: ("report", "offer", "readme"),
        AREA_PRIVACY: ("privacy", "local", "transmit", "logs"),
    }
    for area in (AREA_RENDER, AREA_PIN, AREA_CONFIG, AREA_DRYRUN,
                 AREA_REPORT, AREA_PRIVACY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RENDER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RENDER])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def token_card_patterns_card_render_decision(ok: bool) -> dict:
    """Decide the card_render decision.

    Grounded in the token_card_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"card_render": bool, "reason": str}``.
    """
    if ok:
        return {"card_render": True, "reason": "Render the SVG card with tokens, cost, streak, and the per-agent split"}
    return {"card_render": False, "reason": "the card_render idiom is not satisfied"}
def token_card_patterns_pinned_version_decision(ok: bool) -> dict:
    """Decide the pinned_version decision.

    Grounded in the token_card_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pinned_version": bool, "reason": str}``.
    """
    if ok:
        return {"pinned_version": True, "reason": "Pin the tool to an exact version and raise the pin knowingly"}
    return {"pinned_version": False, "reason": "the pinned_version idiom is not satisfied"}
def token_card_patterns_configure_step_decision(ok: bool) -> dict:
    """Decide the configure_step decision.

    Grounded in the token_card_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"configure_step": bool, "reason": str}``.
    """
    if ok:
        return {"configure_step": True, "reason": "Run init to detect agents and record the config unless this is a dry run"}
    return {"configure_step": False, "reason": "the configure_step idiom is not satisfied"}
def token_card_patterns_dry_run_preview_decision(ok: bool) -> dict:
    """Decide the dry_run_preview decision.

    Grounded in the token_card_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dry_run_preview": bool, "reason": str}``.
    """
    if ok:
        return {"dry_run_preview": True, "reason": "Preview with dry-run, printing what would be written and touching nothing"}
    return {"dry_run_preview": False, "reason": "the dry_run_preview idiom is not satisfied"}
def token_card_patterns_report_offer_decision(ok: bool) -> dict:
    """Decide the report_offer decision.

    Grounded in the token_card_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"report_offer": bool, "reason": str}``.
    """
    if ok:
        return {"report_offer": True, "reason": "Report the figures and path, and offer the README snippet only when asked"}
    return {"report_offer": False, "reason": "the report_offer idiom is not satisfied"}
def token_card_patterns_privacy_boundary_decision(ok: bool) -> dict:
    """Decide the privacy_boundary decision.

    Grounded in the token_card_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"privacy_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"privacy_boundary": True, "reason": "Keep reads local: the tool reads session logs locally and transmits nothing"}
    return {"privacy_boundary": False, "reason": "the privacy_boundary idiom is not satisfied"}
def token_card_patterns_anti_unpinned_latest_decision(clean: bool) -> dict:
    """Decide the token_card_patterns anti-unpinned_latest decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The tool runs at @latest instead of a deliberately pinned exact version"}
    return {"clean": False, "reason": "anti-pattern present: The tool runs at @latest instead of a deliberately pinned exact version"}
def token_card_patterns_anti_download_without_confirm_decision(clean: bool) -> dict:
    """Decide the token_card_patterns anti-download_without_confirm decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The first remote download runs without explicit user confirmation"}
    return {"clean": False, "reason": "anti-pattern present: The first remote download runs without explicit user confirmation"}
def token_card_patterns_anti_dry_run_writes_config_decision(clean: bool) -> dict:
    """Decide the token_card_patterns anti-dry_run_writes_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A dry-run preview writes the config file instead of touching nothing"}
    return {"clean": False, "reason": "anti-pattern present: A dry-run preview writes the config file instead of touching nothing"}
def token_card_patterns_anti_placeholder_in_flags_decision(clean: bool) -> dict:
    """Decide the token_card_patterns anti-placeholder_in_flags decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A placeholder is copied into the command flags instead of spelling them exactly"}
    return {"clean": False, "reason": "anti-pattern present: A placeholder is copied into the command flags instead of spelling them exactly"}
def token_card_patterns_anti_readme_edited_unasked_decision(clean: bool) -> dict:
    """Decide the token_card_patterns anti-readme_edited_unasked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The README is edited without being asked"}
    return {"clean": False, "reason": "anti-pattern present: The README is edited without being asked"}
def token_card_patterns_anti_publish_without_optin_decision(clean: bool) -> dict:
    """Decide the token_card_patterns anti-publish_without_optin decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The card is published to the leaderboard without explicit opt-in"}
    return {"clean": False, "reason": "anti-pattern present: The card is published to the leaderboard without explicit opt-in"}


@dataclass(frozen=True)
class TokenCardReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_token_card_code(code: str) -> TokenCardReview:
    area = classify_pattern_area(code)
    return TokenCardReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: TokenCardReview) -> str:
    lines = [
        "# Token Card Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
