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
]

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
