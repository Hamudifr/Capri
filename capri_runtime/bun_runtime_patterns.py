"""Bun Runtime patterns core (S570).

Deterministic, stdlib-only model of ECC's `bun-runtime` skill: Bun as
runtime, package manager, bundler, and test runner — choosing Bun vs
Node, migration notes, and Vercel support. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> bun area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no version check, npm scripts instead of bun run,
  lockfile not committed, node command kept, native addon assumed
  compatible, audit fix applied blindly);
* ``BunRuntimeReview`` / ``review_bun_runtime_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SELECT", "AREA_RUNTIME", "AREA_PACKAGE", "AREA_BUNDLE", "AREA_TEST", "AREA_VERCEL",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BunRuntimeReview", "review_bun_runtime_code", "format_review",
"bun_runtime_patterns_runtime_selection_decision", "bun_runtime_patterns_runtime_usage_decision", "bun_runtime_patterns_package_management_decision", "bun_runtime_patterns_bundling_decision", "bun_runtime_patterns_testing_decision", "bun_runtime_patterns_vercel_deploy_decision", "bun_runtime_patterns_anti_no_version_check_decision", "bun_runtime_patterns_anti_npm_scripts_instead_decision", "bun_runtime_patterns_anti_lockfile_not_committed_decision", "bun_runtime_patterns_anti_node_command_kept_decision", "bun_runtime_patterns_anti_native_addon_assumed_decision", "bun_runtime_patterns_anti_audit_fix_blind_decision", ]

AREA_SELECT = "runtime_selection"
AREA_RUNTIME = "runtime_usage"
AREA_PACKAGE = "package_management"
AREA_BUNDLE = "bundling"
AREA_TEST = "testing"
AREA_VERCEL = "vercel_deploy"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SELECT: "Runtime selection: prefer Bun for new JS/TS, Node for ecosystem compatibility",
    AREA_RUNTIME: "Runtime usage: bun run / bun script.ts, Node built-ins, native TS execution",
    AREA_PACKAGE: "Package management: bun install/add/remove, bun.lock, bun pm, audit, dedupe, prune",
    AREA_BUNDLE: "Bundling: built-in bundler and transpiler for apps and libraries",
    AREA_TEST: "Testing: bun test with Jest-like API and CI flags (changed, isolate, parallel, shard)",
    AREA_VERCEL: "Vercel deploy: bunVersion in vercel.json, frozen-lockfile installs, build command",
}

IDIOMS: Dict[str, str] = {
    AREA_SELECT: "Choose Bun vs Node by ecosystem compatibility needs first",
    AREA_RUNTIME: "Check bun --version before relying on flag names",
    AREA_PACKAGE: "Commit bun.lock and treat audit fix as a modifying install",
    AREA_BUNDLE: "Use the built-in bundler before adding tooling",
    AREA_TEST: "Use bun test with CI-appropriate flags",
    AREA_VERCEL: "Pin bunVersion and use --frozen-lockfile for reproducible deploys",
}


def _no_version_check(code: str) -> bool:
    return bool(re.search(r"(?i)(bun|runtime)", code)) and bool(
        re.search(r"(?i)(no.*version.*check|version.*not.*checked|flag.*names.*assumed)", code)
    ) and not bool(re.search(r"(?i)(bun.*--version|version.*checked|bun.*--version.*run)", code))


def _npm_scripts_instead(code: str) -> bool:
    return bool(re.search(r"(?i)(script|run)", code)) and bool(
        re.search(r"(?i)(npm.*run.*instead.*of.*bun|npm.*scripts.*kept.*in.*bun.*project|npm.*run.*bun.*project)", code)
    ) and not bool(re.search(r"(?i)(bun.*run.*used|bun.*scripts)", code))


def _lockfile_not_committed(code: str) -> bool:
    return bool(re.search(r"(?i)(lockfile|bun.lock|commit)", code)) and bool(
        re.search(r"(?i)(lockfile.*not.*committed|bun.lock.*ignored|lockfile.*uncommitted)", code)
    ) and not bool(re.search(r"(?i)(committed.*and.*tracked|lockfile.*committed.*reproducible)", code))


def _node_command_kept(code: str) -> bool:
    return bool(re.search(r"(?i)(node|command)", code)) and bool(
        re.search(r"(?i)(node.*script.*kept.*in.*bun.*project|node.*command.*instead.*of.*bun|node.*run.*kept|node.*command.*kept.*in.*bun.*project)", code)
    ) and not bool(re.search(r"(?i)(bun.*run.*or.*bun.*script|bun.*command.*used)", code))


def _native_addon_assumed(code: str) -> bool:
    return bool(re.search(r"(?i)(native|addon|node.:)", code)) and bool(
        re.search(r"(?i)(native.*addon.*assumed.*compatible|node.*internals.*assumed.*work|addon.*assumed.*ok)", code)
    ) and not bool(re.search(r"(?i)(verified.*before.*depending|addon.*verified|compatibility.*checked)", code))


def _audit_fix_blind(code: str) -> bool:
    return bool(re.search(r"(?i)(audit|fix)", code)) and bool(
        re.search(r"(?i)(audit.*fix.*blind|bun.*audit.*fix.*without.*review|fix.*applied.*unreviewed)", code)
    ) and not bool(re.search(r"(?i)(audit.*fix.*reviewed|fix.*reviewed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_version_check": "Relying on Bun CLI flags without checking bun --version first",
    "npm_scripts_instead": "Keeping npm run scripts in a Bun project instead of bun run",
    "lockfile_not_committed": "Not committing bun.lock, breaking reproducible installs",
    "node_command_kept": "Keeping node script commands in a Bun project instead of bun",
    "native_addon_assumed": "Assuming native addons and Node internals work under Bun without verification",
    "audit_fix_blind": "Applying bun audit fix without reviewing it as a modifying install",
}
_ANTI_CHECKS = {
    "no_version_check": _no_version_check,
    "npm_scripts_instead": _npm_scripts_instead,
    "lockfile_not_committed": _lockfile_not_committed,
    "node_command_kept": _node_command_kept,
    "native_addon_assumed": _native_addon_assumed,
    "audit_fix_blind": _audit_fix_blind,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SELECT: ("select", "choose", "bun vs node", "when to use", "prefer"),
        AREA_RUNTIME: ("runtime", "bun run", "bun script", "node built", "bun --version"),
        AREA_PACKAGE: ("package", "install", "bun.lock", "audit", "dedupe", "prune"),
        AREA_BUNDLE: ("bundl", "transpile", "build"),
        AREA_TEST: ("test", "bun test", "jest"),
        AREA_VERCEL: ("vercel", "deploy", "bunversion", "frozen"),
    }
    for area in (AREA_SELECT, AREA_RUNTIME, AREA_PACKAGE, AREA_BUNDLE, AREA_TEST, AREA_VERCEL):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SELECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SELECT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def bun_runtime_patterns_runtime_selection_decision(ok: bool) -> dict:
    """Decide the runtime_selection decision.

    Grounded in the bun_runtime_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"runtime_selection": bool, "reason": str}``.
    """
    if ok:
        return {"runtime_selection": True, "reason": "Choose Bun vs Node by ecosystem compatibility needs first"}
    return {"runtime_selection": False, "reason": "the runtime_selection idiom is not satisfied"}
def bun_runtime_patterns_runtime_usage_decision(ok: bool) -> dict:
    """Decide the runtime_usage decision.

    Grounded in the bun_runtime_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"runtime_usage": bool, "reason": str}``.
    """
    if ok:
        return {"runtime_usage": True, "reason": "Check bun --version before relying on flag names"}
    return {"runtime_usage": False, "reason": "the runtime_usage idiom is not satisfied"}
def bun_runtime_patterns_package_management_decision(ok: bool) -> dict:
    """Decide the package_management decision.

    Grounded in the bun_runtime_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"package_management": bool, "reason": str}``.
    """
    if ok:
        return {"package_management": True, "reason": "Commit bun.lock and treat audit fix as a modifying install"}
    return {"package_management": False, "reason": "the package_management idiom is not satisfied"}
def bun_runtime_patterns_bundling_decision(ok: bool) -> dict:
    """Decide the bundling decision.

    Grounded in the bun_runtime_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bundling": bool, "reason": str}``.
    """
    if ok:
        return {"bundling": True, "reason": "Use the built-in bundler before adding tooling"}
    return {"bundling": False, "reason": "the bundling idiom is not satisfied"}
def bun_runtime_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the bun_runtime_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Use bun test with CI-appropriate flags"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def bun_runtime_patterns_vercel_deploy_decision(ok: bool) -> dict:
    """Decide the vercel_deploy decision.

    Grounded in the bun_runtime_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"vercel_deploy": bool, "reason": str}``.
    """
    if ok:
        return {"vercel_deploy": True, "reason": "Pin bunVersion and use --frozen-lockfile for reproducible deploys"}
    return {"vercel_deploy": False, "reason": "the vercel_deploy idiom is not satisfied"}
def bun_runtime_patterns_anti_no_version_check_decision(clean: bool) -> dict:
    """Decide the bun_runtime_patterns anti-no_version_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Relying on Bun CLI flags without checking bun --version first"}
    return {"clean": False, "reason": "anti-pattern present: Relying on Bun CLI flags without checking bun --version first"}
