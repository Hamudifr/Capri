"""Android Clean Architecture patterns core (S425).

Deterministic, stdlib-only model of ECC's `android-clean-architecture`
skill: Clean Architecture patterns for Android and Kotlin Multiplatform
projects (module structure, dependency rules, UseCases, Repositories,
mappers, dependency injection, and data layer design with Room,
SQLDelight, and Ktor). The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for
  an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (Android framework classes in domain, exposing
  entities/DTOs to the UI, business logic in ViewModels, GlobalScope or
  unstructured coroutines, fat repositories, circular module
  dependencies);
* ``AndroidCleanArchitectureReview`` / ``review_android_clean_architecture(code)``
  -> a deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Android/Kotlin runtime is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_MODULE_STRUCTURE", "AREA_DEPENDENCY_RULES", "AREA_USE_CASES",
    "AREA_REPOSITORIES", "AREA_MAPPERS", "AREA_DEPENDENCY_INJECTION",
    "AREA_ERROR_HANDLING", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AndroidCleanArchitectureReview", "review_android_clean_architecture",
    "format_review",
"android_clean_architecture_patterns_module_structure_decision", "android_clean_architecture_patterns_dependency_rules_decision", "android_clean_architecture_patterns_use_cases_decision", "android_clean_architecture_patterns_repositories_decision", "android_clean_architecture_patterns_mappers_decision", "android_clean_architecture_patterns_dependency_injection_decision", "android_clean_architecture_patterns_error_handling_decision", "android_clean_architecture_patterns_anti_android_framework_in_domain_decision", "android_clean_architecture_patterns_anti_entities_exposed_to_ui_decision", "android_clean_architecture_patterns_anti_business_logic_in_viewmodel_decision", "android_clean_architecture_patterns_anti_globalscope_or_unstructured_decision", "android_clean_architecture_patterns_anti_fat_repository_decision", "android_clean_architecture_patterns_anti_circular_module_dependency_decision", ]

AREA_MODULE_STRUCTURE = "module_structure"
AREA_DEPENDENCY_RULES = "dependency_rules"
AREA_USE_CASES = "use_cases"
AREA_REPOSITORIES = "repositories"
AREA_MAPPERS = "mappers"
AREA_DEPENDENCY_INJECTION = "dependency_injection"
AREA_ERROR_HANDLING = "error_handling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODULE_STRUCTURE: "app/core/domain/data/presentation/feature module layout",
    AREA_DEPENDENCY_RULES: "layer dependency direction (domain never depends on data)",
    AREA_USE_CASES: "UseCase objects with operator fun invoke",
    AREA_REPOSITORIES: "repository interfaces in domain, implementations in data",
    AREA_MAPPERS: "entity/DTO to domain mappers as extension functions",
    AREA_DEPENDENCY_INJECTION: "Koin or Hilt module wiring",
    AREA_ERROR_HANDLING: "Result/Try sealed types for error propagation",
}

IDIOMS: Dict[str, str] = {
    AREA_MODULE_STRUCTURE: "Split into app/core/domain/data/presentation modules by responsibility",
    AREA_DEPENDENCY_RULES: "Keep dependency direction inward; domain depends on nothing but core",
    AREA_USE_CASES: "Model one business operation per UseCase with operator fun invoke",
    AREA_REPOSITORIES: "Define repository interfaces in domain and implement them in data",
    AREA_MAPPERS: "Keep entity/DTO to domain mappers as extension functions in the data layer",
    AREA_DEPENDENCY_INJECTION: "Wire dependencies with Koin (KMP) or Hilt (Android) modules",
    AREA_ERROR_HANDLING: "Propagate errors with Result or a sealed Try type",
}


def _android_framework_in_domain(code: str) -> bool:
    return bool(re.search(r"(?i)\b(android\.|Context|Activity|Fragment|Bundle)\b", code)) and bool(
        re.search(r"(?i)domain", code)
    )


def _entities_exposed_to_ui(code: str) -> bool:
    return bool(re.search(r"(?i)(entity|dto)", code)) and bool(
        re.search(r"(?i)(ui|presentation|viewmodel|screen)", code)
    )


def _business_logic_in_viewmodel(code: str) -> bool:
    return bool(re.search(r"(?i)\bclass\s+\w+ViewModel\b", code)) and bool(
        re.search(r"(?i)(repository|usecase|domain|business|save|create|delete)", code)
    ) and not bool(re.search(r"(?i)(Get\w*UseCase|UseCase)", code))


def _globalscope_or_unstructured(code: str) -> bool:
    return bool(re.search(r"\bGlobalScope\.", code)) or bool(
        re.search(r"(?i)\bCoroutineScope\s*\(\s*\)", code)
    )


def _fat_repository(code: str) -> bool:
    return bool(re.search(r"(?i)\bclass\s+\w+Repository(Impl)?\b", code)) and bool(
        re.search(r"(?i)(localDataSource|remoteDataSource|DataSource)", code)
    ) and _class_body_line_count(code) > 80


def _class_body_line_count(code: str) -> int:
    m = re.search(r"class\s+\w+[^\n]*\n(.*)", code, re.DOTALL)
    if not m:
        return 0
    return m.group(1).count("\n") + 1


def _circular_module_dependency(code: str) -> bool:
    # Circular means A depends on B and B depends on A (or explicit "circular").
    if re.search(r"(?i)\bcircular\b", code):
        return True
    has_ab = bool(re.search(r"(?i)A\s+depends on\s+B", code))
    has_ba = bool(re.search(r"(?i)B\s+depends on\s+A", code))
    return has_ab and has_ba


ANTI_PATTERNS: Dict[str, str] = {
    "android_framework_in_domain": "importing Android framework classes in the domain layer",
    "entities_exposed_to_ui": "exposing database entities or DTOs to the UI layer",
    "business_logic_in_viewmodel": "putting business logic in ViewModels instead of UseCases",
    "globalscope_or_unstructured": "using GlobalScope or unstructured coroutines",
    "fat_repository": "fat repository implementations instead of focused DataSources",
    "circular_module_dependency": "circular module dependencies",
}
_ANTI_CHECKS = {
    "android_framework_in_domain": _android_framework_in_domain,
    "entities_exposed_to_ui": _entities_exposed_to_ui,
    "business_logic_in_viewmodel": _business_logic_in_viewmodel,
    "globalscope_or_unstructured": _globalscope_or_unstructured,
    "fat_repository": _fat_repository,
    "circular_module_dependency": _circular_module_dependency,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Clean Architecture area.

    Matches keyword signals; defaults to module_structure for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_MODULE_STRUCTURE: ("module structure", "module layout", "app/core/domain", "module boundaries", "feature module"),
        AREA_DEPENDENCY_RULES: ("dependency rule", "dependency rules", "dependency direction", "dependency inversion", "domain must not depend"),
        AREA_USE_CASES: ("usecase", "use case", "operator fun invoke", "business operation"),
        AREA_REPOSITORIES: ("repository", "repositories", "datasource", "data source", "repository interface"),
        AREA_MAPPERS: ("mapper", "mappers", "todomain", "toentity", "extension function"),
        AREA_DEPENDENCY_INJECTION: ("dependency injection", "koin", "hilt", "di module", "di wiring"),
        AREA_ERROR_HANDLING: ("error handling", "result type", "try pattern", "sealed type", "apperror"),
    }
    for area in (AREA_MODULE_STRUCTURE, AREA_DEPENDENCY_RULES, AREA_USE_CASES,
                 AREA_REPOSITORIES, AREA_MAPPERS, AREA_DEPENDENCY_INJECTION,
                 AREA_ERROR_HANDLING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODULE_STRUCTURE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_MODULE_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Android Clean Architecture anti-patterns in
    code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def android_clean_architecture_patterns_module_structure_decision(ok: bool) -> dict:
    """Decide the module_structure decision.

    Grounded in the android_clean_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"module_structure": bool, "reason": str}``.
    """
    if ok:
        return {"module_structure": True, "reason": "Split into app/core/domain/data/presentation modules by responsibility"}
    return {"module_structure": False, "reason": "the module_structure idiom is not satisfied"}
def android_clean_architecture_patterns_dependency_rules_decision(ok: bool) -> dict:
    """Decide the dependency_rules decision.

    Grounded in the android_clean_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_rules": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_rules": True, "reason": "Keep dependency direction inward; domain depends on nothing but core"}
    return {"dependency_rules": False, "reason": "the dependency_rules idiom is not satisfied"}
