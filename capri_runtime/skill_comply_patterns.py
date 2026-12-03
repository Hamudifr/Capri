"""Skill Comply patterns core (S739).

Deterministic, stdlib-only model of ECC's `skill-comply` skill: Automated compliance measurement that classifies tool-call traces against skill, rule, and agent expectations using prompt-independent scenarios The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_spec, single_scenario, score_omitted, trace_missing, prompt_dependent, promotion_missed);
* ``SkillComplyReview`` / ``review_skill_comply_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SPEC", "AREA_SCENARIOS", "AREA_SCORES", "AREA_TRACES", "AREA_INDEPENDENCE", "AREA_PROMOTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SkillComplyReview", "review_skill_comply_code", "format_review",
]

AREA_SPEC = "spec_sequence"
AREA_SCENARIOS = "scenario_prompts"
AREA_SCORES = "compliance_scores"
AREA_TRACES = "tool_traces"
AREA_INDEPENDENCE = "prompt_independence"
AREA_PROMOTION = "hook_promotion"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SPEC: 'Spec sequence: the auto-generated expected behavioral sequence for the skill or rule',
    AREA_SCENARIOS: 'Scenario prompts: the prompts issued at each strictness level during measurement',
    AREA_SCORES: 'Compliance scores: the measured compliance score for each scenario',
    AREA_TRACES: 'Tool traces: tool-call timelines with LLM classification labels for each step',
    AREA_INDEPENDENCE: 'Prompt independence: measures compliance even when the prompt does not support the rule',
    AREA_PROMOTION: 'Hook promotion: recommendations to promote low-compliance steps to hooks',
}

IDIOMS: Dict[str, str] = {
    AREA_SPEC: 'Generate the expected behavioral sequence as a spec before running any scenario',
    AREA_SCENARIOS: 'Run scenario prompts at each strictness level to test compliance',
    AREA_SCORES: 'Record the compliance score for every scenario separately',
    AREA_TRACES: 'Capture tool-call timelines and label each step with an LLM classification',
    AREA_INDEPENDENCE: 'Measure whether the rule is followed even when the prompt omits support',
    AREA_PROMOTION: 'Suggest hook promotion for steps whose compliance score is low',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_spec': 'Compliance run without an expected spec',
    'single_scenario': 'Only one strictness level tested',
    'score_omitted': 'Compliance score not reported',
    'trace_missing': 'Tool trace without classification labels',
    'prompt_dependent': 'Measurement assumes prompt support',
    'promotion_missed': 'Low compliance with no promotion suggestion',
}

def _check_no_spec(code: str) -> bool:
    if not re.search(r"compliance measured without an auto-generated expected behavioral sequence", code, re.IGNORECASE):
        return False
    return not re.search(r"compliance measured against an auto-generated expected behavioral sequence", code, re.IGNORECASE)

def _check_single_scenario(code: str) -> bool:
    if not re.search(r"compliance tested at only one strictness level", code, re.IGNORECASE):
        return False
    return not re.search(r"compliance tested across strictness levels", code, re.IGNORECASE)

def _check_score_omitted(code: str) -> bool:
    if not re.search(r"compliance run without reporting a score per scenario", code, re.IGNORECASE):
        return False
    return not re.search(r"compliance reports a score for every scenario", code, re.IGNORECASE)

def _check_trace_missing(code: str) -> bool:
    if not re.search(r"tool trace captured without LLM classification labels", code, re.IGNORECASE):
        return False
    return not re.search(r"tool trace captured with LLM classification labels on each step", code, re.IGNORECASE)

def _check_prompt_dependent(code: str) -> bool:
    if not re.search(r"compliance assumed only when the prompt explicitly supports the rule", code, re.IGNORECASE):
        return False
    return not re.search(r"compliance measured with prompt independence", code, re.IGNORECASE)

def _check_promotion_missed(code: str) -> bool:
    if not re.search(r"low-compliance step with no hook promotion recommendation", code, re.IGNORECASE):
        return False
    return not re.search(r"low-compliance step with a hook promotion recommendation", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_spec': _check_no_spec,
    'single_scenario': _check_single_scenario,
    'score_omitted': _check_score_omitted,
    'trace_missing': _check_trace_missing,
    'prompt_dependent': _check_prompt_dependent,
    'promotion_missed': _check_promotion_missed
}

_CLASSIFY_SIGNALS = {
    AREA_SPEC: ['spec sequence', 'expected behavioral sequence', 'behavioral sequence'],
    AREA_SCENARIOS: ['scenario prompts', 'strictness level', 'scenario'],
    AREA_SCORES: ['compliance scores', 'compliance score', 'score per scenario'],
    AREA_TRACES: ['tool traces', 'tool-call timelines', 'classification labels'],
    AREA_INDEPENDENCE: ['prompt independence', 'prompt omits support', 'prompt support'],
    AREA_PROMOTION: ['hook promotion', 'promote low-compliance', 'low-compliance step'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SPEC, AREA_SCENARIOS, AREA_SCORES, AREA_TRACES, AREA_INDEPENDENCE, AREA_PROMOTION):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SPEC


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SPEC])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class SkillComplyReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_skill_comply_code(code: str) -> SkillComplyReview:
    area = classify_pattern_area(code)
    return SkillComplyReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SkillComplyReview) -> str:
    lines = ["# Skill Comply Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
