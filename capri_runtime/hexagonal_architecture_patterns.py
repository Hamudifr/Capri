"""Hexagonal architecture patterns core (S434).

Deterministic, stdlib-only model of ECC's `hexagonal-architecture` skill:
Ports & Adapters systems with clear domain boundaries, dependency
inversion, and testable use-case orchestration across TypeScript, Java,
Kotlin, and Go. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and review**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> architecture
  area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (domain framework dependencies, transport details in
  use cases, logic split across layers, hidden service locator, missing
  outbound port, e2e-only testing);
* ``HexagonalReview`` / ``review_hexagonal_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DOMAIN", "AREA_USE_CASES", "AREA_INBOUND", "AREA_OUTBOUND",
    "AREA_ADAPTERS", "AREA_COMPOSITION", "AREA_TESTING", "PATTERN_AREAS",
    "IDIOMS", "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "HexagonalReview", "review_hexagonal_code",
    "format_review",
"hexagonal_architecture_patterns_domain_model_decision", "hexagonal_architecture_patterns_use_cases_decision", "hexagonal_architecture_patterns_inbound_ports_decision", "hexagonal_architecture_patterns_outbound_ports_decision", "hexagonal_architecture_patterns_adapters_decision", "hexagonal_architecture_patterns_composition_root_decision", "hexagonal_architecture_patterns_testing_per_boundary_decision", "hexagonal_architecture_patterns_anti_domain_framework_dependency_decision", "hexagonal_architecture_patterns_anti_transport_in_usecase_decision", "hexagonal_architecture_patterns_anti_logic_split_across_layers_decision", "hexagonal_architecture_patterns_anti_hidden_service_locator_decision", "hexagonal_architecture_patterns_anti_missing_outbound_port_decision", "hexagonal_architecture_patterns_anti_e2e_only_testing_decision", ]

AREA_DOMAIN = "domain_model"
AREA_USE_CASES = "use_cases"
AREA_INBOUND = "inbound_ports"
AREA_OUTBOUND = "outbound_ports"
AREA_ADAPTERS = "adapters"
AREA_COMPOSITION = "composition_root"
AREA_TESTING = "testing_per_boundary"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DOMAIN: "domain model: business rules, entities, value objects",
    AREA_USE_CASES: "use cases orchestrating domain behavior",
    AREA_INBOUND: "inbound ports describing what the app can do",
    AREA_OUTBOUND: "outbound ports for dependencies the app needs",
    AREA_ADAPTERS: "inbound/outbound adapters at the edges",
    AREA_COMPOSITION: "composition root wiring adapters to use cases",
    AREA_TESTING: "unit/integration/e2e testing per boundary",
}

IDIOMS: Dict[str, str] = {
    AREA_DOMAIN: "Keep domain pure: no framework or infrastructure imports",
    AREA_USE_CASES: "Orchestrate domain behavior with pure use-case functions/classes",
    AREA_INBOUND: "Define inbound port contracts for commands/queries",
    AREA_OUTBOUND: "Define outbound ports for repositories, gateways, and side effects",
    AREA_ADAPTERS: "Implement ports as adapters at the edges; keep mapping in adapters",
    AREA_COMPOSITION: "Wire adapters into use cases in a single composition root",
    AREA_TESTING: "Unit test use cases with fakes, integration test adapters, e2e the flows",
}


def _domain_framework_deps(code: str) -> bool:
    return bool(re.search(r"(?i)\b(import|using|require)\s+.*(express|spring|django|fastify|k8s|prisma|typeorm|sql)", code)) and bool(
        re.search(r"(?i)(domain|entity|model)", code)
    )


def _transport_in_usecase(code: str) -> bool:
    return bool(re.search(r"(?i)(UseCase|usecase|use_case)", code)) and bool(
        re.search(r"(?i)(req\.|res\.|request\.|response\.|http|graphql|route)", code)
    )


def _logic_split_across_layers(code: str) -> bool:
    return bool(re.search(r"(?i)(domain|usecase|adapter|port)", code)) and bool(
        re.search(r"(?i)(business|domain|validation)\s+logic", code)
    ) and bool(re.search(r"(?i)(adapter|controller|route)", code))


def _hidden_service_locator(code: str) -> bool:
    return bool(re.search(r"(?i)(ServiceLocator|getService|container\.get|DI\.get)", code)) and bool(
        re.search(r"(?i)(usecase|use_case|domain)", code)
    )


def _missing_outbound_port(code: str) -> bool:
    if not re.search(r"(?i)(usecase|use_case)", code):
        return False
    infra = re.search(r"(?i)(db\.\w+|database\.\w+|http\.\w+|api\.\w+|client\.\w+|new\s+\w*(Repository|Gateway|Client)\s*\()", code)
    if not infra:
        return False
    return not bool(re.search(r"(?i)(port|interface|protocol|abstract)", code))


def _e2e_only_testing(code: str) -> bool:
    return bool(re.search(r"(?i)(e2e|end-to-end)", code)) and not bool(
        re.search(r"(?i)(unit test|unit|fake|mock)", code)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "domain_framework_dependency": "domain layer importing framework/infrastructure",
    "transport_in_usecase": "transport details leaking into use cases",
    "logic_split_across_layers": "business logic split across domain and adapters",
    "hidden_service_locator": "hidden service-locator composition",
    "missing_outbound_port": "use cases reaching infrastructure without a port",
    "e2e_only_testing": "only e2e tests, no unit tests for use cases",
}
_ANTI_CHECKS = {
    "domain_framework_dependency": _domain_framework_deps,
    "transport_in_usecase": _transport_in_usecase,
    "logic_split_across_layers": _logic_split_across_layers,
    "hidden_service_locator": _hidden_service_locator,
    "missing_outbound_port": _missing_outbound_port,
    "e2e_only_testing": _e2e_only_testing,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower()
    signals = {
        AREA_DOMAIN: ("domain model", "domain", "entity", "value object", "business rules"),
        AREA_USE_CASES: ("use case", "usecase", "use_case", "application layer", "orchestration"),
        AREA_INBOUND: ("inbound port", "inbound", "command", "query interface"),
        AREA_OUTBOUND: ("outbound port", "outbound", "repository port", "gateway port"),
        AREA_ADAPTERS: ("adapter", "adapters", "inbound adapter", "outbound adapter"),
        AREA_COMPOSITION: ("composition root", "composition", "wiring", "dependency injection"),
        AREA_TESTING: ("testing", "test per boundary", "unit test", "integration test", "e2e"),
    }
    for area in (AREA_DOMAIN, AREA_USE_CASES, AREA_ADAPTERS, AREA_INBOUND,
                 AREA_OUTBOUND, AREA_COMPOSITION, AREA_TESTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DOMAIN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DOMAIN])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def hexagonal_architecture_patterns_domain_model_decision(ok: bool) -> dict:
    """Decide the domain_model decision.

    Grounded in the hexagonal_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"domain_model": bool, "reason": str}``.
    """
    if ok:
        return {"domain_model": True, "reason": "Keep domain pure: no framework or infrastructure imports"}
    return {"domain_model": False, "reason": "the domain_model idiom is not satisfied"}
def hexagonal_architecture_patterns_use_cases_decision(ok: bool) -> dict:
    """Decide the use_cases decision.

    Grounded in the hexagonal_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"use_cases": bool, "reason": str}``.
    """
    if ok:
        return {"use_cases": True, "reason": "Orchestrate domain behavior with pure use-case functions/classes"}
    return {"use_cases": False, "reason": "the use_cases idiom is not satisfied"}
def hexagonal_architecture_patterns_inbound_ports_decision(ok: bool) -> dict:
    """Decide the inbound_ports decision.

    Grounded in the hexagonal_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"inbound_ports": bool, "reason": str}``.
    """
    if ok:
        return {"inbound_ports": True, "reason": "Define inbound port contracts for commands/queries"}
    return {"inbound_ports": False, "reason": "the inbound_ports idiom is not satisfied"}
def hexagonal_architecture_patterns_outbound_ports_decision(ok: bool) -> dict:
    """Decide the outbound_ports decision.

    Grounded in the hexagonal_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"outbound_ports": bool, "reason": str}``.
    """
    if ok:
        return {"outbound_ports": True, "reason": "Define outbound ports for repositories, gateways, and side effects"}
    return {"outbound_ports": False, "reason": "the outbound_ports idiom is not satisfied"}
def hexagonal_architecture_patterns_adapters_decision(ok: bool) -> dict:
    """Decide the adapters decision.

    Grounded in the hexagonal_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"adapters": bool, "reason": str}``.
    """
    if ok:
        return {"adapters": True, "reason": "Implement ports as adapters at the edges; keep mapping in adapters"}
    return {"adapters": False, "reason": "the adapters idiom is not satisfied"}
def hexagonal_architecture_patterns_composition_root_decision(ok: bool) -> dict:
    """Decide the composition_root decision.

    Grounded in the hexagonal_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"composition_root": bool, "reason": str}``.
    """
    if ok:
        return {"composition_root": True, "reason": "Wire adapters into use cases in a single composition root"}
    return {"composition_root": False, "reason": "the composition_root idiom is not satisfied"}
def hexagonal_architecture_patterns_testing_per_boundary_decision(ok: bool) -> dict:
    """Decide the testing_per_boundary decision.

    Grounded in the hexagonal_architecture_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing_per_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"testing_per_boundary": True, "reason": "Unit test use cases with fakes, integration test adapters, e2e the flows"}
    return {"testing_per_boundary": False, "reason": "the testing_per_boundary idiom is not satisfied"}
