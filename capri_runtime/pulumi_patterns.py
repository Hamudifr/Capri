"""Pulumi infrastructure-as-code patterns core (S814).

Deterministic, stdlib-only model of Pulumi's infrastructure-as-code
framework. Pulumi composes **programs** (code in a familiar language),
**stacks** (per-environment resource collections), **components**
(reusable resource abstractions), **resources** (the managed
infrastructure), **providers** (300+ cloud/service integrations),
**state** (the recorded resource graph), and the **Automation API** for
embedding IaC in applications.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Pulumi area
  a concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Pulumi anti-patterns;
* ``PulumiReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_PROGRAMS",
    "AREA_STACKS",
    "AREA_COMPONENTS",
    "AREA_RESOURCES",
    "AREA_PROVIDERS",
    "AREA_STATE",
    "AREA_AUTOMATION",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_stack_strategy",
    "select_component_kind",
    "select_provider_family",
    "select_state_strategy",
    "detect_anti_pattern",
    "pulumi_programs_decision",
    "pulumi_stacks_decision",
    "pulumi_components_decision",
    "pulumi_resources_decision",
    "pulumi_providers_decision",
    "pulumi_state_decision",
    "pulumi_automation_decision",
    "pulumi_anti_secret_in_state_decision",
    "pulumi_anti_component_without_schema_decision",
    "pulumi_anti_drift_ignoring_decision",
    "pulumi_anti_raw_resource_decision",
    "pulumi_anti_unmanaged_state_decision",
    "pulumi_anti_hardcoded_provider_decision",
    "PulumiReview",
    "format_review",
    "PulumiPlan",
    "plan_infra",
    "format_plan",
]

AREA_PROGRAMS = "programs"
AREA_STACKS = "stacks"
AREA_COMPONENTS = "components"
AREA_RESOURCES = "resources"
AREA_PROVIDERS = "providers"
AREA_STATE = "state"
AREA_AUTOMATION = "automation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PROGRAMS: "Write a Pulumi program in a familiar language that declares the desired infrastructure",
    AREA_STACKS: "Organize resources into per-environment stacks with named configuration",
    AREA_COMPONENTS: "Encapsulate reusable resource groups as components with a defined schema",
    AREA_RESOURCES: "Declare individual managed resources with explicit properties",
    AREA_PROVIDERS: "Select the provider for each cloud or service integration",
    AREA_STATE: "Manage the recorded resource graph and apply drift detection",
    AREA_AUTOMATION: "Embed IaC in applications via the Automation API",
}

IDIOMS: Dict[str, str] = {
    AREA_PROGRAMS: "Keep programs declarative: describe the desired end state, let Pulumi reconcile",
    AREA_STACKS: "Use one stack per environment and parameterize via config, not code edits",
    AREA_COMPONENTS: "Wrap repeated resource groups in components with an explicit input schema",
    AREA_RESOURCES: "Declare resources with explicit properties and imports for pre-existing infra",
    AREA_PROVIDERS: "Pin the provider version and scope credentials per stack",
    AREA_STATE: "Review state changes in a preview before applying, and detect drift",
    AREA_AUTOMATION: "Drive stack operations through the Automation API with structured outputs",
}

_CLASSIFY_SIGNALS = {
    AREA_PROGRAMS: ("program", "declare", "desired infrastructure", "code", "pulumi program"),
    AREA_STACKS: ("stack", "environment", "per-environment", "config", "named configuration"),
    AREA_COMPONENTS: ("component", "reusable", "abstraction", "resource group", "encapsulat"),
    AREA_RESOURCES: ("resource", "managed resource", "property", "import", "declare resource"),
    AREA_PROVIDERS: ("provider", "cloud", "service", "integration", "300+ providers"),
    AREA_STATE: ("state", "resource graph", "drift", "preview", "apply"),
    AREA_AUTOMATION: ("automation api", "embed", "embed iac", "structured output", "stack operation"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "secret_in_state": "a secret is stored in plaintext in the Pulumi state",
    "component_without_schema": "a component has no explicit input/output schema",
    "drift_ignoring": "drift in the running infrastructure is never detected or reconciled",
    "raw_resource": "resources are declared inline without wrapping in components",
    "unmanaged_state": "state is edited manually instead of through Pulumi operations",
    "hardcoded_provider": "provider credentials or versions are hardcoded in the program",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Pulumi concern into a Pulumi pattern area."""
    c = concern.strip().lower()
    for area in (AREA_PROGRAMS, AREA_STACKS, AREA_COMPONENTS, AREA_RESOURCES,
                 AREA_PROVIDERS, AREA_STATE, AREA_AUTOMATION):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_PROGRAMS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Pulumi area."""
    return IDIOMS.get(area, IDIOMS[AREA_PROGRAMS])


def select_stack_strategy(env: str) -> str:
    """Select a stack strategy (per-env/per-region/single)."""
    e = env.strip().lower()
    if "region" in e or "multi-region" in e or "geo" in e:
        return "per_region"
    if "single" in e or "one" in e or "monolith" in e:
        return "single"
    return "per_env"


def select_component_kind(group: str) -> str:
    """Select a component kind (composition/container/package)."""
    g = group.strip().lower()
    if "container" in g or "image" in g or "serverless" in g:
        return "container"
    if "package" in g or "module" in g or "library" in g:
        return "package"
    return "composition"


def select_provider_family(cloud: str) -> str:
    """Select a provider family (aws/azure/gcp/k8s)."""
    c = cloud.strip().lower()
    if "azure" in c or "arm" in c:
        return "azure"
    if "gcp" in c or "google" in c:
        return "gcp"
    if "k8s" in c or "kubernetes" in c:
        return "kubernetes"
    return "aws"


def select_state_strategy(mode: str) -> str:
    """Select a state strategy (preview_first/apply_direct/import)."""
    m = mode.strip().lower()
    if "import" in m or "pre-existing" in m or "bring your own" in m:
        return "import"
    if "direct" in m or "apply" in m and "preview" not in m:
        return "apply_direct"
    return "preview_first"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "secret_in_state": {
        "affirm": ("secret stored in state", "plaintext secret in state", "secret in pulumi state", "credential in state"),
        "guard": ("secret in a secret manager", "secret sealed", "secret not in state", "secret externalized"),
    },
    "component_without_schema": {
        "affirm": ("component without a schema", "component no input schema", "schema not defined", "component untyped"),
        "guard": ("component has a schema", "input schema defined", "component typed", "schema declared"),
    },
    "drift_ignoring": {
        "affirm": ("drift never detected", "drift ignored", "no drift detection", "drift unreconciled"),
        "guard": ("drift detected", "drift reconciled", "drift check enabled", "drift monitored"),
    },
    "raw_resource": {
        "affirm": ("resources declared inline", "raw resource", "no component wrapping", "inline resource"),
        "guard": ("resource wrapped in a component", "component encapsulates", "resource abstracted"),
    },
    "unmanaged_state": {
        "affirm": ("state edited manually", "manual state edit", "state not through pulumi", "hand-edited state"),
        "guard": ("state via pulumi", "state managed by pulumi", "state operated on", "pulumi-managed state"),
    },
    "hardcoded_provider": {
        "affirm": ("provider hardcoded", "credential hardcoded", "version hardcoded", "hardcoded provider"),
        "guard": ("provider pinned via config", "credential from config", "provider versioned", "provider scoped"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def pulumi_programs_decision(ok: bool) -> dict:
    """Decide the programs decision.

    Grounded in the Pulumi idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"programs": bool, "reason": str}``.
    """
    if ok:
        return {"programs": True, "reason": "Keep programs declarative: describe the desired end state, let Pulumi reconcile"}
    return {"programs": False, "reason": "the programs idiom is not satisfied"}


def pulumi_stacks_decision(ok: bool) -> dict:
    """Decide the stacks decision.

    Grounded in the Pulumi idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stacks": bool, "reason": str}``.
    """
    if ok:
        return {"stacks": True, "reason": "Use one stack per environment and parameterize via config, not code edits"}
    return {"stacks": False, "reason": "the stacks idiom is not satisfied"}


def pulumi_components_decision(ok: bool) -> dict:
    """Decide the components decision.

    Grounded in the Pulumi idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"components": bool, "reason": str}``.
    """
    if ok:
        return {"components": True, "reason": "Wrap repeated resource groups in components with an explicit input schema"}
    return {"components": False, "reason": "the components idiom is not satisfied"}


def pulumi_resources_decision(ok: bool) -> dict:
    """Decide the resources decision.

    Grounded in the Pulumi idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"resources": bool, "reason": str}``.
    """
    if ok:
        return {"resources": True, "reason": "Declare resources with explicit properties and imports for pre-existing infra"}
    return {"resources": False, "reason": "the resources idiom is not satisfied"}


def pulumi_providers_decision(ok: bool) -> dict:
    """Decide the providers decision.

    Grounded in the Pulumi idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"providers": bool, "reason": str}``.
    """
    if ok:
        return {"providers": True, "reason": "Pin the provider version and scope credentials per stack"}
    return {"providers": False, "reason": "the providers idiom is not satisfied"}


def pulumi_state_decision(ok: bool) -> dict:
    """Decide the state decision.

    Grounded in the Pulumi idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state": bool, "reason": str}``.
    """
    if ok:
        return {"state": True, "reason": "Review state changes in a preview before applying, and detect drift"}
    return {"state": False, "reason": "the state idiom is not satisfied"}


def pulumi_automation_decision(ok: bool) -> dict:
    """Decide the automation decision.

    Grounded in the Pulumi idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"automation": bool, "reason": str}``.
    """
    if ok:
        return {"automation": True, "reason": "Drive stack operations through the Automation API with structured outputs"}
    return {"automation": False, "reason": "the automation idiom is not satisfied"}


def pulumi_anti_secret_in_state_decision(clean: bool) -> dict:
    """Decide the pulumi anti-secret_in_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a secret is stored in plaintext in the Pulumi state"}
    return {"clean": False, "reason": "anti-pattern present: a secret is stored in plaintext in the Pulumi state"}


