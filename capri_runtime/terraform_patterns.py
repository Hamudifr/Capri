"""Terraform / OpenTofu patterns core (S403).

Deterministic, stdlib-only model of ECC's `terraform-patterns` skill:
project layout, versions/providers, remote state, variables/outputs,
secrets, resources, modules, refactoring, safe plan/apply workflows,
and CI for writing reviewable, repeatable, safe infrastructure code.
The skill ships HCL/YAML/bash examples; the adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (apply without saved plan, -auto-approve, local state,
  one huge state, secrets in .tf/.tfvars, unpinned providers/modules,
  count over a list, routine -target, editing state by hand, locking
  disabled);
* ``TerraformReview`` / ``review_terraform_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Terraform runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_LAYOUT", "AREA_STATE", "AREA_VARIABLES", "AREA_SECRETS",
    "AREA_RESOURCES", "AREA_MODULES", "AREA_WORKFLOW",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TerraformReview", "review_terraform_code", "format_review",
"terraform_project_layout_decision", ]

AREA_LAYOUT = "project_layout"
AREA_STATE = "remote_state"
AREA_VARIABLES = "variables_outputs"
AREA_SECRETS = "secrets"
AREA_RESOURCES = "resources"
AREA_MODULES = "modules"
AREA_WORKFLOW = "safe_workflow"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LAYOUT: "thin environment roots calling reusable modules",
    AREA_STATE: "encrypted, locked, per-environment remote state backends",
    AREA_VARIABLES: "typed, validated variables and minimal outputs",
    AREA_SECRETS: "keeping values out of code and state exposure",
    AREA_RESOURCES: "for_each over count, lifecycle guards, secure defaults",
    AREA_MODULES: "small, single-purpose, versioned modules",
    AREA_WORKFLOW: "plan-saved, reviewed, applied workflow and CI",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_LAYOUT: "Keep environments as thin roots that call reusable modules, differing by inputs not copied resources",
    AREA_STATE: "Use an encrypted, locked, per-environment remote backend with versioning and restricted access",
    AREA_VARIABLES: "Type and validate inputs so mistakes fail at plan time, and mark credential outputs sensitive",
    AREA_SECRETS: "Keep secrets out of .tf and .tfvars; supply at runtime via TF_VAR_* or a secret manager",
    AREA_RESOURCES: "Prefer for_each over count for named things, add lifecycle guards, and use secure defaults",
    AREA_MODULES: "Make modules small and single-purpose, pin versions, and compose via inputs",
    AREA_WORKFLOW: "Format and validate, plan to a saved file, review it, then apply exactly that plan",
}

# Anti-pattern -> detection predicate over code text.
def _apply_no_saved_plan(code: str) -> bool:
    return bool(re.search(r"terraform\s+apply\b(?!\s+tfplan)", code, re.IGNORECASE))


def _auto_approve(code: str) -> bool:
    return bool(re.search(r"-auto-approve", code, re.IGNORECASE))


def _local_state(code: str) -> bool:
    return bool(re.search(r"backend\s+\"local\"|terraform\.tfstate\b", code, re.IGNORECASE)) and "encrypt" not in code.lower()


def _one_huge_state(code: str) -> bool:
    return bool(re.search(r"one\s+(huge|giant)\s+state|single\s+state\s+for\s+everything", code, re.IGNORECASE))


def _secrets_in_code(code: str) -> bool:
    return bool(re.search(r"(PASSWORD|SECRET|API_KEY|ACCESS_KEY|TOKEN)\s*=\s*['\"]?[A-Za-z0-9_\-]{8,}", code, re.IGNORECASE))


def _unpinned_providers(code: str) -> bool:
    return bool(re.search(r"required_providers\s*\{", code, re.IGNORECASE)) and not bool(
        re.search(r"version\s*=", code, re.IGNORECASE)
    )


def _count_over_list(code: str) -> bool:
    return bool(re.search(r"count\s*=\s*length\s*\(\s*var\.\w+\s*\)", code, re.IGNORECASE))


def _routine_target(code: str) -> bool:
    return bool(re.search(r"-target\b", code, re.IGNORECASE))


def _edit_state_by_hand(code: str) -> bool:
    return bool(re.search(r"terraform\s+state\s+(rm|push|mv)\b", code, re.IGNORECASE))


def _locking_disabled(code: str) -> bool:
    return bool(re.search(r"-lock\s*=\s*false", code, re.IGNORECASE))


ANTI_PATTERNS: Dict[str, str] = {
    "apply_no_saved_plan": "terraform apply without a saved plan (applies something other than what was reviewed)",
    "auto_approve": "-auto-approve on a human workflow (removes the last safety check)",
    "local_state": "local state for shared infrastructure (lost state, no locking)",
    "one_huge_state": "one huge state for everything (slow plans, large blast radius)",
    "secrets_in_code": "secrets in .tf or committed .tfvars (leaked credentials)",
    "unpinned_providers": "unpinned providers or modules (surprising changes between runs)",
    "count_over_list": "count over a list of named things (index shift causes destroys)",
    "routine_target": "-target as routine practice (skips dependencies, inconsistent state)",
    "edit_state_by_hand": "editing state by hand (corrupts state)",
    "locking_disabled": "disabling locking to bypass a stuck lock (concurrent writes corrupt state)",
}
_ANTI_CHECKS = {
    "apply_no_saved_plan": _apply_no_saved_plan,
    "auto_approve": _auto_approve,
    "local_state": _local_state,
    "one_huge_state": _one_huge_state,
    "secrets_in_code": _secrets_in_code,
    "unpinned_providers": _unpinned_providers,
    "count_over_list": _count_over_list,
    "routine_target": _routine_target,
    "edit_state_by_hand": _edit_state_by_hand,
    "locking_disabled": _locking_disabled,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Terraform pattern area.

    Matches keyword signals; defaults to project_layout for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_LAYOUT: ("project layout", "environment", "thin root", "repo layout", "module layout"),
        AREA_STATE: ("remote state", "state", "backend", "state locking", "state migration", "lockfile"),
        AREA_VARIABLES: ("variable", "output", "validation", "typed input", "sensitive output"),
        AREA_SECRETS: ("secret", "credential", "tf_var", "secret manager", "ephemeral"),
        AREA_RESOURCES: ("resource", "for_each", "count", "lifecycle", "prevent_destroy", "secure default", "tagging"),
        AREA_MODULES: ("module", "module version", "registry module", "composition", "single-purpose"),
        AREA_WORKFLOW: ("safe workflow", "plan", "apply", "ci", "plan review", "plan -out", "apply tfplan"),
    }
    for area in (AREA_LAYOUT, AREA_STATE, AREA_VARIABLES, AREA_SECRETS,
                 AREA_RESOURCES, AREA_MODULES, AREA_WORKFLOW):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_LAYOUT


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_LAYOUT])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Terraform anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def terraform_project_layout_decision(thin_roots: bool) -> Dict[str, object]:
    """Decide the Terraform project-layout decision.

    Mirrors the project_layout idiom: thin environment roots that call
    reusable modules, differing by inputs not copied resources.

    Args:
        thin_roots: whether roots are thin and call modules.

    Returns:
        ``{"thin": bool, "reason": str}``.
    """
    if thin_roots:
        return {"thin": True, "reason": "environment roots are thin and differ by inputs, not copied resources"}
    return {"thin": False, "reason": "roots copy resources; make them thin roots calling reusable modules"}


def terraform_remote_state_decision(remote_locked: bool) -> Dict[str, object]:
    """Decide the Terraform remote-state decision.

    Mirrors the remote_state idiom: an encrypted, locked, per-environment
    remote backend with versioning and restricted access.

    Args:
        remote_locked: whether remote state is encrypted and locked.

    Returns:
        ``{"remote_locked": bool, "reason": str}``.
    """
    if remote_locked:
        return {"remote_locked": True, "reason": "encrypted, locked, per-environment remote backend with versioning"}
    return {"remote_locked": False, "reason": "state is local; use an encrypted, locked remote backend"}


def terraform_variables_outputs_decision(typed: bool) -> Dict[str, object]:
    """Decide the Terraform variables/outputs decision.

    Mirrors the variables_outputs idiom: type and validate inputs so
    mistakes fail at plan time; mark credential outputs sensitive.

    Args:
        typed: whether inputs are typed and validated.

    Returns:
        ``{"typed": bool, "reason": str}``.
    """
    if typed:
        return {"typed": True, "reason": "inputs typed and validated; credential outputs marked sensitive"}
    return {"typed": False, "reason": "inputs untyped; type and validate them so plan-time failures surface"}


def terraform_secrets_decision(out_of_code: bool) -> Dict[str, object]:
    """Decide the Terraform secrets decision (anti-pattern secrets_in_code).

    Args:
        out_of_code: whether secrets are kept out of .tf and .tfvars.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if out_of_code:
        return {"clean": True, "reason": "secrets kept out of .tf/.tfvars, supplied at runtime via TF_VAR_*"}
    return {"clean": False, "reason": "secrets committed in code; supply them at runtime instead"}


