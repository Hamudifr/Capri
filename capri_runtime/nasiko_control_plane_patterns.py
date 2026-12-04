"""Deterministic pattern rules for the nasiko-control-plane skill (S624).

Adopts the nasiko-control-plane ECC skill: the Nasiko CLI lifecycle bridge —
read-only status, consent-gated pinned installation with dry-run preview,
and ownership-checked uninstall under telemetry and secrets boundaries.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_STATUS", "AREA_INSTALL", "AREA_PREVIEW", "AREA_VALIDATION",
    "AREA_UNINSTALL", "AREA_TELEMETRY",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NasikoControlPlaneReview", "review_nasiko_control_plane_code",
    "format_review",
"nasiko_control_plane_patterns_status_check_decision", "nasiko_control_plane_patterns_consent_install_decision", "nasiko_control_plane_patterns_dry_run_preview_decision", "nasiko_control_plane_patterns_validated_artifact_decision", "nasiko_control_plane_patterns_ownership_uninstall_decision", "nasiko_control_plane_patterns_telemetry_boundaries_decision", "nasiko_control_plane_patterns_anti_install_without_consent_decision", "nasiko_control_plane_patterns_anti_unpinned_version_decision", "nasiko_control_plane_patterns_anti_secret_in_args_decision", "nasiko_control_plane_patterns_anti_fallback_to_latest_decision", "nasiko_control_plane_patterns_anti_partial_install_as_success_decision", "nasiko_control_plane_patterns_anti_telemetry_opt_out_decision", ]

AREA_STATUS = "status_check"
AREA_INSTALL = "consent_install"
AREA_PREVIEW = "dry_run_preview"
AREA_VALIDATION = "validated_artifact"
AREA_UNINSTALL = "ownership_uninstall"
AREA_TELEMETRY = "telemetry_boundaries"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STATUS: "Status check: begin with read-only `ecc nasiko status --json`",
    AREA_INSTALL: "Consent install: require explicit user consent and `--yes` for every installation",
    AREA_PREVIEW: "Dry-run preview: preview the pinned version before any install or uninstall",
    AREA_VALIDATION: "Validated artifact: verify version, registry origin, digest, and destination before running",
    AREA_UNINSTALL: "Ownership uninstall: remove only still-qualified ECC-managed binaries after preview",
    AREA_TELEMETRY: "Telemetry boundaries: telemetry and sharing are opt-in and separately disclosed",
}

IDIOMS: Dict[str, str] = {
    AREA_STATUS: "Start with a read-only status check before any lifecycle action",
    AREA_INSTALL: "Install only with explicit consent and the pinned qualified version",
    AREA_PREVIEW: "Preview every install and uninstall with --dry-run first",
    AREA_VALIDATION: "Validate version, registry, digest, and destination before executing the artifact",
    AREA_UNINSTALL: "Uninstall only still-qualified ECC-managed binaries after a dry-run",
    AREA_TELEMETRY: "Keep telemetry and sharing opt-in, separately disclosed, and secret-free",
}


def _install_without_consent(code: str) -> bool:
    return bool(re.search(r"(?i)(install|consent|yes)", code)) and bool(
        re.search(r"(?i)(install.*without.*consent|install.*without.*yes|consent.*skipped)", code)
    ) and not bool(re.search(r"(?i)(consent.*obtained|explicit.*consent)", code))


def _unpinned_version(code: str) -> bool:
    return bool(re.search(r"(?i)(version|pin|qualified)", code)) and bool(
        re.search(r"(?i)(install.*latest|unpinned.*version|version.*not.*pinned)", code)
    ) and not bool(re.search(r"(?i)(pinned.*version|qualified.*version)", code))


def _secret_in_args(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|credential|key|token)", code)) and bool(
        re.search(r"(?i)(secret.*in.*arguments|credential.*in.*logs|key.*in.*skill.*output|token.*persisted)", code)
    ) and not bool(re.search(r"(?i)(secrets.*never.*in.*args|credentials.*protected)", code))


def _fallback_to_latest(code: str) -> bool:
    return bool(re.search(r"(?i)(fallback|latest|validation)", code)) and bool(
        re.search(r"(?i)(fallback.*to.*latest|fall.*back.*to.*unqualified|fallback.*latest.*used)", code)
    ) and not bool(re.search(r"(?i)(stop.*without.*executing|no.*fallback)", code))


def _partial_install_as_success(code: str) -> bool:
    return bool(re.search(r"(?i)(install|partial|ambiguous)", code)) and bool(
        re.search(r"(?i)(partial.*install.*as.*success|ambiguous.*install.*treated.*as.*success)", code)
    ) and not bool(re.search(r"(?i)(partial.*install.*detected|ambiguous.*install.*flagged)", code))


def _telemetry_opt_out(code: str) -> bool:
    return bool(re.search(r"(?i)(telemetry|sharing|opt.?in)", code)) and bool(
        re.search(r"(?i)(telemetry.*not.*opt.?in|sharing.*enabled.*without.*disclosure|install.*as.*telemetry.*consent)", code)
    ) and not bool(re.search(r"(?i)(telemetry.*opt.?in|separately.*disclosed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "install_without_consent": "The CLI is installed without explicit user consent or --yes",
    "unpinned_version": "An unpinned or latest version is installed instead of the qualified pinned version",
    "secret_in_args": "Secrets or credentials appear in arguments, logs, or skill output",
    "fallback_to_latest": "A failed validation falls back to latest instead of stopping",
    "partial_install_as_success": "A partial or ambiguous installation is treated as success",
    "telemetry_opt_out": "Telemetry or sharing is enabled without separate opt-in disclosure",
}

_ANTI_CHECKS = {
    "install_without_consent": _install_without_consent,
    "unpinned_version": _unpinned_version,
    "secret_in_args": _secret_in_args,
    "fallback_to_latest": _fallback_to_latest,
    "partial_install_as_success": _partial_install_as_success,
    "telemetry_opt_out": _telemetry_opt_out,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_STATUS: ("status", "read-only", "inspect", "present"),
        AREA_INSTALL: ("install", "consent", "yes"),
        AREA_PREVIEW: ("preview", "dry-run", "dry run"),
        AREA_VALIDATION: ("validate", "digest", "registry", "destination"),
        AREA_UNINSTALL: ("uninstall", "remove", "ownership"),
        AREA_TELEMETRY: ("telemetry", "sharing", "opt-in"),
    }
    for area in (AREA_STATUS, AREA_INSTALL, AREA_PREVIEW, AREA_VALIDATION,
                 AREA_UNINSTALL, AREA_TELEMETRY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STATUS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STATUS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def nasiko_control_plane_patterns_status_check_decision(ok: bool) -> dict:
    """Decide the status_check decision.

    Grounded in the nasiko_control_plane_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"status_check": bool, "reason": str}``.
    """
    if ok:
        return {"status_check": True, "reason": "Start with a read-only status check before any lifecycle action"}
    return {"status_check": False, "reason": "the status_check idiom is not satisfied"}
def nasiko_control_plane_patterns_consent_install_decision(ok: bool) -> dict:
    """Decide the consent_install decision.

    Grounded in the nasiko_control_plane_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"consent_install": bool, "reason": str}``.
    """
    if ok:
        return {"consent_install": True, "reason": "Install only with explicit consent and the pinned qualified version"}
    return {"consent_install": False, "reason": "the consent_install idiom is not satisfied"}
def nasiko_control_plane_patterns_dry_run_preview_decision(ok: bool) -> dict:
    """Decide the dry_run_preview decision.

    Grounded in the nasiko_control_plane_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dry_run_preview": bool, "reason": str}``.
    """
    if ok:
        return {"dry_run_preview": True, "reason": "Preview every install and uninstall with --dry-run first"}
    return {"dry_run_preview": False, "reason": "the dry_run_preview idiom is not satisfied"}
def nasiko_control_plane_patterns_validated_artifact_decision(ok: bool) -> dict:
    """Decide the validated_artifact decision.

    Grounded in the nasiko_control_plane_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"validated_artifact": bool, "reason": str}``.
    """
    if ok:
        return {"validated_artifact": True, "reason": "Validate version, registry, digest, and destination before executing the artifact"}
    return {"validated_artifact": False, "reason": "the validated_artifact idiom is not satisfied"}
def nasiko_control_plane_patterns_ownership_uninstall_decision(ok: bool) -> dict:
    """Decide the ownership_uninstall decision.

    Grounded in the nasiko_control_plane_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ownership_uninstall": bool, "reason": str}``.
    """
    if ok:
        return {"ownership_uninstall": True, "reason": "Uninstall only still-qualified ECC-managed binaries after a dry-run"}
    return {"ownership_uninstall": False, "reason": "the ownership_uninstall idiom is not satisfied"}
def nasiko_control_plane_patterns_telemetry_boundaries_decision(ok: bool) -> dict:
    """Decide the telemetry_boundaries decision.

    Grounded in the nasiko_control_plane_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"telemetry_boundaries": bool, "reason": str}``.
    """
    if ok:
        return {"telemetry_boundaries": True, "reason": "Keep telemetry and sharing opt-in, separately disclosed, and secret-free"}
    return {"telemetry_boundaries": False, "reason": "the telemetry_boundaries idiom is not satisfied"}
def nasiko_control_plane_patterns_anti_install_without_consent_decision(clean: bool) -> dict:
    """Decide the nasiko_control_plane_patterns anti-install_without_consent decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The CLI is installed without explicit user consent or --yes"}
    return {"clean": False, "reason": "anti-pattern present: The CLI is installed without explicit user consent or --yes"}
