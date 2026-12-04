"""Platform Factory patterns core (S539).

Deterministic, stdlib-only model of ECC's `platform-factory` skill:
building deterministic OCI images, SBOM/provenance evidence, and
hardened container or microVM runs from a compiled executable with
the Platform Factory (pf) CLI — detect, plan, freeze, build, verify,
run, launch — plus the companion freeze-guard hook. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> platform area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (build before freeze, skip verify, unreviewed
  plugins, ambiguity bypass, secrets in inputs, unreviewed hook
  config, hand-edited lock, unauthorized launch, no dry run),
* ``PlatformFactoryReview`` / ``review_platform_factory_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_WORKFLOW", "AREA_FREEZE", "AREA_VERIFY", "AREA_SECURITY", "AREA_HOOKS", "AREA_AUTH",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PlatformFactoryReview", "review_platform_factory_code", "format_review",
"platform_factory_patterns_workflow_decision", "platform_factory_patterns_freeze_gate_decision", "platform_factory_patterns_verify_gate_decision", "platform_factory_patterns_security_decision", "platform_factory_patterns_hooks_decision", "platform_factory_patterns_authorization_decision", "platform_factory_patterns_anti_build_before_freeze_decision", "platform_factory_patterns_anti_skip_verify_decision", "platform_factory_patterns_anti_unreviewed_plugins_decision", "platform_factory_patterns_anti_ambiguity_bypass_decision", "platform_factory_patterns_anti_secrets_in_inputs_decision", "platform_factory_patterns_anti_unreviewed_hook_config_decision", "platform_factory_patterns_anti_hand_edited_lock_decision", "platform_factory_patterns_anti_unauthorized_launch_decision", "platform_factory_patterns_anti_no_dry_run_decision", ]

AREA_WORKFLOW = "workflow"
AREA_FREEZE = "freeze_gate"
AREA_VERIFY = "verify_gate"
AREA_SECURITY = "security"
AREA_HOOKS = "hooks"
AREA_AUTH = "authorization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_WORKFLOW: "Workflow: detect, plan, freeze, build, verify, run, launch",
    AREA_FREEZE: "Freeze gate: freeze before build after any manifest change",
    AREA_VERIFY: "Verify gate: pf verify is the release gate; a build is not done until verify passes",
    AREA_SECURITY: "Security: no secrets in build inputs; inputs end up in image and evidence",
    AREA_HOOKS: "Hooks: callbacks are opt-in via an explicitly reviewed config file",
    AREA_AUTH: "Authorization: confirm target, image reference, and effects before publish/deploy/launch",
}

IDIOMS: Dict[str, str] = {
    AREA_WORKFLOW: "Run the pf workflow in order: detect, plan, freeze, build, verify, run",
    AREA_FREEZE: "Freeze dependencies before building after any manifest change",
    AREA_VERIFY: "Treat pf verify as the release gate",
    AREA_SECURITY: "Never add secrets to build inputs",
    AREA_HOOKS: "Run callbacks only from an explicitly reviewed config file",
    AREA_AUTH: "Confirm target, image reference, and effects before outward-facing actions",
}


def _build_before_freeze(code: str) -> bool:
    return bool(re.search(r"(?i)(build|freeze|manifest)", code)) and bool(
        re.search(r"(?i)(build.*before.*freeze|build.*without.*freeze|skip.*freeze.*build)", code)
    ) and not bool(re.search(r"(?i)(freeze.*before.*build|freeze.*first)", code))


def _skip_verify(code: str) -> bool:
    return bool(re.search(r"(?i)(verify|build)", code)) and bool(
        re.search(r"(?i)(skip.*verify|no.*verify.*gate|verify.*omitted)", code)
    ) and not bool(re.search(r"(?i)(verify.*gate.*passed|pf.*verify.*ran|verify.*gate.*met)", code))


def _unreviewed_plugins(code: str) -> bool:
    return bool(re.search(r"(?i)(plugin|detect)", code)) and bool(
        re.search(r"(?i)(unreviewed.*plugin|plugin.*without.*review|no.*plugin.*review)", code)
    ) and not bool(re.search(r"(?i)(\breviewed\b.*plugin|review.*the.*plugin|plugin.*\breviewed\b)", code))


def _ambiguity_bypass(code: str) -> bool:
    return bool(re.search(r"(?i)(ambiguous|accept.?ambiguous)", code)) and bool(
        re.search(r"(?i)(bypass.*ambiguity|accept.*ambiguous.*without.*confirm|ignore.*ambiguity)", code)
    ) and not bool(re.search(r"(?i)(confirm.*the.*ambiguity|ask.*the.*user.*first|confirm.*with.*user)", code))


def _secrets_in_inputs(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|input)", code)) and bool(
        re.search(r"(?i)(secret.*in.*input|add.*secret.*build|secret.*to.*inputs)", code)
    ) and not bool(re.search(r"(?i)(no.*secret.*in.*input|exclude.*secrets)", code))


def _unreviewed_hook_config(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|callback)", code)) and bool(
        re.search(r"(?i)(unreviewed.*hook|hook.*config.*unreviewed|no.*review.*hook)", code)
    ) and not bool(re.search(r"(?i)(hook.*config.*\breviewed\b|review.*the.*hook.*config)", code))


def _hand_edited_lock(code: str) -> bool:
    return bool(re.search(r"(?i)(lock|freeze)", code)) and bool(
        re.search(r"(?i)(hand.?edit.*lock|edit.*lock.*manually|manual.*lock.*edit)", code)
    ) and not bool(re.search(r"(?i)(pf.*freeze|re.?run.*freeze)", code))


def _unauthorized_launch(code: str) -> bool:
    return bool(re.search(r"(?i)(publish|deploy|launch|run)", code)) and bool(
        re.search(r"(?i)(launch.*without.*authoriz|publish.*without.*confirm|no.*authoriz.*check)", code)
    ) and not bool(re.search(r"(?i)(confirm.*authoriz|authoriz.*scope)", code))


def _no_dry_run(code: str) -> bool:
    return bool(re.search(r"(?i)(dry.?run|mutation)", code)) and bool(
        re.search(r"(?i)(no.*dry.?run|skip.*dry.?run)", code)
    ) and not bool(re.search(r"(?i)(dry.?run.*first|use.*dry.?run)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "build_before_freeze": "Building after a manifest change without freezing first",
    "skip_verify": "Shipping an image without the pf verify gate",
    "unreviewed_plugins": "Running directory detection with unreviewed plugins",
    "ambiguity_bypass": "Silencing detect ambiguity without confirming the ecosystem",
    "secrets_in_inputs": "Adding secrets to build inputs",
    "unreviewed_hook_config": "Running with an unreviewed hook configuration file",
    "hand_edited_lock": "Hand-editing the freeze lock instead of re-running pf project freeze",
    "unauthorized_launch": "Publishing, deploying, or launching outside the user's authorization",
    "no_dry_run": "Mutating without a dry run where available",
}
_ANTI_CHECKS = {
    "build_before_freeze": _build_before_freeze,
    "skip_verify": _skip_verify,
    "unreviewed_plugins": _unreviewed_plugins,
    "ambiguity_bypass": _ambiguity_bypass,
    "secrets_in_inputs": _secrets_in_inputs,
    "unreviewed_hook_config": _unreviewed_hook_config,
    "hand_edited_lock": _hand_edited_lock,
    "unauthorized_launch": _unauthorized_launch,
    "no_dry_run": _no_dry_run,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_WORKFLOW: ("workflow", "detect", "plan", "run", "launch"),
        AREA_FREEZE: ("freeze gate", "freeze before", "freeze lock", "freeze"),
        AREA_VERIFY: ("verify gate", "pf verify", "verify", "release gate"),
        AREA_SECURITY: ("security", "secret", "build inputs", "evidence"),
        AREA_HOOKS: ("hooks", "callback", "hook config"),
        AREA_AUTH: ("authorization", "authorize", "publish", "deploy"),
    }
    for area in (AREA_SECURITY, AREA_WORKFLOW, AREA_FREEZE, AREA_VERIFY, AREA_HOOKS, AREA_AUTH):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_WORKFLOW


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_WORKFLOW])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def platform_factory_patterns_workflow_decision(ok: bool) -> dict:
    """Decide the workflow decision.

    Grounded in the platform_factory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"workflow": bool, "reason": str}``.
    """
    if ok:
        return {"workflow": True, "reason": "Run the pf workflow in order: detect, plan, freeze, build, verify, run"}
    return {"workflow": False, "reason": "the workflow idiom is not satisfied"}
def platform_factory_patterns_freeze_gate_decision(ok: bool) -> dict:
    """Decide the freeze_gate decision.

    Grounded in the platform_factory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"freeze_gate": bool, "reason": str}``.
    """
    if ok:
        return {"freeze_gate": True, "reason": "Freeze dependencies before building after any manifest change"}
    return {"freeze_gate": False, "reason": "the freeze_gate idiom is not satisfied"}
def platform_factory_patterns_verify_gate_decision(ok: bool) -> dict:
    """Decide the verify_gate decision.

    Grounded in the platform_factory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verify_gate": bool, "reason": str}``.
    """
    if ok:
        return {"verify_gate": True, "reason": "Treat pf verify as the release gate"}
    return {"verify_gate": False, "reason": "the verify_gate idiom is not satisfied"}
def platform_factory_patterns_security_decision(ok: bool) -> dict:
    """Decide the security decision.

    Grounded in the platform_factory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security": bool, "reason": str}``.
    """
    if ok:
        return {"security": True, "reason": "Never add secrets to build inputs"}
    return {"security": False, "reason": "the security idiom is not satisfied"}
def platform_factory_patterns_hooks_decision(ok: bool) -> dict:
    """Decide the hooks decision.

    Grounded in the platform_factory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hooks": bool, "reason": str}``.
    """
    if ok:
        return {"hooks": True, "reason": "Run callbacks only from an explicitly reviewed config file"}
    return {"hooks": False, "reason": "the hooks idiom is not satisfied"}
def platform_factory_patterns_authorization_decision(ok: bool) -> dict:
    """Decide the authorization decision.

    Grounded in the platform_factory_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authorization": bool, "reason": str}``.
    """
    if ok:
        return {"authorization": True, "reason": "Confirm target, image reference, and effects before outward-facing actions"}
    return {"authorization": False, "reason": "the authorization idiom is not satisfied"}
def platform_factory_patterns_anti_build_before_freeze_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-build_before_freeze decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Building after a manifest change without freezing first"}
    return {"clean": False, "reason": "anti-pattern present: Building after a manifest change without freezing first"}
def platform_factory_patterns_anti_skip_verify_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-skip_verify decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Shipping an image without the pf verify gate"}
    return {"clean": False, "reason": "anti-pattern present: Shipping an image without the pf verify gate"}
def platform_factory_patterns_anti_unreviewed_plugins_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-unreviewed_plugins decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running directory detection with unreviewed plugins"}
    return {"clean": False, "reason": "anti-pattern present: Running directory detection with unreviewed plugins"}
def platform_factory_patterns_anti_ambiguity_bypass_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-ambiguity_bypass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Silencing detect ambiguity without confirming the ecosystem"}
    return {"clean": False, "reason": "anti-pattern present: Silencing detect ambiguity without confirming the ecosystem"}
def platform_factory_patterns_anti_secrets_in_inputs_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-secrets_in_inputs decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Adding secrets to build inputs"}
    return {"clean": False, "reason": "anti-pattern present: Adding secrets to build inputs"}
def platform_factory_patterns_anti_unreviewed_hook_config_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-unreviewed_hook_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running with an unreviewed hook configuration file"}
    return {"clean": False, "reason": "anti-pattern present: Running with an unreviewed hook configuration file"}
def platform_factory_patterns_anti_hand_edited_lock_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-hand_edited_lock decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hand-editing the freeze lock instead of re-running pf project freeze"}
    return {"clean": False, "reason": "anti-pattern present: Hand-editing the freeze lock instead of re-running pf project freeze"}
def platform_factory_patterns_anti_unauthorized_launch_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-unauthorized_launch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Publishing, deploying, or launching outside the user's authorization"}
    return {"clean": False, "reason": "anti-pattern present: Publishing, deploying, or launching outside the user's authorization"}
def platform_factory_patterns_anti_no_dry_run_decision(clean: bool) -> dict:
    """Decide the platform_factory_patterns anti-no_dry_run decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutating without a dry run where available"}
    return {"clean": False, "reason": "anti-pattern present: Mutating without a dry run where available"}


@dataclass(frozen=True)
class PlatformFactoryReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_platform_factory_code(code: str) -> PlatformFactoryReview:
    area = classify_pattern_area(code)
    return PlatformFactoryReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PlatformFactoryReview) -> str:
    lines = ["# Platform Factory Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
