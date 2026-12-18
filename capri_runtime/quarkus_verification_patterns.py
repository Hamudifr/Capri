"""Quarkus verification patterns core (S451).

Deterministic, stdlib-only model of ECC's `quarkus-verification` skill:
the Quarkus verification loop — build, static analysis, coverage,
dependency/security checks, native image build, health checks, and
deployment config validation. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> verification
  phase;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (debug in native, missing static analysis, coverage
  below target, vulnerable dependencies, unverified health checks,
  missing production config, native build failure);
* ``QuarkusVerificationReview`` / ``review_quarkus_verification_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_BUILD", "AREA_STATIC", "AREA_COVERAGE", "AREA_SECURITY", "AREA_NATIVE",
    "AREA_HEALTH", "AREA_CONFIG", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "QuarkusVerificationReview", "review_quarkus_verification_code",
    "format_review",
"quarkus_verification_patterns_build_check_decision", "quarkus_verification_patterns_static_analysis_decision", "quarkus_verification_patterns_coverage_decision", "quarkus_verification_patterns_dependency_security_decision", "quarkus_verification_patterns_native_image_decision", "quarkus_verification_patterns_health_checks_decision", "quarkus_verification_patterns_deploy_config_decision", "quarkus_verification_patterns_anti_debug_in_native_decision", "quarkus_verification_patterns_anti_missing_static_analysis_decision", "quarkus_verification_patterns_anti_coverage_below_target_decision", "quarkus_verification_patterns_anti_vulnerable_dependencies_decision", "quarkus_verification_patterns_anti_unverified_health_checks_decision", "quarkus_verification_patterns_anti_missing_prod_config_decision", "quarkus_verification_patterns_anti_native_build_failure_decision", ]

AREA_BUILD = "build_check"
AREA_STATIC = "static_analysis"
AREA_COVERAGE = "coverage"
AREA_SECURITY = "dependency_security"
AREA_NATIVE = "native_image"
AREA_HEALTH = "health_checks"
AREA_CONFIG = "deploy_config"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BUILD: "Quarkus build and compilation checks",
    AREA_STATIC: "Checkstyle, PMD, SpotBugs, javadoc, git hooks",
    AREA_COVERAGE: "JaCoCo coverage verification",
    AREA_SECURITY: "OWASP dependency-check, gradle-audit, trivy",
    AREA_NATIVE: "GraalVM native image build verification",
    AREA_HEALTH: "liveness/readiness health check verification",
    AREA_CONFIG: "deployment config, logging, profiles, keycloak check",
}

IDIOMS: Dict[str, str] = {
    AREA_BUILD: "Run the full Quarkus build with default profile",
    AREA_STATIC: "Run Checkstyle, PMD, SpotBugs, javadoc, and the git hook",
    AREA_COVERAGE: "Verify coverage meets targets with JaCoCo",
    AREA_SECURITY: "Run OWASP dependency-check and scan the container image",
    AREA_NATIVE: "Build the GraalVM native image and smoke test it",
    AREA_HEALTH: "Verify liveness/readiness endpoints respond",
    AREA_CONFIG: "Validate deployment config, logging, and profile settings",
}


def _debug_in_native(code: str) -> bool:
    return bool(re.search(r"(?i)(debug\s*=\s*true|dev-mode|quarkus\.debug)", code)) and bool(
        re.search(r"(?i)(native|graalvm)", code)
    )


def _missing_static_analysis(code: str) -> bool:
    return bool(re.search(r"(?i)(checkstyle|pmd|spotbugs)", code)) and not bool(
        re.search(r"(?i)(checkstyle:check|pmd:check|spotbugs:check|verify)", code)
    )


def _coverage_below_target(code: str) -> bool:
    return bool(re.search(r"(?i)(jacoco|coverage)", code)) and bool(
        re.search(r"(?i)(check|threshold|target)", code)
    ) and not bool(re.search(r"(?i)(0\.8|80%|80\s*%|0\.7|70%|met|pass)", code))


def _vulnerable_dependencies(code: str) -> bool:
    return bool(re.search(r"(?i)(dependency-check|owasp|trivy|gradle-audit)", code)) and bool(
        re.search(r"(?i)(vulnerable|cve|vulnerabilit)", code)
    ) and not bool(re.search(r"(?i)(no (vulnerable|issues)|clean|pass)", code))


def _unverified_health_checks(code: str) -> bool:
    return bool(re.search(r"(?i)(/q/health|liveness|readiness)", code)) and bool(
        re.search(r"(?i)(health|verify)", code)
    ) and not bool(re.search(r"(?i)(ok|pass|200|healthy|success)", code))


def _missing_prod_config(code: str) -> bool:
    return bool(re.search(r"(?i)(production|deploy|release)", code)) and bool(
        re.search(r"(?i)(profile|config|logging)", code)
    ) and not bool(re.search(r"(?i)(prod.*profile|production.*config|validated|ok)", code))


def _native_build_failure(code: str) -> bool:
    return bool(re.search(r"(?i)(native:build|native build|graalvm build)", code)) and bool(
        re.search(r"(?i)(fail|error|failed)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "debug_in_native": "debug/dev-mode enabled in a native build",
    "missing_static_analysis": "static analysis not actually run",
    "coverage_below_target": "coverage below target",
    "vulnerable_dependencies": "vulnerable dependencies found",
    "unverified_health_checks": "health checks not verified",
    "missing_prod_config": "production config missing or unvalidated",
    "native_build_failure": "native image build failed",
}
_ANTI_CHECKS = {
    "debug_in_native": _debug_in_native,
    "missing_static_analysis": _missing_static_analysis,
    "coverage_below_target": _coverage_below_target,
    "vulnerable_dependencies": _vulnerable_dependencies,
    "unverified_health_checks": _unverified_health_checks,
    "missing_prod_config": _missing_prod_config,
    "native_build_failure": _native_build_failure,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_BUILD: ("build check", "build", "compile", "compile check"),
        AREA_STATIC: ("static analysis", "checkstyle", "pmd", "spotbugs", "javadoc"),
        AREA_COVERAGE: ("coverage", "jacoco"),
        AREA_SECURITY: ("dependency", "owasp", "dependency-check", "trivy", "security"),
        AREA_NATIVE: ("native image", "graalvm", "native:build"),
        AREA_HEALTH: ("health check", "health", "liveness", "readiness"),
        AREA_CONFIG: ("deploy config", "config review", "logging", "profile", "keycloak"),
    }
    for area in (AREA_NATIVE, AREA_BUILD, AREA_STATIC, AREA_COVERAGE, AREA_SECURITY, AREA_HEALTH, AREA_CONFIG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_BUILD


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_BUILD])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def quarkus_verification_patterns_build_check_decision(ok: bool) -> dict:
    """Decide the build_check decision.

    Grounded in the quarkus_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"build_check": bool, "reason": str}``.
    """
    if ok:
        return {"build_check": True, "reason": "Run the full Quarkus build with default profile"}
    return {"build_check": False, "reason": "the build_check idiom is not satisfied"}
def quarkus_verification_patterns_static_analysis_decision(ok: bool) -> dict:
    """Decide the static_analysis decision.

    Grounded in the quarkus_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"static_analysis": bool, "reason": str}``.
    """
    if ok:
        return {"static_analysis": True, "reason": "Run Checkstyle, PMD, SpotBugs, javadoc, and the git hook"}
    return {"static_analysis": False, "reason": "the static_analysis idiom is not satisfied"}
def quarkus_verification_patterns_coverage_decision(ok: bool) -> dict:
    """Decide the coverage decision.

    Grounded in the quarkus_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coverage": bool, "reason": str}``.
    """
    if ok:
        return {"coverage": True, "reason": "Verify coverage meets targets with JaCoCo"}
    return {"coverage": False, "reason": "the coverage idiom is not satisfied"}
def quarkus_verification_patterns_dependency_security_decision(ok: bool) -> dict:
    """Decide the dependency_security decision.

    Grounded in the quarkus_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_security": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_security": True, "reason": "Run OWASP dependency-check and scan the container image"}
    return {"dependency_security": False, "reason": "the dependency_security idiom is not satisfied"}
