"""Agent Runtime Gateway Smoke Test patterns core (S475).

Deterministic, stdlib-only model of ECC's
`agent-runtime-gateway-smoke-test` skill: verifying a local agent API,
temporary gateway tunnel, and remote sandbox callback with a tool-free
task, then restoring the original app connection. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> smoke-test area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no route restore, no auth probe, no callback check,
  production app switched, no cleanup, credentials in URL);
* ``AgentRuntimeGatewaySmokeTestReview`` /
  ``review_agent_runtime_gateway_smoke_test_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INPUTS", "AREA_AUTH", "AREA_PROBE", "AREA_SWITCH", "AREA_TASK",
    "AREA_RESTORE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentRuntimeGatewaySmokeTestReview", "review_agent_runtime_gateway_smoke_test_code",
    "format_review",
"agent_runtime_gateway_smoke_test_patterns_required_inputs_decision", "agent_runtime_gateway_smoke_test_patterns_authorization_cleanup_decision", "agent_runtime_gateway_smoke_test_patterns_gateway_probe_decision", "agent_runtime_gateway_smoke_test_patterns_route_switch_decision", "agent_runtime_gateway_smoke_test_patterns_tool_free_task_decision", "agent_runtime_gateway_smoke_test_patterns_route_restore_decision", "agent_runtime_gateway_smoke_test_patterns_anti_no_route_restore_decision", "agent_runtime_gateway_smoke_test_patterns_anti_no_auth_probe_decision", "agent_runtime_gateway_smoke_test_patterns_anti_no_callback_check_decision", "agent_runtime_gateway_smoke_test_patterns_anti_production_app_switched_decision", "agent_runtime_gateway_smoke_test_patterns_anti_no_cleanup_decision", "agent_runtime_gateway_smoke_test_patterns_anti_credentials_in_url_decision", ]

AREA_INPUTS = "required_inputs"
AREA_AUTH = "authorization_cleanup"
AREA_PROBE = "gateway_probe"
AREA_SWITCH = "route_switch"
AREA_TASK = "tool_free_task"
AREA_RESTORE = "route_restore"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INPUTS: "Required inputs: API, tunnel, expected answer, inspection",
    AREA_AUTH: "Authorization to expose the API and scoped cleanup",
    AREA_PROBE: "Anonymous gateway probe and local-log confirmation",
    AREA_SWITCH: "Switching the web app route after both checks pass",
    AREA_TASK: "Running one tool-free task with an exact expected answer",
    AREA_RESTORE: "Restoring the original route and verifying health",
}

IDIOMS: Dict[str, str] = {
    AREA_INPUTS: "Collect all required inputs; report missing ones instead of guessing",
    AREA_AUTH: "Confirm authorization; scope tunnel access to the authenticated route",
    AREA_PROBE: "Probe anonymously and confirm the probe appears in the local API log",
    AREA_SWITCH: "Switch the web app route only after both probe checks pass",
    AREA_TASK: "Run one short tool-free task; confirm terminal state and exact answer",
    AREA_RESTORE: "Restore the recorded route, verify health, then stop API and tunnel",
}


def _no_route_restore(code: str) -> bool:
    return bool(re.search(r"(?i)(route|target|web.?app|switch)", code)) and bool(
        re.search(r"(?i)(smoke|test|gateway)", code)
    ) and not bool(re.search(r"(?i)(restore|original.?route|verified|health)", code))


def _no_auth_probe(code: str) -> bool:
    return bool(re.search(r"(?i)(gateway|tunnel|probe|route)", code)) and bool(
        re.search(r"(?i)(smoke|test|verify)", code)
    ) and not bool(re.search(r"(?i)(401|403|anonymous|auth|probe)", code))


def _no_callback_check(code: str) -> bool:
    return bool(re.search(r"(?i)(callback|sandbox|task|dispatch)", code)) and bool(
        re.search(r"(?i)(smoke|test|verify)", code)
    ) and not bool(re.search(r"(?i)(callback|reached|terminal|local.?log)", code))


def _production_app_switched(code: str) -> bool:
    return bool(re.search(r"(?i)(production|shared|main.?app)", code)) and bool(
        re.search(r"(?i)(switch|route|point.?at|redirect)", code)
    ) and not bool(re.search(r"(?i)(isolated.?app|isolated.?web|test.?deploy|local.?web.?app)", code))


def _no_cleanup(code: str) -> bool:
    return bool(re.search(r"(?i)(tunnel|api|process|start)", code)) and bool(
        re.search(r"(?i)(smoke|test|gateway)", code)
    ) and not bool(re.search(r"(?i)(cleanup|restore|stop|finally|on.?success|on.?fail)", code))


def _credentials_in_url(code: str) -> bool:
    return bool(re.search(r"(?i)(curl|url|probe|gateway)", code)) and bool(
        re.search(r"(?i)(token|key|secret|password)", code)
    ) and not bool(re.search(r"(?i)(env|secret.?store|redact|credential.?store)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_route_restore": "Original web API route not restored after the test",
    "no_auth_probe": "Gateway not probed anonymously for the documented auth response",
    "no_callback_check": "No confirmation the sandbox callback reached the local API",
    "production_app_switched": "Production/shared app switched instead of an isolated one",
    "no_cleanup": "No cleanup path for tunnel/API processes on success or failure",
    "credentials_in_url": "Credential values placed in URLs or probe commands",
}
_ANTI_CHECKS = {
    "no_route_restore": _no_route_restore,
    "no_auth_probe": _no_auth_probe,
    "no_callback_check": _no_callback_check,
    "production_app_switched": _production_app_switched,
    "no_cleanup": _no_cleanup,
    "credentials_in_url": _credentials_in_url,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INPUTS: ("required inputs", "inputs", "expected answer", "inspection"),
        AREA_AUTH: ("authorization", "cleanup", "scoped", "authorization cleanup"),
        AREA_PROBE: ("gateway probe", "anonymous probe", "local log", "probe"),
        AREA_SWITCH: ("route switch", "switch route", "web app route"),
        AREA_TASK: ("tool-free task", "tool free task", "expected answer", "task"),
        AREA_RESTORE: ("restore", "route restore", "original route", "verify health"),
    }
    for area in (AREA_INPUTS, AREA_AUTH, AREA_PROBE, AREA_SWITCH, AREA_TASK, AREA_RESTORE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INPUTS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INPUTS])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def agent_runtime_gateway_smoke_test_patterns_required_inputs_decision(ok: bool) -> dict:
    """Decide the required_inputs decision.

    Grounded in the agent_runtime_gateway_smoke_test_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"required_inputs": bool, "reason": str}``.
    """
    if ok:
        return {"required_inputs": True, "reason": "Collect all required inputs; report missing ones instead of guessing"}
    return {"required_inputs": False, "reason": "the required_inputs idiom is not satisfied"}
def agent_runtime_gateway_smoke_test_patterns_authorization_cleanup_decision(ok: bool) -> dict:
    """Decide the authorization_cleanup decision.

    Grounded in the agent_runtime_gateway_smoke_test_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authorization_cleanup": bool, "reason": str}``.
    """
    if ok:
        return {"authorization_cleanup": True, "reason": "Confirm authorization; scope tunnel access to the authenticated route"}
    return {"authorization_cleanup": False, "reason": "the authorization_cleanup idiom is not satisfied"}
def agent_runtime_gateway_smoke_test_patterns_gateway_probe_decision(ok: bool) -> dict:
    """Decide the gateway_probe decision.

    Grounded in the agent_runtime_gateway_smoke_test_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"gateway_probe": bool, "reason": str}``.
    """
    if ok:
        return {"gateway_probe": True, "reason": "Probe anonymously and confirm the probe appears in the local API log"}
    return {"gateway_probe": False, "reason": "the gateway_probe idiom is not satisfied"}
def agent_runtime_gateway_smoke_test_patterns_route_switch_decision(ok: bool) -> dict:
    """Decide the route_switch decision.

    Grounded in the agent_runtime_gateway_smoke_test_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"route_switch": bool, "reason": str}``.
    """
    if ok:
        return {"route_switch": True, "reason": "Switch the web app route only after both probe checks pass"}
    return {"route_switch": False, "reason": "the route_switch idiom is not satisfied"}
def agent_runtime_gateway_smoke_test_patterns_tool_free_task_decision(ok: bool) -> dict:
    """Decide the tool_free_task decision.

    Grounded in the agent_runtime_gateway_smoke_test_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"tool_free_task": bool, "reason": str}``.
    """
    if ok:
        return {"tool_free_task": True, "reason": "Run one short tool-free task; confirm terminal state and exact answer"}
    return {"tool_free_task": False, "reason": "the tool_free_task idiom is not satisfied"}
def agent_runtime_gateway_smoke_test_patterns_route_restore_decision(ok: bool) -> dict:
    """Decide the route_restore decision.

    Grounded in the agent_runtime_gateway_smoke_test_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"route_restore": bool, "reason": str}``.
    """
    if ok:
        return {"route_restore": True, "reason": "Restore the recorded route, verify health, then stop API and tunnel"}
    return {"route_restore": False, "reason": "the route_restore idiom is not satisfied"}
def agent_runtime_gateway_smoke_test_patterns_anti_no_route_restore_decision(clean: bool) -> dict:
    """Decide the agent_runtime_gateway_smoke_test_patterns anti-no_route_restore decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Original web API route not restored after the test"}
    return {"clean": False, "reason": "anti-pattern present: Original web API route not restored after the test"}
