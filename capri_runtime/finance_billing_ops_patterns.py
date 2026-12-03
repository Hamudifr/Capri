"""Finance billing ops patterns core (S593).

Deterministic, stdlib-only model of ECC's `finance-billing-ops` skill:
evidence-first revenue, pricing, refunds, team-billing, and
billing-model truth workflow. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> finance area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (stale snapshot, failed as revenue, marketing truth,
  no code truth, refund before classify, conflated impact);
* ``FinanceBillingOpsReview`` / ``review_finance_billing_ops_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_EVIDENCE", "AREA_SNAPSHOT", "AREA_INCIDENT", "AREA_TRUTH",
    "AREA_DECISION", "AREA_GAP",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FinanceBillingOpsReview", "review_finance_billing_ops_code",
    "format_review",
]

AREA_EVIDENCE = "evidence_freshness"
AREA_SNAPSHOT = "snapshot_normalization"
AREA_INCIDENT = "incident_classification"
AREA_TRUTH = "code_backed_truth"
AREA_DECISION = "decision_making"
AREA_GAP = "product_gap"

PATTERN_AREAS: Dict[str, str] = {
    AREA_EVIDENCE: "Evidence freshness: prefer live billing data or state the snapshot timestamp explicitly",
    AREA_SNAPSHOT: "Snapshot normalization: normalize paid sales, subscriptions, failures, refunds, disputes, duplicates",
    AREA_INCIDENT: "Incident classification: separate customer-specific incidents from broader product questions",
    AREA_TRUTH: "Code-backed truth: inspect checkout, pricing, entitlement, seat, and portal code paths",
    AREA_DECISION: "Decision making: end with a refund, preserve, convert, or no-op decision",
    AREA_GAP: "Product gap: report the exact follow-up item to build or fix",
}

IDIOMS: Dict[str, str] = {
    AREA_EVIDENCE: "Start from the freshest billing evidence and state the snapshot timestamp",
    AREA_SNAPSHOT: "Normalize revenue, subscriptions, and anomalies before diagnosing",
    AREA_INCIDENT: "Classify the customer incident before acting on it",
    AREA_TRUTH: "Verify product-truth claims against the code path, not marketing language",
    AREA_DECISION: "Separate customer impact from product truth, then decide",
    AREA_GAP: "End with the exact product or backlog gap to fix",
}


def _stale_snapshot(code: str) -> bool:
    return bool(re.search(r"(?i)(snapshot|revenue|data|timestamp)", code)) and bool(
        re.search(r"(?i)(stale.*snapshot|snapshot.*without.*timestamp|saved.*data.*stated.*as.*live)", code)
    ) and not bool(re.search(r"(?i)(snapshot.*timestamp.*stated|live.*data.*used)", code))


def _failed_as_revenue(code: str) -> bool:
    return bool(re.search(r"(?i)(failed|revenue|checkout|net)", code)) and bool(
        re.search(r"(?i)(failed.*attempts.*counted.*as.*revenue|failed.*conflated.*with.*revenue|failed.*counted.*as.*revenue|count.*failed.*as.*revenue)", code)
    ) and not bool(re.search(r"(?i)(failed.*attempts.*excluded|net.*revenue.*separated)", code))


def _marketing_truth(code: str) -> bool:
    return bool(re.search(r"(?i)(team.?billing|per.?seat|marketing|entitlement)", code)) and bool(
        re.search(r"(?i)(team.?billing.*inferred.*from.*marketing|per.?seat.*claimed.*without.*entitlement|marketing.*language.*as.*truth|infer.*team.?billing.*from.*marketing)", code)
    ) and not bool(re.search(r"(?i)(entitlement.*path.*verified|per.?seat.*enforced.*in.*code)", code))


def _no_code_truth(code: str) -> bool:
    return bool(re.search(r"(?i)(behavior|code|truth|checkout)", code)) and bool(
        re.search(r"(?i)(behavior.*claim.*without.*code.*inspection|no.*code.*backed.*truth|implementation.*truth.*skipped|claim.*behavior.*without.*code.*inspection)", code)
    ) and not bool(re.search(r"(?i)(code.*inspected|code.*backed.*claim)", code))


def _refund_before_classify(code: str) -> bool:
    return bool(re.search(r"(?i)(refund|classif|issue|diagnose)", code)) and bool(
        re.search(r"(?i)(refund.*before.*classif|jump.*to.*refund.*without.*classif|diagnosis.*skipped.*for.*refund)", code)
    ) and not bool(re.search(r"(?i)(issue.*classified.*before.*refund|classification.*first)", code))


def _conflated_impact(code: str) -> bool:
    return bool(re.search(r"(?i)(customer|impact|product|truth)", code)) and bool(
        re.search(r"(?i)(customer.*impact.*conflated.*with.*product.*truth|impact.*and.*truth.*not.*separated)", code)
    ) and not bool(re.search(r"(?i)(customer.*impact.*separated|impact.*and.*truth.*distinguished)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "stale_snapshot": "Presenting a saved snapshot as live data without a timestamp statement",
    "failed_as_revenue": "Counting failed checkout attempts as net revenue",
    "marketing_truth": "Inferring team or per-seat billing from marketing language without entitlement proof",
    "no_code_truth": "Claiming billing behavior without inspecting the code path",
    "refund_before_classify": "Refunding before classifying the customer issue",
    "conflated_impact": "Conflating customer impact with product truth in the conclusion",
}

_ANTI_CHECKS = {
    "stale_snapshot": _stale_snapshot,
    "failed_as_revenue": _failed_as_revenue,
    "marketing_truth": _marketing_truth,
    "no_code_truth": _no_code_truth,
    "refund_before_classify": _refund_before_classify,
    "conflated_impact": _conflated_impact,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_EVIDENCE: ("evidence", "fresh", "live", "timestamp"),
        AREA_SNAPSHOT: ("snapshot", "revenue", "subscription", "normalize", "anomaly"),
        AREA_INCIDENT: ("incident", "customer", "classify", "issue", "duplicate"),
        AREA_TRUTH: ("code", "truth", "implementation", "entitlement", "checkout", "seat"),
        AREA_DECISION: ("decision", "refund", "preserve", "convert", "no-op"),
        AREA_GAP: ("gap", "product", "backlog", "follow-up", "build"),
    }
    for area in (AREA_EVIDENCE, AREA_SNAPSHOT, AREA_INCIDENT,
                 AREA_TRUTH, AREA_DECISION, AREA_GAP):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_EVIDENCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_EVIDENCE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class FinanceBillingOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_finance_billing_ops_code(code: str) -> FinanceBillingOpsReview:
    area = classify_pattern_area(code)
    return FinanceBillingOpsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FinanceBillingOpsReview) -> str:
    lines = [
        "# Finance Billing Ops Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