def nasiko_control_plane_patterns_anti_unpinned_version_decision(clean: bool) -> dict:
    """Decide the nasiko_control_plane_patterns anti-unpinned_version decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An unpinned or latest version is installed instead of the qualified pinned version"}
    return {"clean": False, "reason": "anti-pattern present: An unpinned or latest version is installed instead of the qualified pinned version"}
def nasiko_control_plane_patterns_anti_secret_in_args_decision(clean: bool) -> dict:
    """Decide the nasiko_control_plane_patterns anti-secret_in_args decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Secrets or credentials appear in arguments, logs, or skill output"}
    return {"clean": False, "reason": "anti-pattern present: Secrets or credentials appear in arguments, logs, or skill output"}
def nasiko_control_plane_patterns_anti_fallback_to_latest_decision(clean: bool) -> dict:
    """Decide the nasiko_control_plane_patterns anti-fallback_to_latest decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A failed validation falls back to latest instead of stopping"}
    return {"clean": False, "reason": "anti-pattern present: A failed validation falls back to latest instead of stopping"}
def nasiko_control_plane_patterns_anti_partial_install_as_success_decision(clean: bool) -> dict:
    """Decide the nasiko_control_plane_patterns anti-partial_install_as_success decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A partial or ambiguous installation is treated as success"}
    return {"clean": False, "reason": "anti-pattern present: A partial or ambiguous installation is treated as success"}
def nasiko_control_plane_patterns_anti_telemetry_opt_out_decision(clean: bool) -> dict:
    """Decide the nasiko_control_plane_patterns anti-telemetry_opt_out decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Telemetry or sharing is enabled without separate opt-in disclosure"}
    return {"clean": False, "reason": "anti-pattern present: Telemetry or sharing is enabled without separate opt-in disclosure"}


@dataclass(frozen=True)
class NasikoControlPlaneReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nasiko_control_plane_code(code: str) -> NasikoControlPlaneReview:
    area = classify_pattern_area(code)
    return NasikoControlPlaneReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: NasikoControlPlaneReview) -> str:
    lines = [
        "# Nasiko Control Plane Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
