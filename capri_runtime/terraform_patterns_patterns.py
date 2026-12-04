"""Terraform Patterns patterns core (S744).

Deterministic, stdlib-only model of ECC's `terraform-patterns` skill: Terraform patterns for project layout, remote state, module versioning, secrets handling, safe workflow with plan approval, and refactoring without destroys The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (apply_no_plan, auto_approve, local_state, secret_in_code, count_over_each, hand_edit_state);
* ``TerraformPatternsReview`` / ``review_terraform_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_LAYOUT", "AREA_STATE", "AREA_MODULES", "AREA_SECRETS", "AREA_WORKFLOW", "AREA_REFACTOR",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TerraformPatternsReview", "review_terraform_patterns_code", "format_review",
"terraform_patterns_patterns_project_layout_decision", "terraform_patterns_patterns_remote_state_decision", "terraform_patterns_patterns_module_versioning_decision", "terraform_patterns_patterns_secrets_handling_decision", "terraform_patterns_patterns_safe_workflow_decision", "terraform_patterns_patterns_refactor_without_destroy_decision", "terraform_patterns_patterns_anti_apply_no_plan_decision", "terraform_patterns_patterns_anti_auto_approve_decision", "terraform_patterns_patterns_anti_local_state_decision", "terraform_patterns_patterns_anti_secret_in_code_decision", "terraform_patterns_patterns_anti_count_over_each_decision", "terraform_patterns_patterns_anti_hand_edit_state_decision", ]

AREA_LAYOUT = "project_layout"
AREA_STATE = "remote_state"
AREA_MODULES = "module_versioning"
AREA_SECRETS = "secrets_handling"
AREA_WORKFLOW = "safe_workflow"
AREA_REFACTOR = "refactor_without_destroy"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LAYOUT: 'Project layout: directory structure, versions, and provider configuration',
    AREA_STATE: 'Remote state: backend configuration, locking, and state splitting by environment',
    AREA_MODULES: 'Module versioning: pinned module versions, interfaces, and registry modules',
    AREA_SECRETS: 'Secrets handling: secret values, secret managers, and sensitive outputs',
    AREA_WORKFLOW: 'Safe workflow: plan-out-apply approval, for_each, and lifecycle guards',
    AREA_REFACTOR: 'Refactor without destroy: moved, import, and state edits with backup',
}

IDIOMS: Dict[str, str] = {
    AREA_LAYOUT: 'Structure the project with pinned Terraform and provider versions',
    AREA_STATE: 'Keep state remote, encrypted, and locked with a shared backend',
    AREA_MODULES: 'Pin module versions and define explicit module interfaces',
    AREA_SECRETS: 'Keep secret values out of code and mark sensitive outputs',
    AREA_WORKFLOW: 'Plan, review, and apply the saved plan with human approval',
    AREA_REFACTOR: 'Refactor with moved and import instead of destroy and recreate',
}

ANTI_PATTERNS: Dict[str, str] = {
    'apply_no_plan': 'Apply without a saved plan',
    'auto_approve': 'Auto-approve in a human workflow',
    'local_state': 'Local state for shared infrastructure',
    'secret_in_code': 'Secret in Terraform code',
    'count_over_each': 'count used over a named list',
    'hand_edit_state': 'State edited by hand',
}

def _check_apply_no_plan(code: str) -> bool:
    if not re.search(r"apply run directly without a saved and reviewed plan", code, re.IGNORECASE):
        return False
    return not re.search(r"apply run against a saved and reviewed plan file", code, re.IGNORECASE)

def _check_auto_approve(code: str) -> bool:
    if not re.search(r"auto-approve used in a workflow that needs human approval", code, re.IGNORECASE):
        return False
    return not re.search(r"auto-approve reserved for pipelines applying a reviewed plan", code, re.IGNORECASE)

def _check_local_state(code: str) -> bool:
    if not re.search(r"local state used for shared infrastructure without locking", code, re.IGNORECASE):
        return False
    return not re.search(r"remote backend state with locking for shared infrastructure", code, re.IGNORECASE)

def _check_secret_in_code(code: str) -> bool:
    if not re.search(r"secret value defined directly in Terraform code or tfvars", code, re.IGNORECASE):
        return False
    return not re.search(r"secret value supplied at runtime through a secret manager", code, re.IGNORECASE)

def _check_count_over_each(code: str) -> bool:
    if not re.search(r"count used for a list of named things causing index shifts", code, re.IGNORECASE):
        return False
    return not re.search(r"for_each used with stable keys for a list of named things", code, re.IGNORECASE)

def _check_hand_edit_state(code: str) -> bool:
    if not re.search(r"state edited manually without a backup", code, re.IGNORECASE):
        return False
    return not re.search(r"state changed through moved or import with a backup", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'apply_no_plan': _check_apply_no_plan,
    'auto_approve': _check_auto_approve,
    'local_state': _check_local_state,
    'secret_in_code': _check_secret_in_code,
    'count_over_each': _check_count_over_each,
    'hand_edit_state': _check_hand_edit_state
}

_CLASSIFY_SIGNALS = {
    AREA_LAYOUT: ['project layout', 'directory structure', 'provider configuration'],
    AREA_STATE: ['remote state', 'backend configuration', 'state splitting'],
    AREA_MODULES: ['module versioning', 'pinned module versions', 'module interfaces'],
    AREA_SECRETS: ['secrets handling', 'secret manager', 'sensitive outputs'],
    AREA_WORKFLOW: ['safe workflow', 'plan-out-apply', 'lifecycle guards'],
    AREA_REFACTOR: ['refactor without destroy', 'moved and import', 'destroy and recreate'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_LAYOUT, AREA_STATE, AREA_MODULES, AREA_SECRETS, AREA_WORKFLOW, AREA_REFACTOR):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_LAYOUT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LAYOUT])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def terraform_patterns_patterns_project_layout_decision(ok: bool) -> dict:
    """Decide the project_layout decision.

    Grounded in the terraform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_layout": bool, "reason": str}``.
    """
    if ok:
        return {"project_layout": True, "reason": "Structure the project with pinned Terraform and provider versions"}
    return {"project_layout": False, "reason": "the project_layout idiom is not satisfied"}
def terraform_patterns_patterns_remote_state_decision(ok: bool) -> dict:
    """Decide the remote_state decision.

    Grounded in the terraform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"remote_state": bool, "reason": str}``.
    """
    if ok:
        return {"remote_state": True, "reason": "Keep state remote, encrypted, and locked with a shared backend"}
    return {"remote_state": False, "reason": "the remote_state idiom is not satisfied"}
def terraform_patterns_patterns_module_versioning_decision(ok: bool) -> dict:
    """Decide the module_versioning decision.

    Grounded in the terraform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"module_versioning": bool, "reason": str}``.
    """
    if ok:
        return {"module_versioning": True, "reason": "Pin module versions and define explicit module interfaces"}
    return {"module_versioning": False, "reason": "the module_versioning idiom is not satisfied"}
def terraform_patterns_patterns_secrets_handling_decision(ok: bool) -> dict:
    """Decide the secrets_handling decision.

    Grounded in the terraform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"secrets_handling": bool, "reason": str}``.
    """
    if ok:
        return {"secrets_handling": True, "reason": "Keep secret values out of code and mark sensitive outputs"}
    return {"secrets_handling": False, "reason": "the secrets_handling idiom is not satisfied"}
def terraform_patterns_patterns_safe_workflow_decision(ok: bool) -> dict:
    """Decide the safe_workflow decision.

    Grounded in the terraform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safe_workflow": bool, "reason": str}``.
    """
    if ok:
        return {"safe_workflow": True, "reason": "Plan, review, and apply the saved plan with human approval"}
    return {"safe_workflow": False, "reason": "the safe_workflow idiom is not satisfied"}
def terraform_patterns_patterns_refactor_without_destroy_decision(ok: bool) -> dict:
    """Decide the refactor_without_destroy decision.

    Grounded in the terraform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"refactor_without_destroy": bool, "reason": str}``.
    """
    if ok:
        return {"refactor_without_destroy": True, "reason": "Refactor with moved and import instead of destroy and recreate"}
    return {"refactor_without_destroy": False, "reason": "the refactor_without_destroy idiom is not satisfied"}
def terraform_patterns_patterns_anti_apply_no_plan_decision(clean: bool) -> dict:
    """Decide the terraform_patterns_patterns anti-apply_no_plan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Apply without a saved plan"}
    return {"clean": False, "reason": "anti-pattern present: Apply without a saved plan"}