def hexagonal_architecture_patterns_anti_domain_framework_dependency_decision(clean: bool) -> dict:
    """Decide the hexagonal_architecture_patterns anti-domain_framework_dependency decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: domain layer importing framework/infrastructure"}
    return {"clean": False, "reason": "anti-pattern present: domain layer importing framework/infrastructure"}
def hexagonal_architecture_patterns_anti_transport_in_usecase_decision(clean: bool) -> dict:
    """Decide the hexagonal_architecture_patterns anti-transport_in_usecase decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: transport details leaking into use cases"}
    return {"clean": False, "reason": "anti-pattern present: transport details leaking into use cases"}
def hexagonal_architecture_patterns_anti_logic_split_across_layers_decision(clean: bool) -> dict:
    """Decide the hexagonal_architecture_patterns anti-logic_split_across_layers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: business logic split across domain and adapters"}
    return {"clean": False, "reason": "anti-pattern present: business logic split across domain and adapters"}
def hexagonal_architecture_patterns_anti_hidden_service_locator_decision(clean: bool) -> dict:
    """Decide the hexagonal_architecture_patterns anti-hidden_service_locator decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hidden service-locator composition"}
    return {"clean": False, "reason": "anti-pattern present: hidden service-locator composition"}
def hexagonal_architecture_patterns_anti_missing_outbound_port_decision(clean: bool) -> dict:
    """Decide the hexagonal_architecture_patterns anti-missing_outbound_port decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: use cases reaching infrastructure without a port"}
    return {"clean": False, "reason": "anti-pattern present: use cases reaching infrastructure without a port"}
def hexagonal_architecture_patterns_anti_e2e_only_testing_decision(clean: bool) -> dict:
    """Decide the hexagonal_architecture_patterns anti-e2e_only_testing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: only e2e tests, no unit tests for use cases"}
    return {"clean": False, "reason": "anti-pattern present: only e2e tests, no unit tests for use cases"}


@dataclass(frozen=True)
class HexagonalReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_hexagonal_code(code: str) -> HexagonalReview:
    area = classify_pattern_area(code)
    return HexagonalReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: HexagonalReview) -> str:
    lines = ["# Hexagonal Architecture Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