def quarkus_verification_patterns_native_image_decision(ok: bool) -> dict:
    """Decide the native_image decision.

    Grounded in the quarkus_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"native_image": bool, "reason": str}``.
    """
    if ok:
        return {"native_image": True, "reason": "Build the GraalVM native image and smoke test it"}
    return {"native_image": False, "reason": "the native_image idiom is not satisfied"}
def quarkus_verification_patterns_health_checks_decision(ok: bool) -> dict:
    """Decide the health_checks decision.

    Grounded in the quarkus_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"health_checks": bool, "reason": str}``.
    """
    if ok:
        return {"health_checks": True, "reason": "Verify liveness/readiness endpoints respond"}
    return {"health_checks": False, "reason": "the health_checks idiom is not satisfied"}
def quarkus_verification_patterns_deploy_config_decision(ok: bool) -> dict:
    """Decide the deploy_config decision.

    Grounded in the quarkus_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"deploy_config": bool, "reason": str}``.
    """
    if ok:
        return {"deploy_config": True, "reason": "Validate deployment config, logging, and profile settings"}
    return {"deploy_config": False, "reason": "the deploy_config idiom is not satisfied"}
def quarkus_verification_patterns_anti_debug_in_native_decision(clean: bool) -> dict:
    """Decide the quarkus_verification_patterns anti-debug_in_native decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: debug/dev-mode enabled in a native build"}
    return {"clean": False, "reason": "anti-pattern present: debug/dev-mode enabled in a native build"}
def quarkus_verification_patterns_anti_missing_static_analysis_decision(clean: bool) -> dict:
    """Decide the quarkus_verification_patterns anti-missing_static_analysis decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: static analysis not actually run"}
    return {"clean": False, "reason": "anti-pattern present: static analysis not actually run"}
