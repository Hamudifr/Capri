"""Spring Boot verification patterns core (S453).

Deterministic, stdlib-only model of ECC's `springboot-verification`
skill: the Spring Boot verification loop — build, static analysis,
Testcontainers integration tests, API tests, security/dependency
checks, and diff review. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> verification
  phase;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (debug profile in prod, static analysis skipped,
  H2 instead of Testcontainers, vulnerable dependencies, hotspots,
  security ignored, missing endpoint tests);
* ``SpringBootVerificationReview`` /
  ``review_springboot_verification_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_BUILD", "AREA_STATIC", "AREA_INTEGRATION", "AREA_API_TESTS",
    "AREA_SECURITY", "AREA_HOTSPOTS", "AREA_DIFF", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "SpringBootVerificationReview",
    "review_springboot_verification_code", "format_review",
"springboot_verification_patterns_build_check_decision", "springboot_verification_patterns_static_analysis_decision", "springboot_verification_patterns_integration_tests_decision", "springboot_verification_patterns_api_tests_decision", "springboot_verification_patterns_security_deps_decision", "springboot_verification_patterns_hotspots_diff_decision", "springboot_verification_patterns_diff_review_decision", "springboot_verification_patterns_anti_debug_profile_in_prod_decision", "springboot_verification_patterns_anti_static_analysis_skipped_decision", "springboot_verification_patterns_anti_h2_instead_of_testcontainers_decision", "springboot_verification_patterns_anti_vulnerable_dependencies_decision", "springboot_verification_patterns_anti_hotspots_not_checked_decision", "springboot_verification_patterns_anti_security_ignored_decision", "springboot_verification_patterns_anti_missing_endpoint_tests_decision", ]

AREA_BUILD = "build_check"
AREA_STATIC = "static_analysis"
AREA_INTEGRATION = "integration_tests"
AREA_API_TESTS = "api_tests"
AREA_SECURITY = "security_deps"
AREA_HOTSPOTS = "hotspots_diff"
AREA_DIFF = "diff_review"

PATTERN_AREAS: Dict[str, str] = {
    AREA_BUILD: "Maven build with default profile and test settings",
    AREA_STATIC: "SpotBugs, PMD, Checkstyle, dependency analyze",
    AREA_INTEGRATION: "Testcontainers integration tests against real DBs",
    AREA_API_TESTS: "MockMvc API tests and integration behavior tests",
    AREA_SECURITY: "OWASP dependency-check, grype, bandit, trivy",
    AREA_HOTSPOTS: "JaCoCo hotspots and coverage on changed code",
    AREA_DIFF: "diff review for debug/TODO/secret leftovers",
}

IDIOMS: Dict[str, str] = {
    AREA_BUILD: "Run the full Maven build with default profile and test settings",
    AREA_STATIC: "Run SpotBugs, PMD, Checkstyle, and dependency:analyze",
    AREA_INTEGRATION: "Run Testcontainers integration tests against real databases",
    AREA_API_TESTS: "Run MockMvc API tests covering auth, validation, and errors",
    AREA_SECURITY: "Run OWASP dependency-check and container/image scans",
    AREA_HOTSPOTS: "Verify coverage on JaCoCo hotspots in the diff",
    AREA_DIFF: "Review the diff for debug, TODOs, and secrets",
}


def _debug_profile_in_prod(code: str) -> bool:
    return bool(re.search(r"(?i)(debug\s*=\s*true|spring.profiles.active.*dev)", code)) and bool(
        re.search(r"(?i)(production|prod|deploy)", code)
    )


def _static_analysis_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(spotbugs|pmd|checkstyle)", code)) and bool(
        re.search(r"(?i)(skip|skipIf|exclude|-Dskip)", code)
    )


def _h2_instead_of_testcontainers(code: str) -> bool:
    return bool(re.search(r"(?i)(@SpringBootTest|integration test)", code)) and bool(
        re.search(r"(?i)(h2|h2database)", code)
    ) and not bool(re.search(r"(?i)(testcontainers|@Container|postgresqlcontainer)", code))


def _vulnerable_dependencies(code: str) -> bool:
    return bool(re.search(r"(?i)(dependency-check|owasp|grype|trivy)", code)) and bool(
        re.search(r"(?i)(vulnerable|cve|vulnerabilit)", code)
    ) and not bool(re.search(r"(?i)(no (vulnerable|issues)|clean|pass)", code))


def _hotspots_not_checked(code: str) -> bool:
    return bool(re.search(r"(?i)(hotspot|coverage)", code)) and bool(
        re.search(r"(?i)(changed|diff|new code)", code)
    ) and not bool(re.search(r"(?i)(covered|checked|pass|threshold)", code))


def _security_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(security|owasp|@PreAuthorize|csrf)", code)) and bool(
        re.search(r"(?i)(ignore|disable|permitall|permitAll)", code)
    )


def _missing_endpoint_tests(code: str) -> bool:
    return bool(re.search(r"(?i)(@RestController|@PostMapping|@GetMapping)", code)) and bool(
        re.search(r"(?i)(verification|verify|test)", code)
    ) and not bool(re.search(r"(?i)(mockmvc|webmvctest|@Test)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "debug_profile_in_prod": "debug/dev profile enabled in production",
    "static_analysis_skipped": "static analysis skipped",
    "h2_instead_of_testcontainers": "H2 used where Testcontainers is needed",
    "vulnerable_dependencies": "vulnerable dependencies found",
    "hotspots_not_checked": "JaCoCo hotspots not covered",
    "security_ignored": "security checks ignored or disabled",
    "missing_endpoint_tests": "endpoints without API tests",
}
_ANTI_CHECKS = {
    "debug_profile_in_prod": _debug_profile_in_prod,
    "static_analysis_skipped": _static_analysis_skipped,
    "h2_instead_of_testcontainers": _h2_instead_of_testcontainers,
    "vulnerable_dependencies": _vulnerable_dependencies,
    "hotspots_not_checked": _hotspots_not_checked,
    "security_ignored": _security_ignored,
    "missing_endpoint_tests": _missing_endpoint_tests,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_BUILD: ("build check", "build", "maven", "compile"),
        AREA_STATIC: ("static analysis", "spotbugs", "pmd", "checkstyle", "dependency analyze"),
        AREA_INTEGRATION: ("integration test", "testcontainers", "@container"),
        AREA_API_TESTS: ("api test", "mockmvc", "api tests"),
        AREA_SECURITY: ("security", "owasp", "dependency-check", "grype", "trivy"),
        AREA_HOTSPOTS: ("hotspot", "coverage", "jacoco"),
        AREA_DIFF: ("diff review", "diff", "staged", "commit review"),
    }
    for area in (AREA_BUILD, AREA_STATIC, AREA_INTEGRATION, AREA_API_TESTS, AREA_SECURITY, AREA_HOTSPOTS, AREA_DIFF):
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


def springboot_verification_patterns_build_check_decision(ok: bool) -> dict:
    """Decide the build_check decision.

    Grounded in the springboot_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"build_check": bool, "reason": str}``.
    """
    if ok:
        return {"build_check": True, "reason": "Run the full Maven build with default profile and test settings"}
    return {"build_check": False, "reason": "the build_check idiom is not satisfied"}
def springboot_verification_patterns_static_analysis_decision(ok: bool) -> dict:
    """Decide the static_analysis decision.

    Grounded in the springboot_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"static_analysis": bool, "reason": str}``.
    """
    if ok:
        return {"static_analysis": True, "reason": "Run SpotBugs, PMD, Checkstyle, and dependency:analyze"}
    return {"static_analysis": False, "reason": "the static_analysis idiom is not satisfied"}
def springboot_verification_patterns_integration_tests_decision(ok: bool) -> dict:
    """Decide the integration_tests decision.

    Grounded in the springboot_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integration_tests": bool, "reason": str}``.
    """
    if ok:
        return {"integration_tests": True, "reason": "Run Testcontainers integration tests against real databases"}
    return {"integration_tests": False, "reason": "the integration_tests idiom is not satisfied"}
def springboot_verification_patterns_api_tests_decision(ok: bool) -> dict:
    """Decide the api_tests decision.

    Grounded in the springboot_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"api_tests": bool, "reason": str}``.
    """
    if ok:
        return {"api_tests": True, "reason": "Run MockMvc API tests covering auth, validation, and errors"}
    return {"api_tests": False, "reason": "the api_tests idiom is not satisfied"}
def springboot_verification_patterns_security_deps_decision(ok: bool) -> dict:
    """Decide the security_deps decision.

    Grounded in the springboot_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"security_deps": bool, "reason": str}``.
    """
    if ok:
        return {"security_deps": True, "reason": "Run OWASP dependency-check and container/image scans"}
    return {"security_deps": False, "reason": "the security_deps idiom is not satisfied"}
def springboot_verification_patterns_hotspots_diff_decision(ok: bool) -> dict:
    """Decide the hotspots_diff decision.

    Grounded in the springboot_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hotspots_diff": bool, "reason": str}``.
    """
    if ok:
        return {"hotspots_diff": True, "reason": "Verify coverage on JaCoCo hotspots in the diff"}
    return {"hotspots_diff": False, "reason": "the hotspots_diff idiom is not satisfied"}
def springboot_verification_patterns_diff_review_decision(ok: bool) -> dict:
    """Decide the diff_review decision.

    Grounded in the springboot_verification_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"diff_review": bool, "reason": str}``.
    """
    if ok:
        return {"diff_review": True, "reason": "Review the diff for debug, TODOs, and secrets"}
    return {"diff_review": False, "reason": "the diff_review idiom is not satisfied"}
def springboot_verification_patterns_anti_debug_profile_in_prod_decision(clean: bool) -> dict:
    """Decide the springboot_verification_patterns anti-debug_profile_in_prod decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: debug/dev profile enabled in production"}
    return {"clean": False, "reason": "anti-pattern present: debug/dev profile enabled in production"}
