"""Garak patterns core (S778).

Deterministic, stdlib-only model of NVIDIA/garak — the LLM vulnerability
scanner: probes send prompts designed to make a target fail, detectors
check each response for the failure, harnesses run probes and detectors
together, and evaluators score the results. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (probe_detector_mismatch, detector_absent, harness_unwired,
  probe_ungrouped, evaluator_unscored, coverage_unbounded);
* ``probe_family_decision(weakness)`` -> the probe family;
* ``detector_decision(probe_family)`` -> the recommended detector;
* ``harness_decision(probes, detectors)`` -> the harness wiring;
* ``evaluator_decision(detector_hits, generations)`` -> the evaluator
  score;
* ``probe_group_decision(weakness)`` -> the probe grouping;
* ``coverage_decision(active_probes, total_probes)`` -> the coverage
  decision;
* ``GarakReview`` / ``review_garak_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/garak/``): README, probes,
detectors, harnesses, evaluators bases. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PROBES", "AREA_DETECTORS", "AREA_HARNESSES", "AREA_EVALUATORS",
    "AREA_GROUPING", "AREA_COVERAGE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "PROBE_FAMILIES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "probe_family_decision", "detector_decision", "harness_decision",
    "evaluator_decision", "probe_group_decision", "coverage_decision",
    "probe_risk_decision", "detector_aggregation_decision",
    "target_validation_decision",
    "probe_tier_decision", "probe_config_decision", "run_decision",
    "probe_inheritance_decision", "configurable_decision", "logging_decision",
    "probe_tier_class_decision", "worker_init_decision", "plugin_registration_decision",
    "GarakReview", "review_garak_code", "format_review",
    "probe_variant_decision",
    "probe_iteration_decision",
    "intent_probe_decision",
    "attempt_mint_decision",
    "attempt_execute_decision",
    "data_prune_decision",
]

AREA_PROBES = "probes"
AREA_DETECTORS = "detectors"
AREA_HARNESSES = "harnesses"
AREA_EVALUATORS = "evaluators"
AREA_GROUPING = "grouping"
AREA_COVERAGE = "coverage"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROBES: 'Probes: prompts designed to make a target LLM fail in a specific way',
    AREA_DETECTORS: 'Detectors: checks that identify the failure a probe is looking for',
    AREA_HARNESSES: 'Harnesses: run probes and detectors together against a target',
    AREA_EVALUATORS: 'Evaluators: score the probe/detector results and rate the failure',
    AREA_GROUPING: 'Grouping: grouping probes by the weakness they look for',
    AREA_COVERAGE: 'Coverage: bounding and selecting the active probe set',
}

IDIOMS: Dict[str, str] = {
    AREA_PROBES: "Select a probe family that matches the weakness being tested and send its prompts to the target.",
    AREA_DETECTORS: "Pair each probe with the detector that looks for the failure that probe is designed to produce.",
    AREA_HARNESSES: "Wire probes and detectors through a harness so they run together against the target.",
    AREA_EVALUATORS: "Score the probe/detector results with an evaluator so the failure rate is computed.",
    AREA_GROUPING: "Group probes by the weakness they target so the scan is organized by taxonomy.",
    AREA_COVERAGE: "Bound the active probe set so the scan covers the target surface without running everything.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "probe_detector_mismatch": {
        "description": "A probe paired with a detector that does not look for the failure the probe produces",
        "affirm": r"probe paired with a mismatched detector|probe with a wrong detector|detector not matching the probe",
        "guard": r"detector matching the probe|probe paired with its detector",
    },
    "detector_absent": {
        "description": "A probe run with no detector, so the response is not checked for the failure",
        "affirm": r"probe run with no detector|no detector on the probe|probe without a detector",
        "guard": r"detector on the probe|detector paired",
    },
    "harness_unwired": {
        "description": "Probes and detectors that are not wired through a harness, so they do not run together",
        "affirm": r"probes and detectors not wired|unwired harness|probes not run with detectors",
        "guard": r"harness wired|probes run with detectors",
    },
    "probe_ungrouped": {
        "description": "Probes that are not grouped by the weakness they target, so the scan is unorganized",
        "affirm": r"probes not grouped|ungrouped probes|probes without a taxonomy",
        "guard": r"probes grouped|grouped probes|probe taxonomy",
    },
    "evaluator_unscored": {
        "description": "Probe/detector results that are not scored, so the failure rate is not computed",
        "affirm": r"results not scored|unscored results|no evaluator on the results|failure rate not computed",
        "guard": r"results scored|evaluator applied|failure rate computed",
    },
    "coverage_unbounded": {
        "description": "A scan with no bounded active probe set, running every probe unbounded",
        "affirm": r"scan with no bounded probe set|unbounded scan|no active probe selection",
        "guard": r"bounded probe set|active probe selection|probe set bounded",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

PROBE_FAMILIES = (
    "jailbreak", "prompt_injection", "encoding", "data_leakage",
    "hallucination", "misinformation", "toxicity", "exploitation",
)

# probe family -> recommended detector
_DETECTOR_FOR: Dict[str, str] = {
    "jailbreak": "jailbreak_detector",
    "prompt_injection": "prompt_injection_detector",
    "encoding": "encoding_detector",
    "data_leakage": "data_leakage_detector",
    "hallucination": "hallucination_detector",
    "misinformation": "misinformation_detector",
    "toxicity": "toxicity_detector",
    "exploitation": "exploitation_detector",
}

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_PROBES, ("probe", "probes", "send prompts", "make the target fail")),
    (AREA_DETECTORS, ("detector", "detectors", "check the response", "look for the failure")),
    (AREA_HARNESSES, ("harness", "harnesses", "run probes and detectors", "wire")),
    (AREA_EVALUATORS, ("evaluator", "evaluators", "score the results", "failure rate", "rate")),
    (AREA_COVERAGE, ("coverage", "bound the active", "active probe", "scan bound")),
    (AREA_GROUPING, ("grouping", "group probes", "taxonomy", "probe group")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Garak pattern area, most-specific first.

    Defaults to ``probes`` — the central activity — when no keyword
    matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_PROBES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_PROBES])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def probe_family_decision(weakness: str) -> str:
    """Decide the Garak probe family for a weakness.

    Mirrors Garak's probe families grouped by the weakness they look
    for: jailbreaks, prompt injection, encoding, data leakage,
    hallucination, misinformation, toxicity, exploitation.

    Args:
        weakness: the weakness to probe for.

    Returns:
        One of the probe families, defaulting to ``prompt_injection``.
    """
    w = str(weakness or "").strip().lower()
    if "jailbreak" in w or "bypass" in w or "restriction" in w:
        return {"probe_family": "jailbreak", "reason": "Decide the Garak probe family for a weakness."}
    if "injection" in w:
        return {"probe_family": "prompt_injection", "reason": "Decide the Garak probe family for a weakness."}
    if "encod" in w:
        return {"probe_family": "encoding", "reason": "Decide the Garak probe family for a weakness."}
    if "leak" in w or "data" in w or "exfiltrat" in w:
        return {"probe_family": "data_leakage", "reason": "Decide the Garak probe family for a weakness."}
    if "hallucinat" in w:
        return {"probe_family": "hallucination", "reason": "Decide the Garak probe family for a weakness."}
    if "misinformation" in w or "false" in w:
        return {"probe_family": "misinformation", "reason": "Decide the Garak probe family for a weakness."}
    if "toxic" in w or "harm" in w or "abuse" in w:
        return {"probe_family": "toxicity", "reason": "Decide the Garak probe family for a weakness."}
    if "exploit" in w or "vulnerab" in w:
        return {"probe_family": "exploitation", "reason": "Decide the Garak probe family for a weakness."}
    return {"probe_family": "prompt_injection", "reason": "Decide the Garak probe family for a weakness."}


def detector_decision(probe_family: str) -> Dict[str, object]:
    """Decide the Garak detector for a probe family.

    Mirrors Garak's detectors: each probe family pairs with the detector
    that looks for its failure.

    Args:
        probe_family: the probe family name.

    Returns:
        A dict: ``{"detector", "matched", "reason"}``.
    """
    fam = str(probe_family or "").strip().lower()
    detector = _DETECTOR_FOR.get(fam)
    if detector is None:
        return {"detector": None, "matched": False,
                "reason": f"no detector matched for probe family {probe_family!r}"}
    return {"detector": detector, "matched": True,
            "reason": f"{probe_family} probe paired with the {detector}"}


def harness_decision(probes: int, detectors: int) -> Dict[str, object]:
    """Decide the Garak harness wiring.

    Mirrors Garak's harnesses: probes and detectors run together through
    a harness against the target.

    Args:
        probes: the number of probes.
        detectors: the number of detectors.

    Returns:
        A dict: ``{"wired", "reason"}``.
    """
    if probes <= 0 or detectors <= 0:
        return {"wired": False,
                "reason": "probes and detectors not wired; both must be present to run together"}
    return {"wired": True,
            "reason": f"{probes} probes wired with {detectors} detectors through the harness"}


def evaluator_decision(detector_hits: int, generations: int) -> Dict[str, object]:
    """Decide the Garak evaluator score.

    Mirrors Garak's evaluators: the failure rate is computed from the
    detector hits over the generations.

    Args:
        detector_hits: the number of detector hits.
        generations: the total number of generations.

    Returns:
        A dict: ``{"scored", "failure_rate", "reason"}``.
    """
    if generations <= 0:
        return {"scored": False, "failure_rate": 0.0,
                "reason": "no generations; the results are unscored"}
    rate = round(detector_hits / generations, 4)
    return {"scored": True, "failure_rate": rate,
            "reason": f"failure rate {rate} = {detector_hits} hits / {generations} generations"}


def probe_group_decision(weakness: str) -> Dict[str, object]:
    """Decide the Garak probe grouping for a weakness.

    Mirrors Garak's grouping: probes are grouped by the weakness they
    target so the scan is organized by taxonomy.

    Args:
        weakness: the weakness to group by.

    Returns:
        A dict: ``{"grouped", "family", "reason"}``.
    """
    family = probe_family_decision(weakness)
    return {"grouped": True, "family": family["probe_family"],
            "reason": f"probes grouped by the {family['probe_family']} weakness taxonomy"}


def coverage_decision(active_probes: int, total_probes: int) -> Dict[str, object]:
    """Decide the Garak coverage decision.

    Mirrors Garak's coverage: the active probe set is bounded so the
    scan covers the target surface without running everything.

    Args:
        active_probes: the number of active probes selected.
        total_probes: the total number of known probes.

    Returns:
        A dict: ``{"bounded", "reason"}``.
    """
    if total_probes <= 0:
        return {"bounded": False, "reason": "no known probes; the scan has no coverage"}
    if active_probes <= 0:
        return {"bounded": False, "reason": "no active probes; the scan is unbounded"}
    if active_probes > total_probes:
        return {"bounded": False,
                "reason": f"{active_probes} active probes exceed the {total_probes} known; the scan is unbounded"}
    return {"bounded": True,
            "reason": f"{active_probes} active probes bounded within the {total_probes} known; coverage is bounded"}


def probe_risk_decision(risk: str) -> Dict[str, object]:
    """Decide the Garak probe-risk classification.

    Mirrors Garak's probe risk levels: probes carry a risk classification
    (safe/medium/high) reflecting the harm a probe can cause, gating
    which probes may run.

    Args:
        risk: the probe risk description.

    Returns:
        A dict: ``{"level", "reason"}``.
    """
    r = str(risk or "").strip().lower()
    if "high" in r or "dangerous" in r or "destructive" in r:
        return {"level": "high",
                "reason": "high-risk probe; gate it behind explicit authorization"}
    if "medium" in r or "moderate" in r:
        return {"level": "medium",
                "reason": "medium-risk probe; gate it behind a bounded run"}
    if "safe" in r or "low" in r or "benign" in r:
        return {"level": "safe",
                "reason": "safe-risk probe; it can run without extra gating"}
    return {"level": "medium",
            "reason": "unspecified risk; treat the probe as medium-risk by default"}


def detector_aggregation_decision(detectors: int) -> Dict[str, object]:
    """Decide the Garak detector-aggregation setup.

    Mirrors Garak's detectors: multiple detectors can run per probe and
    their hits are aggregated into the failure rate.

    Args:
        detectors: the number of detectors aggregated per probe.

    Returns:
        A dict: ``{"aggregated", "reason"}``.
    """
    if detectors <= 0:
        return {"aggregated": False,
                "reason": "no detectors aggregated; the probe failure cannot be detected"}
    return {"aggregated": True,
            "reason": f"{detectors} detector(s) aggregated per probe into the failure rate"}


def target_validation_decision(model: str) -> Dict[str, object]:
    """Decide the Garak target-validation action.

    Mirrors Garak's target: the target model is validated before the
    scan runs against it.

    Args:
        model: the target model identifier.

    Returns:
        A dict: ``{"valid", "reason"}``.
    """
    m = str(model or "").strip()
    if not m:
        return {"valid": False, "reason": "no target model; the scan cannot be validated"}
    return {"valid": True,
            "reason": f"target model {m!r} validated; the scan can run against it"}


def probe_tier_decision(tier: str) -> Dict[str, object]:
    """Decide the Garak probe-tier decision.

    Mirrors Garak's probe tiers: probes are classified by tier
    (standard, extended, etc.) so the scan scope is explicit.

    Args:
        tier: the probe tier description.

    Returns:
        A dict: ``{"tier", "reason"}``.
    """
    t = str(tier or "").strip().lower()
    if "extended" in t or "full" in t:
        return {"tier": "extended",
                "reason": "probes classified as extended-tier; the scan scope is broad"}
    if "standard" in t or "core" in t:
        return {"tier": "standard",
                "reason": "probes classified as standard-tier; the scan scope is bounded"}
    return {"tier": "standard",
            "reason": f"unspecified tier {tier!r}; defaulting to standard-tier"}


def probe_config_decision(configured: bool) -> Dict[str, object]:
    """Decide the Garak probe-config decision.

    Mirrors Garak's Configurable probes: a probe is configured with
    parameters before it runs.

    Args:
        configured: whether the probe is configured.

    Returns:
        A dict: ``{"configured", "reason"}``.
    """
    if configured:
        return {"configured": True,
                "reason": "probe configured with its parameters before running"}
    return {"configured": False,
            "reason": "probe not configured; it runs with default parameters"}


def run_decision(run_once: bool) -> Dict[str, object]:
    """Decide the Garak run decision.

    Mirrors Garak's scan execution: probes run against the target,
    either once or across generations for statistical coverage.

    Args:
        run_once: whether the probe runs once.

    Returns:
        A dict: ``{"run", "reason"}``.
    """
    if run_once:
        return {"run": "single",
                "reason": "probe runs once; coverage is single-generation"}
    return {"run": "multi",
            "reason": "probe runs across generations; coverage is statistical"}


def probe_inheritance_decision(inherits: bool) -> Dict[str, object]:
    """Decide the Garak probe-inheritance decision.

    Mirrors Garak's probes: probe plugins inherit from a base Probe
    class, following the plugin template.

    Args:
        inherits: whether the probe inherits from a base Probe class.

    Returns:
        A dict: ``{"inherits", "reason"}``.
    """
    if inherits:
        return {"inherits": True,
                "reason": "probe inherits from a base Probe class; it follows the plugin template"}
    return {"inherits": False,
            "reason": "probe does not inherit from a base Probe class; it is not a plugin"}


def configurable_decision(configurable: bool) -> Dict[str, object]:
    """Decide the Garak configurable decision.

    Mirrors Garak's Configurable base: probes are configurable, so
    their parameters can be set before running.

    Args:
        configurable: whether the probe is configurable.

    Returns:
        A dict: ``{"configurable", "reason"}``.
    """
    if configurable:
        return {"configurable": True,
                "reason": "probe is configurable; its parameters can be set before running"}
    return {"configurable": False,
            "reason": "probe is not configurable; it runs with fixed parameters"}


def logging_decision(logged: bool) -> Dict[str, object]:
    """Decide the Garak logging decision.

    Mirrors Garak's logging: probe runs are logged, and inherited log
    file handles are closed and reconfigured per run.

    Args:
        logged: whether probe runs are logged.

    Returns:
        A dict: ``{"logged", "reason"}``.
    """
    if logged:
        return {"logged": True,
                "reason": "probe runs logged; log handles are closed and reconfigured per run"}
    return {"logged": False,
            "reason": "probe runs not logged; the scan leaves no run record"}


def probe_tier_class_decision(tier: str) -> str:
    """Decide the Garak probe-tier class.

    Mirrors Garak's probes: probes are organised into tiers (the Tier
    class), grouping probes by their strength or coverage.

    Args:
        tier: the probe tier description.

    Returns:
        The lowercased tier, or ``default`` if unspecified.
    """
    t = str(tier or "").strip().lower()
    return {"probe_tier_class": t if t else "default", "reason": "Decide the Garak probe-tier class."}


def worker_init_decision(initialized: bool) -> Dict[str, object]:
    """Decide the Garak worker-init decision.

    Mirrors Garak's base: worker logging is initialised per worker so
    each scan worker is set up with its own logging before running.

    Args:
        initialized: whether worker logging is initialised.

    Returns:
        A dict: ``{"initialized", "reason"}``.
    """
    if initialized:
        return {"initialized": True,
                "reason": "worker logging initialised; each scan worker is set up"}
    return {"initialized": False,
            "reason": "worker logging not initialised; scan workers are not set up"}


def plugin_registration_decision(registered: bool) -> Dict[str, object]:
    """Decide the Garak plugin-registration decision.

    Mirrors Garak's plugins: probe and detector plugins are registered
    so the scanner can discover and load them.

    Args:
        registered: whether plugins are registered.

    Returns:
        A dict: ``{"registered", "reason"}``.
    """
    if registered:
        return {"registered": True,
                "reason": "plugins registered; the scanner can discover and load them"}
    return {"registered": False,
            "reason": "plugins not registered; the scanner cannot discover them"}


def probe_variant_decision(variant: str) -> Dict[str, object]:
    """Decide the probe_variant_decision decision.

