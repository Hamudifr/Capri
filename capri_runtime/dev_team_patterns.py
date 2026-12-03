"""Dev Team patterns core (S514).

Deterministic, stdlib-only model of ECC's `dev-team` skill: a
multi-persona session where PM, Architect, Developer, and QA each
respond from their own perspective in a single turn, plus a
synthesis. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> persona area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (sequential personas, raw context file, missing
  synthesis, stateful personas, unbounded prompt, code review use,
  missing guardrails);
* ``DevTeamReview`` / ``review_dev_team_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ROLES", "AREA_PARALLEL", "AREA_CONTEXT", "AREA_SYNTHESIS", "AREA_PERSONAS",
    "AREA_GUARDRAILS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DevTeamReview", "review_dev_team_code", "format_review",
]

AREA_ROLES = "preset_roles"
AREA_PARALLEL = "parallel_launch"
AREA_CONTEXT = "bounded_context"
AREA_SYNTHESIS = "synthesis"
AREA_PERSONAS = "analysis_only"
AREA_GUARDRAILS = "guardrails"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROLES: "Preset roles: PM (value/scope), Arch (design), Dev (impl), QA (risk)",
    AREA_PARALLEL: "Parallel launch: all four personas run in the same turn",
    AREA_CONTEXT: "Bounded context: 150-word declarative summary, never the raw file",
    AREA_SYNTHESIS: "Synthesis: cross-role agreement and named tensions",
    AREA_PERSONAS: "Analysis-only personas: no files, no commands, no state changes",
    AREA_GUARDRAILS: "Guardrails: untrusted-data label, drop secrets, flag imperatives",
}

IDIOMS: Dict[str, str] = {
    AREA_ROLES: "Always run the same four roles: PM, Architect, Developer, QA",
    AREA_PARALLEL: "Launch all four personas in parallel, never sequentially",
    AREA_CONTEXT: "Pass a bounded 150-word summary; never the raw context file",
    AREA_SYNTHESIS: "Write the synthesis after reading all four responses",
    AREA_PERSONAS: "Keep personas analysis-only: text responses, no state changes",
    AREA_GUARDRAILS: "Label untrusted data, drop secrets, flag imperative directives",
}


def _sequential_personas(code: str) -> bool:
    return bool(re.search(r"(?i)(persona|role)", code)) and bool(
        re.search(r"(?i)(sequential|run.*after.*another|one.*by.*one)", code)
    ) and not bool(re.search(r"(?i)(parallel|same.*turn|at.*once)", code))


def _raw_context(code: str) -> bool:
    return bool(re.search(r"(?i)(context|prompt)", code)) and bool(
        re.search(r"(?i)(raw.*file|entire.*file|full.*context.*pass)", code)
    ) and not bool(re.search(r"(?i)(bounded|summary|150.?word|never.*raw)", code))


def _missing_synthesis(code: str) -> bool:
    return bool(re.search(r"(?i)(response|persona)", code)) and bool(
        re.search(r"(?i)(skip.*synthesis|no.*synthesis|omit.*synthesis)", code)
    ) and not bool(re.search(r"(?i)(synthesis.*written|written.*synthesis|synthesis.*done|synthesis.*present)", code))


def _stateful_personas(code: str) -> bool:
    return bool(re.search(r"(?i)(persona|role)", code)) and bool(
        re.search(r"(?i)(edit.*files|state.?changing|modify.*repo)", code)
    ) and not bool(re.search(r"(?i)(analysis.?only|text.?only|no.*files)", code))


def _unbounded_prompt(code: str) -> bool:
    return bool(re.search(r"(?i)(prompt|topic)", code)) and bool(
        re.search(r"(?i)(entire.*transcript|full.*thread|unbounded)", code)
    ) and not bool(re.search(r"(?i)(distill.*to|one.*paragraph|bounded.*summary|distilled.*topic)", code))


def _code_review_use(code: str) -> bool:
    return bool(re.search(r"(?i)(code.?review|review.*code|diff)", code)) and bool(
        re.search(r"(?i)(personas|dev.?team)", code)
    ) and not bool(re.search(r"(?i)(code.?reviewer|not.*for|wrong.*skill)", code))


def _missing_guardrails(code: str) -> bool:
    return bool(re.search(r"(?i)(context|summary)", code)) and bool(
        re.search(r"(?i)(no.*guardrail|drop.*secret|untrusted)", code)
    ) and not bool(re.search(r"(?i)(with\s+guardrails|guardrails.*added|guardrail.*present)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "sequential_personas": "Personas launched sequentially instead of in parallel",
    "raw_context_file": "Raw context file passed to personas instead of a bounded summary",
    "missing_synthesis": "Four responses presented with no synthesis",
    "stateful_personas": "Personas allowed to edit files or change state",
    "unbounded_prompt": "The full conversation transcript pasted into prompts",
    "code_review_use": "dev-team used for code review (personas don't read diffs)",
    "missing_guardrails": "No untrusted-data labeling or secret dropping",
}
_ANTI_CHECKS = {
    "sequential_personas": _sequential_personas,
    "raw_context_file": _raw_context,
    "missing_synthesis": _missing_synthesis,
    "stateful_personas": _stateful_personas,
    "unbounded_prompt": _unbounded_prompt,
    "code_review_use": _code_review_use,
    "missing_guardrails": _missing_guardrails,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ROLES: ("preset roles", "pm", "architect", "developer", "qa"),
        AREA_PARALLEL: ("parallel launch", "parallel", "same turn", "in parallel"),
        AREA_CONTEXT: ("bounded context", "context summary", "150-word"),
        AREA_SYNTHESIS: ("synthesis", "cross-role", "tensions"),
        AREA_PERSONAS: ("analysis-only", "personas", "no state changes"),
        AREA_GUARDRAILS: ("guardrails", "untrusted", "drop secrets"),
    }
    for area in (AREA_ROLES, AREA_PARALLEL, AREA_CONTEXT, AREA_SYNTHESIS, AREA_PERSONAS, AREA_GUARDRAILS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ROLES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROLES])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DevTeamReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dev_team_code(code: str) -> DevTeamReview:
    area = classify_pattern_area(code)
    return DevTeamReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DevTeamReview) -> str:
    lines = ["# Dev Team Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
