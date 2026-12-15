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
"council_multi_model_patterns_activation_decision", "council_multi_model_patterns_transfer_consent_decision", "council_multi_model_patterns_review_packet_decision", "council_multi_model_patterns_bounded_adapter_decision", "council_multi_model_patterns_provider_label_decision", "council_multi_model_patterns_absent_fallback_decision", "council_multi_model_patterns_anti_skipped_consent_decision", "council_multi_model_patterns_anti_untrusted_blocks_decision", "council_multi_model_patterns_anti_unredacted_secrets_decision", "council_multi_model_patterns_anti_missing_label_decision", "council_multi_model_patterns_anti_fake_review_decision", "council_multi_model_patterns_anti_added_voting_decision", "council_multi_model_patterns_anti_broad_packet_decision", "council_multi_model_patterns_anti_persist_leak_decision", ]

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


def council_multi_model_patterns_activation_decision(ok: bool) -> dict:
    """Decide the activation decision.

    Grounded in the council_multi_model_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"activation": bool, "reason": str}``.
    """
    if ok:
        return {"activation": True, "reason": "Activate only after council draft + consequence + explicit agreement"}
    return {"activation": False, "reason": "the activation idiom is not satisfied"}
def council_multi_model_patterns_transfer_consent_decision(ok: bool) -> dict:
    """Decide the transfer_consent decision.

    Grounded in the council_multi_model_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transfer_consent": bool, "reason": str}``.
    """
    if ok:
        return {"transfer_consent": True, "reason": "State the OpenAI destination and show the packet; continue only on explicit yes"}
    return {"transfer_consent": False, "reason": "the transfer_consent idiom is not satisfied"}
def council_multi_model_patterns_review_packet_decision(ok: bool) -> dict:
    """Decide the review_packet decision.

    Grounded in the council_multi_model_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"review_packet": bool, "reason": str}``.
    """
    if ok:
        return {"review_packet": True, "reason": "Include only the disagreement and draft inside UNTRUSTED blocks"}
    return {"review_packet": False, "reason": "the review_packet idiom is not satisfied"}
def council_multi_model_patterns_bounded_adapter_decision(ok: bool) -> dict:
    """Decide the bounded_adapter decision.

    Grounded in the council_multi_model_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bounded_adapter": bool, "reason": str}``.
    """
    if ok:
        return {"bounded_adapter": True, "reason": "Run the bounded adapter in a temp dir with tool-less Codex CLI"}
    return {"bounded_adapter": False, "reason": "the bounded_adapter idiom is not satisfied"}
def council_multi_model_patterns_provider_label_decision(ok: bool) -> dict:
    """Decide the provider_label decision.

    Grounded in the council_multi_model_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"provider_label": bool, "reason": str}``.
    """
    if ok:
        return {"provider_label": True, "reason": "Label the provider relationship honestly in the final result"}
    return {"provider_label": False, "reason": "the provider_label idiom is not satisfied"}
def council_multi_model_patterns_absent_fallback_decision(ok: bool) -> dict:
    """Decide the absent_fallback decision.

    Grounded in the council_multi_model_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"absent_fallback": bool, "reason": str}``.
    """
    if ok:
        return {"absent_fallback": True, "reason": "Mark external review absent with the concrete reason; never fake a review"}
    return {"absent_fallback": False, "reason": "the absent_fallback idiom is not satisfied"}
def council_multi_model_patterns_anti_skipped_consent_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-skipped_consent decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sending the packet without explicit transfer consent"}
    return {"clean": False, "reason": "anti-pattern present: Sending the packet without explicit transfer consent"}
def council_multi_model_patterns_anti_untrusted_blocks_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-untrusted_blocks decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Draft and disagreement sent without UNTRUSTED blocks"}
    return {"clean": False, "reason": "anti-pattern present: Draft and disagreement sent without UNTRUSTED blocks"}
def council_multi_model_patterns_anti_unredacted_secrets_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-unredacted_secrets decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sending secrets or credentials without redaction"}
    return {"clean": False, "reason": "anti-pattern present: Sending secrets or credentials without redaction"}
def council_multi_model_patterns_anti_missing_label_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-missing_label decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: External critique without an honest provider label"}
    return {"clean": False, "reason": "anti-pattern present: External critique without an honest provider label"}
def council_multi_model_patterns_anti_fake_review_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-fake_review decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inventing or pretending a review occurred"}
    return {"clean": False, "reason": "anti-pattern present: Inventing or pretending a review occurred"}
def council_multi_model_patterns_anti_added_voting_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-added_voting decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Adding voting or automatic judging authority"}
    return {"clean": False, "reason": "anti-pattern present: Adding voting or automatic judging authority"}
def council_multi_model_patterns_anti_broad_packet_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-broad_packet decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Attaching repository files or broad conversation history"}
    return {"clean": False, "reason": "anti-pattern present: Attaching repository files or broad conversation history"}
def council_multi_model_patterns_anti_persist_leak_decision(clean: bool) -> dict:
    """Decide the council_multi_model_patterns anti-persist_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating a running review log instead of persisting only real decisions"}
    return {"clean": False, "reason": "anti-pattern present: Creating a running review log instead of persisting only real decisions"}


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
