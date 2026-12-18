"""Production Scheduling patterns core (S532).

Deterministic, stdlib-only model of ECC's `production-scheduling`
skill: manufacturing scheduling grounded in Theory of Constraints,
Drum-Buffer-Rope, SMED, and OEE — sequencing, buffer management,
disruption response, and labour constraints. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> scheduling area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (utilization maximization, shortest-job-first,
  ignore bottleneck, no buffer, ignore changeover, ignore OEE
  losses, no subordination, reschedule reactively, no disruption
  plan, ignore labour matrix),
* ``ProductionSchedulingReview`` / ``review_production_scheduling_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TOC", "AREA_DBR", "AREA_SMED", "AREA_OEE", "AREA_DISRUPTION", "AREA_LABOUR",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ProductionSchedulingReview", "review_production_scheduling_code", "format_review",
"ps_toc_constraint_decision", ]

AREA_TOC = "toc_constraint"
AREA_DBR = "dbr_buffer"
AREA_SMED = "smed_changeover"
AREA_OEE = "oee_losses"
AREA_DISRUPTION = "disruption_response"
AREA_LABOUR = "labour_constraints"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TOC: "TOC: schedule the constraint; required-hours ratio identifies the true constraint",
    AREA_DBR: "DBR: time buffer ~50% of constraint lead time; monitor buffer penetration",
    AREA_SMED: "SMED: reduce changeover time; campaign length trades off against cycle stock",
    AREA_OEE: "OEE: availability, performance, and quality losses drive capacity",
    AREA_DISRUPTION: "Disruption: protect constraint uptime, then commitments, then changeover cost",
    AREA_LABOUR: "Labour: skill matrices, shift patterns, and union rules are hard constraints",
}

IDIOMS: Dict[str, str] = {
    AREA_TOC: "Schedule the constraint; the true constraint has the highest required-to-available hours ratio",
    AREA_DBR: "Set a time buffer near 50% of constraint lead time and monitor penetration",
    AREA_SMED: "Apply SMED to changeovers; compute the changeover vs. carrying cost crossover",
    AREA_OEE: "Decompose OEE into availability, performance, and quality losses",
    AREA_DISRUPTION: "On disruption: protect constraint uptime, then commitments, then changeover cost",
    AREA_LABOUR: "Treat skill matrices and union rules as hard scheduling constraints",
}


def _util_maximization(code: str) -> bool:
    return bool(re.search(r"(?i)(schedul|capacit)", code)) and bool(
        re.search(r"(?i)(maxim.*utilization|maxim.*capacity.*everywhere|utilization.*max)", code)
    ) and not bool(re.search(r"(?i)(subordination|serve.*constraint|idle.*non.?constraint)", code))


def _shortest_job_first(code: str) -> bool:
    return bool(re.search(r"(?i)(sequence|schedul)", code)) and bool(
        re.search(r"(?i)(shortest.*job.*first|shortest.*processing.*time.*always)", code)
    ) and not bool(re.search(r"(?i)(constraint.*sequenc|drum.*dictates)", code))


def _ignore_bottleneck(code: str) -> bool:
    return bool(re.search(r"(?i)(constraint|bottleneck)", code)) and bool(
        re.search(r"(?i)(ignore.*bottleneck|no.*constraint.*focus|skip.*constraint)", code)
    ) and not bool(re.search(r"(?i)(protect.*constraint|schedule.*constraint)", code))


def _no_buffer(code: str) -> bool:
    return bool(re.search(r"(?i)(buffer|dbr)", code)) and bool(
        re.search(r"(?i)(no.*buffer|zero.*buffer|buffer.*omitted)", code)
    ) and not bool(re.search(r"(?i)(time.*buffer|buffer.*penetration)", code))


def _ignore_changeover(code: str) -> bool:
    return bool(re.search(r"(?i)(sequence|campaign|changeover)", code)) and bool(
        re.search(r"(?i)(ignore.*changeover|no.*changeover.*cost|changeover.*omitted)", code)
    ) and not bool(re.search(r"(?i)(changeover.*cost.*considered|changeover.*cost.*included|smed.*applied)", code))


def _ignore_oee(code: str) -> bool:
    return bool(re.search(r"(?i)(oee|capacity)", code)) and bool(
        re.search(r"(?i)(ignore.*oee|no.*oee.*loss|oee.*omitted)", code)
    ) and not bool(re.search(r"(?i)(oee.*loss.*measured|oee.*loss.*tracked|availability.*performance.*tracked)", code))


def _no_subordination(code: str) -> bool:
    return bool(re.search(r"(?i)(subordination|non.?constraint)", code)) and bool(
        re.search(r"(?i)(no.*subordination|ignore.*subordination|subordination.*omitted)", code)
    ) and not bool(re.search(r"(?i)(subordination.*principle|serve.*constraint)", code))


def _reactive_reschedule(code: str) -> bool:
    return bool(re.search(r"(?i)(reschedul|disruption)", code)) and bool(
        re.search(r"(?i)(reschedul.*reactive|constant.*reschedul|no.*lock)", code)
    ) and not bool(re.search(r"(?i)(lock.*schedule|re.?sequence.*framework)", code))


def _no_disruption_plan(code: str) -> bool:
    return bool(re.search(r"(?i)(disruption|breakdown|shortage)", code)) and bool(
        re.search(r"(?i)(no.*disruption.*plan|disruption.*ignored)", code)
    ) and not bool(re.search(r"(?i)(disruption.*response|contingency)", code))


def _ignore_labour_matrix(code: str) -> bool:
    return bool(re.search(r"(?i)(labour|labor|skill matrix|certification)", code)) and bool(
        re.search(r"(?i)(ignore.*skill.*matrix|no.*labour.*constraint|certification.*ignored)", code)
    ) and not bool(re.search(r"(?i)(skill.*matrix.*enforced|labour.*constraint.*enforced|skill.*matrix.*respected)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "utilization_maximization": "Maximizing utilization at every work centre instead of the constraint",
    "shortest_job_first": "Shortest-job-first sequencing ignoring the constraint",
    "ignore_bottleneck": "Ignoring the true constraint in sequencing",
    "no_buffer": "Running with no time buffer in front of the constraint",
    "ignore_changeover": "Ignoring changeover cost in campaign and sequencing decisions",
    "ignore_oee": "Ignoring OEE availability, performance, and quality losses",
    "no_subordination": "Ignoring the subordination principle for non-constraints",
    "reactive_reschedule": "Reactive rescheduling without locking the schedule",
    "no_disruption_plan": "No disruption response plan for breakdowns, shortages, or holds",
    "ignore_labour_matrix": "Ignoring skill matrices and labour constraints",
}
_ANTI_CHECKS = {
    "utilization_maximization": _util_maximization,
    "shortest_job_first": _shortest_job_first,
    "ignore_bottleneck": _ignore_bottleneck,
    "no_buffer": _no_buffer,
    "ignore_changeover": _ignore_changeover,
    "ignore_oee": _ignore_oee,
    "no_subordination": _no_subordination,
    "reactive_reschedule": _reactive_reschedule,
    "no_disruption_plan": _no_disruption_plan,
    "ignore_labour_matrix": _ignore_labour_matrix,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TOC: ("toc", "constraint", "drum", "required hours"),
        AREA_DBR: ("dbr", "buffer", "penetration", "time buffer"),
        AREA_SMED: ("smed", "changeover", "campaign", "setup"),
        AREA_OEE: ("oee", "availability", "performance", "quality losses"),
        AREA_DISRUPTION: ("disruption", "breakdown", "shortage", "resequenc"),
        AREA_LABOUR: ("labour", "labor", "skill matrix", "shift", "union"),
    }
    for area in (AREA_TOC, AREA_DBR, AREA_SMED, AREA_OEE, AREA_DISRUPTION, AREA_LABOUR):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TOC


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TOC])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def ps_toc_constraint_decision(scheduled: bool) -> Dict[str, object]:
    """Decide the production-scheduling TOC-constraint decision.

    Mirrors the toc_constraint idiom: schedule the constraint; the true
    constraint has the highest required-to-available hours ratio.

    Args:
        scheduled: whether the true constraint is scheduled.

    Returns:
        ``{"scheduled": bool, "reason": str}``.
    """
    if scheduled:
        return {"scheduled": True, "reason": "true constraint scheduled by the highest required-to-available ratio"}
    return {"scheduled": False, "reason": "constraint not scheduled; schedule the true constraint first"}


def ps_dbr_buffer_decision(buffer_set: bool) -> Dict[str, object]:
    """Decide the production-scheduling DBR-buffer decision.

    Mirrors the dbr_buffer idiom: set a time buffer near 50% of
    constraint lead time and monitor penetration.

    Args:
        buffer_set: whether a ~50% time buffer is set and monitored.

    Returns:
        ``{"buffer_set": bool, "reason": str}``.
    """
    if buffer_set:
        return {"buffer_set": True, "reason": "time buffer near 50% of constraint lead time, penetration monitored"}
    return {"buffer_set": False, "reason": "no constraint time buffer; set one near 50% of lead time"}


def ps_smed_changeover_decision(smed_applied: bool) -> Dict[str, object]:
    """Decide the production-scheduling SMED-changeover decision.

    Mirrors the smed_changeover idiom: apply SMED to changeovers;
    compute the changeover vs. carrying cost crossover.

    Args:
        smed_applied: whether SMED is applied to changeovers.

    Returns:
        ``{"smed_applied": bool, "reason": str}``.
    """
    if smed_applied:
        return {"smed_applied": True, "reason": "SMED applied to changeovers with the changeover/carrying crossover"}
    return {"smed_applied": False, "reason": "changeovers not SMED-reduced; apply SMED and compute the crossover"}


def ps_oee_losses_decision(decomposed: bool) -> Dict[str, object]:
    """Decide the production-scheduling OEE-losses decision.

    Mirrors the oee_losses idiom: decompose OEE into availability,
    performance, and quality losses.

    Args:
        decomposed: whether OEE is decomposed into its loss buckets.

    Returns:
        ``{"decomposed": bool, "reason": str}``.
    """
    if decomposed:
        return {"decomposed": True, "reason": "OEE decomposed into availability, performance, and quality losses"}
    return {"decomposed": False, "reason": "OEE not decomposed; break it into availability/performance/quality"}


def ps_disruption_response_decision(protected: bool) -> Dict[str, object]:
    """Decide the production-scheduling disruption-response decision.

    Mirrors the disruption_response idiom: on disruption, protect
    constraint uptime, then commitments, then changeover cost.

    Args:
        protected: whether disruption response protects constraint uptime first.

    Returns:
        ``{"protected": bool, "reason": str}``.
    """
    if protected:
        return {"protected": True, "reason": "disruption response protects constraint uptime, then commitments, then cost"}
    return {"protected": False, "reason": "disruption response mis-ordered; protect constraint uptime first"}


def ps_labour_constraints_decision(respected: bool) -> Dict[str, object]:
    """Decide the production-scheduling labour-constraints decision.

    Mirrors the labour_constraints idiom: treat skill matrices and union
    rules as hard scheduling constraints.

    Args:
        respected: whether skill matrices and union rules are hard constraints.

    Returns:
        ``{"respected": bool, "reason": str}``.
    """
    if respected:
        return {"respected": True, "reason": "skill matrices and union rules treated as hard scheduling constraints"}
    return {"respected": False, "reason": "labour rules ignored; treat skill matrices and union rules as hard constraints"}


def ps_anti_utilization_max_decision(not_maximized: bool) -> Dict[str, object]:
    """Decide the production-scheduling anti-utilization-maximization decision.

    Args:
        not_maximized: whether utilization is not maximized at the constraint's expense.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if not_maximized:
        return {"clean": True, "reason": "utilization not maximized blindly; constraint throughput protected"}
    return {"clean": False, "reason": "utilization maximized blindly; protect constraint throughput instead"}