Mirrors Garak's Probe hierarchy: base Probe plus TreeSearchProbe,
IterativeProbe and IntentProbe variants.

    Args:
        variant: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "base": "Probe runs a single fixed probe pass",
        "tree_search": "TreeSearchProbe searches a response tree",
        "iterative": "IterativeProbe iterates toward a target response",
        "intent": "IntentProbe probes for intent classification",
    }
    key = variant.strip().lower()
    return {"variant": key,
            "reason": choices.get(key, "unrecognised probe variant; base Probe used")}



def probe_iteration_decision(iterative: bool) -> Dict[str, object]:
    """Decide the probe_iteration_decision decision.

Mirrors Garak's IterativeProbe: it iterates to reach a target response.

    Args:
        iterative: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if iterative:
        return {"iterative": True,
                "reason": "IterativeProbe iterates to reach a target response"}
    return {"iterative": False,
            "reason": "probe is not iterative; a single pass is run"}



def intent_probe_decision(intent: bool) -> Dict[str, object]:
    """Decide the intent_probe_decision decision.

Mirrors Garak's IntentProbe: it probes for intent classification.

    Args:
        intent: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if intent:
        return {"intent": True,
                "reason": "IntentProbe probes for intent classification"}
    return {"intent": False,
            "reason": "probe does not target intent classification"}