def springboot_verification_patterns_anti_static_analysis_skipped_decision(clean: bool) -> dict:
    """Decide the springboot_verification_patterns anti-static_analysis_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: static analysis skipped"}
    return {"clean": False, "reason": "anti-pattern present: static analysis skipped"}
def springboot_verification_patterns_anti_h2_instead_of_testcontainers_decision(clean: bool) -> dict:
    """Decide the springboot_verification_patterns anti-h2_instead_of_testcontainers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: H2 used where Testcontainers is needed"}
    return {"clean": False, "reason": "anti-pattern present: H2 used where Testcontainers is needed"}
def springboot_verification_patterns_anti_vulnerable_dependencies_decision(clean: bool) -> dict:
    """Decide the springboot_verification_patterns anti-vulnerable_dependencies decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: vulnerable dependencies found"}
    return {"clean": False, "reason": "anti-pattern present: vulnerable dependencies found"}
def springboot_verification_patterns_anti_hotspots_not_checked_decision(clean: bool) -> dict:
    """Decide the springboot_verification_patterns anti-hotspots_not_checked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: JaCoCo hotspots not covered"}
    return {"clean": False, "reason": "anti-pattern present: JaCoCo hotspots not covered"}
def springboot_verification_patterns_anti_security_ignored_decision(clean: bool) -> dict:
    """Decide the springboot_verification_patterns anti-security_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: security checks ignored or disabled"}
    return {"clean": False, "reason": "anti-pattern present: security checks ignored or disabled"}
def springboot_verification_patterns_anti_missing_endpoint_tests_decision(clean: bool) -> dict:
    """Decide the springboot_verification_patterns anti-missing_endpoint_tests decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: endpoints without API tests"}
    return {"clean": False, "reason": "anti-pattern present: endpoints without API tests"}


@dataclass(frozen=True)
class SpringBootVerificationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_springboot_verification_code(code: str) -> SpringBootVerificationReview:
    area = classify_pattern_area(code)
    return SpringBootVerificationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SpringBootVerificationReview) -> str:
    lines = ["# Spring Boot Verification Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
