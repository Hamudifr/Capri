"""Deterministic pattern rules for the hermes-imports skill (S603).

Adopts the hermes-imports ECC skill: converting local Hermes operator
workflows into sanitized ECC skills and release-pack artifacts without
leaking private workspace state, credentials, or local-only paths.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_IDENTIFICATION", "AREA_SANITIZATION", "AREA_PATHS",
    "AREA_ROLE_LABELS", "AREA_CONTRACT", "AREA_RISK",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "HermesImportsReview", "review_hermes_imports_code", "format_review",
"hermes_imports_patterns_workflow_identification_decision", "hermes_imports_patterns_sanitization_scan_decision", "hermes_imports_patterns_path_conversion_decision", "hermes_imports_patterns_role_labeling_decision", "hermes_imports_patterns_output_contract_decision", "hermes_imports_patterns_risk_assessment_decision", "hermes_imports_patterns_anti_raw_export_shipped_decision", "hermes_imports_patterns_anti_local_paths_kept_decision", "hermes_imports_patterns_anti_credentials_shipped_decision", "hermes_imports_patterns_anti_private_names_kept_decision", "hermes_imports_patterns_anti_no_pr_scan_decision", "hermes_imports_patterns_anti_private_state_required_decision", ]

AREA_IDENTIFICATION = "workflow_identification"
AREA_SANITIZATION = "sanitization_scan"
AREA_PATHS = "path_conversion"
AREA_ROLE_LABELS = "role_labeling"
AREA_CONTRACT = "output_contract"
AREA_RISK = "risk_assessment"

PATTERN_AREAS: Dict[str, str] = {
    AREA_IDENTIFICATION: "Identification: spot the repeatable operator loop that is ready to become an ECC skill",
    AREA_SANITIZATION: "Sanitization: scan for absolute paths, secrets, private names, and private data before shipping",
    AREA_PATHS: "Path conversion: rewrite local paths as repo-relative paths or placeholders",
    AREA_ROLE_LABELS: "Role labeling: replace live account names with role labels like operator or workspace owner",
    AREA_CONTRACT: "Output contract: return skill name, summary, inputs, removed private inputs, risks, and files",
    AREA_RISK: "Risk assessment: state remaining risks and keep workflows that need private state local",
}

IDIOMS: Dict[str, str] = {
    AREA_IDENTIFICATION: "Identify the repeatable operator loop before converting anything",
    AREA_SANITIZATION: "Run a secret and local-path scan before opening a PR",
    AREA_PATHS: "Convert local paths to repo-relative paths or placeholders",
    AREA_ROLE_LABELS: "Describe credentials by provider name and accounts by role labels",
    AREA_CONTRACT: "Return the full output contract with private inputs explicitly removed",
    AREA_RISK: "Keep workflows that require private state local and state the remaining risks",
}


def _raw_export_shipped(code: str) -> bool:
    return bool(re.search(r"(?i)(export|workspace|ship)", code)) and bool(
        re.search(r"(?i)(ship.*raw.*export|raw.*workspace.*export.*committed|export.*shipped.*verbatim)", code)
    ) and not bool(re.search(r"(?i)(raw.*export.*stripped|sanitized.*before.*ship)", code))


def _local_paths_kept(code: str) -> bool:
    return bool(re.search(r"(?i)(path|local|repo)", code)) and bool(
        re.search(r"(?i)(local.*path.*kept|absolute.*path.*shipped|~/.hermes.*shipped)", code)
    ) and not bool(re.search(r"(?i)(path.*converted|repo-relative)", code))


def _credentials_shipped(code: str) -> bool:
    return bool(re.search(r"(?i)(token|credential|key|secret)", code)) and bool(
        re.search(r"(?i)(token.*shipped|credential.*in.*skill|api.*key.*committed)", code)
    ) and not bool(re.search(r"(?i)(credential.*removed|token.*stripped)", code))


def _private_names_kept(code: str) -> bool:
    return bool(re.search(r"(?i)(name|account|client)", code)) and bool(
        re.search(r"(?i)(live.*account.*name.*kept|client.*name.*shipped|personal.*name.*shipped)", code)
    ) and not bool(re.search(r"(?i)(role.*label|account.*labeled)", code))


def _no_pr_scan(code: str) -> bool:
    return bool(re.search(r"(?i)(scan|pr|check)", code)) and bool(
        re.search(r"(?i)(no.*pre.*pr.*scan|scan.*skipped|commit.*without.*scan)", code)
    ) and not bool(re.search(r"(?i)(scan.*run.*before.*pr|pre-pr.*scan)", code))


def _private_state_required(code: str) -> bool:
    return bool(re.search(r"(?i)(workflow|private|state)", code)) and bool(
        re.search(r"(?i)(workflow.*requires.*private.*state.*shipped|ship.*workflow.*needs.*private)", code)
    ) and not bool(re.search(r"(?i)(keep.*local|private.*state.*kept.*local)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "raw_export_shipped": "Raw workspace exports are shipped verbatim instead of stripped of private state",
    "local_paths_kept": "Local absolute paths are kept in the shipped skill",
    "credentials_shipped": "Tokens, API keys, or OAuth files are shipped inside the skill",
    "private_names_kept": "Live account or client names are kept instead of role labels",
    "no_pr_scan": "The import is committed without a secret and local-path scan before the PR",
    "private_state_required": "A workflow that needs private state to make sense is shipped instead of kept local",
}

_ANTI_CHECKS = {
    "raw_export_shipped": _raw_export_shipped,
    "local_paths_kept": _local_paths_kept,
    "credentials_shipped": _credentials_shipped,
    "private_names_kept": _private_names_kept,
    "no_pr_scan": _no_pr_scan,
    "private_state_required": _private_state_required,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_IDENTIFICATION: ("workflow", "repeatable", "loop", "identify"),
        AREA_SANITIZATION: ("sanitiz", "scan", "checklist", "secret"),
        AREA_PATHS: ("path", "repo-relative", "placeholder"),
        AREA_ROLE_LABELS: ("role", "account", "label"),
        AREA_CONTRACT: ("output contract", "return", "handoff"),
        AREA_RISK: ("risk", "remaining", "local"),
    }
    for area in (AREA_IDENTIFICATION, AREA_SANITIZATION, AREA_PATHS,
                 AREA_ROLE_LABELS, AREA_CONTRACT, AREA_RISK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_IDENTIFICATION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_IDENTIFICATION])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def hermes_imports_patterns_workflow_identification_decision(ok: bool) -> dict:
    """Decide the workflow_identification decision.

    Grounded in the hermes_imports_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"workflow_identification": bool, "reason": str}``.
    """
    if ok:
        return {"workflow_identification": True, "reason": "Identify the repeatable operator loop before converting anything"}
    return {"workflow_identification": False, "reason": "the workflow_identification idiom is not satisfied"}
def hermes_imports_patterns_sanitization_scan_decision(ok: bool) -> dict:
    """Decide the sanitization_scan decision.

    Grounded in the hermes_imports_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sanitization_scan": bool, "reason": str}``.
    """
    if ok:
        return {"sanitization_scan": True, "reason": "Run a secret and local-path scan before opening a PR"}
    return {"sanitization_scan": False, "reason": "the sanitization_scan idiom is not satisfied"}
def hermes_imports_patterns_path_conversion_decision(ok: bool) -> dict:
    """Decide the path_conversion decision.

    Grounded in the hermes_imports_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"path_conversion": bool, "reason": str}``.
    """
    if ok:
        return {"path_conversion": True, "reason": "Convert local paths to repo-relative paths or placeholders"}
    return {"path_conversion": False, "reason": "the path_conversion idiom is not satisfied"}
def hermes_imports_patterns_role_labeling_decision(ok: bool) -> dict:
    """Decide the role_labeling decision.

    Grounded in the hermes_imports_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"role_labeling": bool, "reason": str}``.
    """
    if ok:
        return {"role_labeling": True, "reason": "Describe credentials by provider name and accounts by role labels"}
    return {"role_labeling": False, "reason": "the role_labeling idiom is not satisfied"}
def hermes_imports_patterns_output_contract_decision(ok: bool) -> dict:
    """Decide the output_contract decision.

    Grounded in the hermes_imports_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"output_contract": bool, "reason": str}``.
    """
    if ok:
        return {"output_contract": True, "reason": "Return the full output contract with private inputs explicitly removed"}
    return {"output_contract": False, "reason": "the output_contract idiom is not satisfied"}
def hermes_imports_patterns_risk_assessment_decision(ok: bool) -> dict:
    """Decide the risk_assessment decision.

    Grounded in the hermes_imports_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"risk_assessment": bool, "reason": str}``.
    """
    if ok:
        return {"risk_assessment": True, "reason": "Keep workflows that require private state local and state the remaining risks"}
    return {"risk_assessment": False, "reason": "the risk_assessment idiom is not satisfied"}
def hermes_imports_patterns_anti_raw_export_shipped_decision(clean: bool) -> dict:
    """Decide the hermes_imports_patterns anti-raw_export_shipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Raw workspace exports are shipped verbatim instead of stripped of private state"}
    return {"clean": False, "reason": "anti-pattern present: Raw workspace exports are shipped verbatim instead of stripped of private state"}