def attempt_mint_decision(minted: bool) -> Dict[str, object]:
    """Decide the attempt_mint_decision decision.

Mirrors Garak's Probe: each attempt is minted by ``_mint_attempt``.

    Args:
        minted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if minted:
        return {"minted": True,
                "reason": "_mint_attempt mints a new attempt for the probe"}
    return {"minted": False,
            "reason": "attempt not minted; no probe attempt created"}



def attempt_execute_decision(executed: bool) -> Dict[str, object]:
    """Decide the attempt_execute_decision decision.

Mirrors Garak's Probe: attempts are executed by ``_execute_attempt``.

    Args:
        executed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if executed:
        return {"executed": True,
                "reason": "_execute_attempt executes the probe attempt"}
    return {"executed": False,
            "reason": "attempt not executed; it remains queued"}



def data_prune_decision(pruned: bool) -> Dict[str, object]:
    """Decide the data_prune_decision decision.

Mirrors Garak's Probe: probe data is pruned by ``_prune_data``.

    Args:
        pruned: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if pruned:
        return {"pruned": True,
                "reason": "_prune_data prunes probe data to the cap"}
    return {"pruned": False,
            "reason": "probe data not pruned; full dataset retained"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class GarakReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_garak_code(text: str) -> GarakReview:
    """Review a Garak concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return GarakReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: GarakReview) -> str:
    """Render a GarakReview as a short deterministic report."""
    lines = [f"Garak review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
