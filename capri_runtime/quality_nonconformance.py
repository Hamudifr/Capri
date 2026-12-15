"""Quality and non-conformance management core (S353).

Deterministic, offline, stdlib-only model of ECC's quality-nonconformance
skill: quality control and non-conformance management for regulated
manufacturing (FDA 21 CFR 820, IATF 16949, AS9100) - NCR lifecycle and
disposition, root-cause analysis, CAPA, SPC interpretation, and AQL sampling.

The skill's buildable core is the **quantitative and rule-based machinery**,
not the engineering judgment:

* **western_electric_signals** detects the four Western Electric control-chart
  signals (one point beyond 3σ, nine consecutive on one side of center, six
  steadily increasing/decreasing, fourteen alternating);
* **capability** computes the Cp/Cpk (within-subgroup) and Pp/Ppk (overall)
  capability indices and interprets them;
* **classify_severity** grades an NCR critical / major / minor from safety,
  regulatory, and functional impact;
* **disposition** applies the MRB disposition constraints (use-as-is, rework,
  repair, return-to-vendor, scrap);
* **fault_tree_eval** evaluates a fault tree of AND/OR gates;
* **capa_can_close** checks the CAPA closure criteria (implemented, effective,
  minimum monitoring days and lots);
* **sampling_plan** / **inspection_switch** / **classify_lot** model AQL
  incoming-inspection sampling and the normal/tightened/reduced switching rules.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

__all__ = [
    "western_electric_signals",
    "capability",
    "classify_severity",
    "disposition",
    "fault_tree_eval",
    "capa_can_close",
    "sampling_plan",
    "inspection_switch",
    "classify_lot",
]


# --- SPC: Western Electric rules -------------------------------------

def western_electric_signals(points: List[float], center: float,
                             sigma: float) -> List[Dict[str, object]]:
    """Detect Western Electric control-chart signals in a point series.

    Rule 1: one point beyond 3 sigma.
    Rule 2: nine consecutive points on one side of the center line.
    Rule 3: six consecutive points steadily increasing or decreasing.
    Rule 4: fourteen consecutive points alternating up and down.

    Returns a list of ``{rule, index, detail}`` dicts; ``index`` is the 0-based
    start of the triggering window (the point index for Rule 1).
    """
    signals: List[Dict[str, object]] = []
    n = len(points)
    if n == 0 or sigma <= 0:
        return signals

    # Rule 1: one point beyond 3 sigma.
    for i, p in enumerate(points):
        if abs(p - center) > 3 * sigma:
            side = "above" if p > center else "below"
            signals.append({
                "rule": 1, "index": i,
                "detail": f"point {i} is {side} the 3σ limit",
            })

    # Rule 2: nine consecutive points on one side of center.
    for i in range(n - 8):
        window = points[i:i + 9]
        if all(p > center for p in window):
            signals.append({"rule": 2, "index": i,
                            "detail": f"nine consecutive points above center at {i}"})
        elif all(p < center for p in window):
            signals.append({"rule": 2, "index": i,
                            "detail": f"nine consecutive points below center at {i}"})

    # Rule 3: six consecutive points steadily increasing or decreasing.
    for i in range(n - 5):
        window = points[i:i + 6]
        diffs = [window[j + 1] - window[j] for j in range(len(window) - 1)]
        if all(d > 0 for d in diffs):
            signals.append({"rule": 3, "index": i,
                            "detail": f"six consecutive increasing points at {i}"})
        elif all(d < 0 for d in diffs):
            signals.append({"rule": 3, "index": i,
                            "detail": f"six consecutive decreasing points at {i}"})

    # Rule 4: fourteen consecutive points alternating up and down.
    for i in range(n - 13):
        window = points[i:i + 14]
        diffs = [window[j + 1] - window[j] for j in range(len(window) - 1)]
        if all(d != 0 for d in diffs) and all(
            (diffs[j] > 0) != (diffs[j + 1] > 0) for j in range(len(diffs) - 1)
        ):
            signals.append({"rule": 4, "index": i,
                            "detail": f"fourteen consecutive alternating points at {i}"})

    return signals


# --- SPC: capability indices ----------------------------------------

def capability(mean: float, sigma_within: float, sigma_overall: float,
               lsl: float, usl: float) -> Dict[str, object]:
    """Compute Cp/Cpk (within-subgroup) and Pp/Ppk (overall) capability.

    Cp  = (usl - lsl) / (6 * sigma_within)
    Cpk = min((usl - mean), (mean - lsl)) / (3 * sigma_within)
    Pp / Ppk use sigma_overall instead.
    """
    spread = usl - lsl
    cp = spread / (6 * sigma_within)
    cpk = min(usl - mean, mean - lsl) / (3 * sigma_within)
    pp = spread / (6 * sigma_overall)
    ppk = min(usl - mean, mean - lsl) / (3 * sigma_overall)
    # A capable but off-center process has Cp high but Cpk low.
    centered = cpk >= cp - 1e-9
    if cpk >= 1.67:
        verdict = "excellent"
    elif cpk >= 1.33:
        verdict = "capable"
    elif cpk >= 1.0:
        verdict = "marginal"
    else:
        verdict = "incapable"
    return {
        "Cp": cp, "Cpk": cpk, "Pp": pp, "Ppk": ppk,
        "centered": centered, "verdict": verdict,
    }


# --- NCR severity / disposition -------------------------------------

def classify_severity(safety_critical: bool, regulatory_impact: bool,
                      functional_impact: bool) -> str:
    """Grade an NCR: critical, major, or minor.

    Critical when it affects safety or violates a regulatory requirement;
    major when it affects function/fit/form; minor otherwise.
    """
    if safety_critical or regulatory_impact:
        return "critical"
    if functional_impact:
        return "major"
    return "minor"


DISPOSITIONS = ("use_as_is", "rework", "repair", "return_to_vendor", "scrap")


def disposition(option: str, safety_critical: bool = False,
                engineering_justification: bool = False,
                rework_procedure: bool = False, customer_approval: bool = False,
                scar: bool = False, scrap_approval: bool = False
                ) -> Dict[str, object]:
    """Evaluate an MRB disposition against its constraints.

    Returns ``{allowed, reason}``. use-as-is needs engineering justification
    (and customer approval when safety-critical); rework needs an approved
    rework procedure; repair needs engineering disposition; return-to-vendor
    needs a SCAR; scrap needs authorized approval (mandatory for
    safety-critical material).
    """
    if option not in DISPOSITIONS:
        return {"allowed": False, "reason": f"unknown disposition {option!r}"}

    if option == "use_as_is":
        if not engineering_justification:
            return {"allowed": False, "reason": "use-as-is requires engineering justification"}
        if safety_critical and not customer_approval:
            return {"allowed": False, "reason": "safety-critical use-as-is requires customer approval"}
        return {"allowed": True, "reason": "use-as-is approved"}

    if option == "rework":
        if not rework_procedure:
            return {"allowed": False, "reason": "rework requires an approved rework procedure"}
        return {"allowed": True, "reason": "rework approved with procedure"}

    if option == "repair":
        if not engineering_justification:
            return {"allowed": False, "reason": "repair requires engineering disposition"}
        return {"allowed": True, "reason": "repair approved with engineering disposition"}

    if option == "return_to_vendor":
        if not scar:
            return {"allowed": False, "reason": "return-to-vendor requires a SCAR"}
        return {"allowed": True, "reason": "return-to-vendor approved with SCAR"}

    if option == "scrap":
        if not scrap_approval:
            return {"allowed": False, "reason": "scrap requires authorized approval"}
        return {"allowed": True, "reason": "scrap approved with authorization"}

    return {"allowed": False, "reason": "unreachable"}


# --- Root cause: fault tree analysis ---------------------------------

def fault_tree_eval(node: Dict[str, object]) -> bool:
    """Evaluate a fault tree node of AND/OR gates and events.

    ``{"type": "event", "occurred": bool}`` is a leaf; ``{"type": "AND"/"OR",
    "children": [...]}`` combines children (AND = all, OR = any).
    """
    node_type = node["type"]
    if node_type == "event":
        return bool(node["occurred"])
    children = node.get("children", [])
    if node_type == "AND":
        return all(fault_tree_eval(child) for child in children)
    if node_type == "OR":
        return any(fault_tree_eval(child) for child in children)
    raise ValueError(f"unknown fault-tree node type {node_type!r}")


# --- CAPA closure ----------------------------------------------------

def capa_can_close(implemented: bool, effective: bool, monitoring_days: int,
                   min_days: int, lots_monitored: int, min_lots: int
                   ) -> Tuple[bool, str]:
    """Check the CAPA closure criteria.

    Closure needs the action implemented AND effective, plus the minimum
    effectiveness monitoring (90 days for process changes, 3 lots for material
    changes) - both supplied as parameters.
    """
    if not implemented:
        return False, "corrective action not implemented"
    if not effective:
        return False, "effectiveness not validated"
    if monitoring_days < min_days:
        return False, f"monitoring {monitoring_days}d is below the {min_days}d minimum"
    if lots_monitored < min_lots:
        return False, f"monitored {lots_monitored} lots is below the {min_lots}-lot minimum"
    return True, "closure criteria met"


# --- AQL incoming inspection ----------------------------------------

# Lot-size ranges -> sample-size code letter (ANSI/ASQ Z1.4, Level II).
_LOT_SIZE_TO_LETTER = [
    (8, "A"), (15, "B"), (25, "C"), (50, "D"), (90, "E"),
    (150, "F"), (280, "G"), (500, "H"), (1200, "J"), (3200, "K"),
    (10000, "L"), (35000, "M"), (150000, "N"),
]

# Code letter -> sample size.
_LETTER_TO_SIZE = {
    "A": 2, "B": 3, "C": 5, "D": 8, "E": 13, "F": 20, "G": 32,
    "H": 50, "J": 80, "K": 125, "L": 200, "M": 315, "N": 500,
    "P": 800, "Q": 1250, "R": 2000,
}


def sampling_plan(lot_size: int, level: str = "II") -> Dict[str, object]:
    """Return the sample-size code letter and sample size for a lot.

    Implements the ANSI/ASQ Z1.4 Level II lot-size -> code-letter table and the
    code-letter -> sample-size table.
    """
    letter = "A"
    for upper, code in _LOT_SIZE_TO_LETTER:
        if lot_size <= upper:
            letter = code
            break
    else:
        letter = "R"
    return {"code_letter": letter, "sample_size": _LETTER_TO_SIZE[letter]}


def inspection_switch(recent_outcomes: List[str]) -> str:
    """Return the current inspection regime from recent lot outcomes.

    Tightened after 2 of the last 5 lots rejected; reduced after 10
    consecutive lots accepted; normal otherwise.
    """
    outcomes = [o.lower() for o in recent_outcomes]
    last5 = outcomes[-5:]
    if last5.count("reject") >= 2:
        return "tightened"
    last10 = outcomes[-10:]
    if len(last10) >= 10 and all(o == "accept" for o in last10):
        return "reduced"
    return "normal"


def classify_lot(defects: int, sample_size: int, aql: float,
                 critical: bool = False) -> str:
    """Decide accept/reject for a sampled lot under an AQL plan.

    Critical defects use AQL 0 and require zero defects. Otherwise the lot is
    accepted when the observed defect rate is at or below the AQL.
    """
    if critical or aql == 0:
        return "accept" if defects == 0 else "reject"
    # accept when defect rate (defects / sample_size) <= aql / 100
    if defects * 100 <= sample_size * aql:
        return "accept"
    return "reject"
