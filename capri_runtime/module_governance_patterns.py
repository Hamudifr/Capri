"""Module Governance patterns core (S491).

Deterministic, stdlib-only model of ECC's `module-governance` skill:
a local AGENTS.md for module-local constraints only, routed from
existing ECC workflows (context-and-decisions,
architecture-decision-records, contract-first, living-docs,
change-impact) and verified with the docs-governance module audit. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> module area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (global copy, no delegation, missing ADR handoff,
  public contract edit, stale map, checklist in AGENTS, module-local
  scope miss, non-verify governance);
* ``ModuleGovernanceReview`` / ``review_module_governance_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_LOCAL", "AREA_DELEGATE", "AREA_ADR", "AREA_CONTRACT", "AREA_MAP",
    "AREA_AUDIT", "AREA_SCOPE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ModuleGovernanceReview", "review_module_governance_code",
    "format_review",
"module_governance_patterns_module_local_decision", "module_governance_patterns_delegate_route_decision", "module_governance_patterns_adr_handoff_decision", "module_governance_patterns_contract_first_decision", "module_governance_patterns_docs_map_decision", "module_governance_patterns_verify_audit_decision", "module_governance_patterns_scope_scope_decision", "module_governance_patterns_anti_global_copy_decision", "module_governance_patterns_anti_no_delegate_decision", "module_governance_patterns_anti_missing_adr_handoff_decision", "module_governance_patterns_anti_public_contract_edit_decision", "module_governance_patterns_anti_stale_map_decision", "module_governance_patterns_anti_checklist_in_agents_decision", "module_governance_patterns_anti_module_local_scope_miss_decision", "module_governance_patterns_anti_non_verify_governance_decision", ]

AREA_LOCAL = "module_local"
AREA_DELEGATE = "delegate_route"
AREA_ADR = "adr_handoff"
AREA_CONTRACT = "contract_first"
AREA_MAP = "docs_map"
AREA_AUDIT = "verify_audit"
AREA_SCOPE = "scope_scope"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LOCAL: "Module-local constraints only: layout, conventions, commands, invariants",
    AREA_DELEGATE: "Delegate global decisions to ECC workflows instead of re-inventing",
    AREA_ADR: "Hand durable decisions to architecture-decision-records",
    AREA_CONTRACT: "Use contract-first for cross-module API changes",
    AREA_MAP: "Keep module map current; cross-reference docs, not copies",
    AREA_AUDIT: "Verify module governance via docs-governance module audit",
    AREA_SCOPE: "Detect stale or missing module scope in the map",
}

IDIOMS: Dict[str, str] = {
    AREA_LOCAL: "Keep AGENTS.md module-local: conventions, commands, invariants",
    AREA_DELEGATE: "Route global decisions to context/ADR workflows instead of storing them locally",
    AREA_ADR: "Hand durable tradeoffs to architecture-decision-records",
    AREA_CONTRACT: "Define and verify contracts before implementing cross-module changes",
    AREA_MAP: "Update the module map in place; never duplicate shared rules",
    AREA_AUDIT: "Run the docs-governance module audit to verify module governance",
    AREA_SCOPE: "Fix stale module scope before writing module-local rules",
}


def _global_copy(code: str) -> bool:
    return bool(re.search(r"(?i)(agents\.md|module.?governance|module.?constraint)", code)) and bool(
        re.search(r"(?i)(copy|duplicate|repeat|rewrite|global)", code)
    ) and not bool(re.search(r"(?i)(module.?local|scope.*module)", code))


def _no_delegate(code: str) -> bool:
    return bool(re.search(r"(?i)(decision|decide|rule|guideline)", code)) and bool(
        re.search(r"(?i)(module|agents\.md)", code)
    ) and not bool(re.search(r"(?i)(delegate|route to|existing workflow|global)", code))


def _missing_adr_handoff(code: str) -> bool:
    return bool(re.search(r"(?i)(decision|tradeoff|adr)", code)) and bool(
        re.search(r"(?i)(module|governance)", code)
    ) and not bool(re.search(r"(?i)(adr|architecture.?decision.?records|handoff|route)", code))


def _public_contract_edit(code: str) -> bool:
    return bool(re.search(r"(?i)(contract|api.?change|public|cross.?module)", code)) and bool(
        re.search(r"(?i)(edit|change|modify|update)", code)
    ) and not bool(re.search(r"(?i)(contract.?first|contract.?spec|contract.?file)", code))


def _stale_map(code: str) -> bool:
    return bool(re.search(r"(?i)(map|module.?map|docs)", code)) and bool(
        re.search(r"(?i)(stale|old|outdated|unchanged)", code)
    ) and not bool(re.search(r"(?i)(update.*map|map.*update|refresh)", code))


def _checklist_in_agents(code: str) -> bool:
    return bool(re.search(r"(?i)(agents\.md|module.?local)", code)) and bool(
        re.search(r"(?i)(checklist|todo|task list)", code)
    ) and not bool(re.search(r"(?i)(constraint|invariant|convention)", code))


def _module_local_scope_miss(code: str) -> bool:
    return bool(re.search(r"(?i)(module.?scope|module.?map|scope)", code)) and bool(
        re.search(r"(?i)(missing|stale|wrong|unclear)", code)
    ) and not bool(re.search(r"(?i)(fix|update|clarify|resolve)", code))


def _non_verify_governance(code: str) -> bool:
    return bool(re.search(r"(?i)(governance|module.?rule|agents\.md)", code)) and bool(
        re.search(r"(?i)(write|create|add|update)", code)
    ) and not bool(re.search(r"(?i)(audit|verify|docs.?governance)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "global_copy": "Copying global rules into module AGENTS.md instead of module-local ones",
    "no_delegate": "Storing global decisions locally instead of delegating",
    "missing_adr_handoff": "Durable module decision not handed to the ADR workflow",
    "public_contract_edit": "Editing a public contract without contract-first",
    "stale_map": "Stale module map left after a rename or move",
    "checklist_in_agents": "Checklists/tasks instead of constraints in module AGENTS.md",
    "module_local_scope_miss": "Module-local scope missing or stale",
    "non_verify_governance": "Governance changes without a verification audit",
}
_ANTI_CHECKS = {
    "global_copy": _global_copy,
    "no_delegate": _no_delegate,
    "missing_adr_handoff": _missing_adr_handoff,
    "public_contract_edit": _public_contract_edit,
    "stale_map": _stale_map,
    "checklist_in_agents": _checklist_in_agents,
    "module_local_scope_miss": _module_local_scope_miss,
    "non_verify_governance": _non_verify_governance,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_LOCAL: ("module local", "agents.md", "module constraints", "local constraints"),
        AREA_DELEGATE: ("delegate route", "delegate", "route to workflow"),
        AREA_ADR: ("adr handoff", "adr", "decision record"),
        AREA_CONTRACT: ("contract first", "contract-first", "contract"),
        AREA_MAP: ("docs map", "module map", "map"),
        AREA_AUDIT: ("verify audit", "module audit", "audit"),
        AREA_SCOPE: ("scope scope", "module scope", "scope"),
    }
    for area in (AREA_LOCAL, AREA_DELEGATE, AREA_ADR, AREA_CONTRACT, AREA_MAP, AREA_AUDIT, AREA_SCOPE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_LOCAL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LOCAL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def module_governance_patterns_module_local_decision(ok: bool) -> dict:
    """Decide the module_local decision.

    Grounded in the module_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"module_local": bool, "reason": str}``.
    """
    if ok:
        return {"module_local": True, "reason": "Keep AGENTS.md module-local: conventions, commands, invariants"}
    return {"module_local": False, "reason": "the module_local idiom is not satisfied"}
def module_governance_patterns_delegate_route_decision(ok: bool) -> dict:
    """Decide the delegate_route decision.

    Grounded in the module_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"delegate_route": bool, "reason": str}``.
    """
    if ok:
        return {"delegate_route": True, "reason": "Route global decisions to context/ADR workflows instead of storing them locally"}
    return {"delegate_route": False, "reason": "the delegate_route idiom is not satisfied"}
def module_governance_patterns_adr_handoff_decision(ok: bool) -> dict:
    """Decide the adr_handoff decision.

    Grounded in the module_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"adr_handoff": bool, "reason": str}``.
    """
    if ok:
        return {"adr_handoff": True, "reason": "Hand durable tradeoffs to architecture-decision-records"}
    return {"adr_handoff": False, "reason": "the adr_handoff idiom is not satisfied"}
def module_governance_patterns_contract_first_decision(ok: bool) -> dict:
    """Decide the contract_first decision.

    Grounded in the module_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"contract_first": bool, "reason": str}``.
    """
    if ok:
        return {"contract_first": True, "reason": "Define and verify contracts before implementing cross-module changes"}
    return {"contract_first": False, "reason": "the contract_first idiom is not satisfied"}
def module_governance_patterns_docs_map_decision(ok: bool) -> dict:
    """Decide the docs_map decision.

    Grounded in the module_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"docs_map": bool, "reason": str}``.
    """
    if ok:
        return {"docs_map": True, "reason": "Update the module map in place; never duplicate shared rules"}
    return {"docs_map": False, "reason": "the docs_map idiom is not satisfied"}
def module_governance_patterns_verify_audit_decision(ok: bool) -> dict:
    """Decide the verify_audit decision.

    Grounded in the module_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verify_audit": bool, "reason": str}``.
    """
    if ok:
        return {"verify_audit": True, "reason": "Run the docs-governance module audit to verify module governance"}
    return {"verify_audit": False, "reason": "the verify_audit idiom is not satisfied"}
def module_governance_patterns_scope_scope_decision(ok: bool) -> dict:
    """Decide the scope_scope decision.

    Grounded in the module_governance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scope_scope": bool, "reason": str}``.
    """
    if ok:
        return {"scope_scope": True, "reason": "Fix stale module scope before writing module-local rules"}
    return {"scope_scope": False, "reason": "the scope_scope idiom is not satisfied"}
def module_governance_patterns_anti_global_copy_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-global_copy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Copying global rules into module AGENTS.md instead of module-local ones"}
    return {"clean": False, "reason": "anti-pattern present: Copying global rules into module AGENTS.md instead of module-local ones"}
def module_governance_patterns_anti_no_delegate_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-no_delegate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Storing global decisions locally instead of delegating"}
    return {"clean": False, "reason": "anti-pattern present: Storing global decisions locally instead of delegating"}
def module_governance_patterns_anti_missing_adr_handoff_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-missing_adr_handoff decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Durable module decision not handed to the ADR workflow"}
    return {"clean": False, "reason": "anti-pattern present: Durable module decision not handed to the ADR workflow"}
def module_governance_patterns_anti_public_contract_edit_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-public_contract_edit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Editing a public contract without contract-first"}
    return {"clean": False, "reason": "anti-pattern present: Editing a public contract without contract-first"}
def module_governance_patterns_anti_stale_map_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-stale_map decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stale module map left after a rename or move"}
    return {"clean": False, "reason": "anti-pattern present: Stale module map left after a rename or move"}
def module_governance_patterns_anti_checklist_in_agents_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-checklist_in_agents decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Checklists/tasks instead of constraints in module AGENTS.md"}
    return {"clean": False, "reason": "anti-pattern present: Checklists/tasks instead of constraints in module AGENTS.md"}
def module_governance_patterns_anti_module_local_scope_miss_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-module_local_scope_miss decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Module-local scope missing or stale"}
    return {"clean": False, "reason": "anti-pattern present: Module-local scope missing or stale"}
def module_governance_patterns_anti_non_verify_governance_decision(clean: bool) -> dict:
    """Decide the module_governance_patterns anti-non_verify_governance decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Governance changes without a verification audit"}
    return {"clean": False, "reason": "anti-pattern present: Governance changes without a verification audit"}


@dataclass(frozen=True)
class ModuleGovernanceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_module_governance_code(code: str) -> ModuleGovernanceReview:
    area = classify_pattern_area(code)
    return ModuleGovernanceReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ModuleGovernanceReview) -> str:
    lines = ["# Module Governance Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
