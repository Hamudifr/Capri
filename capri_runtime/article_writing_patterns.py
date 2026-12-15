"""Article Writing patterns core (S562).

Deterministic, stdlib-only model of ECC's `article-writing` skill:
write long-form content (articles, guides, blog posts, tutorials,
newsletter issues) in a distinctive voice derived from supplied
examples or brand guidance. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> writing area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (explanation before example, adjectives over proof,
  banned hype phrases, fake vulnerability arc, engagement-juice
  closing question, bio padding, throat-clearing);
* ``ArticleWritingReview`` / ``review_article_writing_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_VOICE", "AREA_STRUCTURE", "AREA_PROOF", "AREA_SECTIONS",
    "AREA_QUALITY", "AREA_FORMAT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ArticleWritingReview", "review_article_writing_code", "format_review",
"article_writing_patterns_voice_handling_decision", "article_writing_patterns_structure_planning_decision", "article_writing_patterns_proof_and_evidence_decision", "article_writing_patterns_section_writing_decision", "article_writing_patterns_quality_gate_decision", "article_writing_patterns_format_medium_decision", "article_writing_patterns_anti_explanation_before_example_decision", "article_writing_patterns_anti_adjectives_over_proof_decision", "article_writing_patterns_anti_banned_hype_phrases_decision", "article_writing_patterns_anti_fake_vulnerability_arc_decision", "article_writing_patterns_anti_engagement_juice_question_decision", "article_writing_patterns_anti_bio_padding_decision", "article_writing_patterns_anti_throat_clearing_decision", ]

AREA_VOICE = "voice_handling"
AREA_STRUCTURE = "structure_planning"
AREA_PROOF = "proof_and_evidence"
AREA_SECTIONS = "section_writing"
AREA_QUALITY = "quality_gate"
AREA_FORMAT = "format_medium"

PATTERN_AREAS: Dict[str, str] = {
    AREA_VOICE: "Voice handling: reuse the VOICE PROFILE from brand-voice instead of a second pass",
    AREA_STRUCTURE: "Structure planning: hard outline with one job per section",
    AREA_PROOF: "Proof and evidence: lead with the concrete artifact, number, or example",
    AREA_SECTIONS: "Section writing: start with proof, conflict, or example; expand only where earned",
    AREA_QUALITY: "Quality gate: factual claims backed, banned patterns removed, voice matched",
    AREA_FORMAT: "Format and medium: match the intended medium's formatting and scanability",
}

IDIOMS: Dict[str, str] = {
    AREA_VOICE: "Reuse the confirmed VOICE PROFILE; do not run a second style pass",
    AREA_STRUCTURE: "Build a hard outline with one job per section before drafting",
    AREA_PROOF: "Lead with the concrete thing and use proof instead of adjectives",
    AREA_SECTIONS: "Explain after the example and cut anything templated",
    AREA_QUALITY: "Gate on sourced claims, banned phrases, and voice match before delivery",
    AREA_FORMAT: "Match the format to the medium without front-loading filler",
}


def _explanation_before_example(code: str) -> bool:
    return bool(re.search(r"(?i)(explain|section|paragraph)", code)) and bool(
        re.search(r"(?i)(explain.*before.*example|theory.*first.*example.*later|concept.*before.*artifact)", code)
    ) and not bool(re.search(r"(?i)(example.*first|lead.*with.*artifact|start.*with.*proof)", code))


def _adjectives_over_proof(code: str) -> bool:
    return bool(re.search(r"(?i)(amazing|great|excellent|incredible|powerful)", code)) and bool(
        re.search(r"(?i)(adjectives.*over.*proof|claims.*no.*evidence|hype.*no.*number|superlatives.*no.*receipt)", code)
    ) and not bool(re.search(r"(?i)(number.*provided|evidence.*provided|proof.*cited)", code))


def _banned_hype_phrases(code: str) -> bool:
    return bool(re.search(r"(?i)(game-changer|cutting-edge|revolutionary|landscape)", code)) and bool(
        re.search(r"(?i)(game.?changer.*kept|cutting.?edge.*kept|revolutionary.*kept|evolving.*landscape.*kept)", code)
    ) and not bool(re.search(r"(?i)(hype.*removed|banned.*phrases.*cut|rewritten)", code))


def _fake_vulnerability_arc(code: str) -> bool:
    return bool(re.search(r"(?i)(vulnerability|stakes|arc)", code)) and bool(
        re.search(r"(?i)(fake.*vulnerability.*arc|invented.*stakes|manufactured.*crisis)", code)
    ) and not bool(re.search(r"(?i)(real.*evidence.*stakes|sourced.*stakes)", code))


def _engagement_juice_question(code: str) -> bool:
    return bool(re.search(r"(?i)(question|what do you think)", code)) and bool(
        re.search(r"(?i)(closing.*question.*only.*engagement|question.*added.*only.*juice|what do you think.*added.*close)", code)
    ) and not bool(re.search(r"(?i)(question.*earned.*by.*argument|question.*removed)", code))


def _bio_padding(code: str) -> bool:
    return bool(re.search(r"(?i)(bio|background|credentials)", code)) and bool(
        re.search(r"(?i)(bio.*padding|credentials.*padding.*no.*argument|background.*block.*argument)", code)
    ) and not bool(re.search(r"(?i)(bio.*trimmed|padding.*cut)", code))


def _throat_clearing(code: str) -> bool:
    return bool(re.search(r"(?i)(in this article|let's dive|without further)", code)) and bool(
        re.search(r"(?i)(throat.*clearing|delays.*the.*point|generic.*intro.*before.*point)", code)
    ) and not bool(re.search(r"(?i)(intro.*cut|throat.*clearing.*removed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "explanation_before_example": "Explaining concepts before showing the concrete example or artifact",
    "adjectives_over_proof": "Using adjectives and superlatives instead of proof and numbers",
    "banned_hype_phrases": "Keeping banned hype phrases like 'game-changer' or 'cutting-edge'",
    "fake_vulnerability_arc": "Inventing a fake vulnerability arc to manufacture stakes",
    "engagement_juice_question": "Adding a closing question only to juice engagement",
    "bio_padding": "Bio or credential padding that does not move the argument",
    "throat_clearing": "Generic AI throat-clearing that delays the point",
}
_ANTI_CHECKS = {
    "explanation_before_example": _explanation_before_example,
    "adjectives_over_proof": _adjectives_over_proof,
    "banned_hype_phrases": _banned_hype_phrases,
    "fake_vulnerability_arc": _fake_vulnerability_arc,
    "engagement_juice_question": _engagement_juice_question,
    "bio_padding": _bio_padding,
    "throat_clearing": _throat_clearing,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_VOICE: ("voice", "style", "tone", "voice profile"),
        AREA_STRUCTURE: ("outline", "structure", "planning", "sections"),
        AREA_PROOF: ("proof", "evidence", "example", "artifact", "number"),
        AREA_SECTIONS: ("section", "paragraph", "drafting", "pacing"),
        AREA_QUALITY: ("quality", "gate", "review", "checklist"),
        AREA_FORMAT: ("format", "medium", "newsletter", "blog", "tutorial"),
    }
    for area in (AREA_VOICE, AREA_STRUCTURE, AREA_PROOF, AREA_SECTIONS, AREA_QUALITY, AREA_FORMAT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_VOICE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_VOICE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def article_writing_patterns_voice_handling_decision(ok: bool) -> dict:
    """Decide the voice_handling decision.

    Grounded in the article_writing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"voice_handling": bool, "reason": str}``.
    """
    if ok:
        return {"voice_handling": True, "reason": "Reuse the confirmed VOICE PROFILE; do not run a second style pass"}
    return {"voice_handling": False, "reason": "the voice_handling idiom is not satisfied"}
def article_writing_patterns_structure_planning_decision(ok: bool) -> dict:
    """Decide the structure_planning decision.

    Grounded in the article_writing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"structure_planning": bool, "reason": str}``.
    """
    if ok:
        return {"structure_planning": True, "reason": "Build a hard outline with one job per section before drafting"}
    return {"structure_planning": False, "reason": "the structure_planning idiom is not satisfied"}
def article_writing_patterns_proof_and_evidence_decision(ok: bool) -> dict:
    """Decide the proof_and_evidence decision.

    Grounded in the article_writing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"proof_and_evidence": bool, "reason": str}``.
    """
    if ok:
        return {"proof_and_evidence": True, "reason": "Lead with the concrete thing and use proof instead of adjectives"}
    return {"proof_and_evidence": False, "reason": "the proof_and_evidence idiom is not satisfied"}
def article_writing_patterns_section_writing_decision(ok: bool) -> dict:
    """Decide the section_writing decision.

    Grounded in the article_writing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"section_writing": bool, "reason": str}``.
    """
    if ok:
        return {"section_writing": True, "reason": "Explain after the example and cut anything templated"}
    return {"section_writing": False, "reason": "the section_writing idiom is not satisfied"}
def article_writing_patterns_quality_gate_decision(ok: bool) -> dict:
    """Decide the quality_gate decision.

    Grounded in the article_writing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"quality_gate": bool, "reason": str}``.
    """
    if ok:
        return {"quality_gate": True, "reason": "Gate on sourced claims, banned phrases, and voice match before delivery"}
    return {"quality_gate": False, "reason": "the quality_gate idiom is not satisfied"}
def article_writing_patterns_format_medium_decision(ok: bool) -> dict:
    """Decide the format_medium decision.

    Grounded in the article_writing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"format_medium": bool, "reason": str}``.
    """
    if ok:
        return {"format_medium": True, "reason": "Match the format to the medium without front-loading filler"}
    return {"format_medium": False, "reason": "the format_medium idiom is not satisfied"}
def article_writing_patterns_anti_explanation_before_example_decision(clean: bool) -> dict:
    """Decide the article_writing_patterns anti-explanation_before_example decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Explaining concepts before showing the concrete example or artifact"}
    return {"clean": False, "reason": "anti-pattern present: Explaining concepts before showing the concrete example or artifact"}
