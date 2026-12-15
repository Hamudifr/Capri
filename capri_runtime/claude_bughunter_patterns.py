"""Claude-BugHunter patterns core (S804).

Deterministic, stdlib-only model of elementalsouls/Claude-BugHunter — the
self-contained Claude skill bundle for bug hunting and external red-team
work: 85 skills, 16 slash commands and 681 disclosed-report patterns across
four stacked layers (Think, Hunt webapps, Hit the perimeter, Ship it),
anchored by a mode-confirmation step, a 7-Question validation gate,
red-team operator discipline and evidence-hygiene rules. The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (mode_unconfirmed, finding_out_of_scope, gate_bypassed,
  stop_premature, evidence_leak, scope_widened);
* the methodology, triage, mindset, evidence and dispatch distillations
  below;
* ``ClaudeBugHunterReview`` / ``review_claude_bughunter_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/claude_bughunter/``):
README.md, skills/bb-methodology/SKILL.md, skills/redteam-mindset/SKILL.md,
skills/triage-validation/SKILL.md, skills/evidence-hygiene/SKILL.md,
skills/hunt-dispatch/SKILL.md, skills/bug-bounty/SKILL.md, engine/.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_METHOD", "AREA_TRIAGE", "AREA_MINDSET", "AREA_EVIDENCE", "AREA_DISPATCH",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "ENGAGEMENT_MODES", "HUNTING_GOALS", "SEVERITY_TIERS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "mode_confirmation_decision", "finding_scope_decision", "hunting_goal_decision",
    "define_select_execute_decision",
    "seven_question_gate_decision", "pre_submission_gate_decision", "severity_tier_decision",
    "do_not_stop_decision", "stop_at_poc_decision", "data_minimization_decision",
    "evidence_category_decision", "cookie_redaction_decision", "har_sanitization_decision",
    "engagement_frame_decision", "baseline_404_decision", "skill_dispatch_decision",
    "ClaudeBugHunterReview", "review_claude_bughunter_code", "format_review",
]

AREA_METHOD = "methodology"
AREA_TRIAGE = "triage"
AREA_MINDSET = "mindset"
AREA_EVIDENCE = "evidence"
AREA_DISPATCH = "dispatch"

PATTERN_AREAS: Dict[str, str] = {
    AREA_METHOD: "Methodology: the bb-methodology orchestrator — mode confirmation, the 5-phase non-linear workflow, the critical-thinking mindset and the five ultimate goals",
    AREA_TRIAGE: "Triage: the triage-validation 7-Question Gate, pre-submission gates and CVSS 3.1 severity tiers that decide whether a finding is submitted",
    AREA_MINDSET: "Mindset: the redteam-mindset operator discipline — DO NOT STOP, stop-at-PoC, and the data-minimization boundary",
    AREA_EVIDENCE: "Evidence: the evidence-hygiene capture and redaction discipline — sensitive-data categories, cookie redaction and HAR sanitization",
    AREA_DISPATCH: "Dispatch: the hunt-dispatch engagement frame, the mandatory 404 baseline and skill-set loading for the /hunt orchestrator",
}

IDIOMS: Dict[str, str] = {
    AREA_METHOD: "Confirm the engagement mode first, then run the 5-phase workflow toward one chosen ultimate goal.",
    AREA_TRIAGE: "Run the 7-Question Gate in order; one wrong answer kills the finding before any report is written.",
    AREA_MINDSET: "Keep probing past blockers and stop escalating a confirmed class, never stop testing the rest.",
    AREA_EVIDENCE: "Redact your-account secrets and other-user PII while leaving triager-useful metadata visible.",
    AREA_DISPATCH: "Hold the authorized, scope-bounded frame, run the 404 baseline, then load the right skill set.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "mode_unconfirmed": {
        "description": "The engagement type is not confirmed before Phase 0, so what counts as a finding is decided too late",
        "affirm": r"engagement type not confirmed|mode not confirmed before phase 0|finding scope decided without confirming the mode",
        "guard": r"engagement type confirmed|mode confirmed before phase 0|engagement type written first",
    },
    "finding_out_of_scope": {
        "description": "A finding submitted outside the engagement mode's accepted scope, so it is rejected by the triager",
        "affirm": r"finding submitted outside the mode|out-of-scope finding submitted|finding not matched to the engagement scope",
        "guard": r"finding within the mode scope|finding matched to the engagement type|scope-checked finding",
    },
    "gate_bypassed": {
        "description": "A finding submitted without passing the 7-Question Gate, so an unvalidated finding reaches the triager",
        "affirm": r"finding submitted without the gate|7-question gate bypassed|finding reported before validation",
        "guard": r"finding passed the 7-question gate|all seven questions answered|finding validated before submission",
    },
    "stop_premature": {
        "description": "Stopping the engagement on a blocker instead of only killing the individual finding, so coverage is lost",
        "affirm": r"stopping the engagement on a blocker|engagement stopped prematurely|halt the whole run on a blocker",
        "guard": r"only the finding killed, engagement continues|keep probing past the blocker|do not stop the engagement",
    },
    "evidence_leak": {
        "description": "Session cookies or other-user PII left visible in the evidence, so the submission leaks secrets or PII",
        "affirm": r"session cookie left in the evidence|other-user pii visible in the poc|cookie not redacted in the evidence",
        "guard": r"cookies redacted in the evidence|pii masked in the poc|evidence sanitized",
    },
    "scope_widened": {
        "description": "An out-of-scope host widening the run instead of ending it, so testing escapes the authorized scope",
        "affirm": r"out-of-scope host widens the run|scope widened by an out-of-scope host|testing extended beyond scope",
        "guard": r"out-of-scope host ends the run|scope held bounded|run stops at the scope boundary",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

ENGAGEMENT_MODES = ("bug_bounty", "red_team", "pentest", "internal_audit")
HUNTING_GOALS = ("confidentiality", "integrity", "availability", "account_takeover", "rce")
SEVERITY_TIERS = ("critical", "high", "medium", "low")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_DISPATCH, ("dispatch", "hunt", "engagement frame", "404 baseline", "skill set", "orchestrator", "scope-bounded")),
    (AREA_EVIDENCE, ("evidence", "poc", "screenshot", "har", "cookie", "redaction", "pii", "sanitization")),
    (AREA_MINDSET, ("mindset", "red team", "do not stop", "stop at poc", "data minimization", "blocker", "probing")),
    (AREA_TRIAGE, ("triage", "7-question", "gate", "severity", "cvss", "pre-submission", "submission", "kill the finding")),
    (AREA_METHOD, ("methodology", "mode", "engagement type", "workflow", "goal", "thinking", "hunt notes", "phase")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Claude-BugHunter pattern area, most-specific first.

    Defaults to ``methodology`` — the orchestrator everything routes from —
    when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_METHOD


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_METHOD])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def mode_confirmation_decision(mode: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter mode-confirmation decision.

    Mirrors bb-methodology's Part 0: the engagement type (bug bounty, red
    team, pentest, internal audit) is confirmed before Phase 0, because the
    same target produces a different report shape per mode.

    Args:
        mode: the engagement mode.

    Returns:
        A dict: ``{"mode", "reason"}``.
    """
    choices = {
        "bug_bounty": "bug bounty: impact-demonstrated bugs only, hygiene rejected",
        "red_team": "red team: hygiene, recon and IoCs are all deliverables",
        "pentest": "pentest: scope-dependent, usually hygiene + impact + recon",
        "internal_audit": "internal audit: compliance-mapped findings only",
    }
    key = str(mode or "").strip().lower()
    return {"mode": key,
            "reason": choices.get(key, "unrecognised engagement mode; confirm explicitly before Phase 0")}


