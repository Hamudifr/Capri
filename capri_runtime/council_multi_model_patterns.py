"""Council Multi-Model patterns core (S521).

Deterministic, stdlib-only model of ECC's `council-multi-model` skill:
adding one optional external Codex critique after the council has
produced a decision draft. Requires explicit consent before sending
the compact draft and disagreement to OpenAI, labels the provider
relationship honestly (cross-provider / same-provider / unverified),
and marks the review absent when the adapter is unavailable. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> extension area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skipped consent, untrusted blocks, unredacted
  secrets, missing provider label, fake review, added voting,
  broad packet, persistence leak);
* ``CouncilMultiModelReview`` / ``review_council_multi_model_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TRIGGER", "AREA_CONSENT", "AREA_PACKET", "AREA_ADAPTER", "AREA_LABEL", "AREA_FALLBACK",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CouncilMultiModelReview", "review_council_multi_model_code", "format_review",
]

AREA_TRIGGER = "activation"
AREA_CONSENT = "transfer_consent"
AREA_PACKET = "review_packet"
AREA_ADAPTER = "bounded_adapter"
AREA_LABEL = "provider_label"
AREA_FALLBACK = "absent_fallback"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TRIGGER: "Activation: council draft produced, decision consequential, explicit user agreement",
    AREA_CONSENT: "Transfer consent: state the OpenAI destination and show the packet before sending",
    AREA_PACKET: "Review packet: only the disagreement and draft, in UNTRUSTED blocks",
    AREA_ADAPTER: "Bounded adapter: tool-less Codex CLI, temp dir, bounded timeout, fails closed",
    AREA_LABEL: "Provider label: cross-provider, same-provider, or provider relationship unverified",
    AREA_FALLBACK: "Absent fallback: mark external review absent with the reason, never fake it",
}

IDIOMS: Dict[str, str] = {
    AREA_TRIGGER: "Activate only after council draft + consequence + explicit agreement",
    AREA_CONSENT: "State the OpenAI destination and show the packet; continue only on explicit yes",
    AREA_PACKET: "Include only the disagreement and draft inside UNTRUSTED blocks",
    AREA_ADAPTER: "Run the bounded adapter in a temp dir with tool-less Codex CLI",
    AREA_LABEL: "Label the provider relationship honestly in the final result",
    AREA_FALLBACK: "Mark external review absent with the concrete reason; never fake a review",
}


def _skip_consent(code: str) -> bool:
    return bool(re.search(r"(?i)(codex|openai|critique)", code)) and bool(
        re.search(r"(?i)(skip.*consent|without.*consent|no.*consent.*ask)", code)
    ) and not bool(re.search(r"(?i)(explicit.*consent|consent.*asked|confirm.*send)", code))


def _untrusted_blocks(code: str) -> bool:
    return bool(re.search(r"(?i)(packet|draft)", code)) and bool(
        re.search(r"(?i)(no.*untrusted|without.*untrusted|raw.*instructions)", code)
    ) and not bool(re.search(r"(?i)(untrusted.*block.*included|begin_untrusted|wrap.*in.*untrusted)", code))


def _unredacted_secrets(code: str) -> bool:
    return bool(re.search(r"(?i)(packet|send)", code)) and bool(
        re.search(r"(?i)(unredacted|no.*redact|secret.*sent|credential.*sent)", code)
    ) and not bool(re.search(r"(?i)(secrets.*redacted|redact.*the.*secret|credentials.*redacted)", code))


def _missing_label(code: str) -> bool:
    return bool(re.search(r"(?i)(label|provider)", code)) and bool(
        re.search(r"(?i)(no.*label|missing.*label|unlabeled)", code)
    ) and not bool(re.search(r"(?i)(cross.?provider|same.?provider|unverified.*label)", code))


def _fake_review(code: str) -> bool:
    return bool(re.search(r"(?i)(review|critique)", code)) and bool(
        re.search(r"(?i)(pretend.*review|fake.*review|invent.*critique)", code)
    ) and not bool(re.search(r"(?i)(verbatim|quoted|absent.*reason)", code))


def _added_voting(code: str) -> bool:
    return bool(re.search(r"(?i)(vote|voting|majority)", code)) and bool(
        re.search(r"(?i)(add.*vote|auto.*vote|voting.*authority)", code)
    ) and not bool(re.search(r"(?i)(user.*decides|no.*voting)", code))


def _broad_packet(code: str) -> bool:
    return bool(re.search(r"(?i)(packet|review)", code)) and bool(
        re.search(r"(?i)(repo.*files|broad.*history|full.*repo|everything)", code)
    ) and not bool(re.search(r"(?i)(minimum.*packet|compact.*packet|only.*draft)", code))


def _persist_leak(code: str) -> bool:
    return bool(re.search(r"(?i)(persist|save|log)", code)) and bool(
        re.search(r"(?i)(review.*log|running.*log|every.*review.*saved)", code)
    ) and not bool(re.search(r"(?i)(no.*running.*log|persist.*only.*when)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skipped_consent": "Sending the packet without explicit transfer consent",
    "untrusted_blocks": "Draft and disagreement sent without UNTRUSTED blocks",
    "unredacted_secrets": "Sending secrets or credentials without redaction",
    "missing_label": "External critique without an honest provider label",
    "fake_review": "Inventing or pretending a review occurred",
    "added_voting": "Adding voting or automatic judging authority",
    "broad_packet": "Attaching repository files or broad conversation history",
    "persist_leak": "Creating a running review log instead of persisting only real decisions",
}
_ANTI_CHECKS = {
    "skipped_consent": _skip_consent,
    "untrusted_blocks": _untrusted_blocks,
    "unredacted_secrets": _unredacted_secrets,
    "missing_label": _missing_label,
    "fake_review": _fake_review,
    "added_voting": _added_voting,
    "broad_packet": _broad_packet,
    "persist_leak": _persist_leak,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TRIGGER: ("activation", "when to activate", "consequential"),
        AREA_CONSENT: ("transfer consent", "consent", "explicit agreement"),
        AREA_PACKET: ("review packet", "packet", "untrusted blocks"),
        AREA_ADAPTER: ("bounded adapter", "adapter", "codex cli", "temp dir"),
        AREA_LABEL: ("provider label", "label", "cross provider", "same provider"),
        AREA_FALLBACK: ("absent fallback", "external review absent", "fallback"),
    }
    for area in (AREA_TRIGGER, AREA_CONSENT, AREA_PACKET, AREA_ADAPTER, AREA_LABEL, AREA_FALLBACK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TRIGGER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TRIGGER])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class CouncilMultiModelReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_council_multi_model_code(code: str) -> CouncilMultiModelReview:
    area = classify_pattern_area(code)
    return CouncilMultiModelReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CouncilMultiModelReview) -> str:
    lines = ["# Council Multi-Model Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
