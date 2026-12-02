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
]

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