def android_clean_architecture_patterns_use_cases_decision(ok: bool) -> dict:
    """Decide the use_cases decision.

    Grounded in the android_clean_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"use_cases": bool, "reason": str}``.
    """
    if ok:
        return {"use_cases": True, "reason": "Model one business operation per UseCase with operator fun invoke"}
    return {"use_cases": False, "reason": "the use_cases idiom is not satisfied"}
def android_clean_architecture_patterns_repositories_decision(ok: bool) -> dict:
    """Decide the repositories decision.

    Grounded in the android_clean_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repositories": bool, "reason": str}``.
    """
    if ok:
        return {"repositories": True, "reason": "Define repository interfaces in domain and implement them in data"}
    return {"repositories": False, "reason": "the repositories idiom is not satisfied"}
def android_clean_architecture_patterns_mappers_decision(ok: bool) -> dict:
    """Decide the mappers decision.

    Grounded in the android_clean_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mappers": bool, "reason": str}``.
    """
    if ok:
        return {"mappers": True, "reason": "Keep entity/DTO to domain mappers as extension functions in the data layer"}
    return {"mappers": False, "reason": "the mappers idiom is not satisfied"}
def android_clean_architecture_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the android_clean_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Wire dependencies with Koin (KMP) or Hilt (Android) modules"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def android_clean_architecture_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the android_clean_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Propagate errors with Result or a sealed Try type"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def android_clean_architecture_patterns_anti_android_framework_in_domain_decision(clean: bool) -> dict:
    """Decide the android_clean_architecture_patterns anti-android_framework_in_domain decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: importing Android framework classes in the domain layer"}
    return {"clean": False, "reason": "anti-pattern present: importing Android framework classes in the domain layer"}
def android_clean_architecture_patterns_anti_entities_exposed_to_ui_decision(clean: bool) -> dict:
    """Decide the android_clean_architecture_patterns anti-entities_exposed_to_ui decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: exposing database entities or DTOs to the UI layer"}
    return {"clean": False, "reason": "anti-pattern present: exposing database entities or DTOs to the UI layer"}