def ps_anti_ignore_bottleneck_decision(scheduled: bool) -> Dict[str, object]:
    """Decide the production-scheduling anti-ignore-bottleneck decision.

    Args:
        scheduled: whether the bottleneck is scheduled.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if scheduled:
        return {"clean": True, "reason": "bottleneck scheduled and protected"}
    return {"clean": False, "reason": "bottleneck ignored; schedule the true constraint"}


def ps_anti_no_buffer_decision(buffer_set: bool) -> Dict[str, object]:
    """Decide the production-scheduling anti-no-buffer decision.

    Args:
        buffer_set: whether a time buffer is set.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if buffer_set:
        return {"clean": True, "reason": "constraint time buffer set and monitored"}
    return {"clean": False, "reason": "no time buffer; set a buffer near 50% of constraint lead time"}


def ps_anti_ignore_changeover_decision(smed_applied: bool) -> Dict[str, object]:
    """Decide the production-scheduling anti-ignore-changeover decision.

    Args:
        smed_applied: whether SMED is applied to changeovers.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if smed_applied:
        return {"clean": True, "reason": "changeovers reduced with SMED"}
    return {"clean": False, "reason": "changeover cost ignored; apply SMED and compute the crossover"}


def ps_anti_reactive_reschedule_decision(planned: bool) -> Dict[str, object]:
    """Decide the production-scheduling anti-reactive-reschedule decision.

    Args:
        planned: whether reschedules are planned, not purely reactive.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if planned:
        return {"clean": True, "reason": "reschedules planned proactively, not purely reactive"}
    return {"clean": False, "reason": "purely reactive reschedules; plan disruption response up front"}


def ps_anti_ignore_labour_decision(respected: bool) -> Dict[str, object]:
    """Decide the production-scheduling anti-ignore-labour-matrix decision.

    Args:
        respected: whether labour constraints are respected.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if respected:
        return {"clean": True, "reason": "skill matrix and union rules respected as hard constraints"}
    return {"clean": False, "reason": "labour matrix ignored; treat it as a hard scheduling constraint"}


@dataclass(frozen=True)
class ProductionSchedulingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_production_scheduling_code(code: str) -> ProductionSchedulingReview:
    area = classify_pattern_area(code)
    return ProductionSchedulingReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ProductionSchedulingReview) -> str:
    lines = ["# Production Scheduling Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