def finding_scope_decision(scope: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter finding-scope decision.

    Mirrors bb-methodology: what counts as a finding depends on the mode —
    bug bounty accepts impact-demonstrated bugs only, while red team accepts
    hygiene, recon and defensive observations as deliverables.

    Args:
        scope: the finding-scope mode.

    Returns:
        A dict: ``{"scope", "reason"}``.
    """
    choices = {
        "impact_only": "impact-demonstrated bugs only (bug bounty); hygiene rejected",
        "all_deliverables": "hygiene, recon and IoCs all count (red team)",
        "sow_dependent": "scope-of-work dependent (pentest); read the SoW explicitly",
        "compliance_mapped": "compliance-mapped findings only (internal audit)",
    }
    key = str(scope or "").strip().lower()
    return {"scope": key,
            "reason": choices.get(key, "unrecognised finding scope; match it to the confirmed mode")}


def hunting_goal_decision(goal: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter hunting-goal decision.

    Mirrors bb-methodology: one ultimate goal is picked per session —
    confidentiality, integrity, availability, account takeover or RCE —
    and the hunt is driven toward proving that attack scenario.

    Args:
        goal: the chosen ultimate goal.

    Returns:
        A dict: ``{"goal", "reason"}``.
    """
    choices = {
        "confidentiality": "confidentiality: steal data the attacker should not see",
        "integrity": "integrity: modify data the attacker should not change",
        "availability": "availability: disrupt service (app-level DoS only)",
        "account_takeover": "account takeover: control another user's account",
        "rce": "rce: execute commands on the server",
    }
    key = str(goal or "").strip().lower()
    return {"goal": key,
            "reason": choices.get(key, "unrecognised hunting goal; pick one of the five ultimate goals per session")}


def define_select_execute_decision(disciplined: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter define/select/execute decision.

    Mirrors bb-methodology's daily discipline: before touching any tool,
    define the target and impact, select 1-2 vuln classes, and execute only
    the selected techniques without wandering.

    Args:
        disciplined: whether the define/select/execute discipline is followed.

    Returns:
        A dict: ``{"disciplined", "reason"}``.
    """
    if disciplined:
        return {"disciplined": True,
                "reason": "define/select/execute discipline: one target, 1-2 vuln classes, no wandering"}
    return {"disciplined": False,
            "reason": "no define/select/execute discipline; techniques chosen without a focused target"}


def seven_question_gate_decision(passed: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter 7-Question-Gate decision.

    Mirrors triage-validation: the 7-Question Gate is asked in order and one
    wrong answer kills the finding immediately — only findings that pass all
    seven are submitted.

    Args:
        passed: whether the finding passes all seven questions.

    Returns:
        A dict: ``{"passed", "reason"}``.
    """
    if passed:
        return {"passed": True,
                "reason": "finding passes all seven questions of the gate and may be submitted"}
    return {"passed": False,
            "reason": "one or more of the seven questions failed; the finding is killed and testing moves on"}


def pre_submission_gate_decision(gated: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter pre-submission-gate decision.

    Mirrors triage-validation: four pre-submission gates are applied after
    the 7-Question Gate, with an always-rejected list, before a report is
    written.

    Args:
        gated: whether the pre-submission gates are applied.

    Returns:
        A dict: ``{"gated", "reason"}``.
    """
    if gated:
        return {"gated": True,
                "reason": "four pre-submission gates applied with the always-rejected list before writing"}
    return {"gated": False,
            "reason": "pre-submission gates skipped; an unvalidated report may reach the triager"}


def severity_tier_decision(tier: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter severity-tier decision.

    Mirrors triage-validation's CVSS 3.1 severity guide: a finding maps to a
    tier (critical, high, medium, low) from its impact on the program's
    accepted impact list.

    Args:
        tier: the severity tier.

    Returns:
        A dict: ``{"tier", "reason"}``.
    """
    choices = {
        "critical": "critical: any-user ATO without interaction, RCE, SQLi exfil, admin auth bypass",
        "high": "high: mass PII exfil, privilege escalation, internal SSRF with data, stored XSS all users",
        "medium": "medium: IDOR on non-critical data, XSS on a sensitive page requiring click",
        "low": "low: non-sensitive info disclosure, clickjacking with PoC",
    }
    key = str(tier or "").strip().lower()
    return {"tier": key,
            "reason": choices.get(key, "unrecognised severity tier; map to the CVSS 3.1 guide")}


def do_not_stop_decision(continue_probing: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter DO-NOT-STOP decision.

    Mirrors redteam-mindset's primary directive: authorization given at
    engagement start covers the whole engagement, so the operator keeps
    probing past blockers — discipline rules judge findings, they do not
    throttle effort.

    Args:
        continue_probing: whether to keep probing past the blocker.

    Returns:
        A dict: ``{"continue_probing", "reason"}``.
    """
    if continue_probing:
        return {"continue_probing": True,
                "reason": "DO NOT STOP: authorization covers the engagement; keep probing past the blocker"}
    return {"continue_probing": False,
            "reason": "engagement halted on a blocker; the DO NOT STOP directive is not honoured"}


def stop_at_poc_decision(escalating: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter stop-at-PoC decision.

    Mirrors redteam-mindset: on confirming impact on a bug class, stop
    escalating that class but keep testing the remaining classes — "stop at
    PoC" means stop escalating, not stop testing.

    Args:
        escalating: whether the operator keeps escalating the confirmed class.

    Returns:
        A dict: ``{"escalating", "reason"}``.
    """
    if escalating:
        return {"escalating": True,
                "reason": "still escalating a confirmed class; stop escalating it and move to the next class"}
    return {"escalating": False,
            "reason": "stopped escalating the confirmed class; remaining classes still get tested"}


def data_minimization_decision(minimized: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter data-minimization decision.

    Mirrors redteam-mindset: the data-minimization boundary is as loud as
    DO NOT STOP — capture only what demonstrates impact and no more.

    Args:
        minimized: whether evidence is minimized to what demonstrates impact.

    Returns:
        A dict: ``{"minimized", "reason"}``.
    """
    if minimized:
        return {"minimized": True,
                "reason": "data minimized to what demonstrates impact; the boundary is enforced as loudly as DO NOT STOP"}
    return {"minimized": False,
            "reason": "evidence not minimized; more data captured than needed to demonstrate impact"}


def evidence_category_decision(category: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter evidence-category decision.

    Mirrors evidence-hygiene: every PoC artifact holds data in one of the
    sensitive-data categories — your-account secrets (always redact),
    other-user PII (redact), triager-useful metadata (leave visible), or
    test-account passwords (rotate after submission).

    Args:
        category: the evidence data category.

    Returns:
        A dict: ``{"category", "reason"}``.
    """
    choices = {
        "your_account_secrets": "your-account secrets (session cookies, tokens, API keys): always redact",
        "other_user_pii": "other-user PII (names, emails, phones, faces): redact unless demonstrating cross-account impact",
        "triager_metadata": "triager-useful metadata (trace ids, request ids, timestamps): leave visible",
        "test_account_password": "test-account passwords: acceptable if rotated immediately after submission",
    }
    key = str(category or "").strip().lower()
    return {"category": key,
            "reason": choices.get(key, "unrecognised evidence category; classify the data before capture")}


def cookie_redaction_decision(redacted: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter cookie-redaction decision.

    Mirrors evidence-hygiene's cookie protocol: session cookies, CSRF tokens
    bound to the session, and Authorization headers are always masked, while
    bot-management and analytics cookies stay visible.

    Args:
        redacted: whether session-bearing cookies are redacted.

    Returns:
        A dict: ``{"redacted", "reason"}``.
    """
    if redacted:
        return {"redacted": True,
                "reason": "session cookies, CSRF tokens and Authorization headers masked; bot/analytics cookies left visible"}
    return {"redacted": False,
            "reason": "session-bearing cookie or Authorization header left visible; the highest-value secret leaks"}


def har_sanitization_decision(sanitized: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter HAR-sanitization decision.

    Mirrors evidence-hygiene: a HAR export is sanitized with jq filters that
    strip Cookie, Set-Cookie and Authorization headers before it is attached.

    Args:
        sanitized: whether the HAR is sanitized.

    Returns:
        A dict: ``{"sanitized", "reason"}``.
    """
    if sanitized:
        return {"sanitized": True,
                "reason": "HAR sanitized with jq filters stripping Cookie, Set-Cookie and Authorization headers"}
    return {"sanitized": False,
            "reason": "HAR not sanitized; session headers leak in the attached evidence"}


def engagement_frame_decision(bounded: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter engagement-frame decision.

    Mirrors hunt-dispatch: every /hunt run holds one frame — authorized and
    scope-bounded, the output is a finding (a reproducible proof) not an
    exploit, and remediation is the point.

    Args:
        bounded: whether the run stays inside the authorized, scope-bounded frame.

    Returns:
        A dict: ``{"bounded", "reason"}``.
    """
    if bounded:
        return {"bounded": True,
                "reason": "run held to the authorized, scope-bounded frame; output is a reproducible finding, not an exploit"}
    return {"bounded": False,
            "reason": "run left the authorized frame; scope or deliverable is not bounded"}


def baseline_404_decision(baselined: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter 404-baseline decision.

    Mirrors hunt-dispatch's step 0: a 404 baseline is run for every host
    before any enumeration, because SPAs can return HTTP 200 for paths that
    do not exist — the cheapest false-positive kill in the toolkit.

    Args:
        baselined: whether the 404 baseline was run.

    Returns:
        A dict: ``{"baselined", "reason"}``.
    """
    if baselined:
        return {"baselined": True,
                "reason": "404 baseline run for the host before enumeration; false positives killed cheaply"}
    return {"baselined": False,
            "reason": "no 404 baseline; SPA 200-for-missing-path responses will produce false positives"}


def skill_dispatch_decision(dispatched: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter skill-dispatch decision.

    Mirrors hunt-dispatch: after the mode answer, the right skill set is
    loaded for the mode and box (redteam, or wapt with blackbox/greybox)
    before any hunt-* skill runs.

    Args:
        dispatched: whether the correct skill set was dispatched.

    Returns:
        A dict: ``{"dispatched", "reason"}``.
    """
    if dispatched:
        return {"dispatched": True,
                "reason": "correct skill set dispatched for the mode and box before hunt-* skills load"}
    return {"dispatched": False,
            "reason": "skill set not dispatched; hunt-* skills may run against the wrong mode/box"}


def hunting_phase_decision(phase: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter hunting-phase decision.

    Mirrors bb-methodology: the 5-phase non-linear workflow — Phase 0
    Session Start, 1 Recon, 2 Mapping & Analysis, 3 Vulnerability
    Discovery, 4 Prove & Escalate, 5 Validate & Report — and the flow is
    non-linear: stuck at any phase returns to a previous one.

    Args:
        phase: the current hunting phase.

    Returns:
        A dict: ``{"phase", "reason"}``.
    """
    choices = {
        "0": "Phase 0: Session Start — confirm mode, set the goal, write hunt notes",
        "1": "Phase 1: Recon — maximize attack surface, find what others missed",
        "2": "Phase 2: Mapping & Analysis — understand the app like its developer",
        "3": "Phase 3: Vulnerability Discovery — find the bug, error-based then blind-based",
        "4": "Phase 4: Prove & Escalate — prove maximum business impact",
        "5": "Phase 5: Validate & Report — make the triager's job easy",
    }
    key = str(phase or "").strip()
    if key not in choices:
        return {"phase": key,
                "reason": "unrecognised hunting phase; the 5-phase flow is non-linear, return to a previous phase when stuck"}
    return {"phase": key, "reason": choices[key]}

def always_rejected_decision(rejected: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter always-rejected decision.

    Mirrors triage-validation: the always-rejected / Never Submit list
    aligns with security-arsenal's Always Rejected table; an entry-point
    lookup decides whether a primitive is reportable alone or only with
    a chain.

    Args:
        rejected: whether the primitive is on the always-rejected list.

    Returns:
        A dict: ``{"rejected", "reason"}``.
    """
    if rejected:
        return {"rejected": True,
                "reason": "primitive on the always-rejected list; not reportable alone, only possibly with a chain"}
    return {"rejected": False,
            "reason": "primitive not on the always-rejected list; reportable per the entry-point lookup"}

def discipline_rule_decision(rule: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter discipline-rule decision.

    Mirrors redteam-mindset: the discipline rules (OOB-Or-It-Didn't-Happen,
    Marker Discipline, Body-Diff, Pre-Severity Gate, Server-Policy-vs-State,
    Statistical Sampling) answer "is this signal actually a finding?",
    never "should I send the next probe?".

    Args:
        rule: the discipline rule name.

    Returns:
        A dict: ``{"rule", "reason"}``.
    """
    choices = {
        "oob": "OOB-Or-It-Didn't-Happen: out-of-band proof or the signal did not happen",
        "marker": "Marker Discipline: which payloads to use, never how many",
        "body_diff": "Body-Diff: diff the response to see what changed",
        "pre_severity": "Pre-Severity Gate: check the severity class before labelling",
        "server_policy": "Server-Policy-vs-State: do not mistake a deny-list for a state oracle",
        "sampling": "Statistical Sampling: sample to confirm a pattern, not to prove absence",
    }
    key = str(rule or "").strip().lower()
    return {"rule": key,
            "reason": choices.get(key, "unrecognised discipline rule; discipline rules judge findings, not effort")}

def thinking_domain_decision(domain: str) -> Dict[str, object]:
    """Decide the Claude-BugHunter thinking-domain decision.

    Mirrors bb-methodology's four thinking domains: Critical Thinking
    (deep analysis), Multi-Perspective (multiple angles), Tactical
    Thinking (pattern detection) and Strategic Thinking (big picture).

    Args:
        domain: the thinking domain.

    Returns:
        A dict: ``{"domain", "reason"}``.
    """
    choices = {
        "critical": "Critical Thinking: deep analysis — trust boundaries, developer psychology, What-If experiments",
        "multi_perspective": "Multi-Perspective: multiple angles — horizontal, vertical, data flow, time/state, client, business impact",
        "tactical": "Tactical Thinking: pattern detection — naming, error, environment, version, supply-chain anomalies",
        "strategic": "Strategic Thinking: big picture — asymmetry, intuition engineering, unknown management",
    }
    key = str(domain or "").strip().lower()
    return {"domain": key,
            "reason": choices.get(key, "unrecognised thinking domain; use critical, multi_perspective, tactical or strategic")}

def pre_severity_gate_decision(gated: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter pre-severity-gate decision.

    Mirrors triage-validation: the Pre-Severity Gate runs all seven
    questions specifically against the Critical claim, not the generic
    "is this a bug" claim, before a Critical is reported — catching
    chains that did not actually complete end-to-end.

    Args:
        gated: whether the Pre-Severity Gate was run against the Critical claim.

    Returns:
        A dict: ``{"gated", "reason"}``.
    """
    if gated:
        return {"gated": True,
                "reason": "Pre-Severity Gate ran all seven questions against the Critical claim before reporting"}
    return {"gated": False,
            "reason": "no Pre-Severity Gate; a Critical may be reported on an incomplete chain"}

def wapt_vs_redteam_decision(wapt: bool) -> Dict[str, object]:
    """Decide the Claude-BugHunter WAPT-vs-red-team decision.

    Mirrors redteam-mindset's decision rule: if the bug, exploited fully,
    does not lead to a session/token/foothold or sensitive-data exfil, it
    is WAPT-class — note it briefly but do not burn time on it.

    Args:
        wapt: whether the bug is WAPT-class (no access/impact chain).

    Returns:
        A dict: ``{"wapt_class", "reason"}``.
    """
    if wapt:
        return {"wapt_class": True,
                "reason": "the bug exploited fully leads to no session/token/foothold or sensitive-data exfil; it is WAPT-class"}
    return {"wapt_class": False,
            "reason": "the bug leads to a session/token/foothold or sensitive-data exfil; it is a red-team finding"}

# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class ClaudeBugHunterReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_claude_bughunter_code(text: str) -> ClaudeBugHunterReview:
    """Review a Claude-BugHunter concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return ClaudeBugHunterReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: ClaudeBugHunterReview) -> str:
    """Render a ClaudeBugHunterReview as a short deterministic report."""
    lines = [f"Claude-BugHunter review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
