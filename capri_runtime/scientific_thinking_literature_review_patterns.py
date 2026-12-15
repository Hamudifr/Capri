"""Scientific Thinking Literature Review patterns core (S548).

Deterministic, stdlib-only model of ECC's
`scientific-thinking-literature-review` skill: a systematic
literature-review workflow for academic, biomedical, technical, and
scientific topics — search planning, source screening, synthesis,
citation checks, and evidence logging. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> review area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (snippets as evidence, unlabeled mixed types,
  omitted negative findings, fake systematic rigor, single-db broad
  claim);
* ``ScientificThinkingLiteratureReviewReview`` /
  ``review_scientific_thinking_literature_review_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TYPE", "AREA_QUESTION", "AREA_SEARCH", "AREA_SCREEN", "AREA_SYNTHESIS", "AREA_CITE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ScientificThinkingLiteratureReviewReview", "review_scientific_thinking_literature_review_code", "format_review",
"scientific_thinking_literature_review_patterns_review_type_decision", "scientific_thinking_literature_review_patterns_define_question_decision", "scientific_thinking_literature_review_patterns_plan_search_decision", "scientific_thinking_literature_review_patterns_screen_sources_decision", "scientific_thinking_literature_review_patterns_synthesize_decision", "scientific_thinking_literature_review_patterns_verify_citations_decision", "scientific_thinking_literature_review_patterns_anti_snippets_as_evidence_decision", "scientific_thinking_literature_review_patterns_anti_unlabeled_mixed_decision", "scientific_thinking_literature_review_patterns_anti_omitted_negative_decision", "scientific_thinking_literature_review_patterns_anti_fake_systematic_decision", "scientific_thinking_literature_review_patterns_anti_single_db_broad_decision", "scientific_thinking_literature_review_patterns_area_classify_decision", ]

AREA_TYPE = "review_type"
AREA_QUESTION = "define_question"
AREA_SEARCH = "plan_search"
AREA_SCREEN = "screen_sources"
AREA_SYNTHESIS = "synthesize"
AREA_CITE = "verify_citations"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TYPE: "Review type: narrative, scoping, systematic, or meta-analysis chosen by rigor need",
    AREA_QUESTION: "Define the question: PICO for clinical work, system/method/baseline/metric for technical work",
    AREA_SEARCH: "Plan the search: databases, date range, languages, inclusion/exclusion, exact search strings",
    AREA_SCREEN: "Screen sources: title, abstract, full text with recorded exclusion reasons",
    AREA_SYNTHESIS: "Synthesize: group evidence by theme, separate claims by confidence level",
    AREA_CITE: "Verify citations: DOI/PMID/arXiv, authors, year, label preprints and reviews",
}

IDIOMS: Dict[str, str] = {
    AREA_TYPE: "Choose the review type by the rigor the work needs",
    AREA_QUESTION: "Define a searchable research question with PICO or technical framing",
    AREA_SEARCH: "Plan the search across multiple databases with explicit strings and criteria",
    AREA_SCREEN: "Screen in stages with recorded exclusion reasons",
    AREA_SYNTHESIS: "Synthesize by theme and separate claims by confidence",
    AREA_CITE: "Verify citations and label preprints and reviews",
}


def _snippets_as_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(snippet|evidence)", code)) and bool(
        re.search(r"(?i)(treat.*snippet.*as.*evidence|snippet.*as.*evidence|snippets.*as.*evidence)", code)
    ) and not bool(re.search(r"(?i)(full.*text.*evidence|read.*full.*text)", code))


def _unlabeled_mixed(code: str) -> bool:
    return bool(re.search(r"(?i)(preprint|review|primary)", code)) and bool(
        re.search(r"(?i)(mix.*preprint.*review.*primary|unlabeled.*preprint|mix.*without.*label)", code)
    ) and not bool(re.search(r"(?i)(label.*preprint|label.*review|distinguish.*preprint)", code))


def _omitted_negative(code: str) -> bool:
    return bool(re.search(r"(?i)(negative|conflicting|finding)", code)) and bool(
        re.search(r"(?i)(omit.*negative|omit.*conflicting|skip.*negative.*finding|drop.*conflicting)", code)
    ) and not bool(re.search(r"(?i)(include.*negative|report.*conflicting|include.*conflicting)", code))


def _fake_systematic(code: str) -> bool:
    return bool(re.search(r"(?i)(systematic|rigor|protocol)", code)) and bool(
        re.search(r"(?i)(claim.*systematic.*without.*protocol|systematic.*rigor.*no.*protocol|fake.*systematic)", code)
    ) and not bool(re.search(r"(?i)(reproducible.*protocol|protocol.*defined|explicit.*protocol)", code))


def _single_db_broad(code: str) -> bool:
    return bool(re.search(r"(?i)(single.*database|one.*database|broad.*claim)", code)) and bool(
        re.search(r"(?i)(single.*database.*broad.*claim|one.*database.*broad|broad.*claim.*single.*db)", code)
    ) and not bool(re.search(r"(?i)(multiple.*databases|multi.*database|scope.*limited.*explicitly)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "snippets_as_evidence": "Treating search snippets as evidence",
    "unlabeled_mixed": "Mixing preprints, reviews, and primary studies without labeling them",
    "omitted_negative": "Omitting negative or conflicting findings",
    "fake_systematic": "Claiming systematic-review rigor without a reproducible protocol",
    "single_db_broad": "Using a single database for a broad claim without explicit scope limits",
}
_ANTI_CHECKS = {
    "snippets_as_evidence": _snippets_as_evidence,
    "unlabeled_mixed": _unlabeled_mixed,
    "omitted_negative": _omitted_negative,
    "fake_systematic": _fake_systematic,
    "single_db_broad": _single_db_broad,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TYPE: ("review type", "narrative", "scoping", "systematic", "meta-analysis"),
        AREA_QUESTION: ("define question", "research question", "pico", "system or domain"),
        AREA_SEARCH: ("plan search", "search strategy", "databases", "search strings"),
        AREA_SCREEN: ("screen", "screening", "exclusion reason", "full text"),
        AREA_SYNTHESIS: ("synthesize", "synthesis", "theme", "confidence"),
        AREA_CITE: ("verify citations", "citation", "doi", "pmid", "arxiv"),
    }
    for area in (AREA_TYPE, AREA_QUESTION, AREA_SEARCH, AREA_SCREEN, AREA_SYNTHESIS, AREA_CITE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TYPE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TYPE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def scientific_thinking_literature_review_patterns_review_type_decision(ok: bool) -> dict:
    """Decide the review_type decision.

    Grounded in the scientific_thinking_literature_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"review_type": bool, "reason": str}``.
    """
    if ok:
        return {"review_type": True, "reason": "Choose the review type by the rigor the work needs"}
    return {"review_type": False, "reason": "the review_type idiom is not satisfied"}
def scientific_thinking_literature_review_patterns_define_question_decision(ok: bool) -> dict:
    """Decide the define_question decision.

    Grounded in the scientific_thinking_literature_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"define_question": bool, "reason": str}``.
    """
    if ok:
        return {"define_question": True, "reason": "Define a searchable research question with PICO or technical framing"}
    return {"define_question": False, "reason": "the define_question idiom is not satisfied"}
def scientific_thinking_literature_review_patterns_plan_search_decision(ok: bool) -> dict:
    """Decide the plan_search decision.

    Grounded in the scientific_thinking_literature_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"plan_search": bool, "reason": str}``.
    """
    if ok:
        return {"plan_search": True, "reason": "Plan the search across multiple databases with explicit strings and criteria"}
    return {"plan_search": False, "reason": "the plan_search idiom is not satisfied"}
def scientific_thinking_literature_review_patterns_screen_sources_decision(ok: bool) -> dict:
    """Decide the screen_sources decision.

    Grounded in the scientific_thinking_literature_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"screen_sources": bool, "reason": str}``.
    """
    if ok:
        return {"screen_sources": True, "reason": "Screen in stages with recorded exclusion reasons"}
    return {"screen_sources": False, "reason": "the screen_sources idiom is not satisfied"}
def scientific_thinking_literature_review_patterns_synthesize_decision(ok: bool) -> dict:
    """Decide the synthesize decision.

    Grounded in the scientific_thinking_literature_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"synthesize": bool, "reason": str}``.
    """
    if ok:
        return {"synthesize": True, "reason": "Synthesize by theme and separate claims by confidence"}
    return {"synthesize": False, "reason": "the synthesize idiom is not satisfied"}
def scientific_thinking_literature_review_patterns_verify_citations_decision(ok: bool) -> dict:
    """Decide the verify_citations decision.

    Grounded in the scientific_thinking_literature_review_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verify_citations": bool, "reason": str}``.
    """
    if ok:
        return {"verify_citations": True, "reason": "Verify citations and label preprints and reviews"}
    return {"verify_citations": False, "reason": "the verify_citations idiom is not satisfied"}
def scientific_thinking_literature_review_patterns_anti_snippets_as_evidence_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_literature_review_patterns anti-snippets_as_evidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treating search snippets as evidence"}
    return {"clean": False, "reason": "anti-pattern present: Treating search snippets as evidence"}
def scientific_thinking_literature_review_patterns_anti_unlabeled_mixed_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_literature_review_patterns anti-unlabeled_mixed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mixing preprints, reviews, and primary studies without labeling them"}
    return {"clean": False, "reason": "anti-pattern present: Mixing preprints, reviews, and primary studies without labeling them"}
def scientific_thinking_literature_review_patterns_anti_omitted_negative_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_literature_review_patterns anti-omitted_negative decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting negative or conflicting findings"}
    return {"clean": False, "reason": "anti-pattern present: Omitting negative or conflicting findings"}
def scientific_thinking_literature_review_patterns_anti_fake_systematic_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_literature_review_patterns anti-fake_systematic decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming systematic-review rigor without a reproducible protocol"}
    return {"clean": False, "reason": "anti-pattern present: Claiming systematic-review rigor without a reproducible protocol"}
def scientific_thinking_literature_review_patterns_anti_single_db_broad_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_literature_review_patterns anti-single_db_broad decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using a single database for a broad claim without explicit scope limits"}
    return {"clean": False, "reason": "anti-pattern present: Using a single database for a broad claim without explicit scope limits"}
def scientific_thinking_literature_review_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the scientific_thinking_literature_review_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}


@dataclass(frozen=True)
class ScientificThinkingLiteratureReviewReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_scientific_thinking_literature_review_code(code: str) -> ScientificThinkingLiteratureReviewReview:
    area = classify_pattern_area(code)
    return ScientificThinkingLiteratureReviewReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ScientificThinkingLiteratureReviewReview) -> str:
    lines = ["# Scientific Thinking Literature Review Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