def bun_runtime_patterns_anti_npm_scripts_instead_decision(clean: bool) -> dict:
    """Decide the bun_runtime_patterns anti-npm_scripts_instead decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Keeping npm run scripts in a Bun project instead of bun run"}
    return {"clean": False, "reason": "anti-pattern present: Keeping npm run scripts in a Bun project instead of bun run"}
def bun_runtime_patterns_anti_lockfile_not_committed_decision(clean: bool) -> dict:
    """Decide the bun_runtime_patterns anti-lockfile_not_committed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Not committing bun.lock, breaking reproducible installs"}
    return {"clean": False, "reason": "anti-pattern present: Not committing bun.lock, breaking reproducible installs"}
def bun_runtime_patterns_anti_node_command_kept_decision(clean: bool) -> dict:
    """Decide the bun_runtime_patterns anti-node_command_kept decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Keeping node script commands in a Bun project instead of bun"}
    return {"clean": False, "reason": "anti-pattern present: Keeping node script commands in a Bun project instead of bun"}
def bun_runtime_patterns_anti_native_addon_assumed_decision(clean: bool) -> dict:
    """Decide the bun_runtime_patterns anti-native_addon_assumed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assuming native addons and Node internals work under Bun without verification"}
    return {"clean": False, "reason": "anti-pattern present: Assuming native addons and Node internals work under Bun without verification"}
def bun_runtime_patterns_anti_audit_fix_blind_decision(clean: bool) -> dict:
    """Decide the bun_runtime_patterns anti-audit_fix_blind decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying bun audit fix without reviewing it as a modifying install"}
    return {"clean": False, "reason": "anti-pattern present: Applying bun audit fix without reviewing it as a modifying install"}


@dataclass(frozen=True)
class BunRuntimeReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_bun_runtime_code(code: str) -> BunRuntimeReview:
    area = classify_pattern_area(code)
    return BunRuntimeReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BunRuntimeReview) -> str:
    lines = ["# Bun Runtime Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