def article_writing_patterns_anti_adjectives_over_proof_decision(clean: bool) -> dict:
    """Decide the article_writing_patterns anti-adjectives_over_proof decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using adjectives and superlatives instead of proof and numbers"}
    return {"clean": False, "reason": "anti-pattern present: Using adjectives and superlatives instead of proof and numbers"}
def article_writing_patterns_anti_banned_hype_phrases_decision(clean: bool) -> dict:
    """Decide the article_writing_patterns anti-banned_hype_phrases decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Keeping banned hype phrases like 'game-changer' or 'cutting-edge'"}
    return {"clean": False, "reason": "anti-pattern present: Keeping banned hype phrases like 'game-changer' or 'cutting-edge'"}
def article_writing_patterns_anti_fake_vulnerability_arc_decision(clean: bool) -> dict:
    """Decide the article_writing_patterns anti-fake_vulnerability_arc decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Inventing a fake vulnerability arc to manufacture stakes"}
    return {"clean": False, "reason": "anti-pattern present: Inventing a fake vulnerability arc to manufacture stakes"}
def article_writing_patterns_anti_engagement_juice_question_decision(clean: bool) -> dict:
    """Decide the article_writing_patterns anti-engagement_juice_question decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Adding a closing question only to juice engagement"}
    return {"clean": False, "reason": "anti-pattern present: Adding a closing question only to juice engagement"}
def article_writing_patterns_anti_bio_padding_decision(clean: bool) -> dict:
    """Decide the article_writing_patterns anti-bio_padding decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Bio or credential padding that does not move the argument"}
    return {"clean": False, "reason": "anti-pattern present: Bio or credential padding that does not move the argument"}
def article_writing_patterns_anti_throat_clearing_decision(clean: bool) -> dict:
    """Decide the article_writing_patterns anti-throat_clearing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generic AI throat-clearing that delays the point"}
    return {"clean": False, "reason": "anti-pattern present: Generic AI throat-clearing that delays the point"}


@dataclass(frozen=True)
class ArticleWritingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_article_writing_code(code: str) -> ArticleWritingReview:
    area = classify_pattern_area(code)
    return ArticleWritingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ArticleWritingReview) -> str:
    lines = ["# Article Writing Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
