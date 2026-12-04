"""Browser QA patterns core (S569).

Deterministic, stdlib-only model of ECC's `browser-qa` skill: automated
post-deploy UI verification with a browser automation MCP — console
error and Core Web Vitals smoke checks, form and auth-flow
interaction tests, screenshot visual regression across breakpoints,
and axe-core accessibility audits ending in a SHIP / DO-NOT-SHIP
verdict. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> QA area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (mutating journey on prod, real credentials, no
  baseline silent pass, axe-only accessibility claim, vitals skipped,
  no verdict);
* ``BrowserQaReview`` / ``review_browser_qa_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SMOKE", "AREA_INTERACT", "AREA_VISUAL", "AREA_A11Y", "AREA_VITAL", "AREA_VERDICT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BrowserQaReview", "review_browser_qa_code", "format_review",
"browser_qa_patterns_smoke_test_decision", "browser_qa_patterns_interaction_test_decision", "browser_qa_patterns_visual_regression_decision", "browser_qa_patterns_accessibility_audit_decision", "browser_qa_patterns_vitals_check_decision", "browser_qa_patterns_verdict_decision", "browser_qa_patterns_anti_mutating_on_prod_decision", "browser_qa_patterns_anti_real_credentials_decision", "browser_qa_patterns_anti_no_baseline_silent_pass_decision", "browser_qa_patterns_anti_axe_only_claim_decision", "browser_qa_patterns_anti_vitals_skipped_decision", "browser_qa_patterns_anti_no_verdict_decision", ]

AREA_SMOKE = "smoke_test"
AREA_INTERACT = "interaction_test"
AREA_VISUAL = "visual_regression"
AREA_A11Y = "accessibility_audit"
AREA_VITAL = "vitals_check"
AREA_VERDICT = "verdict"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SMOKE: "Smoke test: console errors, 4xx/5xx network, above-the-fold screenshots",
    AREA_INTERACT: "Interaction test: nav links, form valid/invalid states, auth flow, journeys",
    AREA_VISUAL: "Visual regression: 3 breakpoints against committed baselines, dark mode",
    AREA_A11Y: "Accessibility audit: axe-core plus keyboard, focus order, screen-reader landmarks",
    AREA_VITAL: "Vitals check: LCP < 2.5s, CLS < 0.1, INP < 200ms",
    AREA_VERDICT: "Verdict: SHIP / SHIP WITH FIXES / DO NOT SHIP, INCONCLUSIVE without baseline",
}

IDIOMS: Dict[str, str] = {
    AREA_SMOKE: "Run read-only smoke checks and filter analytics noise from console errors",
    AREA_INTERACT: "Exercise real journeys with test credentials only",
    AREA_VISUAL: "Compare against committed baselines and report INCONCLUSIVE when absent",
    AREA_A11Y: "Run axe-core and still verify keyboard and focus manually",
    AREA_VITAL: "Measure LCP, CLS, and INP against the web.dev thresholds",
    AREA_VERDICT: "Emit an explicit verdict with issue and blocker counts",
}


def _mutating_on_prod(code: str) -> bool:
    return bool(re.search(r"(?i)(checkout|payment|delete|mutat)", code)) and bool(
        re.search(r"(?i)(mutating.*journey.*production|checkout.*on.*prod|delete.*on.*production)", code)
    ) and not bool(re.search(r"(?i)(staging|preview|opt.?in|test.*creds)", code))


def _real_credentials(code: str) -> bool:
    return bool(re.search(r"(?i)(credential|login|auth)", code)) and bool(
        re.search(r"(?i)(real.*credentials|production.*login.*used|real.*login.*credentials)", code)
    ) and not bool(re.search(r"(?i)(test.*credentials|seeded.*creds|redacted)", code))


def _no_baseline_silent_pass(code: str) -> bool:
    return bool(re.search(r"(?i)(baseline|screenshot|visual)", code)) and bool(
        re.search(r"(?i)(no.*baseline.*silent.*pass|baseline.*missing.*pass|no.*baseline.*report.*pass)", code)
    ) and not bool(re.search(r"(?i)(inconclusive|no.*baseline.*inconclusive)", code))


def _axe_only_claim(code: str) -> bool:
    return bool(re.search(r"(?i)(axe|accessible|a11y)", code)) and bool(
        re.search(r"(?i)(axe.*only.*accessible|accessible.*from.*automated.*alone|axe.*clean.*claim.*accessible)", code)
    ) and not bool(re.search(r"(?i)(keyboard.*verified|focus.*order.*checked|manual.*check)", code))


def _vitals_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(vitals|lcp|cls|inp|performance)", code)) and bool(
        re.search(r"(?i)(vitals.*skipped|lcp.*not.*measured|performance.*not.*checked)", code)
    ) and not bool(re.search(r"(?i)(vitals.*measured|lcp.*checked)", code))


def _no_verdict(code: str) -> bool:
    return bool(re.search(r"(?i)(verdict|ship|report)", code)) and bool(
        re.search(r"(?i)(no.*verdict|verdict.*omitted|ship.*not.*decided)", code)
    ) and not bool(re.search(r"(?i)(verdict.*emitted|ship.*decision)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "mutating_on_prod": "Running mutating journeys (checkout, payment, delete) against production",
    "real_credentials": "Using real production credentials instead of seeded test credentials",
    "no_baseline_silent_pass": "Passing visual regression silently when no baseline exists",
    "axe_only_claim": "Claiming accessible from an automated axe-core pass alone",
    "vitals_skipped": "Skipping Core Web Vitals measurement",
    "no_verdict": "Producing a QA report without an explicit SHIP / DO-NOT-SHIP verdict",
}
_ANTI_CHECKS = {
    "mutating_on_prod": _mutating_on_prod,
    "real_credentials": _real_credentials,
    "no_baseline_silent_pass": _no_baseline_silent_pass,
    "axe_only_claim": _axe_only_claim,
    "vitals_skipped": _vitals_skipped,
    "no_verdict": _no_verdict,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SMOKE: ("smoke", "console", "network", "4xx", "5xx"),
        AREA_INTERACT: ("interaction", "form", "auth", "journey", "nav"),
        AREA_VISUAL: ("visual", "screenshot", "baseline", "breakpoint", "dark mode"),
        AREA_A11Y: ("axe", "accessibility", "a11y", "keyboard", "screen reader"),
        AREA_VITAL: ("vitals", "lcp", "cls", "inp", "performance"),
        AREA_VERDICT: ("verdict", "ship", "do not ship", "inconclusive"),
    }
    for area in (AREA_SMOKE, AREA_INTERACT, AREA_VISUAL, AREA_A11Y, AREA_VITAL, AREA_VERDICT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SMOKE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SMOKE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def browser_qa_patterns_smoke_test_decision(ok: bool) -> dict:
    """Decide the smoke_test decision.

    Grounded in the browser_qa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"smoke_test": bool, "reason": str}``.
    """
    if ok:
        return {"smoke_test": True, "reason": "Run read-only smoke checks and filter analytics noise from console errors"}
    return {"smoke_test": False, "reason": "the smoke_test idiom is not satisfied"}
def browser_qa_patterns_interaction_test_decision(ok: bool) -> dict:
    """Decide the interaction_test decision.

    Grounded in the browser_qa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"interaction_test": bool, "reason": str}``.
    """
    if ok:
        return {"interaction_test": True, "reason": "Exercise real journeys with test credentials only"}
    return {"interaction_test": False, "reason": "the interaction_test idiom is not satisfied"}
def browser_qa_patterns_visual_regression_decision(ok: bool) -> dict:
    """Decide the visual_regression decision.

    Grounded in the browser_qa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"visual_regression": bool, "reason": str}``.
    """
    if ok:
        return {"visual_regression": True, "reason": "Compare against committed baselines and report INCONCLUSIVE when absent"}
    return {"visual_regression": False, "reason": "the visual_regression idiom is not satisfied"}
def browser_qa_patterns_accessibility_audit_decision(ok: bool) -> dict:
    """Decide the accessibility_audit decision.

    Grounded in the browser_qa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"accessibility_audit": bool, "reason": str}``.
    """
    if ok:
        return {"accessibility_audit": True, "reason": "Run axe-core and still verify keyboard and focus manually"}
    return {"accessibility_audit": False, "reason": "the accessibility_audit idiom is not satisfied"}
def browser_qa_patterns_vitals_check_decision(ok: bool) -> dict:
    """Decide the vitals_check decision.

    Grounded in the browser_qa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"vitals_check": bool, "reason": str}``.
    """
    if ok:
        return {"vitals_check": True, "reason": "Measure LCP, CLS, and INP against the web.dev thresholds"}
    return {"vitals_check": False, "reason": "the vitals_check idiom is not satisfied"}
def browser_qa_patterns_verdict_decision(ok: bool) -> dict:
    """Decide the verdict decision.

    Grounded in the browser_qa_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verdict": bool, "reason": str}``.
    """
    if ok:
        return {"verdict": True, "reason": "Emit an explicit verdict with issue and blocker counts"}
    return {"verdict": False, "reason": "the verdict idiom is not satisfied"}
def browser_qa_patterns_anti_mutating_on_prod_decision(clean: bool) -> dict:
    """Decide the browser_qa_patterns anti-mutating_on_prod decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Running mutating journeys (checkout, payment, delete) against production"}
    return {"clean": False, "reason": "anti-pattern present: Running mutating journeys (checkout, payment, delete) against production"}
