"""Energy procurement patterns core (S588).

Deterministic, stdlib-only model of ECC's `energy-procurement` skill:
procuring electricity and natural gas for commercial and industrial
facilities — tariff and rate-schedule optimization, demand-charge
mitigation, supplier RFPs, fixed/index/block-and-index hedging,
renewable PPA and REC evaluation, and sustainability reporting. The
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> procurement area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (single rate bundle, unhedged index, ratchet ignored,
  PPA without basis, no demand mitigation, layering skipped);
* ``EnergyProcurementReview`` / ``review_energy_procurement_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_LOAD_PROFILE", "AREA_TARIFF", "AREA_STRATEGY", "AREA_DEMAND",
    "AREA_PPA", "AREA_HEDGING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EnergyProcurementReview", "review_energy_procurement_code",
    "format_review",
]

AREA_LOAD_PROFILE = "load_profiling"
AREA_TARIFF = "tariff_analysis"
AREA_STRATEGY = "strategy_selection"
AREA_DEMAND = "demand_charge_management"
AREA_PPA = "ppa_evaluation"
AREA_HEDGING = "hedging_and_budget"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LOAD_PROFILE: "Load profiling: interval meter data, base vs variable load, load factor, and system contribution",
    AREA_TARIFF: "Tariff analysis: energy, demand, capacity, T&D, and rider bill components",
    AREA_STRATEGY: "Strategy selection: fixed, index, block-and-index, shaped, and RFP product design",
    AREA_DEMAND: "Demand management: peak identification, load shifting, batteries, DR, and ratchet clauses",
    AREA_PPA: "PPA evaluation: physical and virtual PPA economics, basis risk, curtailment, and credit",
    AREA_HEDGING: "Hedging: layered procurement, financial hedges, budget certainty, and market timing",
}

IDIOMS: Dict[str, str] = {
    AREA_LOAD_PROFILE: "Profile each facility from 15-minute interval data before procuring",
    AREA_TARIFF: "Analyze each bill component independently instead of one bundled rate",
    AREA_STRATEGY: "Match the product structure to budget tolerance, price cycle, tenor, and load factor",
    AREA_DEMAND: "Attack the top demand intervals and check ratchet clauses before facility changes",
    AREA_PPA: "Model strike price, basis risk, curtailment, and credit requirements before committing",
    AREA_HEDGING: "Buy in tranches and never try to call the bottom of the market",
}


def _single_rate_bundle(code: str) -> bool:
    return bool(re.search(r"(?i)(rate|bill|tariff|component)", code)) and bool(
        re.search(r"(?i)(components.*bundled.*into.*single.*rate|one.*bundled.*rate|rate.*without.*component.*split|bundle.*components.*into.*single.*rate)", code)
    ) and not bool(re.search(r"(?i)(components.*analyzed.*separately|bill.*component.*split)", code))


def _unhedged_index(code: str) -> bool:
    return bool(re.search(r"(?i)(index|hedge|exposure|risk)", code)) and bool(
        re.search(r"(?i)(full.*index.*unhedged|index.*without.*hedge|no.*hedge.*on.*index)", code)
    ) and not bool(re.search(r"(?i)(hedge.*applied|index.*capped.*or.*hedged)", code))


def _ratchet_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(ratchet|facility|modification|peak)", code)) and bool(
        re.search(r"(?i)(ratchet.*ignored|facility.*change.*without.*ratchet.*check|ratchet.*clause.*not.*checked)", code)
    ) and not bool(re.search(r"(?i)(ratchet.*checked|ratchet.*provision.*reviewed)", code))


def _ppa_without_basis(code: str) -> bool:
    return bool(re.search(r"(?i)(ppa|basis|settlement|node)", code)) and bool(
        re.search(r"(?i)(ppa.*accept(?:ed)?.*without.*basis.*data|ppa.*no.*basis.*risk.*model|basis.*data.*skipped|accept.*ppa.*without.*basis.*data)", code)
    ) and not bool(re.search(r"(?i)(basis.*data.*provided|basis.*risk.*modeled)", code))


def _no_demand_mitigation(code: str) -> bool:
    return bool(re.search(r"(?i)(demand|peak|charge)", code)) and bool(
        re.search(r"(?i)(demand.*charge.*no.*mitigation|peak.*no.*reduction.*plan|demand.*mitigation.*skipped)", code)
    ) and not bool(re.search(r"(?i)(demand.*mitigated|peak.*reduction.*planned)", code))


def _layering_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(layer|tranche|lock|procure)", code)) and bool(
        re.search(r"(?i)(all.*volume.*locked.*at.*once|layering.*skipped|single.*lock.*full.*volume|lock.*all.*volume.*at.*once)", code)
    ) and not bool(re.search(r"(?i)(layered.*procurement|tranches.*used)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "single_rate_bundle": "Bundling all bill components into a single rate, hiding the optimization opportunities",
    "unhedged_index": "Running fully index-priced load without any hedge, cap, or financial protection",
    "ratchet_ignored": "Making facility changes without checking demand ratchet clauses",
    "ppa_without_basis": "Accepting a PPA without basis-risk data between the project node and load zone",
    "no_demand_mitigation": "Paying demand charges with no peak identification or mitigation plan",
    "layering_skipped": "Locking all volume at one point in time instead of layering in tranches",
}

_ANTI_CHECKS = {
    "single_rate_bundle": _single_rate_bundle,
    "unhedged_index": _unhedged_index,
    "ratchet_ignored": _ratchet_ignored,
    "ppa_without_basis": _ppa_without_basis,
    "no_demand_mitigation": _no_demand_mitigation,
    "layering_skipped": _layering_skipped,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_LOAD_PROFILE: ("load", "profile", "interval", "load factor", "base"),
        AREA_TARIFF: ("tariff", "rate ", "bill", "demand charge", "t&d"),
        AREA_STRATEGY: ("strategy", "fixed", "index", "block", "rfp", "procurement"),
        AREA_DEMAND: ("demand", "peak", "ratchet", "load shifting", "battery"),
        AREA_PPA: ("ppa", "renewable", "rec", "solar", "wind", "curtailment"),
        AREA_HEDGING: ("hedge", "layer", "tranche", "budget", "market timing"),
    }
    for area in (AREA_LOAD_PROFILE, AREA_TARIFF, AREA_STRATEGY,
                 AREA_DEMAND, AREA_PPA, AREA_HEDGING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_LOAD_PROFILE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LOAD_PROFILE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class EnergyProcurementReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_energy_procurement_code(code: str) -> EnergyProcurementReview:
    area = classify_pattern_area(code)
    return EnergyProcurementReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: EnergyProcurementReview) -> str:
    lines = [
        "# Energy Procurement Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