def terraform_resources_decision(for_each: bool) -> Dict[str, object]:
    """Decide the Terraform resources decision.

    Mirrors the resources idiom: prefer for_each over count for named
    things, add lifecycle guards, and use secure defaults.

    Args:
        for_each: whether named resources use for_each.

    Returns:
        ``{"for_each": bool, "reason": str}``.
    """
    if for_each:
        return {"for_each": True, "reason": "named things use for_each, with lifecycle guards and secure defaults"}
    return {"for_each": False, "reason": "named things use count; prefer for_each with lifecycle guards"}


def terraform_modules_decision(small_pinned: bool) -> Dict[str, object]:
    """Decide the Terraform modules decision.

    Mirrors the modules idiom: modules small and single-purpose, pinned
    versions, composed via inputs.

    Args:
        small_pinned: whether modules are small and versions pinned.

    Returns:
        ``{"small_pinned": bool, "reason": str}``.
    """
    if small_pinned:
        return {"small_pinned": True, "reason": "modules small, single-purpose, version-pinned, composed via inputs"}
    return {"small_pinned": False, "reason": "modules are large or unpinned; make them small and pin versions"}


def terraform_safe_workflow_decision(planned: bool) -> Dict[str, object]:
    """Decide the Terraform safe-workflow decision.

    Mirrors the safe_workflow idiom: format and validate, plan to a saved
    file, review it, then apply exactly that plan.

    Args:
        planned: whether changes are planned to a saved file then applied.

    Returns:
        ``{"planned": bool, "reason": str}``.
    """
    if planned:
        return {"planned": True, "reason": "changes planned to a saved file, reviewed, then applied exactly"}
    return {"planned": False, "reason": "changes applied without a saved plan; plan to a file and apply it"}