def browser_qa_patterns_anti_real_credentials_decision(clean: bool) -> dict:
    """Decide the browser_qa_patterns anti-real_credentials decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using real production credentials instead of seeded test credentials"}
    return {"clean": False, "reason": "anti-pattern present: Using real production credentials instead of seeded test credentials"}
def browser_qa_patterns_anti_no_baseline_silent_pass_decision(clean: bool) -> dict:
    """Decide the browser_qa_patterns anti-no_baseline_silent_pass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Passing visual regression silently when no baseline exists"}
    return {"clean": False, "reason": "anti-pattern present: Passing visual regression silently when no baseline exists"}
def browser_qa_patterns_anti_axe_only_claim_decision(clean: bool) -> dict:
    """Decide the browser_qa_patterns anti-axe_only_claim decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claiming accessible from an automated axe-core pass alone"}
    return {"clean": False, "reason": "anti-pattern present: Claiming accessible from an automated axe-core pass alone"}
def browser_qa_patterns_anti_vitals_skipped_decision(clean: bool) -> dict:
    """Decide the browser_qa_patterns anti-vitals_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping Core Web Vitals measurement"}
    return {"clean": False, "reason": "anti-pattern present: Skipping Core Web Vitals measurement"}
def browser_qa_patterns_anti_no_verdict_decision(clean: bool) -> dict:
    """Decide the browser_qa_patterns anti-no_verdict decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Producing a QA report without an explicit SHIP / DO-NOT-SHIP verdict"}
    return {"clean": False, "reason": "anti-pattern present: Producing a QA report without an explicit SHIP / DO-NOT-SHIP verdict"}


@dataclass(frozen=True)
class BrowserQaReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_browser_qa_code(code: str) -> BrowserQaReview:
    area = classify_pattern_area(code)
    return BrowserQaReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BrowserQaReview) -> str:
    lines = ["# Browser QA Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
