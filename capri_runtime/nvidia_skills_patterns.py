"""NVIDIA Skills patterns core (S791).

Deterministic, stdlib-only model of NVIDIA/skills — official,
NVIDIA-verified Agent Skills and Plugins for coding agents, maintained
as a catalog where every skill and every Verified Plugin is **signed,
scanned, and evaluated** before it ships. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
review, and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (signing_skipped, scanning_skipped, evaluation_skipped,
  plugin_unbundled, provenance_unverified, catalog_stale);
* ``verification_step_decision(step)`` -> the NVIDIA verification step;
* ``signing_decision(signed)`` -> the signing decision;
* ``scanning_decision(scanned)`` -> the scanning decision;
* ``evaluation_decision(evaluated)`` -> the evaluation decision;
* ``plugin_decision(bundled)`` -> the plugin decision;
* ``provenance_decision(verified)`` -> the provenance decision;
* ``catalog_decision(synced)`` -> the catalog decision;
* ``NVIDIASkillsReview`` / ``review_nvidia_skills_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/nvidia-skills/``): README.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SIGNING", "AREA_SCANNING", "AREA_EVALUATION", "AREA_PLUGINS",
    "AREA_PROVENANCE", "AREA_CATALOG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "VERIFICATION_STEPS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "verification_step_decision", "signing_decision", "scanning_decision",
    "evaluation_decision", "plugin_decision", "provenance_decision",
    "catalog_decision",
    "trust_decision", "ship_decision", "verification_gate_decision",
    "verification_complete_decision", "portable_skill_decision",
    "product_scope_decision",
    "plugin_bundle_decision", "physical_ai_decision", "governance_decision",
    "simulation_decision", "cudax_decision", "blueprint_decision",
    "NVIDIASkillsReview", "review_nvidia_skills_code", "format_review",
    "catalog_sync_decision",
    "signature_check_decision",
    "skill_finder_decision",
    "plugin_verification_decision",
    "catalog_entry_decision",
    "roadmap_decision",
]

AREA_SIGNING = "signing"
AREA_SCANNING = "scanning"
AREA_EVALUATION = "evaluation"
AREA_PLUGINS = "plugins"
AREA_PROVENANCE = "provenance"
AREA_CATALOG = "catalog"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SIGNING: "Signing: every skill and plugin is cryptographically signed before it ships",
    AREA_SCANNING: "Scanning: every skill and plugin is scanned for issues before it ships",
    AREA_EVALUATION: "Evaluation: every skill and plugin is evaluated before it ships",
    AREA_PLUGINS: "Plugins: a plugin bundles a product's skills plus a local MCP server into one install",
    AREA_PROVENANCE: "Provenance: the verified origin and trust of each skill and plugin",
    AREA_CATALOG: "Catalog: the maintained catalog synced daily from the product repos",
}

IDIOMS: Dict[str, str] = {
    AREA_SIGNING: "Sign every skill and plugin before it ships so its origin is verifiable.",
    AREA_SCANNING: "Scan every skill and plugin before it ships to catch issues.",
    AREA_EVALUATION: "Evaluate every skill and plugin before it ships to confirm it works.",
    AREA_PLUGINS: "Bundle a product's skills and a local MCP server into one plugin install.",
    AREA_PROVENANCE: "Maintain the verified provenance and trust of each skill and plugin.",
    AREA_CATALOG: "Keep the catalog synced from the product repos so it stays current.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "signing_skipped": {
        "description": "A skill or plugin that ships without being signed, so its origin is unverifiable",
        "affirm": r"skill or plugin that ships unsigned|signing skipped|ships without being signed",
        "guard": r"skill signed|plugin signed|signed before shipping",
    },
    "scanning_skipped": {
        "description": "A skill or plugin that ships without being scanned, so issues are missed",
        "affirm": r"skill or plugin that ships unscanned|scanning skipped|ships without scanning",
        "guard": r"skill scanned|plugin scanned|scanned before shipping",
    },
    "evaluation_skipped": {
        "description": "A skill or plugin that ships without being evaluated, so it is unverified",
        "affirm": r"skill or plugin that ships unevaluated|evaluation skipped|ships without evaluation",
        "guard": r"skill evaluated|plugin evaluated|evaluated before shipping",
    },
    "plugin_unbundled": {
        "description": "A plugin that does not bundle its skills and MCP server, so it is not one install",
        "affirm": r"plugin that does not bundle its skills|plugin unbundled|plugin missing its mcp server",
        "guard": r"plugin bundles its skills|bundled plugin|skills and mcp bundled",
    },
    "provenance_unverified": {
        "description": "A skill or plugin with unverified provenance, so its trust is unknown",
        "affirm": r"skill with unverified provenance|provenance unverified|trust of the skill unknown",
        "guard": r"provenance verified|verified provenance|trust verified",
    },
    "catalog_stale": {
        "description": "A catalog that is not synced from the product repos, so it is out of date",
        "affirm": r"catalog not synced from the repos|catalog stale|catalog out of date",
        "guard": r"catalog synced|catalog kept current|catalog synced daily",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

VERIFICATION_STEPS = ("signing", "scanning", "evaluation")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_CATALOG, ("catalog", "synced", "synced daily", "product repos", "catalog sync")),
    (AREA_PROVENANCE, ("provenance", "trust", "verified origin", "verified provenance")),
    (AREA_PLUGINS, ("plugin", "plugins", "bundle", "bundled", "mcp server", "one install")),
    (AREA_EVALUATION, ("evaluat", "evaluated", "evaluation", "confirm it works", "verified plugin")),
    (AREA_SCANNING, ("scan", "scanned", "scanning", "catch issues")),
    (AREA_SIGNING, ("sign", "signed", "signing", "cryptographic", "origin verifiable")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a NVIDIA Skills area, most-specific first.

    Defaults to ``signing`` — the foundational trust step — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_SIGNING


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SIGNING])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def verification_step_decision(step: str) -> str:
    """Decide the NVIDIA verification step.

    Mirrors NVIDIA's verification pipeline: signing, scanning,
    evaluation.

    Args:
        step: the verification step description.

    Returns:
        One of the verification steps, defaulting to ``signing``.
    """
    s = str(step or "").strip().lower()
    if "sign" in s:
        return {"verification_step": "signing", "reason": "Decide the NVIDIA verification step."}
    if "scan" in s:
        return {"verification_step": "scanning", "reason": "Decide the NVIDIA verification step."}
    if "evaluat" in s or "eval" in s:
        return {"verification_step": "evaluation", "reason": "Decide the NVIDIA verification step."}
    return {"verification_step": "signing", "reason": "Decide the NVIDIA verification step."}


def signing_decision(signed: bool) -> Dict[str, object]:
    """Decide the signing decision.

    Mirrors NVIDIA's signing: every skill and plugin is signed before it
    ships.

    Args:
        signed: whether the skill/plugin is signed.

    Returns:
        A dict: ``{"signed", "reason"}``.
    """
    if signed:
        return {"signed": True,
                "reason": "skill/plugin signed before shipping; origin is verifiable"}
    return {"signed": False,
            "reason": "skill/plugin ships unsigned; origin is unverifiable"}


def scanning_decision(scanned: bool) -> Dict[str, object]:
    """Decide the scanning decision.

    Mirrors NVIDIA's scanning: every skill and plugin is scanned.

    Args:
        scanned: whether the skill/plugin is scanned.

    Returns:
        A dict: ``{"scanned", "reason"}``.
    """
    if scanned:
        return {"scanned": True,
                "reason": "skill/plugin scanned before shipping; issues are caught"}
    return {"scanned": False,
            "reason": "skill/plugin ships unscanned; issues are missed"}


def evaluation_decision(evaluated: bool) -> Dict[str, object]:
    """Decide the evaluation decision.

    Mirrors NVIDIA's evaluation: every skill and plugin is evaluated.

    Args:
        evaluated: whether the skill/plugin is evaluated.

    Returns:
        A dict: ``{"evaluated", "reason"}``.
    """
    if evaluated:
        return {"evaluated": True,
                "reason": "skill/plugin evaluated before shipping; it is verified to work"}
    return {"evaluated": False,
            "reason": "skill/plugin ships unevaluated; it is unverified"}


def plugin_decision(bundled: bool) -> Dict[str, object]:
    """Decide the plugin decision.

    Mirrors NVIDIA's plugins: a plugin bundles a product's skills and a
    local MCP server into one install.

    Args:
        bundled: whether the plugin bundles its skills and MCP server.

    Returns:
        A dict: ``{"bundled", "reason"}``.
    """
    if bundled:
        return {"bundled": True,
                "reason": "plugin bundles its skills and a local MCP server into one install"}
    return {"bundled": False,
            "reason": "plugin does not bundle its skills and MCP server; not one install"}


def provenance_decision(verified: bool) -> Dict[str, object]:
    """Decide the provenance decision.

    Mirrors NVIDIA's provenance: the verified origin and trust of each
    skill and plugin.

    Args:
        verified: whether the provenance is verified.

    Returns:
        A dict: ``{"verified", "reason"}``.
    """
    if verified:
        return {"verified": True,
                "reason": "provenance verified; the trust of the skill/plugin is known"}
    return {"verified": False,
            "reason": "provenance unverified; the trust of the skill/plugin is unknown"}


def catalog_decision(synced: bool) -> Dict[str, object]:
    """Decide the catalog decision.

    Mirrors NVIDIA's catalog: synced daily from the product repos.

    Args:
        synced: whether the catalog is synced.

    Returns:
        A dict: ``{"synced", "reason"}``.
    """
    if synced:
        return {"synced": True,
                "reason": "catalog synced from the product repos; it stays current"}
    return {"synced": False,
            "reason": "catalog not synced; it is out of date"}


def trust_decision(trusted: bool) -> Dict[str, object]:
    """Decide the NVIDIA trust decision.

    Mirrors NVIDIA's verified skills: a skill/plugin that has passed
    signing, scanning, and evaluation is trusted to be used.

    Args:
        trusted: whether the skill/plugin is trusted.

    Returns:
        A dict: ``{"trusted", "reason"}``.
    """
    if trusted:
        return {"trusted": True,
                "reason": "skill/plugin passed verification and is trusted to be used"}
    return {"trusted": False,
            "reason": "skill/plugin did not pass verification; it is not trusted"}


def ship_decision(shipped: bool) -> Dict[str, object]:
    """Decide the NVIDIA ship-gate decision.

    Mirrors NVIDIA's capability governance: nothing ships until it has
    passed every verification step.

    Args:
        shipped: whether the skill/plugin ships.

    Returns:
        A dict: ``{"shipped", "reason"}``.
    """
    if shipped:
        return {"shipped": True,
                "reason": "skill/plugin ships; it passed every verification step"}
    return {"shipped": False,
            "reason": "skill/plugin does not ship; it has not passed verification"}


def verification_gate_decision(gated: bool) -> Dict[str, object]:
    """Decide the NVIDIA verification-gate decision.

    Mirrors NVIDIA's verification pipeline: signing, scanning, and
    evaluation gate the ship decision.

    Args:
        gated: whether the verification pipeline gates the ship.

    Returns:
        A dict: ``{"gated", "reason"}``.
    """
    if gated:
        return {"gated": True,
                "reason": "verification pipeline gates the ship; nothing ships unverified"}
    return {"gated": False,
            "reason": "verification pipeline does not gate the ship; unverified items can ship"}


def verification_complete_decision(complete: bool) -> Dict[str, object]:
    """Decide the NVIDIA verification-complete decision.

    Mirrors NVIDIA's capability governance: the verification is
    complete only when signing, scanning, and evaluation have all
    passed.

    Args:
        complete: whether verification is complete.

    Returns:
        A dict: ``{"complete", "reason"}``.
    """
    if complete:
        return {"complete": True,
                "reason": "verification complete; signing, scanning and evaluation all passed"}
    return {"complete": False,
            "reason": "verification incomplete; not all verification steps have passed"}


def portable_skill_decision(portable: bool) -> Dict[str, object]:
    """Decide the NVIDIA portable-skill decision.

    Mirrors NVIDIA's skills: skills are portable instruction sets that
    teach agents to use NVIDIA software across coding agents.

    Args:
        portable: whether the skill is a portable instruction set.

    Returns:
        A dict: ``{"portable", "reason"}``.
    """
    if portable:
        return {"portable": True,
                "reason": "skill is a portable instruction set; it teaches agents across coding agents"}
    return {"portable": False,
            "reason": "skill is not portable; it is tied to a single agent or environment"}


def product_scope_decision(scope: str) -> Dict[str, object]:
    """Decide the NVIDIA product-scope decision.

    Mirrors NVIDIA's skills: skills cover a product scope (Physical AI
    and robotics, simulation, CUDA-X libraries, RAG and AI Blueprints,
    platform tools).

    Args:
        scope: the product scope description.

    Returns:
        A dict: ``{"scope", "reason"}``.
    """
    s = str(scope or "").strip().lower()
    if not s:
        return {"scope": "unspecified",
                "reason": "no product scope; the skill's product area is undefined"}
    return {"scope": s,
            "reason": f"skill scoped to the {s!r} product area; it targets that domain"}


def plugin_bundle_decision(bundled: bool) -> Dict[str, object]:
    """Decide the NVIDIA Skills plugin-bundle decision.

    Mirrors NVIDIA's plugins: a plugin bundles a product's skills, plus
    a local MCP server where the product needs one, into a single
    install for agents.

    Args:
        bundled: whether the product is bundled as a plugin.

    Returns:
        A dict: ``{"bundled", "reason"}``.
    """
    if bundled:
        return {"bundled": True,
                "reason": "product bundled as a plugin; skills and any MCP server install together"}
    return {"bundled": False,
            "reason": "product not bundled as a plugin; skills are installed separately"}


def physical_ai_decision(physical_ai: bool) -> Dict[str, object]:
    """Decide the NVIDIA Skills physical-AI decision.

    Mirrors NVIDIA's skill domains: skills teach agents how to use
    NVIDIA software optimally for physical AI and robotics workflows,
    simulation, CUDA-X libraries, RAG, and AI Blueprints.

    Args:
        physical_ai: whether the skill targets physical AI / robotics.

    Returns:
        A dict: ``{"physical_ai", "reason"}``.
    """
    if physical_ai:
        return {"physical_ai": True,
                "reason": "skill targets physical AI and robotics workflows; it teaches optimal use"}
    return {"physical_ai": False,
            "reason": "skill does not target physical AI; it targets a different NVIDIA domain"}


def governance_decision(governed: bool) -> Dict[str, object]:
    """Decide the NVIDIA Skills governance decision.

    Mirrors NVIDIA's verified skills: they provide capability governance
    for AI agents via signing, scanning, evaluation, provenance, and a
    catalog.

    Args:
        governed: whether the skill is governed by the verification pipeline.

    Returns:
        A dict: ``{"governed", "reason"}``.
    """
    if governed:
        return {"governed": True,
                "reason": "skill governed; it is signed, scanned, and cataloged before shipping"}
    return {"governed": False,
            "reason": "skill not governed; it is not signed, scanned, or cataloged"}


def simulation_decision(simulated: bool) -> Dict[str, object]:
    """Decide the NVIDIA Skills simulation decision.

    Mirrors NVIDIA's skill domains: skills teach agents how to use
    NVIDIA software for physical AI, robotics workflows, and
    simulation.

    Args:
        simulated: whether the skill targets simulation.

    Returns:
        A dict: ``{"simulated", "reason"}``.
    """
    if simulated:
        return {"simulated": True,
                "reason": "skill targets simulation; it teaches simulation workflows"}
    return {"simulated": False,
            "reason": "skill does not target simulation; it targets another domain"}


def cudax_decision(cudax: bool) -> Dict[str, object]:
    """Decide the NVIDIA Skills CUDA-X decision.

    Mirrors NVIDIA's skill domains: skills teach agents how to use
    NVIDIA CUDA-X libraries optimally.

    Args:
        cudax: whether the skill targets CUDA-X libraries.

    Returns:
        A dict: ``{"cudax", "reason"}``.
    """
    if cudax:
        return {"cudax": True,
                "reason": "skill targets CUDA-X libraries; it teaches optimal use"}
    return {"cudax": False,
            "reason": "skill does not target CUDA-X; it targets another domain"}


def blueprint_decision(blueprint: bool) -> Dict[str, object]:
    """Decide the NVIDIA Skills AI-Blueprint decision.

    Mirrors NVIDIA's skill domains: skills teach agents how to use
    NVIDIA RAG and AI Blueprints.

    Args:
        blueprint: whether the skill targets AI Blueprints.

    Returns:
        A dict: ``{"blueprint", "reason"}``.
    """
    if blueprint:
        return {"blueprint": True,
                "reason": "skill targets AI Blueprints; it teaches RAG and blueprint use"}
    return {"blueprint": False,
            "reason": "skill does not target AI Blueprints; it targets another domain"}


def catalog_sync_decision(synced: bool) -> Dict[str, object]:
    """Decide the catalog_sync_decision decision.

