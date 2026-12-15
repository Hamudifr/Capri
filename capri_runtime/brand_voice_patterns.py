"""Brand Voice patterns core (S567).

Deterministic, stdlib-only model of ECC's `brand-voice` skill: build a
source-derived writing style profile from real posts, essays, launch
notes, docs, or site copy, then reuse that profile across content,
outreach, and social workflows. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> voice area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (generic exemplars as source, profile not reused,
  banned tropes kept, profile too long, voice re-derived per task,
  repo-tracked fingerprint unrequested);
* ``BrandVoiceReview`` / ``review_brand_voice_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SOURCE", "AREA_COLLECT", "AREA_EXTRACT", "AREA_PROFILE",
    "AREA_BAN", "AREA_REUSE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BrandVoiceReview", "review_brand_voice_code", "format_review",
"brand_voice_patterns_source_priority_decision", "brand_voice_patterns_collection_workflow_decision", "brand_voice_patterns_profile_extraction_decision", "brand_voice_patterns_voice_profile_decision", "brand_voice_patterns_hard_bans_decision", "brand_voice_patterns_downstream_reuse_decision", "brand_voice_patterns_anti_generic_exemplars_decision", "brand_voice_patterns_anti_profile_not_reused_decision", "brand_voice_patterns_anti_banned_tropes_kept_decision", "brand_voice_patterns_anti_profile_too_long_decision", "brand_voice_patterns_anti_voice_rederived_decision", "brand_voice_patterns_anti_repo_fingerprint_decision", ]

AREA_SOURCE = "source_priority"
AREA_COLLECT = "collection_workflow"
AREA_EXTRACT = "profile_extraction"
AREA_PROFILE = "voice_profile"
AREA_BAN = "hard_bans"
AREA_REUSE = "downstream_reuse"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOURCE: "Source priority: strongest real source set — posts, essays, emails, docs, site copy",
    AREA_COLLECT: "Collection workflow: 5-20 representative recent samples, split public vs working voice",
    AREA_EXTRACT: "Profile extraction: rhythm, compression, capitalization, claims, receipts, transitions",
    AREA_PROFILE: "Voice profile: structured, short, reusable VOICE PROFILE block",
    AREA_BAN: "Hard bans: delete and rewrite fake curiosity, thought-leader cadence, bait questions",
    AREA_REUSE: "Downstream reuse: reuse the latest confirmed profile across tasks in the session",
}

IDIOMS: Dict[str, str] = {
    AREA_SOURCE: "Use the strongest real source set; never generic platform exemplars",
    AREA_COLLECT: "Collect 5-20 representative samples and split public from working voice",
    AREA_EXTRACT: "Extract operational style signals, not literary criticism",
    AREA_PROFILE: "Produce a structured VOICE PROFILE short enough to reuse in session context",
    AREA_BAN: "Delete and rewrite every banned trope instead of keeping it",
    AREA_REUSE: "Reuse the latest confirmed profile instead of re-deriving style",
}


def _generic_exemplars(code: str) -> bool:
    return bool(re.search(r"(?i)(source|exemplar|sample)", code)) and bool(
        re.search(r"(?i)(generic.*exemplar.*source|platform.*exemplar.*as.*source|generic.*sample.*source)", code)
    ) and not bool(re.search(r"(?i)(real.*source|original.*post.*source|own.*writing.*source)", code))


def _profile_not_reused(code: str) -> bool:
    return bool(re.search(r"(?i)(profile|voice|reuse)", code)) and bool(
        re.search(r"(?i)(profile.*not.*reused|voice.*re.*derived.*per.*task|profile.*ignored.*downstream)", code)
    ) and not bool(re.search(r"(?i)(profile.*reused.*again|reuse.*confirmed)", code))


def _banned_tropes_kept(code: str) -> bool:
    return bool(re.search(r"(?i)(excited to share|thought.?leader|no fluff|thought leader)", code)) and bool(
        re.search(r"(?i)(kept|retained|kept.*in.*profile)", code)
    ) and not bool(re.search(r"(?i)(deleted|rewritten|removed)", code))


def _profile_too_long(code: str) -> bool:
    return bool(re.search(r"(?i)(profile|long|detail)", code)) and bool(
        re.search(r"(?i)(profile.*too.*long|profile.*verbose|profile.*not.*short)", code)
    ) and not bool(re.search(r"(?i)(profile.*short|profile.*compact)", code))


def _voice_rederived(code: str) -> bool:
    return bool(re.search(r"(?i)(voice|style|derive)", code)) and bool(
        re.search(r"(?i)(voice.*re.*derived.*every.*time|style.*re.*derived.*per.*task|voice.*redone)", code)
    ) and not bool(re.search(r"(?i)(profile.*reused|no.*second.*pass)", code))


def _repo_fingerprint(code: str) -> bool:
    return bool(re.search(r"(?i)(repo.*tracked|voice.*fingerprint|persist)", code)) and bool(
        re.search(r"(?i)(repo.*tracked.*fingerprint|fingerprint.*committed.*unrequested)", code)
    ) and not bool(re.search(r"(?i)(workspace.*location|memory.*surface|explicitly.*asked)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "generic_exemplars": "Using generic platform exemplars as source material instead of real writing",
    "profile_not_reused": "Not reusing the confirmed VOICE PROFILE downstream",
    "banned_tropes_kept": "Keeping banned tropes like 'Excited to share' or thought-leader cadence",
    "profile_too_long": "Producing a voice profile too long to reuse in session context",
    "voice_rederived": "Re-deriving voice from scratch for every task instead of reusing the profile",
    "repo_fingerprint": "Creating repo-tracked voice fingerprint files without an explicit request",
}
_ANTI_CHECKS = {
    "generic_exemplars": _generic_exemplars,
    "profile_not_reused": _profile_not_reused,
    "banned_tropes_kept": _banned_tropes_kept,
    "profile_too_long": _profile_too_long,
    "voice_rederived": _voice_rederived,
    "repo_fingerprint": _repo_fingerprint,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SOURCE: ("source", "priority", "exemplar", "material"),
        AREA_COLLECT: ("collect", "sample", "gather", "workflow"),
        AREA_EXTRACT: ("extract", "rhythm", "sentence", "capitalization"),
        AREA_PROFILE: ("profile", "voice profile", "output contract"),
        AREA_BAN: ("ban", "banned", "delete", "rewrite"),
        AREA_REUSE: ("reuse", "downstream", "persist", "session"),
    }
    for area in (AREA_SOURCE, AREA_COLLECT, AREA_EXTRACT, AREA_PROFILE, AREA_BAN, AREA_REUSE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SOURCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SOURCE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def brand_voice_patterns_source_priority_decision(ok: bool) -> dict:
    """Decide the source_priority decision.

    Grounded in the brand_voice_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"source_priority": bool, "reason": str}``.
    """
    if ok:
        return {"source_priority": True, "reason": "Use the strongest real source set; never generic platform exemplars"}
    return {"source_priority": False, "reason": "the source_priority idiom is not satisfied"}
def brand_voice_patterns_collection_workflow_decision(ok: bool) -> dict:
    """Decide the collection_workflow decision.

    Grounded in the brand_voice_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"collection_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"collection_workflow": True, "reason": "Collect 5-20 representative samples and split public from working voice"}
    return {"collection_workflow": False, "reason": "the collection_workflow idiom is not satisfied"}