def terraform_apply_plan_decision(saved_plan: bool) -> Dict[str, object]:
    """Decide the Terraform apply-no-saved-plan decision (anti-pattern).

    Args:
        saved_plan: whether apply uses a saved plan file.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if saved_plan:
        return {"clean": True, "reason": "apply uses a saved, reviewed plan file"}
    return {"clean": False, "reason": "apply without a saved plan; plan to a file and apply exactly that"}


def terraform_auto_approve_decision(approved: bool) -> Dict[str, object]:
    """Decide the Terraform auto-approve decision (anti-pattern auto_approve).

    Args:
        approved: whether apply requires explicit approval (not -auto-approve).

    Returns:
        ``{"explicit": bool, "reason": str}``.
    """
    if approved:
        return {"explicit": True, "reason": "apply requires explicit approval, not -auto-approve"}
    return {"explicit": False, "reason": "apply uses -auto-approve; review and approve the plan explicitly"}


def terraform_unpinned_providers_decision(pinned: bool) -> Dict[str, object]:
    """Decide the Terraform unpinned-providers decision (anti-pattern).

    Args:
        pinned: whether provider versions are pinned.

    Returns:
        ``{"pinned": bool, "reason": str}``.
    """
    if pinned:
        return {"pinned": True, "reason": "provider versions pinned for reproducible plans"}
    return {"pinned": False, "reason": "provider versions unpinned; pin them for reproducibility"}


def terraform_locking_decision(lock_enabled: bool) -> Dict[str, object]:
    """Decide the Terraform locking decision (anti-pattern locking_disabled).

    Args:
        lock_enabled: whether state locking is enabled.

    Returns:
        ``{"lock_enabled": bool, "reason": str}``.
    """
    if lock_enabled:
        return {"lock_enabled": True, "reason": "state locking enabled to prevent concurrent apply corruption"}
    return {"lock_enabled": False, "reason": "state locking disabled; enable it for concurrent safety"}


def terraform_one_huge_state_decision(split: bool) -> Dict[str, object]:
    """Decide the Terraform one-huge-state decision (anti-pattern one_huge_state).

    Args:
        split: whether state is split by environment/module rather than one giant file.

    Returns:
        ``{"split": bool, "reason": str}``.
    """
    if split:
        return {"split": True, "reason": "state split per environment/module instead of one giant file"}
    return {"split": False, "reason": "one giant state file; split it per environment or module"}


@dataclass(frozen=True)
class TerraformReview:
    """A deterministic Terraform code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_terraform_code(code: str) -> TerraformReview:
    """Review Terraform code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return TerraformReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: TerraformReview) -> str:
    """Render the Terraform code review report."""
    lines = ["# Terraform Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
