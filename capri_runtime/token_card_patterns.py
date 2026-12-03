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
]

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
