"""Deterministic pattern rules for the terminal-ops skill (S647).

Adopts the terminal-ops ECC skill: an evidence-first repo execution
workflow — resolve the working surface, read the failing surface first,
keep the fix narrow, and report exact execution state with proof.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SURFACE", "AREA_READ_FIRST", "AREA_NARROW", "AREA_STATUS",
    "AREA_PROOF", "AREA_GUARDRAILS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TerminalOpsReview", "review_terminal_ops_code", "format_review",
"terminal_ops_patterns_resolve_surface_decision", "terminal_ops_patterns_read_failing_first_decision", "terminal_ops_patterns_narrow_fix_decision", "terminal_ops_patterns_exact_status_report_decision", "terminal_ops_patterns_verification_proof_decision", "terminal_ops_patterns_destructive_avoidance_decision", "terminal_ops_patterns_anti_stale_memory_work_decision", "terminal_ops_patterns_anti_wide_fix_churn_decision", "terminal_ops_patterns_anti_destructive_git_decision", "terminal_ops_patterns_anti_claim_without_proof_decision", "terminal_ops_patterns_anti_push_claim_unverified_decision", "terminal_ops_patterns_anti_mode_ignored_decision", ]

AREA_SURFACE = "resolve_surface"
AREA_READ_FIRST = "read_failing_first"
AREA_NARROW = "narrow_fix"
AREA_STATUS = "exact_status_report"
AREA_PROOF = "verification_proof"
AREA_GUARDRAILS = "destructive_avoidance"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SURFACE: "Resolve surface: settle the exact repo path, branch, diff state, and requested mode",
    AREA_READ_FIRST: "Read failing surface: inspect the error, file, test, and git state before changing anything",
    AREA_NARROW: "Narrow fix: solve one dominant failure at a time with the smallest proving command",
    AREA_STATUS: "Exact status: report with exact status words for inspected, changed, verified, committed, pushed",
    AREA_PROOF: "Verification proof: rerun the proving command and name it in the response",
    AREA_GUARDRAILS: "Destructive avoidance: stay read-only for audits and avoid destructive git commands",
}

IDIOMS: Dict[str, str] = {
    AREA_SURFACE: "Settle the repo path, branch, diff state, and requested mode before acting",
    AREA_READ_FIRST: "Inspect the failing error, file, test, and git state before changing anything",
    AREA_NARROW: "Solve one dominant failure at a time with the smallest proving command",
    AREA_STATUS: "Report with exact status words for each execution state",
    AREA_PROOF: "Rerun the proving command and name it in the response",
    AREA_GUARDRAILS: "Stay read-only for audits and avoid destructive git commands",
}


def _stale_memory_work(code: str) -> bool:
    return bool(re.search(r"(?i)(repo|state|memory)", code)) and bool(
        re.search(r"(?i)(work.*from.*stale.*memory|stale.*memory.*instead.*of.*live.*state|memory.*without.*live.*check)", code)
    ) and not bool(re.search(r"(?i)(live.*repo.*state.*read|state.*read.*first)", code))


def _wide_fix_churn(code: str) -> bool:
    return bool(re.search(r"(?i)(fix|scope|churn)", code)) and bool(
        re.search(r"(?i)(wide.*fix.*repo.?wide.*churn|fix.*widened.*into.*churn|repo.?wide.*changes.*for.*one.*fix)", code)
    ) and not bool(re.search(r"(?i)(narrow.*fix|one.*failure.*at.*a.*time)", code))


def _destructive_git(code: str) -> bool:
    return bool(re.search(r"(?i)(git|destructive)", code)) and bool(
        re.search(r"(?i)(destructive.*git.*command|git.*force.*clean.*used|git.*reset.*hard.*without.*care)", code)
    ) and not bool(re.search(r"(?i)(destructive.*avoided|no.*destructive.*git)", code))


def _claim_without_proof(code: str) -> bool:
    return bool(re.search(r"(?i)(claim|fixed|verified)", code)) and bool(
        re.search(r"(?i)(claim.*fixed.*without.*rerun|fixed.*without.*proof|claim.*without.*proving.*command)", code)
    ) and not bool(re.search(r"(?i)(proving.*command.*rerun|verified.*locally)", code))


def _push_claim_unverified(code: str) -> bool:
    return bool(re.search(r"(?i)(push|upstream|branch)", code)) and bool(
        re.search(r"(?i)(push.*claim.*without.*upstream.*check|pushed.*without.*branch.*moving|push.*claim.*unverified)", code)
    ) and not bool(re.search(r"(?i)(branch.*actually.*moved|upstream.*verified)", code))


def _mode_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(mode|inspect|audit)", code)) and bool(
        re.search(r"(?i)(mode.*ignored|inspect.*mode.*ignored|audit.*request.*ignored)", code)
    ) and not bool(re.search(r"(?i)(mode.*respected|requested.*mode.*followed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "stale_memory_work": "Work proceeds from stale memory instead of the live repo state",
    "wide_fix_churn": "A narrow fix is widened into repo-wide churn",
    "destructive_git": "Destructive git commands are used without care",
    "claim_without_proof": "A fix is claimed without rerunning the proving command",
    "push_claim_unverified": "A push is claimed without confirming the branch actually moved upstream",
    "mode_ignored": "The requested execution mode (inspect, fix, verify, push) is ignored",
}

_ANTI_CHECKS = {
    "stale_memory_work": _stale_memory_work,
    "wide_fix_churn": _wide_fix_churn,
    "destructive_git": _destructive_git,
    "claim_without_proof": _claim_without_proof,
    "push_claim_unverified": _push_claim_unverified,
    "mode_ignored": _mode_ignored,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SURFACE: ("surface", "repo path", "branch", "mode"),
        AREA_READ_FIRST: ("read", "failing", "inspect", "error"),
        AREA_NARROW: ("narrow", "fix", "dominant"),
        AREA_STATUS: ("status", "report", "exact"),
        AREA_PROOF: ("proof", "verify", "proving", "rerun"),
        AREA_GUARDRAILS: ("guardrail", "destructive", "read.only", "audit"),
    }
    for area in (AREA_SURFACE, AREA_READ_FIRST, AREA_NARROW, AREA_STATUS,
                 AREA_PROOF, AREA_GUARDRAILS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SURFACE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SURFACE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def terminal_ops_patterns_resolve_surface_decision(ok: bool) -> dict:
    """Decide the resolve_surface decision.

    Grounded in the terminal_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resolve_surface": bool, "reason": str}``.
    """
    if ok:
        return {"resolve_surface": True, "reason": "Settle the repo path, branch, diff state, and requested mode before acting"}
    return {"resolve_surface": False, "reason": "the resolve_surface idiom is not satisfied"}
def terminal_ops_patterns_read_failing_first_decision(ok: bool) -> dict:
    """Decide the read_failing_first decision.

    Grounded in the terminal_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"read_failing_first": bool, "reason": str}``.
    """
    if ok:
        return {"read_failing_first": True, "reason": "Inspect the failing error, file, test, and git state before changing anything"}
    return {"read_failing_first": False, "reason": "the read_failing_first idiom is not satisfied"}
def terminal_ops_patterns_narrow_fix_decision(ok: bool) -> dict:
    """Decide the narrow_fix decision.

    Grounded in the terminal_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"narrow_fix": bool, "reason": str}``.
    """
    if ok:
        return {"narrow_fix": True, "reason": "Solve one dominant failure at a time with the smallest proving command"}
    return {"narrow_fix": False, "reason": "the narrow_fix idiom is not satisfied"}
def terminal_ops_patterns_exact_status_report_decision(ok: bool) -> dict:
    """Decide the exact_status_report decision.

    Grounded in the terminal_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"exact_status_report": bool, "reason": str}``.
    """
    if ok:
        return {"exact_status_report": True, "reason": "Report with exact status words for each execution state"}
    return {"exact_status_report": False, "reason": "the exact_status_report idiom is not satisfied"}
def terminal_ops_patterns_verification_proof_decision(ok: bool) -> dict:
    """Decide the verification_proof decision.

    Grounded in the terminal_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verification_proof": bool, "reason": str}``.
    """
    if ok:
        return {"verification_proof": True, "reason": "Rerun the proving command and name it in the response"}
    return {"verification_proof": False, "reason": "the verification_proof idiom is not satisfied"}
def terminal_ops_patterns_destructive_avoidance_decision(ok: bool) -> dict:
    """Decide the destructive_avoidance decision.

    Grounded in the terminal_ops_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"destructive_avoidance": bool, "reason": str}``.
    """
    if ok:
        return {"destructive_avoidance": True, "reason": "Stay read-only for audits and avoid destructive git commands"}
    return {"destructive_avoidance": False, "reason": "the destructive_avoidance idiom is not satisfied"}
def terminal_ops_patterns_anti_stale_memory_work_decision(clean: bool) -> dict:
    """Decide the terminal_ops_patterns anti-stale_memory_work decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Work proceeds from stale memory instead of the live repo state"}
    return {"clean": False, "reason": "anti-pattern present: Work proceeds from stale memory instead of the live repo state"}
