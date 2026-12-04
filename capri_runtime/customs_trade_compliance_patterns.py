"""Customs trade compliance patterns core (S580).

Deterministic, stdlib-only model of ECC's `customs-trade-compliance`
skill: HS/HTS tariff classification with GRI rules, entry documentation,
Incoterms 2020, FTA qualification and duty optimization, denied-party
screening, and penalty mitigation across US, EU, UK, and APAC
jurisdictions. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> compliance area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (guessing classification, skipping documentation,
  wrong incoterm, unclaimed FTA, unscreened party, no prior disclosure);
* ``CustomsTradeComplianceReview`` / ``review_customs_trade_compliance_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CLASSIFICATION", "AREA_DOCUMENTATION", "AREA_INCOTERMS",
    "AREA_DUTY_OPTIMIZATION", "AREA_SCREENING", "AREA_PENALTIES",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CustomsTradeComplianceReview", "review_customs_trade_compliance_code",
    "format_review",
"customs_trade_compliance_patterns_tariff_classification_decision", "customs_trade_compliance_patterns_entry_documentation_decision", "customs_trade_compliance_patterns_incoterms_decision", "customs_trade_compliance_patterns_duty_optimization_decision", "customs_trade_compliance_patterns_party_screening_decision", "customs_trade_compliance_patterns_penalty_mitigation_decision", "customs_trade_compliance_patterns_anti_guessing_classification_decision", "customs_trade_compliance_patterns_anti_skipping_documentation_decision", "customs_trade_compliance_patterns_anti_wrong_incoterm_decision", "customs_trade_compliance_patterns_anti_unclaimed_fta_decision", "customs_trade_compliance_patterns_anti_unscreened_party_decision", "customs_trade_compliance_patterns_anti_no_prior_disclosure_decision", ]

AREA_CLASSIFICATION = "tariff_classification"
AREA_DOCUMENTATION = "entry_documentation"
AREA_INCOTERMS = "incoterms"
AREA_DUTY_OPTIMIZATION = "duty_optimization"
AREA_SCREENING = "party_screening"
AREA_PENALTIES = "penalty_mitigation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CLASSIFICATION: "Classification: HS/HTS classification via GRI rules, heading analysis, binding rulings, and documented rationale",
    AREA_DOCUMENTATION: "Documentation: commercial invoices, packing lists, certificates of origin, ISF 10+2, and entry summaries",
    AREA_INCOTERMS: "Incoterms: transfer of cost, risk, and responsibility, with valuation implications per regime",
    AREA_DUTY_OPTIMIZATION: "Duty optimization: FTA qualification and RVC, FTZs, drawback, and preferential programs",
    AREA_SCREENING: "Screening: denied-party and restricted-entity screening before shipment with adjudication",
    AREA_PENALTIES: "Penalties: 19 USC 1592 penalty framework, prior disclosure, and record-keeping",
}

IDIOMS: Dict[str, str] = {
    AREA_CLASSIFICATION: "Apply GRI rules in strict order and document every classification decision",
    AREA_DOCUMENTATION: "Match entry documents to the 19 CFR 141.86 invoice elements and jurisdiction requirements",
    AREA_INCOTERMS: "Pick the Incoterm by risk and valuation consequence, not by habit",
    AREA_DUTY_OPTIMIZATION: "Claim preferential treatment only with valid rules of origin and RVC evidence",
    AREA_SCREENING: "Screen every transaction party before shipment and adjudicate every hit",
    AREA_PENALTIES: "Use prior disclosure before CBP initiates an investigation to cap penalty exposure",
}


def _guessing_classification(code: str) -> bool:
    return bool(re.search(r"(?i)(classif|tariff|hs|hts|gri)", code)) and bool(
        re.search(r"(?i)(classify.*from.*name.*only|guess.*classification|classify.*without.*specification)", code)
    ) and not bool(re.search(r"(?i)(gri.*applied|specification.*collected|gri.*rationale.*documented)", code))


def _skipping_documentation(code: str) -> bool:
    return bool(re.search(r"(?i)(invoice|entry|document|iSF)", code)) and bool(
        re.search(r"(?i)(skip.*document|missing.*invoice|no.*documentation|omit.*entry.*docs)", code)
    ) and not bool(re.search(r"(?i)(invoice.*elements.*included|documentation.*validated)", code))


def _wrong_incoterm(code: str) -> bool:
    return bool(re.search(r"(?i)(incoterm|fob|fca|ddp|dap)", code)) and bool(
        re.search(r"(?i)(fob.*container|wrong.*incoterm|incoterm.*misapplied|fob.*ocean)", code)
    ) and not bool(re.search(r"(?i)(fca.*preferred|incoterm.*correct.*for.*carriage)", code))


def _unclaimed_fta(code: str) -> bool:
    return bool(re.search(r"(?i)(fta|usmca|rceP|preferential|duty.*savings)", code)) and bool(
        re.search(r"(?i)(fta.*savings.*missed|no.*fta.*claim|preferential.*not.*claimed|unclaimed.*fta)", code)
    ) and not bool(re.search(r"(?i)(fta.*claim.*filed|preferential.*claim.*with.*evidence)", code))


def _unscreened_party(code: str) -> bool:
    return bool(re.search(r"(?i)(ship|screen|party|consignee)", code)) and bool(
        re.search(r"(?i)(ship.*without.*screen|no.*screening|party.*unscreened|screen.*skipped)", code)
    ) and not bool(re.search(r"(?i)(screening.*completed|all.*parties.*screened)", code))


def _no_prior_disclosure(code: str) -> bool:
    return bool(re.search(r"(?i)(penalty|disclosure|1592|audit)", code)) and bool(
        re.search(r"(?i)(penalty.*without.*prior.*disclosure|no.*prior.*disclosure|disclosure.*skipped)", code)
    ) and not bool(re.search(r"(?i)(prior.*disclosure.*filed|disclosure.*before.*investigation)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "guessing_classification": "Classifying goods from a product name alone without GRI analysis or technical specifications",
    "skipping_documentation": "Preparing entry or shipping without the required invoice, packing list, origin, or ISF documentation",
    "wrong_incoterm": "Applying FOB or an incorrect Incoterm for the carriage mode, breaking risk transfer and valuation",
    "unclaimed_fta": "Shipping eligible goods without claiming available FTA preferential treatment or duty savings",
    "unscreened_party": "Moving goods with transaction parties that were never screened against denied-party lists",
    "no_prior_disclosure": "Responding to penalty exposure without filing a prior disclosure before the investigation",
}

_ANTI_CHECKS = {
    "guessing_classification": _guessing_classification,
    "skipping_documentation": _skipping_documentation,
    "wrong_incoterm": _wrong_incoterm,
    "unclaimed_fta": _unclaimed_fta,
    "unscreened_party": _unscreened_party,
    "no_prior_disclosure": _no_prior_disclosure,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CLASSIFICATION: ("classif", "gri", "tariff", "hts", "hs code"),
        AREA_DOCUMENTATION: ("invoice", "document", "iSF", "entry summary", "packing list"),
        AREA_INCOTERMS: ("incoterm", "fob", "fca", "ddp", "dap", "cpt"),
        AREA_DUTY_OPTIMIZATION: ("fta", "usmca", "rceP", "drawback", "ftz", "duty", "preference"),
        AREA_SCREENING: ("screen", "denied", "sdn", "sanctions", "party"),
        AREA_PENALTIES: ("penalty", "disclosure", "audit", "1592", "record"),
    }
    for area in (AREA_CLASSIFICATION, AREA_DOCUMENTATION, AREA_INCOTERMS,
                 AREA_DUTY_OPTIMIZATION, AREA_SCREENING, AREA_PENALTIES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CLASSIFICATION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CLASSIFICATION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def customs_trade_compliance_patterns_tariff_classification_decision(ok: bool) -> dict:
    """Decide the tariff_classification decision.

    Grounded in the customs_trade_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tariff_classification": bool, "reason": str}``.
    """
    if ok:
        return {"tariff_classification": True, "reason": "Apply GRI rules in strict order and document every classification decision"}
    return {"tariff_classification": False, "reason": "the tariff_classification idiom is not satisfied"}
def customs_trade_compliance_patterns_entry_documentation_decision(ok: bool) -> dict:
    """Decide the entry_documentation decision.

    Grounded in the customs_trade_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"entry_documentation": bool, "reason": str}``.
    """
    if ok:
        return {"entry_documentation": True, "reason": "Match entry documents to the 19 CFR 141.86 invoice elements and jurisdiction requirements"}
    return {"entry_documentation": False, "reason": "the entry_documentation idiom is not satisfied"}
def customs_trade_compliance_patterns_incoterms_decision(ok: bool) -> dict:
    """Decide the incoterms decision.

    Grounded in the customs_trade_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"incoterms": bool, "reason": str}``.
    """
    if ok:
        return {"incoterms": True, "reason": "Pick the Incoterm by risk and valuation consequence, not by habit"}
    return {"incoterms": False, "reason": "the incoterms idiom is not satisfied"}
def customs_trade_compliance_patterns_duty_optimization_decision(ok: bool) -> dict:
    """Decide the duty_optimization decision.

    Grounded in the customs_trade_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"duty_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"duty_optimization": True, "reason": "Claim preferential treatment only with valid rules of origin and RVC evidence"}
    return {"duty_optimization": False, "reason": "the duty_optimization idiom is not satisfied"}
