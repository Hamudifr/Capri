"""Addy Osmani Agent Skills patterns core (S790).

Deterministic, stdlib-only model of addyosmani/agent-skills —
production-grade engineering skills for AI coding agents that encode the
workflows, quality gates, and best practices senior engineers use,
packaged so agents follow them consistently across every phase of
development. Skills auto-activate by task and map to slash commands and
the development lifecycle. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (gate_skipped, lifecycle_unmapped, activation_manual,
  practice_unencoded, review_single_axis, tdd_not_enforced);
* ``skill_phase_decision(phase)`` -> the development-lifecycle phase;
* ``quality_gate_decision(gated)`` -> the quality-gate decision;
* ``activation_decision(auto)`` -> the activation decision;
* ``practice_decision(encoded)`` -> the best-practice decision;
* ``review_axis_decision(axes)`` -> the review-axis decision;
* ``tdd_decision(enforced)`` -> the TDD decision;
* ``AddyOsmaniSkillsReview`` / ``review_addyosmani_skills_code(text)``
  -> a deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/addyosmani-skills/``):
README. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PHASES", "AREA_GATES", "AREA_ACTIVATION", "AREA_PRACTICES",
    "AREA_REVIEW", "AREA_TDD",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "LIFECYCLE_PHASES", "REVIEW_AXES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "skill_phase_decision", "quality_gate_decision", "activation_decision",
    "practice_decision", "review_axis_decision", "tdd_decision",
    "lifecycle_decision", "consistency_decision", "senior_practice_decision",
    "phase_gate_decision", "workflow_encoded_decision", "quality_signal_decision",
    "spec_first_decision", "slash_command_decision", "gate_check_decision",
    "plan_atomicity_decision", "build_incremental_decision", "review_merge_decision",
    "AddyOsmaniSkillsReview", "review_addyosmani_skills_code",
    "format_review",
    "agent_target_decision",
    "install_scope_decision",
    "marketplace_decision",
    "skill_collection_decision",
    "cursor_rules_decision",
    "antigravity_decision",
]

AREA_PHASES = "phases"
AREA_GATES = "gates"
AREA_ACTIVATION = "activation"
AREA_PRACTICES = "practices"
AREA_REVIEW = "review"
AREA_TDD = "tdd"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PHASES: "Phases: mapping skills to the development lifecycle phases (design, build, test, review, ship)",
    AREA_GATES: "Gates: the quality gates that must pass before advancing a phase",
    AREA_ACTIVATION: "Activation: auto-activation of the right skill based on what the agent is doing",
    AREA_PRACTICES: "Practices: the encoded senior-engineer best practices the skills enforce",
    AREA_REVIEW: "Review: the multi-axis code review before merge",
    AREA_TDD: "TDD: the enforced red-green-refactor test-driven development cycle",
}

IDIOMS: Dict[str, str] = {
    AREA_PHASES: "Map each skill to the development-lifecycle phase it belongs to.",
    AREA_GATES: "Enforce a quality gate that must pass before advancing a phase.",
    AREA_ACTIVATION: "Auto-activate the right skill based on what the agent is doing.",
    AREA_PRACTICES: "Encode senior-engineer best practices into the skill so agents follow them.",
    AREA_REVIEW: "Run a multi-axis code review before merge, not a single-axis check.",
    AREA_TDD: "Enforce red-green-refactor test-driven development.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "gate_skipped": {
        "description": "A phase that advances without passing its quality gate",
        "affirm": r"phase advances without a quality gate|quality gate skipped|phase with no gate",
        "guard": r"quality gate passed|gate enforced|phase gated",
    },
    "lifecycle_unmapped": {
        "description": "A skill not mapped to a development-lifecycle phase, so it is not placed",
        "affirm": r"skill not mapped to a phase|lifecycle unmapped|skill with no phase",
        "guard": r"skill mapped to a phase|phase mapped|lifecycle mapped",
    },
    "activation_manual": {
        "description": "A skill that requires manual activation instead of auto-activating by task",
        "affirm": r"skill that requires manual activation|activation not automatic|manual activation only",
        "guard": r"skill auto-activates|automatic activation|auto-activated by task",
    },
    "practice_unencoded": {
        "description": "A skill that does not encode a best practice, so it adds no discipline",
        "affirm": r"skill with no encoded practice|practice not encoded|skill without a best practice",
        "guard": r"practice encoded|best practice encoded|encoded discipline",
    },
    "review_single_axis": {
        "description": "A code review that checks only one axis, so it misses other dimensions",
        "affirm": r"review that checks only one axis|single-axis review|review with one axis",
        "guard": r"multi-axis review|review across axes|review with multiple axes",
    },
    "tdd_not_enforced": {
        "description": "Development that does not enforce red-green-refactor, so tests lag the code",
        "affirm": r"development that does not enforce tdd|tdd not enforced|tests not written first",
        "guard": r"tdd enforced|red-green-refactor enforced|tests written first",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

LIFECYCLE_PHASES = ("design", "build", "test", "review", "ship")
REVIEW_AXES = ("correctness", "quality", "security", "performance", "maintainability")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_TDD, ("tdd", "test-driven", "red-green-refactor", "tests first", "enforce tdd")),
    (AREA_REVIEW, ("review", "code review", "multi-axis", "before merge", "review axis")),
    (AREA_PRACTICES, ("practice", "best practice", "encode", "discipline", "senior engineer")),
    (AREA_ACTIVATION, ("activation", "auto-activate", "automatic activation", "by task", "what you are doing")),
    (AREA_GATES, ("quality gate", "gate", "gated", "pass before", "must pass")),
    (AREA_PHASES, ("phase", "lifecycle", "development lifecycle", "map to a phase", "slash command")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into an Addy Osmani Skills area, most-specific first.

    Defaults to ``phases`` — the lifecycle mapping — when no keyword
    matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_PHASES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_PHASES])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def skill_phase_decision(phase: str) -> str:
    """Decide the development-lifecycle phase.

    Mirrors Addy Osmani's lifecycle mapping: design, build, test,
    review, ship.

    Args:
        phase: the phase description.

    Returns:
        One of the lifecycle phases, defaulting to ``build``.
    """
    p = str(phase or "").strip().lower()
    if "design" in p or "plan" in p or "requirement" in p or "interview" in p:
        return {"skill_phase": "design", "reason": "Decide the development-lifecycle phase."}
    if "test" in p or "tdd" in p:
        return {"skill_phase": "test", "reason": "Decide the development-lifecycle phase."}
    if "review" in p or "quality" in p:
        return {"skill_phase": "review", "reason": "Decide the development-lifecycle phase."}
    if "ship" in p or "deploy" in p or "release" in p or "ci" in p or "cd" in p:
        return {"skill_phase": "ship", "reason": "Decide the development-lifecycle phase."}
    return {"skill_phase": "build", "reason": "Decide the development-lifecycle phase."}


def quality_gate_decision(gated: bool) -> Dict[str, object]:
    """Decide the quality-gate decision.

    Mirrors Addy Osmani's quality gates: a phase must pass its gate
    before advancing.

    Args:
        gated: whether the phase has a quality gate.

    Returns:
        A dict: ``{"gated", "reason"}``.
    """
    if gated:
        return {"gated": True,
                "reason": "quality gate enforced; the phase cannot advance without passing"}
    return {"gated": False,
            "reason": "no quality gate; the phase advances without a check"}


def activation_decision(auto: bool) -> Dict[str, object]:
    """Decide the activation decision.

    Mirrors Addy Osmani's auto-activation: the right skill activates
    based on what the agent is doing.

    Args:
        auto: whether the skill auto-activates.

    Returns:
        A dict: ``{"auto", "reason"}``.
    """
    if auto:
        return {"auto": True,
                "reason": "skill auto-activates based on what the agent is doing"}
    return {"auto": False,
            "reason": "skill requires manual activation; it does not auto-activate"}


def practice_decision(encoded: bool) -> Dict[str, object]:
    """Decide the best-practice decision.

    Mirrors Addy Osmani's encoded best practices.

    Args:
        encoded: whether a best practice is encoded in the skill.

    Returns:
        A dict: ``{"encoded", "reason"}``.
    """
    if encoded:
        return {"encoded": True,
                "reason": "a senior-engineer best practice is encoded in the skill"}
    return {"encoded": False,
            "reason": "no best practice is encoded; the skill adds no discipline"}


def review_axis_decision(axes: int) -> Dict[str, object]:
    """Decide the review-axis decision.

    Mirrors Addy Osmani's multi-axis code review before merge.

    Args:
        axes: the number of review axes.

    Returns:
        A dict: ``{"multi_axis", "reason"}``.
    """
    if axes >= 3:
        return {"multi_axis": True,
                "reason": f"review across {axes} axes; not a single-axis check"}
    if axes == 1:
        return {"multi_axis": False,
                "reason": "review checks only one axis; other dimensions are missed"}
    return {"multi_axis": False,
            "reason": f"review across {axes} axes is too thin; a multi-axis review is needed"}


def tdd_decision(enforced: bool) -> Dict[str, object]:
    """Decide the TDD decision.

    Mirrors Addy Osmani's enforced red-green-refactor TDD.

    Args:
        enforced: whether TDD is enforced.

    Returns:
        A dict: ``{"enforced", "reason"}``.
    """
    if enforced:
        return {"enforced": True,
                "reason": "red-green-refactor TDD enforced; tests are written first"}
    return {"enforced": False,
            "reason": "TDD not enforced; tests lag the code"}


def lifecycle_decision(lifecycle: str) -> Dict[str, object]:
    """Decide the Addy Osmani lifecycle-coverage decision.

    Mirrors Addy Osmani's development-lifecycle phases: skills map to
    the DEFINE, PLAN, BUILD, VERIFY, REVIEW, SHIP phases.

    Args:
        lifecycle: the lifecycle phase description.

    Returns:
        A dict: ``{"phase", "reason"}``.
    """
    ph = str(lifecycle or "").strip().lower()
    for phase in LIFECYCLE_PHASES:
        if phase in ph:
            return {"phase": phase,
                    "reason": f"skill mapped to the {phase} lifecycle phase"}
    return {"phase": "unmapped",
            "reason": f"skill does not map to a known lifecycle phase {lifecycle!r}"}


def consistency_decision(consistent: bool) -> Dict[str, object]:
    """Decide the Addy Osmani consistency decision.

    Mirrors Addy Osmani's consistent workflows: the encoded workflow
    applies consistently across every phase of development.

    Args:
        consistent: whether the workflow is applied consistently.

    Returns:
        A dict: ``{"consistent", "reason"}``.
    """
    if consistent:
        return {"consistent": True,
                "reason": "workflow applied consistently across every development phase"}
    return {"consistent": False,
            "reason": "workflow applied inconsistently; phases drift apart"}


def senior_practice_decision(senior: bool) -> Dict[str, object]:
    """Decide the Addy Osmani senior-practice decision.

    Mirrors Addy Osmani's production-grade practices: the skill encodes
    the workflows and best practices senior engineers use.

    Args:
        senior: whether the skill encodes senior-engineer practices.

    Returns:
        A dict: ``{"senior", "reason"}``.
    """
    if senior:
        return {"senior": True,
                "reason": "skill encodes senior-engineer workflows and best practices"}
    return {"senior": False,
            "reason": "skill does not encode senior-engineer practices; it is not production-grade"}


def phase_gate_decision(gated_phase: bool) -> Dict[str, object]:
    """Decide the Addy Osmani phase-gate decision.

    Mirrors Addy Osmani's quality gates: each lifecycle phase has an
    enforced quality gate that must pass before moving to the next.

    Args:
        gated_phase: whether the phase has an enforced quality gate.

    Returns:
        A dict: ``{"gated", "reason"}``.
    """
    if gated_phase:
        return {"gated": True,
                "reason": "phase has an enforced quality gate; it must pass before the next phase"}
    return {"gated": False,
            "reason": "phase has no enforced quality gate; it can pass unverified"}


def workflow_encoded_decision(encoded: bool) -> Dict[str, object]:
    """Decide the Addy Osmani workflow-encoding decision.

    Mirrors Addy Osmani's workflows: the skill encodes the workflow a
    senior engineer follows, not just a list of rules.

    Args:
        encoded: whether the workflow is encoded in the skill.

    Returns:
        A dict: ``{"encoded", "reason"}``.
    """
    if encoded:
        return {"encoded": True,
                "reason": "the workflow is encoded; the skill captures the whole process"}
    return {"encoded": False,
            "reason": "the workflow is not encoded; the skill captures only rules"}


def quality_signal_decision(signal: str) -> Dict[str, object]:
    """Decide the Addy Osmani quality-signal decision.

    Mirrors Addy Osmani's quality gates: the gate is backed by a
    concrete quality signal (tests, lint, review axes) that can be
    checked.

    Args:
        signal: the quality signal description.

    Returns:
        A dict: ``{"signal", "reason"}``.
    """
    s = str(signal or "").strip().lower()
    if not s:
        return {"signal": "none",
                "reason": "no quality signal; the gate cannot be checked"}
    return {"signal": s,
            "reason": f"quality signal {s!r} backs the gate; the gate is checkable"}


def spec_first_decision(spec_first: bool) -> Dict[str, object]:
    """Decide the Addy Osmani Skills spec-first decision.

    Mirrors Addy Osmani's DEFINE phase: a spec is written before code
    (``/spec``) so the work is defined before it is built.

    Args:
        spec_first: whether the workflow is spec-first.

    Returns:
        A dict: ``{"spec_first", "reason"}``.
    """
    if spec_first:
        return {"spec_first": True,
                "reason": "workflow is spec-first; a spec is written before code"}
    return {"spec_first": False,
            "reason": "workflow is not spec-first; the work is not defined before code"}


def slash_command_decision(has_commands: bool) -> Dict[str, object]:
    """Decide the Addy Osmani Skills slash-command decision.

    Mirrors Addy Osmani's skills: slash commands map to the development
    lifecycle, with each command activating the right skills.

    Args:
        has_commands: whether the workflow has slash commands.

    Returns:
        A dict: ``{"commands", "reason"}``.
    """
    if has_commands:
        return {"commands": True,
                "reason": "workflow has slash commands; each activates the right skills"}
    return {"commands": False,
            "reason": "workflow has no slash commands; skills are not command-activated"}


def gate_check_decision(checked: bool) -> Dict[str, object]:
    """Decide the Addy Osmani Skills gate-check decision.

    Mirrors Addy Osmani's quality gates: each lifecycle phase has a
    quality gate that the work must pass before proceeding.

    Args:
        checked: whether the quality gate is checked.

    Returns:
        A dict: ``{"checked", "reason"}``.
    """
    if checked:
        return {"checked": True,
                "reason": "quality gate checked; the work passes the gate before proceeding"}
    return {"checked": False,
            "reason": "quality gate not checked; the work proceeds without a gate"}


def plan_atomicity_decision(atomic: bool) -> Dict[str, object]:
    """Decide the Addy Osmani Skills plan-atomicity decision.

    Mirrors Addy Osmani's PLAN phase: work is planned as small, atomic
    tasks (``/plan``) so each slice is independently buildable.

    Args:
        atomic: whether the plan is broken into atomic tasks.

    Returns:
        A dict: ``{"atomic", "reason"}``.
    """
    if atomic:
        return {"atomic": True,
                "reason": "plan is atomic; work is broken into small, independently buildable tasks"}
    return {"atomic": False,
            "reason": "plan is not atomic; work is not broken into small tasks"}


def build_incremental_decision(incremental: bool) -> Dict[str, object]:
    """Decide the Addy Osmani Skills build-incremental decision.

    Mirrors Addy Osmani's BUILD phase: the build is incremental, one
    slice at a time (``/build``).

    Args:
        incremental: whether the build is incremental.

    Returns:
        A dict: ``{"incremental", "reason"}``.
    """
    if incremental:
        return {"incremental": True,
                "reason": "build is incremental; work proceeds one slice at a time"}
    return {"incremental": False,
            "reason": "build is not incremental; work is not split into slices"}


def review_merge_decision(reviewed: bool) -> Dict[str, object]:
    """Decide the Addy Osmani Skills review-merge decision.

    Mirrors Addy Osmani's REVIEW phase: code is reviewed before merge
    (``/review``) to improve code health.

    Args:
        reviewed: whether code is reviewed before merge.

    Returns:
        A dict: ``{"reviewed", "reason"}``.
    """
    if reviewed:
        return {"reviewed": True,
                "reason": "code reviewed before merge; code health is improved"}
    return {"reviewed": False,
            "reason": "code not reviewed before merge; code health is not gated"}


def agent_target_decision(target: str) -> Dict[str, object]:
    """Decide the agent_target_decision decision.

