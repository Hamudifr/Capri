"""Spec Kit patterns core (S757).

Deterministic, stdlib-only model of github/spec-kit's specification-driven
development (SDD) disciplines: inverting the code/spec relationship so
specifications are the source of truth and code is the generated output.
The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented anti-patterns
  (code_first, guessed_assumption, gate_skipped, checklist_skipped,
  task_serialized, traceability_broken);
* ``SDD_STAGES`` / ``sdd_ladder(stage, prerequisites)`` -> the specify -> plan
  -> tasks -> implement workflow ladder with prerequisite gating;
* ``mark_clarification(text)`` -> extract ``[NEEDS CLARIFICATION]`` markers
  (the explicit-uncertainty discipline: never guess, mark ambiguity);
* ``CONSTITUTION_ARTICLES`` / ``constitution_gate(article, checks)`` ->
  evaluate a constitutional gate (Library-First, CLI Mandate, Test-First,
  Simplicity, Anti-Abstraction, Integration-First);
* ``checklist_review(items)`` -> checklist-as-unit-test for spec completeness;
* ``task_parallelizable(task, depends_on, same_file)`` -> the [P] parallel
  determination for a task;
* ``story_order(stories)`` -> MVP-first user-story ordering by priority;
* ``SpecKitReview`` / ``review_spec_kit_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_SPEC_FIRST", "AREA_CLARIFICATION", "AREA_CONSTITUTION",
    "AREA_CHECKLIST", "AREA_TASKS", "AREA_TRACEABILITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "SDD_STAGES", "CONSTITUTION_ARTICLES", "CLARIFICATION_MARKER",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "sdd_ladder", "mark_clarification", "constitution_gate",
    "checklist_review", "task_parallelizable", "story_order",
    "SpecKitReview", "review_spec_kit_code", "format_review",
"spec_kit_patterns_spec_first_decision", "spec_kit_patterns_clarification_decision", "spec_kit_patterns_constitution_decision", "spec_kit_patterns_checklist_decision", "spec_kit_patterns_tasks_decision", "spec_kit_patterns_traceability_decision", "spec_kit_patterns_anti_code_first_decision", "spec_kit_patterns_anti_guessed_assumption_decision", "spec_kit_patterns_anti_gate_skipped_decision", "spec_kit_patterns_anti_checklist_skipped_decision", "spec_kit_patterns_anti_task_serialized_decision", "spec_kit_patterns_anti_traceability_broken_decision", ]

AREA_SPEC_FIRST = "spec_first"
AREA_CLARIFICATION = "clarification"
AREA_CONSTITUTION = "constitution"
AREA_CHECKLIST = "checklist"
AREA_TASKS = "tasks"
AREA_TRACEABILITY = "traceability"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SPEC_FIRST: 'Spec-first: specifications are the source of truth and code is the generated output',
    AREA_CLARIFICATION: 'Clarification: mark every ambiguity explicitly with a clarification marker, never guess',
    AREA_CONSTITUTION: 'Constitution: gate every plan against architectural articles before implementation',
    AREA_CHECKLIST: 'Checklist: run the spec completeness checklist as a unit test for the specification',
    AREA_TASKS: 'Tasks: derive tasks from the plan, mark parallelizable ones, and order by MVP priority',
    AREA_TRACEABILITY: 'Traceability: keep requirements, decisions, tests, and tasks bidirectionally linked',
}

IDIOMS: Dict[str, str] = {
    AREA_SPEC_FIRST: 'Write the specification first; code is the generated expression of it',
    AREA_CLARIFICATION: 'Mark ambiguities explicitly instead of guessing them away',
    AREA_CONSTITUTION: 'Gate the plan against constitutional articles before implementing',
    AREA_CHECKLIST: 'Self-review the spec with a completeness checklist before proceeding',
    AREA_TASKS: 'Derive tasks from the plan, mark parallel work, order by MVP priority',
    AREA_TRACEABILITY: 'Link every decision and test back to a requirement, and back again',
}

# The SDD workflow ladder. Each stage declares its prerequisites; sdd_ladder
# gates advancement on them, mirroring Spec Kit's specify -> plan -> tasks ->
# implement flow.
SDD_STAGES: Tuple[str, ...] = ("specify", "plan", "tasks", "implement")
_STAGE_PREREQS: Dict[str, Tuple[str, ...]] = {
    "specify": (),
    "plan": ("specify",),
    "tasks": ("plan",),
    "implement": ("tasks",),
}

# The constitutional articles (the nine-article discipline, with the
# project-defined articles represented as a single extensible slot).
CONSTITUTION_ARTICLES: Dict[str, str] = {
    "library_first": 'Every feature begins as a standalone library',
    "cli_mandate": 'Every library exposes its functionality through a CLI',
    "test_first": 'No implementation code before tests are written, approved, and confirmed to fail',
    "simplicity": 'Start simple; minimal project structure, no future-proofing',
    "anti_abstraction": 'Trust the framework; avoid wrapping layers without justification',
    "integration_first": 'Test in realistic environments; prefer real services over mocks',
}

# The explicit uncertainty marker Spec Kit mandates.
CLARIFICATION_MARKER = "[NEEDS CLARIFICATION"

ANTI_PATTERNS: Dict[str, str] = {
    'code_first': 'Writing implementation before the specification is stable',
    'guessed_assumption': 'Silently guessing an unspecified detail instead of marking it for clarification',
    'gate_skipped': 'Proceeding past a constitutional gate without passing or justifying it',
    'checklist_skipped': 'Skipping the spec completeness checklist self-review',
    'task_serialized': 'Breaking task parallelization or story independence',
    'traceability_broken': 'A decision or test that does not trace back to a requirement',
}

# Each anti-pattern is data: a human description, the affirmative regex
# (trigger), and the guard regex (the positive restatement that suppresses a
# false positive).
_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    'code_first': {
        'description': 'Writing implementation before the specification is stable',
        'affirm': r"implementation written before the specification is stable",
        'guard': r"specification stable before implementation begins",
    },
    'guessed_assumption': {
        'description': 'Silently guessing an unspecified detail instead of marking it for clarification',
        'affirm': r"unspecified detail silently guessed instead of marked for clarification",
        'guard': r"unspecified detail marked for clarification explicitly",
    },
    'gate_skipped': {
        'description': 'Proceeding past a constitutional gate without passing or justifying it',
        'affirm': r"constitutional gate skipped without passing or justification",
        'guard': r"constitutional gate passed or justified in complexity tracking",
    },
    'checklist_skipped': {
        'description': 'Skipping the spec completeness checklist self-review',
        'affirm': r"spec completeness checklist skipped without self-review",
        'guard': r"spec completeness checklist run as a unit test",
    },
    'task_serialized': {
        'description': 'Breaking task parallelization or story independence',
        'affirm': r"task parallelization or story independence broken",
        'guard': r"parallelizable tasks marked and stories kept independent",
    },
    'traceability_broken': {
        'description': 'A decision or test that does not trace back to a requirement',
        'affirm': r"decision or test that does not trace back to a requirement",
        'guard': r"every decision and test traces back to a requirement",
    },
}

# Classify signals per area: distinctive phrases derived from CONCERNS.
_CLASSIFY_SIGNALS = {
    AREA_SPEC_FIRST: ['spec-first', 'specification as the source', 'spec as the source'],
    AREA_CLARIFICATION: ['clarification marker', 'needs clarification', 'uncertainty marker'],
    AREA_CONSTITUTION: ['constitutional gate', 'constitutional article', 'architectural gate'],
    AREA_CHECKLIST: ['completeness checklist', 'spec checklist', 'checklist self-review'],
    AREA_TASKS: ['task parallelization', 'task derivation', 'phase dependency'],
    AREA_TRACEABILITY: ['bidirectional traceability', 'requirement trace', 'traceability'],
}


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    """Return True if an anti-pattern fires: affirm matches and guard does not."""
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SPEC_FIRST, AREA_CLARIFICATION, AREA_CONSTITUTION,
                 AREA_CHECKLIST, AREA_TASKS, AREA_TRACEABILITY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SPEC_FIRST


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SPEC_FIRST])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


def sdd_ladder(stage: str, *, prerequisites_met: Optional[List[str]] = None) -> str:
    """Return the gating verdict for advancing to ``stage`` in the SDD ladder.

    The ladder is specify -> plan -> tasks -> implement. Each stage requires
    its prerequisites to be met (present in ``prerequisites_met``). Returns
    ``"ready"`` when the stage's prerequisites are satisfied, ``"blocked"``
    when they are not, and ``"unknown_stage"`` for a stage not in the ladder.
    """
    if stage not in SDD_STAGES:
        return "unknown_stage"
    prereqs = _STAGE_PREREQS[stage]
    met = set(prerequisites_met or [])
    missing = [p for p in prereqs if p not in met]
    if missing:
        return "blocked"
    return "ready"


def mark_clarification(text: str) -> List[str]:
    """Return the list of ``[NEEDS CLARIFICATION: ...]`` markers in the text.

    The explicit-uncertainty discipline: when something is unspecified, mark
    it rather than guessing. Each marker is captured as the full
    ``[NEEDS CLARIFICATION: question]`` string. An empty list means no
    unresolved clarifications are flagged.
    """
    pattern = r"\[NEEDS CLARIFICATION:[^\]]*\]"
    return re.findall(pattern, text)


def constitution_gate(
    article: str,
    *,
    checks: Optional[List[bool]] = None,
) -> Dict[str, object]:
    """Evaluate a constitutional gate for ``article``.

    ``checks`` is the list of boolean checkpoint results for the article's
    gate (e.g. the Simplicity Gate's "using <=3 projects" and "no
    future-proofing"). Returns a dict with the article, whether it passed
    (all checks True), the failed checks, and whether a complexity-tracking
    justification is required (when the gate fails).
    """
    if article not in CONSTITUTION_ARTICLES:
        return {"article": article, "passed": False, "failed": ["unknown article"], "justification_required": True}
    chk = list(checks or [])
    if not chk:
        # A gate with no checkpoints evaluated has not passed; it requires
        # justification before proceeding.
        return {"article": article, "passed": False, "failed": ["no checks evaluated"], "justification_required": True}
    failed = [i for i, ok in enumerate(chk) if not ok]
    passed = len(failed) == 0
    return {
        "article": article,
        "passed": passed,
        "failed": failed,
        "justification_required": not passed,
    }


def checklist_review(items: Optional[List[str]] = None) -> List[str]:
    """Return the unchecked/incomplete items from a spec completeness checklist.

    Each item is a string; an item counts as satisfied when it is checked
    (starts with ``[x]`` or ``[X]``) or explicitly marked done. The returned
    list is the items still pending -- the checklist-as-unit-test: the spec is
    not complete until this list is empty. Empty input means nothing to review.
    """
    if not items:
        return []
    pending: List[str] = []
    for item in items:
        s = item.strip()
        if re.match(r"^\[[xX]\]", s) or s.lower().startswith("done:") or s.lower() == "done":
            continue
        pending.append(s)
    return pending


def task_parallelizable(
    task: str,
    *,
    depends_on: Optional[List[str]] = None,
    same_file: Optional[List[str]] = None,
) -> bool:
    """Return True if ``task`` can run in parallel (the [P] determination).

    A task is parallelizable when it has no dependencies
    (``depends_on`` is empty) and does not touch a file shared with another
    concurrently-running task (``same_file`` is empty). Tasks touching the
    same file, or depending on unfinished work, must run sequentially.
    """
    if depends_on:
        return False
    if same_file:
        return False
    return True


def story_order(stories: Optional[List[Dict[str, str]]] = None) -> List[str]:
    """Return story IDs ordered MVP-first by priority (P1 before P2 before P3).

    Each story is a dict with ``id`` and ``priority`` (e.g. ``"P1"``). Stories
    are sorted by priority rank; unknown priorities sort last, preserving input
    order among ties. Empty input returns an empty list.
    """
    def _rank(p: str) -> int:
        m = re.search(r"P(\d+)", p or "")
        return int(m.group(1)) if m else 999
    ordered = sorted(stories or [], key=lambda s: _rank(s.get("priority", "")))
    return [s["id"] for s in ordered]


def spec_kit_patterns_spec_first_decision(ok: bool) -> dict:
    """Decide the spec_first decision.

    Grounded in the spec_kit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"spec_first": bool, "reason": str}``.
    """
    if ok:
        return {"spec_first": True, "reason": "Write the specification first; code is the generated expression of it"}
    return {"spec_first": False, "reason": "the spec_first idiom is not satisfied"}
def spec_kit_patterns_clarification_decision(ok: bool) -> dict:
    """Decide the clarification decision.

    Grounded in the spec_kit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"clarification": bool, "reason": str}``.
    """
    if ok:
        return {"clarification": True, "reason": "Mark ambiguities explicitly instead of guessing them away"}
    return {"clarification": False, "reason": "the clarification idiom is not satisfied"}
def spec_kit_patterns_constitution_decision(ok: bool) -> dict:
    """Decide the constitution decision.

    Grounded in the spec_kit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"constitution": bool, "reason": str}``.
    """
    if ok:
        return {"constitution": True, "reason": "Gate the plan against constitutional articles before implementing"}
    return {"constitution": False, "reason": "the constitution idiom is not satisfied"}
def spec_kit_patterns_checklist_decision(ok: bool) -> dict:
    """Decide the checklist decision.

    Grounded in the spec_kit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"checklist": bool, "reason": str}``.
    """
    if ok:
        return {"checklist": True, "reason": "Self-review the spec with a completeness checklist before proceeding"}
    return {"checklist": False, "reason": "the checklist idiom is not satisfied"}
def spec_kit_patterns_tasks_decision(ok: bool) -> dict:
    """Decide the tasks decision.

    Grounded in the spec_kit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tasks": bool, "reason": str}``.
    """
    if ok:
        return {"tasks": True, "reason": "Derive tasks from the plan, mark parallel work, order by MVP priority"}
    return {"tasks": False, "reason": "the tasks idiom is not satisfied"}
def spec_kit_patterns_traceability_decision(ok: bool) -> dict:
    """Decide the traceability decision.

    Grounded in the spec_kit_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"traceability": bool, "reason": str}``.
    """
    if ok:
        return {"traceability": True, "reason": "Link every decision and test back to a requirement, and back again"}
    return {"traceability": False, "reason": "the traceability idiom is not satisfied"}
def spec_kit_patterns_anti_code_first_decision(clean: bool) -> dict:
    """Decide the spec_kit_patterns anti-code_first decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Writing implementation before the specification is stable"}
    return {"clean": False, "reason": "anti-pattern present: Writing implementation before the specification is stable"}