def terraform_patterns_patterns_anti_auto_approve_decision(clean: bool) -> dict:
    """Decide the terraform_patterns_patterns anti-auto_approve decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Auto-approve in a human workflow"}
    return {"clean": False, "reason": "anti-pattern present: Auto-approve in a human workflow"}
def terraform_patterns_patterns_anti_local_state_decision(clean: bool) -> dict:
    """Decide the terraform_patterns_patterns anti-local_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Local state for shared infrastructure"}
    return {"clean": False, "reason": "anti-pattern present: Local state for shared infrastructure"}
def terraform_patterns_patterns_anti_secret_in_code_decision(clean: bool) -> dict:
    """Decide the terraform_patterns_patterns anti-secret_in_code decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Secret in Terraform code"}
    return {"clean": False, "reason": "anti-pattern present: Secret in Terraform code"}
def terraform_patterns_patterns_anti_count_over_each_decision(clean: bool) -> dict:
    """Decide the terraform_patterns_patterns anti-count_over_each decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: count used over a named list"}
    return {"clean": False, "reason": "anti-pattern present: count used over a named list"}
def terraform_patterns_patterns_anti_hand_edit_state_decision(clean: bool) -> dict:
    """Decide the terraform_patterns_patterns anti-hand_edit_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: State edited by hand"}
    return {"clean": False, "reason": "anti-pattern present: State edited by hand"}


@dataclass(frozen=True)
class TerraformPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_terraform_patterns_code(code: str) -> TerraformPatternsReview:
    area = classify_pattern_area(code)
    return TerraformPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: TerraformPatternsReview) -> str:
    lines = ["# Terraform Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