def terminal_ops_patterns_anti_wide_fix_churn_decision(clean: bool) -> dict:
    """Decide the terminal_ops_patterns anti-wide_fix_churn decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A narrow fix is widened into repo-wide churn"}
    return {"clean": False, "reason": "anti-pattern present: A narrow fix is widened into repo-wide churn"}
def terminal_ops_patterns_anti_destructive_git_decision(clean: bool) -> dict:
    """Decide the terminal_ops_patterns anti-destructive_git decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Destructive git commands are used without care"}
    return {"clean": False, "reason": "anti-pattern present: Destructive git commands are used without care"}
def terminal_ops_patterns_anti_claim_without_proof_decision(clean: bool) -> dict:
    """Decide the terminal_ops_patterns anti-claim_without_proof decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A fix is claimed without rerunning the proving command"}
    return {"clean": False, "reason": "anti-pattern present: A fix is claimed without rerunning the proving command"}
def terminal_ops_patterns_anti_push_claim_unverified_decision(clean: bool) -> dict:
    """Decide the terminal_ops_patterns anti-push_claim_unverified decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A push is claimed without confirming the branch actually moved upstream"}
    return {"clean": False, "reason": "anti-pattern present: A push is claimed without confirming the branch actually moved upstream"}
def terminal_ops_patterns_anti_mode_ignored_decision(clean: bool) -> dict:
    """Decide the terminal_ops_patterns anti-mode_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The requested execution mode (inspect, fix, verify, push) is ignored"}
    return {"clean": False, "reason": "anti-pattern present: The requested execution mode (inspect, fix, verify, push) is ignored"}


@dataclass(frozen=True)
class TerminalOpsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_terminal_ops_code(code: str) -> TerminalOpsReview:
    area = classify_pattern_area(code)
    return TerminalOpsReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: TerminalOpsReview) -> str:
    lines = [
        "# Terminal Ops Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