def quarkus_verification_patterns_anti_coverage_below_target_decision(clean: bool) -> dict:
    """Decide the quarkus_verification_patterns anti-coverage_below_target decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: coverage below target"}
    return {"clean": False, "reason": "anti-pattern present: coverage below target"}
def quarkus_verification_patterns_anti_vulnerable_dependencies_decision(clean: bool) -> dict:
    """Decide the quarkus_verification_patterns anti-vulnerable_dependencies decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: vulnerable dependencies found"}
    return {"clean": False, "reason": "anti-pattern present: vulnerable dependencies found"}
def quarkus_verification_patterns_anti_unverified_health_checks_decision(clean: bool) -> dict:
    """Decide the quarkus_verification_patterns anti-unverified_health_checks decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: health checks not verified"}
    return {"clean": False, "reason": "anti-pattern present: health checks not verified"}
def quarkus_verification_patterns_anti_missing_prod_config_decision(clean: bool) -> dict:
    """Decide the quarkus_verification_patterns anti-missing_prod_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: production config missing or unvalidated"}
    return {"clean": False, "reason": "anti-pattern present: production config missing or unvalidated"}
def quarkus_verification_patterns_anti_native_build_failure_decision(clean: bool) -> dict:
    """Decide the quarkus_verification_patterns anti-native_build_failure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: native image build failed"}
    return {"clean": False, "reason": "anti-pattern present: native image build failed"}


@dataclass(frozen=True)
class QuarkusVerificationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_quarkus_verification_code(code: str) -> QuarkusVerificationReview:
    area = classify_pattern_area(code)
    return QuarkusVerificationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: QuarkusVerificationReview) -> str:
    lines = ["# Quarkus Verification Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