def pulumi_anti_component_without_schema_decision(clean: bool) -> dict:
    """Decide the pulumi anti-component_without_schema decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a component has no explicit input/output schema"}
    return {"clean": False, "reason": "anti-pattern present: a component has no explicit input/output schema"}


def pulumi_anti_drift_ignoring_decision(clean: bool) -> dict:
    """Decide the pulumi anti-drift_ignoring decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: drift in the running infrastructure is never detected or reconciled"}
    return {"clean": False, "reason": "anti-pattern present: drift in the running infrastructure is never detected or reconciled"}


def pulumi_anti_raw_resource_decision(clean: bool) -> dict:
    """Decide the pulumi anti-raw_resource decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: resources are declared inline without wrapping in components"}
    return {"clean": False, "reason": "anti-pattern present: resources are declared inline without wrapping in components"}


def pulumi_anti_unmanaged_state_decision(clean: bool) -> dict:
    """Decide the pulumi anti-unmanaged_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: state is edited manually instead of through Pulumi operations"}
    return {"clean": False, "reason": "anti-pattern present: state is edited manually instead of through Pulumi operations"}


def pulumi_anti_hardcoded_provider_decision(clean: bool) -> dict:
    """Decide the pulumi anti-hardcoded_provider decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: provider credentials or versions are hardcoded in the program"}
    return {"clean": False, "reason": "anti-pattern present: provider credentials or versions are hardcoded in the program"}


@dataclass(frozen=True)
class PulumiReview:
    """A deterministic Pulumi infrastructure review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: PulumiReview) -> str:
    """Render the Pulumi infrastructure review report."""
    lines = ["# Pulumi Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class PulumiPlan:
    """A deterministic Pulumi infrastructure plan."""

    concern: str
    area: str
    stack_strategy: str
    component_kind: str
    provider_family: str
    state_strategy: str
    idiom: str
    anti_pattern: Optional[str]


def plan_infra(
    concern: str,
    env: str = "",
    group: str = "",
    cloud: str = "",
    mode: str = "",
) -> PulumiPlan:
    """Compose a deterministic Pulumi infrastructure plan from the inputs."""
    area = classify_pattern_area(concern)
    env_text = env or concern
    group_text = group or concern
    cloud_text = cloud or concern
    mode_text = mode or concern
    hits = detect_anti_pattern(concern + " " + env + " " + mode)
    return PulumiPlan(
        concern=concern,
        area=area,
        stack_strategy=select_stack_strategy(env_text),
        component_kind=select_component_kind(group_text),
        provider_family=select_provider_family(cloud_text),
        state_strategy=select_state_strategy(mode_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: PulumiPlan) -> str:
    """Render the Pulumi infrastructure plan."""
    lines = ["# Pulumi Infrastructure Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- stack strategy: {plan.stack_strategy}")
    lines.append(f"- component kind: {plan.component_kind}")
    lines.append(f"- provider family: {plan.provider_family}")
    lines.append(f"- state strategy: {plan.state_strategy}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