def hermes_imports_patterns_anti_local_paths_kept_decision(clean: bool) -> dict:
    """Decide the hermes_imports_patterns anti-local_paths_kept decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Local absolute paths are kept in the shipped skill"}
    return {"clean": False, "reason": "anti-pattern present: Local absolute paths are kept in the shipped skill"}
def hermes_imports_patterns_anti_credentials_shipped_decision(clean: bool) -> dict:
    """Decide the hermes_imports_patterns anti-credentials_shipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tokens, API keys, or OAuth files are shipped inside the skill"}
    return {"clean": False, "reason": "anti-pattern present: Tokens, API keys, or OAuth files are shipped inside the skill"}
def hermes_imports_patterns_anti_private_names_kept_decision(clean: bool) -> dict:
    """Decide the hermes_imports_patterns anti-private_names_kept decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Live account or client names are kept instead of role labels"}
    return {"clean": False, "reason": "anti-pattern present: Live account or client names are kept instead of role labels"}
def hermes_imports_patterns_anti_no_pr_scan_decision(clean: bool) -> dict:
    """Decide the hermes_imports_patterns anti-no_pr_scan decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The import is committed without a secret and local-path scan before the PR"}
    return {"clean": False, "reason": "anti-pattern present: The import is committed without a secret and local-path scan before the PR"}
def hermes_imports_patterns_anti_private_state_required_decision(clean: bool) -> dict:
    """Decide the hermes_imports_patterns anti-private_state_required decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A workflow that needs private state to make sense is shipped instead of kept local"}
    return {"clean": False, "reason": "anti-pattern present: A workflow that needs private state to make sense is shipped instead of kept local"}


@dataclass(frozen=True)
class HermesImportsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_hermes_imports_code(code: str) -> HermesImportsReview:
    area = classify_pattern_area(code)
    return HermesImportsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: HermesImportsReview) -> str:
    lines = [
        "# Hermes Imports Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
