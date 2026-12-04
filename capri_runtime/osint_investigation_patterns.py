"""Deterministic pattern rules for the osint-investigation skill (S627).

Adopts the osint-investigation ECC skill: sparse-clue OSINT methodology —
extract overlooked leads, separate originals from hypotheses, run the
cheapest decisive test, verify lineage and fidelity, and stop with the
best provisional answer.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_QUESTION", "AREA_ORIGINALS", "AREA_TEST", "AREA_STRATEGY",
    "AREA_LINEAGE", "AREA_CONVERGE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OsintInvestigationReview", "review_osint_investigation_code",
    "format_review",
"osint_investigation_patterns_question_definition_decision", "osint_investigation_patterns_originals_vs_hypotheses_decision", "osint_investigation_patterns_decisive_test_decision", "osint_investigation_patterns_strategy_change_decision", "osint_investigation_patterns_lineage_verification_decision", "osint_investigation_patterns_convergence_stop_decision", "osint_investigation_patterns_anti_theory_from_first_clue_decision", "osint_investigation_patterns_anti_mirror_counting_decision", "osint_investigation_patterns_anti_repeated_searches_decision", "osint_investigation_patterns_anti_tool_success_as_proof_decision", "osint_investigation_patterns_anti_confidence_spillover_decision", "osint_investigation_patterns_anti_hidden_contradictions_decision", ]

AREA_QUESTION = "question_definition"
AREA_ORIGINALS = "originals_vs_hypotheses"
AREA_TEST = "decisive_test"
AREA_STRATEGY = "strategy_change"
AREA_LINEAGE = "lineage_verification"
AREA_CONVERGE = "convergence_stop"

PATTERN_AREAS: Dict[str, str] = {
    AREA_QUESTION: "Question definition: record the exact question, scope, permitted actions, and stop condition",
    AREA_ORIGINALS: "Originals vs hypotheses: keep a primary-evidence queue and a hypothesis ledger",
    AREA_TEST: "Decisive test: execute the cheapest feasible falsifier of the leading explanation",
    AREA_STRATEGY: "Strategy change: change representation, source environment, or method when evidence stalls",
    AREA_LINEAGE: "Lineage verification: retain evidence IDs, dates, publishers, and contradictions",
    AREA_CONVERGE: "Convergence and stop: converge, reopen, or stop with the best provisional answer",
}

IDIOMS: Dict[str, str] = {
    AREA_QUESTION: "Record the exact question, scope, and stop condition before acting",
    AREA_ORIGINALS: "Keep originals and hypotheses in separate records at all times",
    AREA_TEST: "Execute the cheapest decisive falsifier before deepening the leading explanation",
    AREA_STRATEGY: "Change strategy when successive actions leave evidence unchanged",
    AREA_LINEAGE: "Track evidence lineage, dates, and contradictions for every material finding",
    AREA_CONVERGE: "Converge or stop with the best provisional answer and its unresolved items",
}


def _theory_from_first_clue(code: str) -> bool:
    return bool(re.search(r"(?i)(clue|theory|lead)", code)) and bool(
        re.search(r"(?i)(theory.*around.*first.*clue|first.*distinctive.*name.*as.*anchor|lead.*as.*fact.*without.*test)", code)
    ) and not bool(re.search(r"(?i)(clue.*tested|falsifier.*run)", code))


def _mirror_counting(code: str) -> bool:
    return bool(re.search(r"(?i)(mirror|repost|wrapper|corroboration)", code)) and bool(
        re.search(r"(?i)(mirror.*counted.*as.*corroboration|reposts.*as.*independent.*support|wrappers.*counted)", code)
    ) and not bool(re.search(r"(?i)(independent.*mechanisms|lineage.*separated)", code))


def _repeated_searches(code: str) -> bool:
    return bool(re.search(r"(?i)(search|query|repeat)", code)) and bool(
        re.search(r"(?i)(repeat.*searches.*without.*change|searches.*without.*new.*evidence|rewording.*as.*progress)", code)
    ) and not bool(re.search(r"(?i)(evidence.*changed|strategy.*changed)", code))


def _tool_success_as_proof(code: str) -> bool:
    return bool(re.search(r"(?i)(tool|score|success)", code)) and bool(
        re.search(r"(?i)(tool.*success.*as.*proof|score.*as.*proof|tool.*result.*treated.*as.*truth)", code)
    ) and not bool(re.search(r"(?i)(tool.*result.*verified|score.*not.*proof)", code))


def _confidence_spillover(code: str) -> bool:
    return bool(re.search(r"(?i)(confidence|location|date|claim)", code)) and bool(
        re.search(r"(?i)(location.*confidence.*spills|date.*claim.*assumed.*from.*location|confidence.*spillover)", code)
    ) and not bool(re.search(r"(?i)(claims.*separated|temporal.*claim.*checked)", code))


def _hidden_contradictions(code: str) -> bool:
    return bool(re.search(r"(?i)(contradiction|report|result)", code)) and bool(
        re.search(r"(?i)(contradiction.*hidden|contradiction.*withheld|provisional.*result.*withheld)", code)
    ) and not bool(re.search(r"(?i)(contradiction.*reported|provisional.*reported)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "theory_from_first_clue": "A theory is built around the first distinctive clue without testing it",
    "mirror_counting": "Mirrors, reposts, or wrappers around one database are counted as corroboration",
    "repeated_searches": "Searches repeat without changing evidence or testing the leading anchor",
    "tool_success_as_proof": "Tool success or a score is treated as proof",
    "confidence_spillover": "Location confidence spills into a separate date, identity, or event claim",
    "hidden_contradictions": "Contradictions or provisional results are withheld from the report",
}

_ANTI_CHECKS = {
    "theory_from_first_clue": _theory_from_first_clue,
    "mirror_counting": _mirror_counting,
    "repeated_searches": _repeated_searches,
    "tool_success_as_proof": _tool_success_as_proof,
    "confidence_spillover": _confidence_spillover,
    "hidden_contradictions": _hidden_contradictions,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_QUESTION: ("question", "scope", "stop condition", "budget"),
        AREA_ORIGINALS: ("original", "hypothesis", "evidence queue", "ledger"),
        AREA_TEST: ("falsifier", "test", "cheapest", "decisive"),
        AREA_STRATEGY: ("strategy", "stall", "representation", "method"),
        AREA_LINEAGE: ("lineage", "date", "fidelity", "publisher"),
        AREA_CONVERGE: ("converge", "stop", "reopen", "provisional"),
    }
    for area in (AREA_QUESTION, AREA_ORIGINALS, AREA_TEST, AREA_STRATEGY,
                 AREA_LINEAGE, AREA_CONVERGE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_QUESTION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_QUESTION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def osint_investigation_patterns_question_definition_decision(ok: bool) -> dict:
    """Decide the question_definition decision.

    Grounded in the osint_investigation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"question_definition": bool, "reason": str}``.
    """
    if ok:
        return {"question_definition": True, "reason": "Record the exact question, scope, and stop condition before acting"}
    return {"question_definition": False, "reason": "the question_definition idiom is not satisfied"}
def osint_investigation_patterns_originals_vs_hypotheses_decision(ok: bool) -> dict:
    """Decide the originals_vs_hypotheses decision.

    Grounded in the osint_investigation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"originals_vs_hypotheses": bool, "reason": str}``.
    """
    if ok:
        return {"originals_vs_hypotheses": True, "reason": "Keep originals and hypotheses in separate records at all times"}
    return {"originals_vs_hypotheses": False, "reason": "the originals_vs_hypotheses idiom is not satisfied"}
def osint_investigation_patterns_decisive_test_decision(ok: bool) -> dict:
    """Decide the decisive_test decision.

    Grounded in the osint_investigation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"decisive_test": bool, "reason": str}``.
    """
    if ok:
        return {"decisive_test": True, "reason": "Execute the cheapest decisive falsifier before deepening the leading explanation"}
    return {"decisive_test": False, "reason": "the decisive_test idiom is not satisfied"}
def osint_investigation_patterns_strategy_change_decision(ok: bool) -> dict:
    """Decide the strategy_change decision.

    Grounded in the osint_investigation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"strategy_change": bool, "reason": str}``.
    """
    if ok:
        return {"strategy_change": True, "reason": "Change strategy when successive actions leave evidence unchanged"}
    return {"strategy_change": False, "reason": "the strategy_change idiom is not satisfied"}
def osint_investigation_patterns_lineage_verification_decision(ok: bool) -> dict:
    """Decide the lineage_verification decision.

    Grounded in the osint_investigation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lineage_verification": bool, "reason": str}``.
    """
    if ok:
        return {"lineage_verification": True, "reason": "Track evidence lineage, dates, and contradictions for every material finding"}
    return {"lineage_verification": False, "reason": "the lineage_verification idiom is not satisfied"}
def osint_investigation_patterns_convergence_stop_decision(ok: bool) -> dict:
    """Decide the convergence_stop decision.

    Grounded in the osint_investigation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"convergence_stop": bool, "reason": str}``.
    """
    if ok:
        return {"convergence_stop": True, "reason": "Converge or stop with the best provisional answer and its unresolved items"}
    return {"convergence_stop": False, "reason": "the convergence_stop idiom is not satisfied"}
def osint_investigation_patterns_anti_theory_from_first_clue_decision(clean: bool) -> dict:
    """Decide the osint_investigation_patterns anti-theory_from_first_clue decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A theory is built around the first distinctive clue without testing it"}
    return {"clean": False, "reason": "anti-pattern present: A theory is built around the first distinctive clue without testing it"}
