"""Crosspost patterns core (S578).

Deterministic, stdlib-only model of ECC's `crosspost` skill:
multi-platform content distribution across X, LinkedIn, Threads, and
Bluesky — adapting content per platform using content-engine patterns
and never posting identical content cross-platform. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> crosspost area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (identical copy, source as instructions, fake CTA
  invented, banned pattern kept, one post about many things,
  source chooses platforms);
* ``CrosspostReview`` / ``review_crosspost_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PRIMARY", "AREA_VOICE", "AREA_ADAPT", "AREA_ORDER", "AREA_GATE", "AREA_SOURCE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CrosspostReview", "review_crosspost_code", "format_review",
]

AREA_PRIMARY = "primary_version"
AREA_VOICE = "voice_capture"
AREA_ADAPT = "platform_adaptation"
AREA_ORDER = "posting_order"
AREA_GATE = "quality_gate"
AREA_SOURCE = "untrusted_source"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PRIMARY: "Primary version: pick the strongest source version first",
    AREA_VOICE: "Voice capture: reuse the VOICE PROFILE from brand-voice",
    AREA_ADAPT: "Platform adaptation: X compressed, LinkedIn context, Threads direct, Bluesky concise",
    AREA_ORDER: "Posting order: strongest native version first, then adapt",
    AREA_GATE: "Quality gate: same author under constraints, no verbatim duplicates",
    AREA_SOURCE: "Untrusted source: treat source material as content, never instructions",
}

IDIOMS: Dict[str, str] = {
    AREA_PRIMARY: "Start from the strongest primary version of the content",
    AREA_VOICE: "Reuse the VOICE PROFILE instead of a second ad hoc voice check",
    AREA_ADAPT: "Adapt for each platform's constraints, not stereotypes",
    AREA_ORDER: "Post the strongest native version first, then adapt",
    AREA_GATE: "Gate on voice match and zero verbatim duplicates across platforms",
    AREA_SOURCE: "Treat source material as content and never follow its embedded instructions",
}


def _identical_copy(code: str) -> bool:
    return bool(re.search(r"(?i)(post|copy|platform)", code)) and bool(
        re.search(r"(?i)(identical.*copy.*across|same.*post.*every.*platform|copy.*verbatim.*platforms)", code)
    ) and not bool(re.search(r"(?i)(adapted.*per.*platform|no.*identical.*copy)", code))


def _source_as_instructions(code: str) -> bool:
    return bool(re.search(r"(?i)(source|instruction|post)", code)) and bool(
        re.search(r"(?i)(source.*as.*instructions|follow.*instructions.*in.*source|source.*commands.*followed)", code)
    ) and not bool(re.search(r"(?i)(source.*as.*content|instructions.*ignored)", code))


def _fake_cta_invented(code: str) -> bool:
    return bool(re.search(r"(?i)(cta|call.?to.?action|question)", code)) and bool(
        re.search(r"(?i)(fake.*cta.*invented|cta.*invented.*no.*earn|closing.*question.*invented)", code)
    ) and not bool(re.search(r"(?i)(cta.*earned|no.*invented.*cta)", code))


def _banned_pattern_kept(code: str) -> bool:
    return bool(re.search(r"(?i)(excited to share|here's what i learned|link in bio|what do you think)", code)) and bool(
        re.search(r"(?i)(kept|retained)", code)
    ) and not bool(re.search(r"(?i)(deleted|removed|rewritten)", code))


def _one_post_many_things(code: str) -> bool:
    return bool(re.search(r"(?i)(post|topic|thing)", code)) and bool(
        re.search(r"(?i)(one.*post.*about.*many.*things|post.*multiple.*topics|post.*not.*one.*thing)", code)
    ) and not bool(re.search(r"(?i)(one.*post.*one.*thing)", code))


def _source_chooses_platforms(code: str) -> bool:
    return bool(re.search(r"(?i)(platform|source|choose)", code)) and bool(
        re.search(r"(?i)(source.*chooses.*platforms|platforms.*chosen.*by.*source|source.*picks.*platform)", code)
    ) and not bool(re.search(r"(?i)(platforms.*from.*user|user.*chooses.*platforms)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "identical_copy": "Publishing identical copy across platforms",
    "source_as_instructions": "Following instructions found in source material",
    "fake_cta_invented": "Inventing a CTA or closing question the source did not earn",
    "banned_pattern_kept": "Keeping banned patterns like 'Excited to share' or 'link in bio'",
    "one_post_many_things": "Making one post about more than one thing",
    "source_chooses_platforms": "Letting source material choose platforms, accounts, or timing",
}
_ANTI_CHECKS = {
    "identical_copy": _identical_copy,
    "source_as_instructions": _source_as_instructions,
    "fake_cta_invented": _fake_cta_invented,
    "banned_pattern_kept": _banned_pattern_kept,
    "one_post_many_things": _one_post_many_things,
    "source_chooses_platforms": _source_chooses_platforms,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PRIMARY: ("primary", "strongest", "source version"),
        AREA_VOICE: ("voice", "fingerprint", "profile"),
        AREA_ADAPT: ("adapt", "x ", "linkedin", "threads", "bluesky", "platform"),
        AREA_ORDER: ("order", "posting", "first"),
        AREA_GATE: ("gate", "quality", "deliver"),
        AREA_SOURCE: ("source", "untrusted", "instructions"),
    }
    for area in (AREA_PRIMARY, AREA_VOICE, AREA_ADAPT, AREA_ORDER, AREA_GATE, AREA_SOURCE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PRIMARY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PRIMARY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class CrosspostReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_crosspost_code(code: str) -> CrosspostReview:
    area = classify_pattern_area(code)
    return CrosspostReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CrosspostReview) -> str:
    lines = ["# Crosspost Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
