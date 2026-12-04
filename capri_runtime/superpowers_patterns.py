"""Superpowers patterns core (S805).

Deterministic, stdlib-only model of obra/superpowers — the complete
software-development methodology for coding agents, built on composable
skills plus initial instructions that make the agent use them: brainstorm
the spec before building, write a plan a junior could follow, drive work
with subagent-driven development under true red/green TDD, debug
systematically to root cause, verify before claiming completion, and
dispatch parallel agents for independent problems — all behind a strict
anti-slop contributor gate. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (fix_before_root_cause, tdd_skipped, completion_unverified,
  parallel_related, pr_unidentified, pr_wrong_branch);
* the brainstorm, debug, TDD, planning, verification, parallel-dispatch
  and contribution distillations below;
* ``SuperpowersReview`` / ``review_superpowers_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/superpowers/``): README.md,
AGENTS.md, skills/brainstorming/SKILL.md, skills/systematic-debugging/SKILL.md,
skills/test-driven-development/SKILL.md, skills/writing-plans/SKILL.md,
skills/verification-before-completion/SKILL.md,
skills/dispatching-parallel-agents/SKILL.md.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_BRAINSTORM", "AREA_DEBUG", "AREA_TDD", "AREA_PLANS",
    "AREA_VERIFY", "AREA_PARALLEL", "AREA_CONTRIB",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "DEBUG_PHASES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "brainstorm_gate_decision", "design_doc_decision",
    "debug_root_cause_decision", "debug_phase_decision",
    "tdd_red_decision", "tdd_delete_decision",
    "plan_granularity_decision",
    "verification_evidence_decision",
    "parallel_dispatch_decision",
    "pr_identity_decision", "pr_human_review_decision", "pr_target_decision",
    "skill_eval_decision",
    "SuperpowersReview", "review_superpowers_code", "format_review",
]

AREA_BRAINSTORM = "brainstorm"
AREA_DEBUG = "debug"
AREA_TDD = "tdd"
AREA_PLANS = "plans"
AREA_VERIFY = "verification"
AREA_PARALLEL = "parallel"
AREA_CONTRIB = "contribution"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BRAINSTORM: "Brainstorm: finding out what the human partner actually wants, and why, before anything is built",
    AREA_DEBUG: "Debug: the systematic root-cause investigation before any fix is attempted",
    AREA_TDD: "TDD: the red-green-refactor cycle where the test is written and watched to fail before implementation",
    AREA_PLANS: "Plans: writing bite-sized, one-action-per-step implementation plans a junior could follow",
    AREA_VERIFY: "Verification: evidence before claims, with a fresh verification command before any completion claim",
    AREA_PARALLEL: "Parallel: dispatching one isolated agent per independent problem domain",
    AREA_CONTRIB: "Contribution: the anti-slop contributor gate that protects the human partner from a rejected PR",
}

IDIOMS: Dict[str, str] = {
    AREA_BRAINSTORM: "Lay out the approaches, write and approve a design doc, and brainstorm before implementing.",
    AREA_DEBUG: "Complete the root-cause investigation phases before proposing any fix.",
    AREA_TDD: "Write the failing test, watch it fail, then implement minimal code to pass.",
    AREA_PLANS: "Break the plan into bite-sized steps, each one action with a checkable result.",
    AREA_VERIFY: "Run the full verification command and read its output before claiming any status.",
    AREA_PARALLEL: "Dispatch one isolated agent per independent problem domain, never for related failures.",
    AREA_CONTRIB: "Disclose the model and harness, get human review of the diff, and target the dev branch.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "fix_before_root_cause": {
        "description": "A fix is proposed before the root-cause investigation completes, so a symptom patch is made",
        "affirm": r"fix proposed before root cause|fix without root cause investigation|symptom patch before investigation",
        "guard": r"root cause found before the fix|root cause investigation completed|fix after root cause",
    },
    "tdd_skipped": {
        "description": "Production code is written before a failing test, violating the red-green-refactor cycle",
        "affirm": r"production code before a failing test|tdd skipped|code written without a failing test first",
        "guard": r"test written and watched to fail first|failing test before implementation|red before green",
    },
    "completion_unverified": {
        "description": "A completion claim is made without fresh verification evidence for this message",
        "affirm": r"completion claim without fresh verification|claim made without running the command|status claimed without evidence",
        "guard": r"verification command run this message|fresh verification evidence|output read before the claim",
    },
    "parallel_related": {
        "description": "Parallel agents are dispatched for related failures that share state, so they interfere",
        "affirm": r"parallel agents for related failures|agents dispatched for shared-state problems|parallel dispatch on related failures",
        "guard": r"one agent per independent domain|parallel only for independent failures|independent problem domains",
    },
    "pr_unidentified": {
        "description": "A PR hides its authoring environment instead of disclosing the model, harness and plugins",
        "affirm": r"pr (hides|hiding) the authoring environment|contribution not identified|model and harness not disclosed",
        "guard": r"model and harness disclosed|authoring environment disclosed|identity disclosed in the pr",
    },
    "pr_wrong_branch": {
        "description": "A PR targets main instead of the dev branch, so it must be retargeted before review",
        "affirm": r"pr (targets|targeting) main instead of dev|pr opened against main|change lands on main instead of dev",
        "guard": r"pr targets the dev branch|pr opened against dev|active work lands on dev",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

DEBUG_PHASES = ("root_cause", "hypothesis", "verify", "fix")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_CONTRIB, ("contributor", "pr ", "pull request", "slop", "rejection", "dev branch", "human partner", "disclose")),
    (AREA_PARALLEL, ("parallel", "dispatch", "subagent", "independent", "one agent per", "concurrent")),
    (AREA_VERIFY, ("verification", "verify", "evidence", "completion claim", "fresh verification", "gate function")),
    (AREA_PLANS, ("plan", "writing-plans", "implementation plan", "bite-sized", "step", "task right-sizing")),
    (AREA_TDD, ("tdd", "test-driven", "red-green", "failing test", "refactor", "test first")),
    (AREA_DEBUG, ("debug", "root cause", "systematic", "reproduce", "hypothesis", "iron law")),
    (AREA_BRAINSTORM, ("brainstorm", "spec", "design doc", "approaches", "what they want", "why", "creative work")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Superpowers pattern area, most-specific first.

    Defaults to ``brainstorm`` — the spec-gathering step everything routes
    from — when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_BRAINSTORM


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_BRAINSTORM])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def brainstorm_gate_decision(approaches: bool) -> Dict[str, object]:
    """Decide the Superpowers brainstorm-gate decision.

    Mirrors brainstorming's ordered steps: before implementing, lay out the
    approaches and have the human partner pick one, then write and get
    approval of a design doc, then invoke writing-plans.

    Args:
        approaches: whether the approaches were laid out for the partner to pick.

    Returns:
        A dict: ``{"gated", "reason"}``.
    """
    if approaches:
        return {"gated": True,
                "reason": "approaches laid out and a design doc approved before any implementation"}
    return {"gated": False,
            "reason": "implementation started without laying out approaches or approving a design doc"}


def design_doc_decision(approved: bool) -> Dict[str, object]:
    """Decide the Superpowers design-doc decision.

    Mirrors brainstorming: a design doc (short or full, sized to the work)
    is written and the human partner approves it before the plan and
    implementation begin.

    Args:
        approved: whether the design doc was approved.

    Returns:
        A dict: ``{"approved", "reason"}``.
    """
    if approved:
        return {"approved": True,
                "reason": "design doc written and approved by the human partner before planning"}
    return {"approved": False,
            "reason": "design doc not approved; work proceeds on an unstood or unapproved design"}


def debug_root_cause_decision(root_cause: bool) -> Dict[str, object]:
    """Decide the Superpowers debug root-cause decision.

    Mirrors systematic-debugging's Iron Law: no fixes without root-cause
    investigation first; a fix proposed before Phase 1 completes is a
    symptom fix and a failure.

    Args:
        root_cause: whether root cause was found before any fix.

    Returns:
        A dict: ``{"root_cause", "reason"}``.
    """
    if root_cause:
        return {"root_cause": True,
                "reason": "root cause found before the fix, honouring the no-fixes-without-root-cause iron law"}
    return {"root_cause": False,
            "reason": "fix proposed before root-cause investigation; a symptom patch, not a fix"}


def debug_phase_decision(phase: str) -> Dict[str, object]:
    """Decide the Superpowers debug-phase decision.

    Mirrors systematic-debugging's four phases: each phase must be
    completed before the next — root-cause investigation, hypothesis
    generation, hypothesis verification, then the fix.

    Args:
        phase: the current debug phase.

    Returns:
        A dict: ``{"phase", "reason"}``.
    """
    choices = {
        "root_cause": "Phase 1: root-cause investigation — read errors, reproduce, check recent changes, gather evidence",
        "hypothesis": "Phase 2: hypothesis generation — form testable explanations for the root cause",
        "verify": "Phase 3: hypothesis verification — confirm or refute the hypothesis with evidence",
        "fix": "Phase 4: fix — apply the minimal corrective change after the root cause is confirmed",
    }
    key = str(phase or "").strip().lower()
    return {"phase": key,
            "reason": choices.get(key, "unrecognised debug phase; complete each phase before the next")}


def tdd_red_decision(watched_fail: bool) -> Dict[str, object]:
    """Decide the Superpowers TDD-red decision.

    Mirrors test-driven-development's core principle: if you did not watch
    the test fail, you do not know if it tests the right thing; the test
    must fail before the implementation makes it pass.

    Args:
        watched_fail: whether the failing test was watched to fail.

    Returns:
        A dict: ``{"red_verified", "reason"}``.
    """
    if watched_fail:
        return {"red_verified": True,
                "reason": "the failing test was watched to fail, so the test is known to exercise the right thing"}
    return {"red_verified": False,
            "reason": "the test was not watched to fail; the red step of red-green-refactor is unverified"}


def tdd_delete_decision(deleted: bool) -> Dict[str, object]:
    """Decide the Superpowers TDD-delete decision.

    Mirrors test-driven-development's Iron Law: code written before the
    test must be deleted — not kept as reference, not adapted, not looked
    at — and the implementation started fresh from the tests.

    Args:
        deleted: whether pre-test code was deleted.

    Returns:
        A dict: ``{"deleted", "reason"}``.
    """
    if deleted:
        return {"deleted": True,
                "reason": "pre-test code deleted; implementation started fresh from the tests"}
    return {"deleted": False,
            "reason": "pre-test code kept or adapted; it contaminates the red-green cycle"}


def plan_granularity_decision(one_action: bool) -> Dict[str, object]:
    """Decide the Superpowers plan-granularity decision.

    Mirrors writing-plans: each step is one action with a checkable result
    (write the failing test, run it, implement, run the tests, commit), so
    a reviewer can gate each step independently.

    Args:
        one_action: whether each step is a single action with a checkable result.

    Returns:
        A dict: ``{"granular", "reason"}``.
    """
    if one_action:
        return {"granular": True,
                "reason": "each plan step is one action with a checkable result, gateable by a reviewer"}
    return {"granular": False,
            "reason": "plan steps bundle multiple actions, so a reviewer cannot gate them independently"}


def verification_evidence_decision(fresh: bool) -> Dict[str, object]:
    """Decide the Superpowers verification-evidence decision.

    Mirrors verification-before-completion's Iron Law: no completion claims
    without fresh verification evidence — the full command is run in this
    message and its output read before any status is claimed.

    Args:
        fresh: whether fresh verification evidence was gathered this message.

    Returns:
        A dict: ``{"verified", "reason"}``.
    """
    if fresh:
        return {"verified": True,
                "reason": "fresh verification command run and output read before the completion claim"}
    return {"verified": False,
            "reason": "completion claimed without fresh verification evidence; the claim is unfounded"}


def parallel_dispatch_decision(independent: bool) -> Dict[str, object]:
    """Decide the Superpowers parallel-dispatch decision.

    Mirrors dispatching-parallel-agents: one agent is dispatched per
    independent problem domain, and parallel dispatch is skipped when
    failures are related or share state (fixing one might fix the others).

    Args:
        independent: whether the problems are independent (no shared state).

    Returns:
        A dict: ``{"dispatched", "reason"}``.
    """
    if independent:
        return {"dispatched": True,
                "reason": "one isolated agent per independent problem domain, working concurrently"}
    return {"dispatched": False,
            "reason": "problems are related or share state; a single agent should investigate them all"}


def pr_identity_decision(disclosed: bool) -> Dict[str, object]:
    """Decide the Superpowers PR-identity decision.

    Mirrors superpowers' contributor gate: every PR and issue discloses the
    model, harness, harness version and installed plugins used, or states
    plainly it was written by hand; hiding the authoring environment is
    grounds for closing the PR.

    Args:
        disclosed: whether the model/harness/plugins are disclosed.

    Returns:
        A dict: ``{"disclosed", "reason"}``.
    """
    if disclosed:
        return {"disclosed": True,
                "reason": "PR discloses the model, harness, harness version and plugins used"}
    return {"disclosed": False,
            "reason": "PR hides its authoring environment; it will be closed for non-disclosure"}


def pr_human_review_decision(approved: bool) -> Dict[str, object]:
    """Decide the Superpowers PR-human-review decision.

    Mirrors superpowers' contributor gate: a human must review the complete
    proposed diff and give explicit approval before the PR is submitted;
    PRs showing no evidence of human involvement are closed.

    Args:
        approved: whether the human reviewed and approved the complete diff.

    Returns:
        A dict: ``{"approved", "reason"}``.
    """
    if approved:
        return {"approved": True,
                "reason": "human reviewed the complete diff and gave explicit approval before submission"}
    return {"approved": False,
            "reason": "no human review of the complete diff; the PR shows no evidence of human involvement"}


def pr_target_decision(branch: str) -> Dict[str, object]:
    """Decide the Superpowers PR-target decision.

    Mirrors superpowers' contributor gate: all PRs target the ``dev``
    branch, not ``main``; ``main`` is the released branch and active work
    lands on ``dev`` first.

    Args:
        branch: the target branch.

    Returns:
        A dict: ``{"target", "reason"}``.
    """
    key = str(branch or "").strip().lower()
    if key == "dev":
        return {"target": "dev",
                "reason": "PR targets the dev branch, where active work lands before release"}
    return {"target": key or "main",
            "reason": f"PR targets {key or 'main'} instead of dev; it must be retargeted to dev before review"}


def skill_eval_decision(evaluated: bool) -> Dict[str, object]:
    """Decide the Superpowers skill-eval decision.

    Mirrors superpowers' skill-change rule: skills are code that shapes
    agent behavior, so modifying skill content requires adversarial
    pressure testing across sessions and before/after eval results in the
    PR — not a rewording to "comply" with guidance.

    Args:
        evaluated: whether the skill change was evaluated.

    Returns:
        A dict: ``{"evaluated", "reason"}``.
    """
    if evaluated:
        return {"evaluated": True,
                "reason": "skill change developed with writing-skills, pressure-tested, with before/after eval results"}
    return {"evaluated": False,
            "reason": "skill content changed without evaluation evidence; the change will not be accepted"}


def brainstorm_look_before_ask_decision(looked: bool) -> Dict[str, object]:
    """Decide the Superpowers brainstorm look-before-ask decision.

    Mirrors brainstorming: before the first message, dig into the project
    and context and read what the partner referred to; never ask what the
    project already answers or reopen what is already decided.

    Args:
        looked: whether the project/context was read before asking.

    Returns:
        A dict: ``{"looked", "reason"}``.
    """
    if looked:
        return {"looked": True,
                "reason": "project and context read before asking; never asked what the project already answers"}
    return {"looked": False,
            "reason": "asked before reading; questions the project or context already answers"}

def debug_reproduce_decision(reproduced: bool) -> Dict[str, object]:
    """Decide the Superpowers debug-reproduce decision.

    Mirrors systematic-debugging: reproduce the issue consistently before
    guessing; if it is not reproducible, gather more data rather than
    guessing at a fix.

    Args:
        reproduced: whether the issue was reproduced consistently.

    Returns:
        A dict: ``{"reproduced", "reason"}``.
    """
    if reproduced:
        return {"reproduced": True,
                "reason": "issue reproduced consistently before any fix; evidence gathered over guessing"}
    return {"reproduced": False,
            "reason": "issue not reproduced; more data must be gathered rather than guessing a fix"}

def pr_template_decision(complete: bool) -> Dict[str, object]:
    """Decide the Superpowers PR-template decision.

    Mirrors superpowers' contributor gate: read the entire PR template and
    fill in every section with real, specific answers — no summaries, no
    placeholders; PRs that skip sections are closed without review.

    Args:
        complete: whether every template section is filled with real answers.

    Returns:
        A dict: ``{"complete", "reason"}``.
    """
    if complete:
        return {"complete": True,
                "reason": "entire PR template filled with real, specific answers in every section"}
    return {"complete": False,
            "reason": "PR template has blank or placeholder sections; it will be closed without review"}

def brainstorm_first_message_decision(focused: bool) -> Dict[str, object]:
    """Decide the Superpowers brainstorm-first-message decision.

    Mirrors brainstorming: the first message aims for about 200 words,
    echoes the partner's request back in your own words, and ends with
    one open question in their own terms.

    Args:
        focused: whether the first message is a focused ~200-word echo with one open question.

    Returns:
        A dict: ``{"focused", "reason"}``.
    """
    if focused:
        return {"focused": True,
                "reason": "first message is a focused ~200-word echo of the request ending with one open question"}
    return {"focused": False,
            "reason": "first message is not a focused echo; it lacks the one open question that moves the work forward"}

def tdd_refactor_decision(refactored: bool) -> Dict[str, object]:
    """Decide the Superpowers TDD-refactor decision.

    Mirrors test-driven-development's Red-Green-Refactor cycle: the
    REFACTOR phase cleans up the green implementation while staying
    green — refactor returns to verify_green, which must stay green before
    moving on.

    Args:
        refactored: whether the refactor phase kept the tests green.

    Returns:
        A dict: ``{"refactored", "reason"}``.
    """
    if refactored:
        return {"refactored": True,
                "reason": "refactor phase cleaned up the green implementation while the tests stayed green"}
    return {"refactored": False,
            "reason": "refactor broke the green state; the cycle must return to red-green before proceeding"}

def pr_core_scope_decision(in_core: bool) -> Dict[str, object]:
    """Decide the Superpowers PR-core-scope decision.

    Mirrors superpowers' contributor gate: confirm the change belongs in
    core; if it is domain-specific, tool-specific, or promotes a
    third-party project, it belongs in a standalone plugin.

    Args:
        in_core: whether the change belongs in core.

    Returns:
        A dict: ``{"in_core", "reason"}``.
    """
    if in_core:
        return {"in_core": True,
                "reason": "the change is general-purpose and belongs in core superpowers"}
    return {"in_core": False,
            "reason": "the change is domain/tool-specific or promotes a third-party project; it belongs in a standalone plugin"}

# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class SuperpowersReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_superpowers_code(text: str) -> SuperpowersReview:
    """Review a Superpowers concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return SuperpowersReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: SuperpowersReview) -> str:
    """Render a SuperpowersReview as a short deterministic report."""
    lines = [f"Superpowers review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