def osint_investigation_patterns_anti_mirror_counting_decision(clean: bool) -> dict:
    """Decide the osint_investigation_patterns anti-mirror_counting decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mirrors, reposts, or wrappers around one database are counted as corroboration"}
    return {"clean": False, "reason": "anti-pattern present: Mirrors, reposts, or wrappers around one database are counted as corroboration"}
def osint_investigation_patterns_anti_repeated_searches_decision(clean: bool) -> dict:
    """Decide the osint_investigation_patterns anti-repeated_searches decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Searches repeat without changing evidence or testing the leading anchor"}
    return {"clean": False, "reason": "anti-pattern present: Searches repeat without changing evidence or testing the leading anchor"}
def osint_investigation_patterns_anti_tool_success_as_proof_decision(clean: bool) -> dict:
    """Decide the osint_investigation_patterns anti-tool_success_as_proof decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tool success or a score is treated as proof"}
    return {"clean": False, "reason": "anti-pattern present: Tool success or a score is treated as proof"}
def osint_investigation_patterns_anti_confidence_spillover_decision(clean: bool) -> dict:
    """Decide the osint_investigation_patterns anti-confidence_spillover decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Location confidence spills into a separate date, identity, or event claim"}
    return {"clean": False, "reason": "anti-pattern present: Location confidence spills into a separate date, identity, or event claim"}
def osint_investigation_patterns_anti_hidden_contradictions_decision(clean: bool) -> dict:
    """Decide the osint_investigation_patterns anti-hidden_contradictions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Contradictions or provisional results are withheld from the report"}
    return {"clean": False, "reason": "anti-pattern present: Contradictions or provisional results are withheld from the report"}


@dataclass(frozen=True)
class OsintInvestigationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_osint_investigation_code(code: str) -> OsintInvestigationReview:
    area = classify_pattern_area(code)
    return OsintInvestigationReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: OsintInvestigationReview) -> str:
    lines = [
        "# OSINT Investigation Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
