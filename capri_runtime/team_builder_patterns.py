"""Team Builder patterns core (S522).

Deterministic, stdlib-only model of ECC's `team-builder` skill: an
interactive picker that discovers available agent personas via the
`claude agents` command and agent markdown globs, groups them into
domains, lets the user select up to five, dispatches them in
parallel on one task, and synthesizes agreements and conflicts into
a unified report. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> builder area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (hardcoded agent list, over-five agents, sequential
  dispatch, no synthesis for one agent, TeamCreate misuse, no
  failure note, static domain guess),
* ``TeamBuilderReview`` / ``review_team_builder_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DISCOVERY", "AREA_DOMAINS", "AREA_SELECTION", "AREA_PARALLEL", "AREA_SYNTHESIS",
    "AREA_RULES", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TeamBuilderReview", "review_team_builder_code", "format_review",
]

AREA_DISCOVERY = "dynamic_discovery"
AREA_DOMAINS = "domain_grouping"
AREA_SELECTION = "selection"
AREA_PARALLEL = "parallel_dispatch"
AREA_SYNTHESIS = "synthesis"
AREA_RULES = "rules"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DISCOVERY: "Dynamic discovery: claude agents command + markdown globs, never hardcoded",
    AREA_DOMAINS: "Domain grouping: subdirectory names or shared filename prefixes",
    AREA_SELECTION: "Selection: flexible input, max five agents, confirm before dispatch",
    AREA_PARALLEL: "Parallel dispatch: all agents spawn simultaneously via Agent tool",
    AREA_SYNTHESIS: "Synthesis: agreements, conflicts, and next steps in a unified report",
    AREA_RULES: "Rules: dynamic only, max 5, parallel, Agent calls not TeamCreate",
}

IDIOMS: Dict[str, str] = {
    AREA_DISCOVERY: "Discover agents dynamically; never hardcode the agent list",
    AREA_DOMAINS: "Group agents by subdirectory or shared filename prefix",
    AREA_SELECTION: "Accept flexible input and enforce the five-agent maximum",
    AREA_PARALLEL: "Spawn all selected agents in parallel, not sequentially",
    AREA_SYNTHESIS: "Synthesize agreements, conflicts, and next steps",
    AREA_RULES: "Use parallel Agent calls; TeamCreate only for agent debate",
}


def _hardcoded_list(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|persona)", code)) and bool(
        re.search(r"(?i)(hardcode|static.*list|fixed.*list|manual.*list)", code)
    ) and not bool(re.search(r"(?i)(dynamic.*discover|claude.*agents|glob)", code))


def _over_five(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|team)", code)) and bool(
        re.search(r"(?i)(more.*than.*five|six.*agents|over.?five|no.*limit)", code)
    ) and not bool(re.search(r"(?i)(max.*five|five.*agent.*max|enforce.*five)", code))


def _sequential_dispatch(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|spawn|dispatch)", code)) and bool(
        re.search(r"(?i)(sequential|one.*by.*one|after.*each)", code)
    ) and not bool(re.search(r"(?i)(parallel|simultaneous|same.*time)", code))


def _no_one_agent_synthesis(code: str) -> bool:
    return bool(re.search(r"(?i)(synthesis|one.*agent)", code)) and bool(
        re.search(r"(?i)(synthesis.*one.*agent|no.*synthesis.*single)", code)
    ) and not bool(re.search(r"(?i)(skip.*synthesis.*one|one.*agent.*direct)", code))


def _teamcreate_misuse(code: str) -> bool:
    return bool(re.search(r"(?i)(teamcreate|team.?create)", code)) and bool(
        re.search(r"(?i)(for.*independent|needed.*always|required)", code)
    ) and not bool(re.search(r"(?i)(only.*for.*debate|debate.*needed)", code))


def _no_failure_note(code: str) -> bool:
    return bool(re.search(r"(?i)(agent|fail)", code)) and bool(
        re.search(r"(?i)(no.*failure.*note|ignore.*failure|silent.*failure)", code)
    ) and not bool(re.search(r"(?i)(note.*failure|inline.*failure|continue.*succeeded)", code))


def _static_domain_guess(code: str) -> bool:
    return bool(re.search(r"(?i)(domain|group)", code)) and bool(
        re.search(r"(?i)(guess.*domain|static.*domain|assume.*domain)", code)
    ) and not bool(re.search(r"(?i)(infer.*domain|folder.*name|prefix)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "hardcoded_list": "Hardcoding an agent list instead of dynamic discovery",
    "over_five": "Selecting more than five agents per team",
    "sequential_dispatch": "Dispatching agents sequentially instead of in parallel",
    "no_one_agent_synthesis": "Running synthesis logic when only one agent was selected",
    "teamcreate_misuse": "Using TeamCreate for independent work instead of parallel Agent calls",
    "no_failure_note": "Silently ignoring agent failures without an inline note",
    "static_domain_guess": "Guessing domains statically instead of inferring from layout",
}
_ANTI_CHECKS = {
    "hardcoded_list": _hardcoded_list,
    "over_five": _over_five,
    "sequential_dispatch": _sequential_dispatch,
    "no_one_agent_synthesis": _no_one_agent_synthesis,
    "teamcreate_misuse": _teamcreate_misuse,
    "no_failure_note": _no_failure_note,
    "static_domain_guess": _static_domain_guess,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DISCOVERY: ("dynamic discovery", "discovery", "claude agents", "glob"),
        AREA_DOMAINS: ("domain grouping", "domains", "grouping", "prefix"),
        AREA_SELECTION: ("selection", "max five", "pick", "choose"),
        AREA_PARALLEL: ("parallel dispatch", "parallel", "spawn", "agent tool"),
        AREA_SYNTHESIS: ("synthesis", "agreements", "conflicts", "unified report"),
        AREA_RULES: ("rules", "teamcreate", "five agents", "enforce"),
    }
    for area in (AREA_DISCOVERY, AREA_DOMAINS, AREA_SELECTION, AREA_PARALLEL, AREA_SYNTHESIS, AREA_RULES):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DISCOVERY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DISCOVERY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class TeamBuilderReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_team_builder_code(code: str) -> TeamBuilderReview:
    area = classify_pattern_area(code)
    return TeamBuilderReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: TeamBuilderReview) -> str:
    lines = ["# Team Builder Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
