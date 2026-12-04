"""Customer Billing Ops patterns core (S579).

Deterministic, stdlib-only model of ECC's `customer-billing-ops`
skill: operating customer billing workflows — subscriptions,
refunds, churn triage, billing-portal recovery, and plan analysis
using connected billing tools like Stripe. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> billing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (blind refund, issue not classified, PII exposed,
  portal skipped for custom code, product gap not called out,
  follow-up omitted);
* ``CustomerBillingOpsReview`` / ``review_customer_billing_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_IDENTITY", "AREA_CLASSIFY", "AREA_ACTION", "AREA_PORTAL", "AREA_GAPS", "AREA_HANDOFF",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CustomerBillingOpsReview", "review_customer_billing_ops_code", "format_review",
"customer_billing_ops_patterns_customer_identity_decision", "customer_billing_ops_patterns_issue_classification_decision", "customer_billing_ops_patterns_safest_action_decision", "customer_billing_ops_patterns_portal_first_decision", "customer_billing_ops_patterns_product_gaps_decision", "customer_billing_ops_patterns_operator_handoff_decision", "customer_billing_ops_patterns_anti_blind_refund_decision", "customer_billing_ops_patterns_anti_issue_not_classified_decision", "customer_billing_ops_patterns_anti_pii_exposed_decision", "customer_billing_ops_patterns_anti_portal_skipped_custom_decision", "customer_billing_ops_patterns_anti_product_gap_not_called_out_decision", "customer_billing_ops_patterns_anti_followup_omitted_decision", ]

AREA_IDENTITY = "customer_identity"
AREA_CLASSIFY = "issue_classification"
AREA_ACTION = "safest_action"
AREA_PORTAL = "portal_first"
AREA_GAPS = "product_gaps"
AREA_HANDOFF = "operator_handoff"

PATTERN_AREAS: Dict[str, str] = {
    AREA_IDENTITY: "Customer identity: resolve from email, customer/subscription/invoice ID cleanly",
    AREA_CLASSIFY: "Issue classification: duplicate, multi-seat, failed payment, missing controls, trust break",
    AREA_ACTION: "Safest action: restore self-serve first, then fix billing, then refund affected charge",
    AREA_PORTAL: "Portal first: prefer the hosted billing portal over custom account-management code",
    AREA_GAPS: "Product gaps: call out missing portal, visibility, or cancellation surfaces explicitly",
    AREA_HANDOFF: "Operator handoff: state, action, revenue impact, follow-up, backlog item",
}

IDIOMS: Dict[str, str] = {
    AREA_IDENTITY: "Resolve the customer from the strongest identifier available",
    AREA_CLASSIFY: "Classify the issue into a bucket before acting",
    AREA_ACTION: "Take the safest reversible action first",
    AREA_PORTAL: "Prefer the hosted billing portal over custom code",
    AREA_GAPS: "Call out operator-side product gaps explicitly",
    AREA_HANDOFF: "End with a complete operator handoff",
}


def _blind_refund(code: str) -> bool:
    return bool(re.search(r"(?i)(refund|action)", code)) and bool(
        re.search(r"(?i)(blind.*refund|refund.*without.*classification|refund.*first)", code)
    ) and not bool(re.search(r"(?i)(classify.*before.*refund|refund.*affected.*charge)", code))


def _issue_not_classified(code: str) -> bool:
    return bool(re.search(r"(?i)(issue|case|classify)", code)) and bool(
        re.search(r"(?i)(issue.*not.*classified|classification.*skipped|case.*bucket.*missing)", code)
    ) and not bool(re.search(r"(?i)(classified.*before.*action|case.*bucket.*set)", code))


def _pii_exposed(code: str) -> bool:
    return bool(re.search(r"(?i)(pii|secret|card|key)", code)) and bool(
        re.search(r"(?i)(pii.*exposed|card.*details.*exposed|secret.*key.*exposed)", code)
    ) and not bool(re.search(r"(?i)(pii.*redacted|no.*pii.*exposed|never.*expose)", code))


def _portal_skipped_custom(code: str) -> bool:
    return bool(re.search(r"(?i)(portal|custom|dashboard)", code)) and bool(
        re.search(r"(?i)(portal.*skipped.*for.*custom|custom.*code.*instead.*of.*portal|dashboard.*instead.*of.*portal)", code)
    ) and not bool(re.search(r"(?i)(portal.*preferred|portal.*used)", code))


def _product_gap_not_called_out(code: str) -> bool:
    return bool(re.search(r"(?i)(gap|portal|cancellation|missing)", code)) and bool(
        re.search(r"(?i)(product.*gap.*not.*called.?out|gap.*silent|missing.*surface.*ignored)", code)
    ) and not bool(re.search(r"(?i)(gap.*flagged.*and.*actioned|gap.*called.*out.*and.*documented)", code))


def _followup_omitted(code: str) -> bool:
    return bool(re.search(r"(?i)(follow.?up|handoff|message)", code)) and bool(
        re.search(r"(?i)(follow.?up.*omitted|no.*follow.?up.*message|handoff.*incomplete)", code)
    ) and not bool(re.search(r"(?i)(follow.?up.*sent|handoff.*complete)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "blind_refund": "Refunding blindly before classifying the issue",
    "issue_not_classified": "Acting on a billing case without classifying it first",
    "pii_exposed": "Exposing secret keys, full card details, or unnecessary customer PII",
    "portal_skipped_custom": "Building custom account-management code instead of using the billing portal",
    "product_gap_not_called_out": "Not calling out operator-side product gaps that caused the pain",
    "followup_omitted": "Omitting the customer follow-up from the operator handoff",
}
_ANTI_CHECKS = {
    "blind_refund": _blind_refund,
    "issue_not_classified": _issue_not_classified,
    "pii_exposed": _pii_exposed,
    "portal_skipped_custom": _portal_skipped_custom,
    "product_gap_not_called_out": _product_gap_not_called_out,
    "followup_omitted": _followup_omitted,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_IDENTITY: ("identity", "customer", "email", "identifier", "stripe"),
        AREA_CLASSIFY: ("classify", "classification", "issue", "case", "duplicate", "churn"),
        AREA_ACTION: ("action", "refund", "reversible", "restore"),
        AREA_PORTAL: ("portal", "self-serve", "cancellation", "hosted"),
        AREA_GAPS: ("gap", "product gap", "backlog"),
        AREA_HANDOFF: ("handoff", "follow-up", "follow up", "message"),
    }
    for area in (AREA_IDENTITY, AREA_CLASSIFY, AREA_ACTION, AREA_PORTAL, AREA_GAPS, AREA_HANDOFF):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_IDENTITY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_IDENTITY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def customer_billing_ops_patterns_customer_identity_decision(ok: bool) -> dict:
    """Decide the customer_identity decision.

    Grounded in the customer_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"customer_identity": bool, "reason": str}``.
    """
    if ok:
        return {"customer_identity": True, "reason": "Resolve the customer from the strongest identifier available"}
    return {"customer_identity": False, "reason": "the customer_identity idiom is not satisfied"}
def customer_billing_ops_patterns_issue_classification_decision(ok: bool) -> dict:
    """Decide the issue_classification decision.

    Grounded in the customer_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"issue_classification": bool, "reason": str}``.
    """
    if ok:
        return {"issue_classification": True, "reason": "Classify the issue into a bucket before acting"}
    return {"issue_classification": False, "reason": "the issue_classification idiom is not satisfied"}
def customer_billing_ops_patterns_safest_action_decision(ok: bool) -> dict:
    """Decide the safest_action decision.

    Grounded in the customer_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safest_action": bool, "reason": str}``.
    """
    if ok:
        return {"safest_action": True, "reason": "Take the safest reversible action first"}
    return {"safest_action": False, "reason": "the safest_action idiom is not satisfied"}
def customer_billing_ops_patterns_portal_first_decision(ok: bool) -> dict:
    """Decide the portal_first decision.

    Grounded in the customer_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"portal_first": bool, "reason": str}``.
    """
    if ok:
        return {"portal_first": True, "reason": "Prefer the hosted billing portal over custom code"}
    return {"portal_first": False, "reason": "the portal_first idiom is not satisfied"}
def customer_billing_ops_patterns_product_gaps_decision(ok: bool) -> dict:
    """Decide the product_gaps decision.

    Grounded in the customer_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"product_gaps": bool, "reason": str}``.
    """
    if ok:
        return {"product_gaps": True, "reason": "Call out operator-side product gaps explicitly"}
    return {"product_gaps": False, "reason": "the product_gaps idiom is not satisfied"}
def customer_billing_ops_patterns_operator_handoff_decision(ok: bool) -> dict:
    """Decide the operator_handoff decision.

    Grounded in the customer_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"operator_handoff": bool, "reason": str}``.
    """
    if ok:
        return {"operator_handoff": True, "reason": "End with a complete operator handoff"}
    return {"operator_handoff": False, "reason": "the operator_handoff idiom is not satisfied"}
def customer_billing_ops_patterns_anti_blind_refund_decision(clean: bool) -> dict:
    """Decide the customer_billing_ops_patterns anti-blind_refund decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Refunding blindly before classifying the issue"}
    return {"clean": False, "reason": "anti-pattern present: Refunding blindly before classifying the issue"}