Mirrors Addy Osmani's skills: the skills CLI installs into many agent
targets.

    Args:
        target: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "claude-code": "installs into Claude Code",
        "cursor": "installs into Cursor",
        "codex": "installs into Codex",
        "copilot": "installs into Copilot",
    }
    key = target.strip().lower()
    return {"target": key,
            "reason": choices.get(key, "unrecognised agent target; CLI prompts for one")}



def install_scope_decision(scope: str) -> Dict[str, object]:
    """Decide the install_scope_decision decision.

Mirrors Addy Osmani's skills: install all skills or a single one.

    Args:
        scope: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "all": "installs all skills in the collection",
        "single": "installs a single named skill",
    }
    key = scope.strip().lower()
    return {"scope": key,
            "reason": choices.get(key, "unrecognised install scope; single-skill default")}



def marketplace_decision(marketplace: bool) -> Dict[str, object]:
    """Decide the marketplace_decision decision.

Mirrors Addy Osmani's skills: a marketplace plugin install path is
available.

    Args:
        marketplace: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if marketplace:
        return {"marketplace": True,
                "reason": "plugin marketplace install path used"}
    return {"marketplace": False,
            "reason": "skills installed via the skills CLI, not a marketplace"}


def skill_collection_decision(bundled: bool) -> Dict[str, object]:
    """Decide the skill_collection_decision decision.

Mirrors Addy Osmani's skills: the collection ships a set of skills
installable together.

    Args:
        bundled: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if bundled:
        return {"bundled": True,
                "reason": "the skill collection ships a set of skills installable together"}
    return {"bundled": False,
            "reason": "skills installed individually, not as a collection"}



def cursor_rules_decision(ruled: bool) -> Dict[str, object]:
    """Decide the cursor_rules_decision decision.

Mirrors Addy Osmani's skills: Cursor uses short policy rules rather
than pasted full skills.

    Args:
        ruled: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if ruled:
        return {"ruled": True,
                "reason": "Cursor uses short policy rules rather than pasted full skills"}
    return {"ruled": False,
            "reason": "Cursor configured with pasted full skills, not short rules"}



def antigravity_decision(native: bool) -> Dict[str, object]:
    """Decide the antigravity_decision decision.

Mirrors Addy Osmani's skills: Antigravity CLI installs the collection
as a native plugin.

    Args:
        native: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if native:
        return {"native": True,
                "reason": "Antigravity CLI installs the collection as a native plugin"}
    return {"native": False,
            "reason": "Antigravity not used; skills CLI install path"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class AddyOsmaniSkillsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_addyosmani_skills_code(text: str) -> AddyOsmaniSkillsReview:
    """Review an Addy Osmani Skills concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return AddyOsmaniSkillsReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: AddyOsmaniSkillsReview) -> str:
    """Render an AddyOsmaniSkillsReview as a short deterministic report."""
    lines = [f"Addy Osmani Skills review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