def brand_voice_patterns_profile_extraction_decision(ok: bool) -> dict:
    """Decide the profile_extraction decision.

    Grounded in the brand_voice_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"profile_extraction": bool, "reason": str}``.
    """
    if ok:
        return {"profile_extraction": True, "reason": "Extract operational style signals, not literary criticism"}
    return {"profile_extraction": False, "reason": "the profile_extraction idiom is not satisfied"}
def brand_voice_patterns_voice_profile_decision(ok: bool) -> dict:
    """Decide the voice_profile decision.

    Grounded in the brand_voice_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"voice_profile": bool, "reason": str}``.
    """
    if ok:
        return {"voice_profile": True, "reason": "Produce a structured VOICE PROFILE short enough to reuse in session context"}
    return {"voice_profile": False, "reason": "the voice_profile idiom is not satisfied"}
def brand_voice_patterns_hard_bans_decision(ok: bool) -> dict:
    """Decide the hard_bans decision.

    Grounded in the brand_voice_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hard_bans": bool, "reason": str}``.
    """
    if ok:
        return {"hard_bans": True, "reason": "Delete and rewrite every banned trope instead of keeping it"}
    return {"hard_bans": False, "reason": "the hard_bans idiom is not satisfied"}
def brand_voice_patterns_downstream_reuse_decision(ok: bool) -> dict:
    """Decide the downstream_reuse decision.

    Grounded in the brand_voice_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"downstream_reuse": bool, "reason": str}``.
    """
    if ok:
        return {"downstream_reuse": True, "reason": "Reuse the latest confirmed profile instead of re-deriving style"}
    return {"downstream_reuse": False, "reason": "the downstream_reuse idiom is not satisfied"}
def brand_voice_patterns_anti_generic_exemplars_decision(clean: bool) -> dict:
    """Decide the brand_voice_patterns anti-generic_exemplars decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using generic platform exemplars as source material instead of real writing"}
    return {"clean": False, "reason": "anti-pattern present: Using generic platform exemplars as source material instead of real writing"}
def brand_voice_patterns_anti_profile_not_reused_decision(clean: bool) -> dict:
    """Decide the brand_voice_patterns anti-profile_not_reused decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Not reusing the confirmed VOICE PROFILE downstream"}
    return {"clean": False, "reason": "anti-pattern present: Not reusing the confirmed VOICE PROFILE downstream"}
def brand_voice_patterns_anti_banned_tropes_kept_decision(clean: bool) -> dict:
    """Decide the brand_voice_patterns anti-banned_tropes_kept decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Keeping banned tropes like 'Excited to share' or thought-leader cadence"}
    return {"clean": False, "reason": "anti-pattern present: Keeping banned tropes like 'Excited to share' or thought-leader cadence"}
def brand_voice_patterns_anti_profile_too_long_decision(clean: bool) -> dict:
    """Decide the brand_voice_patterns anti-profile_too_long decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Producing a voice profile too long to reuse in session context"}
    return {"clean": False, "reason": "anti-pattern present: Producing a voice profile too long to reuse in session context"}
def brand_voice_patterns_anti_voice_rederived_decision(clean: bool) -> dict:
    """Decide the brand_voice_patterns anti-voice_rederived decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Re-deriving voice from scratch for every task instead of reusing the profile"}
    return {"clean": False, "reason": "anti-pattern present: Re-deriving voice from scratch for every task instead of reusing the profile"}
def brand_voice_patterns_anti_repo_fingerprint_decision(clean: bool) -> dict:
    """Decide the brand_voice_patterns anti-repo_fingerprint decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating repo-tracked voice fingerprint files without an explicit request"}
    return {"clean": False, "reason": "anti-pattern present: Creating repo-tracked voice fingerprint files without an explicit request"}


@dataclass(frozen=True)
class BrandVoiceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_brand_voice_code(code: str) -> BrandVoiceReview:
    area = classify_pattern_area(code)
    return BrandVoiceReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BrandVoiceReview) -> str:
    lines = ["# Brand Voice Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
