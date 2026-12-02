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
]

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