def agent_runtime_gateway_smoke_test_patterns_anti_no_auth_probe_decision(clean: bool) -> dict:
    """Decide the agent_runtime_gateway_smoke_test_patterns anti-no_auth_probe decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Gateway not probed anonymously for the documented auth response"}
    return {"clean": False, "reason": "anti-pattern present: Gateway not probed anonymously for the documented auth response"}
def agent_runtime_gateway_smoke_test_patterns_anti_no_callback_check_decision(clean: bool) -> dict:
    """Decide the agent_runtime_gateway_smoke_test_patterns anti-no_callback_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No confirmation the sandbox callback reached the local API"}
    return {"clean": False, "reason": "anti-pattern present: No confirmation the sandbox callback reached the local API"}
def agent_runtime_gateway_smoke_test_patterns_anti_production_app_switched_decision(clean: bool) -> dict:
    """Decide the agent_runtime_gateway_smoke_test_patterns anti-production_app_switched decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Production/shared app switched instead of an isolated one"}
    return {"clean": False, "reason": "anti-pattern present: Production/shared app switched instead of an isolated one"}
def agent_runtime_gateway_smoke_test_patterns_anti_no_cleanup_decision(clean: bool) -> dict:
    """Decide the agent_runtime_gateway_smoke_test_patterns anti-no_cleanup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No cleanup path for tunnel/API processes on success or failure"}
    return {"clean": False, "reason": "anti-pattern present: No cleanup path for tunnel/API processes on success or failure"}
def agent_runtime_gateway_smoke_test_patterns_anti_credentials_in_url_decision(clean: bool) -> dict:
    """Decide the agent_runtime_gateway_smoke_test_patterns anti-credentials_in_url decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Credential values placed in URLs or probe commands"}
    return {"clean": False, "reason": "anti-pattern present: Credential values placed in URLs or probe commands"}


@dataclass(frozen=True)
class AgentRuntimeGatewaySmokeTestReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_runtime_gateway_smoke_test_code(code: str) -> AgentRuntimeGatewaySmokeTestReview:
    area = classify_pattern_area(code)
    return AgentRuntimeGatewaySmokeTestReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentRuntimeGatewaySmokeTestReview) -> str:
    lines = ["# Agent Runtime Gateway Smoke Test Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