Mirrors NVIDIA's skills catalog: skills are mirrored by an automated
sync pipeline.

    Args:
        synced: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if synced:
        return {"synced": True,
                "reason": "skills mirrored by the automated sync pipeline"}
    return {"synced": False,
            "reason": "skills not synced; local copy may be stale"}



def signature_check_decision(checked: bool) -> Dict[str, object]:
    """Decide the signature_check_decision decision.

Mirrors NVIDIA's verification: every published skill ships a detached
OMS signature.

    Args:
        checked: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if checked:
        return {"checked": True,
                "reason": "every published skill ships a detached OMS signature"}
    return {"checked": False,
            "reason": "skill missing its OMS signature; not verified"}



def skill_finder_decision(finder: bool) -> Dict[str, object]:
    """Decide the skill_finder_decision decision.

Mirrors NVIDIA's Skill Finder: it searches the catalog and installs the
right skill.

    Args:
        finder: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if finder:
        return {"finder": True,
                "reason": "Skill Finder searches the catalog and installs the right skill"}
    return {"finder": False,
            "reason": "skill installed by name, without the finder"}


def plugin_verification_decision(verified: bool) -> Dict[str, object]:
    """Decide the plugin_verification_decision decision.

Mirrors NVIDIA's plugins: Verified Plugins carry the trust guarantees
at the bundle level.

    Args:
        verified: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if verified:
        return {"verified": True,
                "reason": "Verified Plugins carry the trust guarantees at the bundle level"}
    return {"verified": False,
            "reason": "plugin not verified; no bundle-level guarantee"}



def catalog_entry_decision(complete: bool) -> Dict[str, object]:
    """Decide the catalog_entry_decision decision.

Mirrors NVIDIA's catalog: each skill carries the required artifacts
(SKILL.md, skill-card, signature, evals).

    Args:
        complete: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if complete:
        return {"complete": True,
                "reason": "skill carries the required catalog artifacts"}
    return {"complete": False,
            "reason": "skill missing required catalog artifacts"}



def roadmap_decision(planned: bool) -> Dict[str, object]:
    """Decide the roadmap_decision decision.

Mirrors NVIDIA's roadmap: the catalog tracks planned capabilities.

    Args:
        planned: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if planned:
        return {"planned": True,
                "reason": "the catalog roadmap tracks planned capabilities"}
    return {"planned": False,
            "reason": "no roadmap; capabilities ship without a plan"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class NVIDIASkillsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nvidia_skills_code(text: str) -> NVIDIASkillsReview:
    """Review a NVIDIA Skills concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return NVIDIASkillsReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: NVIDIASkillsReview) -> str:
    """Render an NVIDIASkillsReview as a short deterministic report."""
    lines = [f"NVIDIA Skills review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