def customer_billing_ops_patterns_anti_issue_not_classified_decision(clean: bool) -> dict:
    """Decide the customer_billing_ops_patterns anti-issue_not_classified decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Acting on a billing case without classifying it first"}
    return {"clean": False, "reason": "anti-pattern present: Acting on a billing case without classifying it first"}
def customer_billing_ops_patterns_anti_pii_exposed_decision(clean: bool) -> dict:
    """Decide the customer_billing_ops_patterns anti-pii_exposed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Exposing secret keys, full card details, or unnecessary customer PII"}
    return {"clean": False, "reason": "anti-pattern present: Exposing secret keys, full card details, or unnecessary customer PII"}
def customer_billing_ops_patterns_anti_portal_skipped_custom_decision(clean: bool) -> dict:
    """Decide the customer_billing_ops_patterns anti-portal_skipped_custom decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Building custom account-management code instead of using the billing portal"}
    return {"clean": False, "reason": "anti-pattern present: Building custom account-management code instead of using the billing portal"}
def customer_billing_ops_patterns_anti_product_gap_not_called_out_decision(clean: bool) -> dict:
    """Decide the customer_billing_ops_patterns anti-product_gap_not_called_out decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Not calling out operator-side product gaps that caused the pain"}
    return {"clean": False, "reason": "anti-pattern present: Not calling out operator-side product gaps that caused the pain"}
def customer_billing_ops_patterns_anti_followup_omitted_decision(clean: bool) -> dict:
    """Decide the customer_billing_ops_patterns anti-followup_omitted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the customer follow-up from the operator handoff"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the customer follow-up from the operator handoff"}


@dataclass(frozen=True)
class CustomerBillingOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_customer_billing_ops_code(code: str) -> CustomerBillingOpsReview:
    area = classify_pattern_area(code)
    return CustomerBillingOpsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CustomerBillingOpsReview) -> str:
    lines = ["# Customer Billing Ops Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