def customs_trade_compliance_patterns_party_screening_decision(ok: bool) -> dict:
    """Decide the party_screening decision.

    Grounded in the customs_trade_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"party_screening": bool, "reason": str}``.
    """
    if ok:
        return {"party_screening": True, "reason": "Screen every transaction party before shipment and adjudicate every hit"}
    return {"party_screening": False, "reason": "the party_screening idiom is not satisfied"}
def customs_trade_compliance_patterns_penalty_mitigation_decision(ok: bool) -> dict:
    """Decide the penalty_mitigation decision.

    Grounded in the customs_trade_compliance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"penalty_mitigation": bool, "reason": str}``.
    """
    if ok:
        return {"penalty_mitigation": True, "reason": "Use prior disclosure before CBP initiates an investigation to cap penalty exposure"}
    return {"penalty_mitigation": False, "reason": "the penalty_mitigation idiom is not satisfied"}
def customs_trade_compliance_patterns_anti_guessing_classification_decision(clean: bool) -> dict:
    """Decide the customs_trade_compliance_patterns anti-guessing_classification decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Classifying goods from a product name alone without GRI analysis or technical specifications"}
    return {"clean": False, "reason": "anti-pattern present: Classifying goods from a product name alone without GRI analysis or technical specifications"}
def customs_trade_compliance_patterns_anti_skipping_documentation_decision(clean: bool) -> dict:
    """Decide the customs_trade_compliance_patterns anti-skipping_documentation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Preparing entry or shipping without the required invoice, packing list, origin, or ISF documentation"}
    return {"clean": False, "reason": "anti-pattern present: Preparing entry or shipping without the required invoice, packing list, origin, or ISF documentation"}
