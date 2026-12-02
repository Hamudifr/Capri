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
]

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