def android_clean_architecture_patterns_anti_business_logic_in_viewmodel_decision(clean: bool) -> dict:
    """Decide the android_clean_architecture_patterns anti-business_logic_in_viewmodel decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: putting business logic in ViewModels instead of UseCases"}
    return {"clean": False, "reason": "anti-pattern present: putting business logic in ViewModels instead of UseCases"}
def android_clean_architecture_patterns_anti_globalscope_or_unstructured_decision(clean: bool) -> dict:
    """Decide the android_clean_architecture_patterns anti-globalscope_or_unstructured decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using GlobalScope or unstructured coroutines"}
    return {"clean": False, "reason": "anti-pattern present: using GlobalScope or unstructured coroutines"}
def android_clean_architecture_patterns_anti_fat_repository_decision(clean: bool) -> dict:
    """Decide the android_clean_architecture_patterns anti-fat_repository decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: fat repository implementations instead of focused DataSources"}
    return {"clean": False, "reason": "anti-pattern present: fat repository implementations instead of focused DataSources"}
def android_clean_architecture_patterns_anti_circular_module_dependency_decision(clean: bool) -> dict:
    """Decide the android_clean_architecture_patterns anti-circular_module_dependency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: circular module dependencies"}
    return {"clean": False, "reason": "anti-pattern present: circular module dependencies"}


@dataclass(frozen=True)
class AndroidCleanArchitectureReview:
    """A deterministic Android Clean Architecture review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_android_clean_architecture(code: str) -> AndroidCleanArchitectureReview:
    """Review Android Clean Architecture code: classify the area,
    detect anti-patterns, recommend a technique."""
    area = classify_pattern_area(code)
    return AndroidCleanArchitectureReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: AndroidCleanArchitectureReview) -> str:
    """Render the Android Clean Architecture review report."""
    lines = ["# Android Clean Architecture Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