def customs_trade_compliance_patterns_anti_wrong_incoterm_decision(clean: bool) -> dict:
    """Decide the customs_trade_compliance_patterns anti-wrong_incoterm decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying FOB or an incorrect Incoterm for the carriage mode, breaking risk transfer and valuation"}
    return {"clean": False, "reason": "anti-pattern present: Applying FOB or an incorrect Incoterm for the carriage mode, breaking risk transfer and valuation"}
def customs_trade_compliance_patterns_anti_unclaimed_fta_decision(clean: bool) -> dict:
    """Decide the customs_trade_compliance_patterns anti-unclaimed_fta decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Shipping eligible goods without claiming available FTA preferential treatment or duty savings"}
    return {"clean": False, "reason": "anti-pattern present: Shipping eligible goods without claiming available FTA preferential treatment or duty savings"}
def customs_trade_compliance_patterns_anti_unscreened_party_decision(clean: bool) -> dict:
    """Decide the customs_trade_compliance_patterns anti-unscreened_party decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Moving goods with transaction parties that were never screened against denied-party lists"}
    return {"clean": False, "reason": "anti-pattern present: Moving goods with transaction parties that were never screened against denied-party lists"}
def customs_trade_compliance_patterns_anti_no_prior_disclosure_decision(clean: bool) -> dict:
    """Decide the customs_trade_compliance_patterns anti-no_prior_disclosure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Responding to penalty exposure without filing a prior disclosure before the investigation"}
    return {"clean": False, "reason": "anti-pattern present: Responding to penalty exposure without filing a prior disclosure before the investigation"}


@dataclass(frozen=True)
class CustomsTradeComplianceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_customs_trade_compliance_code(code: str) -> CustomsTradeComplianceReview:
    area = classify_pattern_area(code)
    return CustomsTradeComplianceReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: CustomsTradeComplianceReview) -> str:
    lines = [
        "# Customs Trade Compliance Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
