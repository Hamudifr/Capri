"""Counterparty Channel Discipline patterns core (S577).

Deterministic, stdlib-only model of ECC's
`counterparty-channel-discipline` skill: per-channel strict prompts,
mention gating, silent observation, and a communication autonomy
policy for agents that sit in shared channels with external
counterparties. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> channel area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (trusted display name, unsolicited reply, internal
  context leaked, raw error interpolated, attachments authorize,
  autonomy without consent);
* ``CounterpartyChannelDisciplineReview`` /
  ``review_counterparty_channel_discipline_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_AUDIENCE", "AREA_MENTION", "AREA_OUTPUT", "AREA_AUTONOMY", "AREA_LEAKAGE", "AREA_FAILURE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CounterpartyChannelDisciplineReview", "review_counterparty_channel_discipline_code", "format_review",
]

AREA_AUDIENCE = "audience_classification"
AREA_MENTION = "mention_gating"
AREA_OUTPUT = "output_boundary"
AREA_AUTONOMY = "autonomy_policy"
AREA_LEAKAGE = "leakage_check"
AREA_FAILURE = "safe_failure"

PATTERN_AREAS: Dict[str, str] = {
    AREA_AUDIENCE: "Audience classification: external/unknown, trusted internal, muted or deferred",
    AREA_MENTION: "Mention gating: require_mention default, derive reply author, attachments never authorize",
    AREA_OUTPUT: "Output boundary: classify the decision, check before every send or stream fragment",
    AREA_AUTONOMY: "Autonomy policy: default auto after access, participation, and delivery authority",
    AREA_LEAKAGE: "Leakage check: block sends on suspected leaks, report to a verified internal surface",
    AREA_FAILURE: "Safe failure: state capability limits without raw error interpolation",
}

IDIOMS: Dict[str, str] = {
    AREA_AUDIENCE: "Resolve audience from adapter facts and policy, never from display names",
    AREA_MENTION: "Gate participation on an explicit current mention; attachments never authorize",
    AREA_OUTPUT: "Carry the decision through to the send boundary and re-check after formatting",
    AREA_AUTONOMY: "Scope autonomy to routine content after consent is established",
    AREA_LEAKAGE: "Block suspected leaks and report internally only",
    AREA_FAILURE: "Return safe failures in ordinary user terms",
}


def _trusted_display_name(code: str) -> bool:
    return bool(re.search(r"(?i)(trust|display|identity)", code)) and bool(
        re.search(r"(?i)(trust.*display.*name|elevate.*trust.*display.*name|trusted.*by.*name.*only)", code)
    ) and not bool(re.search(r"(?i)(adapter.*facts|authenticated.*identity|policy.*identity)", code))


def _unsolicited_reply(code: str) -> bool:
    return bool(re.search(r"(?i)(reply|send|unsolicited)", code)) and bool(
        re.search(r"(?i)(unsolicited.*reply|reply.*without.*mention|send.*without.*request)", code)
    ) and not bool(re.search(r"(?i)(require.*mention|gated.*by.*mention)", code))


def _internal_context_leaked(code: str) -> bool:
    return bool(re.search(r"(?i)(leak|internal|secret|trace)", code)) and bool(
        re.search(r"(?i)(internal.*context.*leaked|leak.*external.*send|trace.*sent.*external)", code)
    ) and not bool(re.search(r"(?i)(leak.*blocked|internal.*summarized|no.*leak)", code))


def _raw_error_interpolated(code: str) -> bool:
    return bool(re.search(r"(?i)(error|exception|interpol)", code)) and bool(
        re.search(r"(?i)(raw.*error.*interpolated|exception.*sent.*external|raw.*error.*sent)", code)
    ) and not bool(re.search(r"(?i)(safe.*failure|ordinary.*terms|no.*raw.*error)", code))


def _attachments_authorize(code: str) -> bool:
    return bool(re.search(r"(?i)(attachment|authorize)", code)) and bool(
        re.search(r"(?i)(attachment.*authorize|attachment.*alone.*authorizes|attachment.*grants)", code)
    ) and not bool(re.search(r"(?i)(attachments.*never.*authorize|attachment.*no.*authorization)", code))


def _autonomy_without_consent(code: str) -> bool:
    return bool(re.search(r"(?i)(autonomy|consent|send)", code)) and bool(
        re.search(r"(?i)(autonomy.*without.*consent|send.*permission.*from.*autonomy|unsolicited.*send.*autonomy)", code)
    ) and not bool(re.search(r"(?i)(consent.*before.*send|participation.*established)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "trusted_display_name": "Elevating trust from a conversation display name instead of adapter facts",
    "unsolicited_reply": "Replying or sending without an explicit current mention or request",
    "internal_context_leaked": "Leaking internal context, traces, or secrets into an external send",
    "raw_error_interpolated": "Interpolating raw exceptions or errors into external output",
    "attachments_authorize": "Treating an attachment as authorization for a group response",
    "autonomy_without_consent": "Granting send autonomy without participation consent",
}
_ANTI_CHECKS = {
    "trusted_display_name": _trusted_display_name,
    "unsolicited_reply": _unsolicited_reply,
    "internal_context_leaked": _internal_context_leaked,
    "raw_error_interpolated": _raw_error_interpolated,
    "attachments_authorize": _attachments_authorize,
    "autonomy_without_consent": _autonomy_without_consent,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_AUDIENCE: ("audience", "classification", "external", "trusted"),
        AREA_MENTION: ("mention", "gating", "participation", "consent"),
        AREA_OUTPUT: ("output", "boundary", "send", "delivery"),
        AREA_AUTONOMY: ("autonomy", "policy", "routine"),
        AREA_LEAKAGE: ("leak", "leakage", "confidential"),
        AREA_FAILURE: ("failure", "error", "safe failure", "limit"),
    }
    for area in (AREA_AUDIENCE, AREA_MENTION, AREA_OUTPUT, AREA_AUTONOMY, AREA_LEAKAGE, AREA_FAILURE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_AUDIENCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_AUDIENCE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class CounterpartyChannelDisciplineReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_counterparty_channel_discipline_code(code: str) -> CounterpartyChannelDisciplineReview:
    area = classify_pattern_area(code)
    return CounterpartyChannelDisciplineReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CounterpartyChannelDisciplineReview) -> str:
    lines = ["# Counterparty Channel Discipline Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
