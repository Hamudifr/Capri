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
"finance_billing_ops_patterns_evidence_freshness_decision", "finance_billing_ops_patterns_snapshot_normalization_decision", "finance_billing_ops_patterns_incident_classification_decision", "finance_billing_ops_patterns_code_backed_truth_decision", "finance_billing_ops_patterns_decision_making_decision", "finance_billing_ops_patterns_product_gap_decision", "finance_billing_ops_patterns_anti_stale_snapshot_decision", "finance_billing_ops_patterns_anti_failed_as_revenue_decision", "finance_billing_ops_patterns_anti_marketing_truth_decision", "finance_billing_ops_patterns_anti_no_code_truth_decision", "finance_billing_ops_patterns_anti_refund_before_classify_decision", "finance_billing_ops_patterns_anti_conflated_impact_decision", ]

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


def finance_billing_ops_patterns_evidence_freshness_decision(ok: bool) -> dict:
    """Decide the evidence_freshness decision.

    Grounded in the finance_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence_freshness": bool, "reason": str}``.
    """
    if ok:
        return {"evidence_freshness": True, "reason": "Start from the freshest billing evidence and state the snapshot timestamp"}
    return {"evidence_freshness": False, "reason": "the evidence_freshness idiom is not satisfied"}
def finance_billing_ops_patterns_snapshot_normalization_decision(ok: bool) -> dict:
    """Decide the snapshot_normalization decision.

    Grounded in the finance_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"snapshot_normalization": bool, "reason": str}``.
    """
    if ok:
        return {"snapshot_normalization": True, "reason": "Normalize revenue, subscriptions, and anomalies before diagnosing"}
    return {"snapshot_normalization": False, "reason": "the snapshot_normalization idiom is not satisfied"}
def finance_billing_ops_patterns_incident_classification_decision(ok: bool) -> dict:
    """Decide the incident_classification decision.

    Grounded in the finance_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"incident_classification": bool, "reason": str}``.
    """
    if ok:
        return {"incident_classification": True, "reason": "Classify the customer incident before acting on it"}
    return {"incident_classification": False, "reason": "the incident_classification idiom is not satisfied"}
def finance_billing_ops_patterns_code_backed_truth_decision(ok: bool) -> dict:
    """Decide the code_backed_truth decision.

    Grounded in the finance_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"code_backed_truth": bool, "reason": str}``.
    """
    if ok:
        return {"code_backed_truth": True, "reason": "Verify product-truth claims against the code path, not marketing language"}
    return {"code_backed_truth": False, "reason": "the code_backed_truth idiom is not satisfied"}
def finance_billing_ops_patterns_decision_making_decision(ok: bool) -> dict:
    """Decide the decision_making decision.

    Grounded in the finance_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"decision_making": bool, "reason": str}``.
    """
    if ok:
        return {"decision_making": True, "reason": "Separate customer impact from product truth, then decide"}
    return {"decision_making": False, "reason": "the decision_making idiom is not satisfied"}
def finance_billing_ops_patterns_product_gap_decision(ok: bool) -> dict:
    """Decide the product_gap decision.

    Grounded in the finance_billing_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"product_gap": bool, "reason": str}``.
    """
    if ok:
        return {"product_gap": True, "reason": "End with the exact product or backlog gap to fix"}
    return {"product_gap": False, "reason": "the product_gap idiom is not satisfied"}
def finance_billing_ops_patterns_anti_stale_snapshot_decision(clean: bool) -> dict:
    """Decide the finance_billing_ops_patterns anti-stale_snapshot decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Presenting a saved snapshot as live data without a timestamp statement"}
    return {"clean": False, "reason": "anti-pattern present: Presenting a saved snapshot as live data without a timestamp statement"}
def finance_billing_ops_patterns_anti_failed_as_revenue_decision(clean: bool) -> dict:
    """Decide the finance_billing_ops_patterns anti-failed_as_revenue decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Counting failed checkout attempts as net revenue"}
    return {"clean": False, "reason": "anti-pattern present: Counting failed checkout attempts as net revenue"}
def finance_billing_ops_patterns_anti_marketing_truth_decision(clean: bool) -> dict:
    """Decide the finance_billing_ops_patterns anti-marketing_truth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inferring team or per-seat billing from marketing language without entitlement proof"}
    return {"clean": False, "reason": "anti-pattern present: Inferring team or per-seat billing from marketing language without entitlement proof"}
def finance_billing_ops_patterns_anti_no_code_truth_decision(clean: bool) -> dict:
    """Decide the finance_billing_ops_patterns anti-no_code_truth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming billing behavior without inspecting the code path"}
    return {"clean": False, "reason": "anti-pattern present: Claiming billing behavior without inspecting the code path"}
def finance_billing_ops_patterns_anti_refund_before_classify_decision(clean: bool) -> dict:
    """Decide the finance_billing_ops_patterns anti-refund_before_classify decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Refunding before classifying the customer issue"}
    return {"clean": False, "reason": "anti-pattern present: Refunding before classifying the customer issue"}
def finance_billing_ops_patterns_anti_conflated_impact_decision(clean: bool) -> dict:
    """Decide the finance_billing_ops_patterns anti-conflated_impact decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Conflating customer impact with product truth in the conclusion"}
    return {"clean": False, "reason": "anti-pattern present: Conflating customer impact with product truth in the conclusion"}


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
