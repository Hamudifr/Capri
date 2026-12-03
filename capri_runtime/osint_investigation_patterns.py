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
]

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