def spec_kit_patterns_anti_guessed_assumption_decision(clean: bool) -> dict:
    """Decide the spec_kit_patterns anti-guessed_assumption decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Silently guessing an unspecified detail instead of marking it for clarification"}
    return {"clean": False, "reason": "anti-pattern present: Silently guessing an unspecified detail instead of marking it for clarification"}
def spec_kit_patterns_anti_gate_skipped_decision(clean: bool) -> dict:
    """Decide the spec_kit_patterns anti-gate_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Proceeding past a constitutional gate without passing or justifying it"}
    return {"clean": False, "reason": "anti-pattern present: Proceeding past a constitutional gate without passing or justifying it"}
def spec_kit_patterns_anti_checklist_skipped_decision(clean: bool) -> dict:
    """Decide the spec_kit_patterns anti-checklist_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the spec completeness checklist self-review"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the spec completeness checklist self-review"}
def spec_kit_patterns_anti_task_serialized_decision(clean: bool) -> dict:
    """Decide the spec_kit_patterns anti-task_serialized decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Breaking task parallelization or story independence"}
    return {"clean": False, "reason": "anti-pattern present: Breaking task parallelization or story independence"}
def spec_kit_patterns_anti_traceability_broken_decision(clean: bool) -> dict:
    """Decide the spec_kit_patterns anti-traceability_broken decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A decision or test that does not trace back to a requirement"}
    return {"clean": False, "reason": "anti-pattern present: A decision or test that does not trace back to a requirement"}


@dataclass(frozen=True)
class SpecKitReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_spec_kit_code(text: str) -> SpecKitReview:
    area = classify_pattern_area(text)
    return SpecKitReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(text)),
        idiom=select_idiom(area),
    )


def format_review(review: SpecKitReview) -> str:
    lines = ["# Spec Kit Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
