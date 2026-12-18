"""Agent Skills Standard patterns core (S787).

Deterministic, stdlib-only model of agentskills/agentskills — the
open Agent Skills standard: a skill is a folder with a ``SKILL.md``
containing metadata (``name`` and ``description`` at minimum) and
instructions, loaded through **progressive disclosure** in three
stages (discovery, activation, application). The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (metadata_missing, description_vague, frontmatter_invalid,
  disclosure_violated, resources_unbundled, portability_broken);
* ``skill_structure_decision(has_skill_md, has_metadata)`` -> the
  skill-structure decision;
* ``disclosure_stage_decision(loaded)`` -> the progressive-disclosure
  stage;
* ``metadata_decision(name, description)`` -> the metadata decision;
* ``description_quality_decision(description)`` -> the description
  quality decision;
* ``frontmatter_decision(text)`` -> the frontmatter decision;
* ``portability_decision(self_contained)`` -> the portability decision;
* ``AgentSkillsStandardReview`` / ``review_agentskills_standard_code(text)``
  -> a deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/agentskills-standard/``):
README. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_METADATA", "AREA_DISCLOSURE", "AREA_STRUCTURE", "AREA_FRONTMATTER",
    "AREA_RESOURCES", "AREA_PORTABILITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "DISCLOSURE_STAGES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "skill_structure_decision", "disclosure_stage_decision",
    "metadata_decision", "description_quality_decision",
    "frontmatter_decision", "portability_decision",
    "bundled_resource_decision", "instruction_decision", "name_decision",
    "disclosure_progression_decision", "version_control_decision",
    "activation_decision",
    "folder_layout_decision", "metadata_fields_decision", "portable_expertise_decision",
    "discovery_stage_decision", "execution_stage_decision", "context_footprint_decision",
    "AgentSkillsStandardReview", "review_agentskills_standard_code",
    "format_review",
    "client_support_decision",
    "spec_conformance_decision",
    "progressive_budget_decision",
    "skill_adoption_decision",
    "open_contribution_decision",
    "client_showcase_decision",
]

AREA_METADATA = "metadata"
AREA_DISCLOSURE = "disclosure"
AREA_STRUCTURE = "structure"
AREA_FRONTMATTER = "frontmatter"
AREA_RESOURCES = "resources"
AREA_PORTABILITY = "portability"

PATTERN_AREAS: Dict[str, str] = {
    AREA_METADATA: "Metadata: the name and description in SKILL.md frontmatter that let agents discover the skill",
    AREA_DISCLOSURE: "Disclosure: the three-stage progressive disclosure (discovery, activation, application)",
    AREA_STRUCTURE: "Structure: the skill folder with a required SKILL.md and bundled resources",
    AREA_FRONTMATTER: "Frontmatter: the YAML metadata block at the top of SKILL.md",
    AREA_RESOURCES: "Resources: the scripts, references, templates and other files a skill bundles",
    AREA_PORTABILITY: "Portability: a skill built once and reused across any skills-compatible agent",
}

IDIOMS: Dict[str, str] = {
    AREA_METADATA: "Provide a name and a descriptive trigger in the metadata so agents can discover the skill.",
    AREA_DISCLOSURE: "Load skills through progressive disclosure: discovery, then activation, then application.",
    AREA_STRUCTURE: "Package a skill as a folder with a required SKILL.md holding metadata and instructions.",
    AREA_FRONTMATTER: "Keep the YAML frontmatter valid with at least name and description.",
    AREA_RESOURCES: "Bundle scripts, references and templates the skill needs alongside SKILL.md.",
    AREA_PORTABILITY: "Build a skill once as a portable, version-controlled folder reusable across agents.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "metadata_missing": {
        "description": "A skill with no name or description in its metadata, so it cannot be discovered",
        "affirm": r"skill with no metadata|no name or description|metadata missing from the skill",
        "guard": r"skill with name and description|metadata present|name and description provided",
    },
    "description_vague": {
        "description": "A skill description too vague to trigger on, so the skill is never activated",
        "affirm": r"description too vague to trigger|vague description|description that does not trigger",
        "guard": r"descriptive trigger|description with triggers|clear description",
    },
    "frontmatter_invalid": {
        "description": "A SKILL.md with invalid or missing frontmatter, so the metadata cannot be parsed",
        "affirm": r"skill.md with invalid frontmatter|frontmatter missing or invalid|malformed frontmatter",
        "guard": r"well-formed frontmatter|frontmatter is valid|frontmatter well-formed",
    },
    "disclosure_violated": {
        "description": "A skill that loads its full instructions at discovery, breaking progressive disclosure",
        "affirm": r"skill that loads full instructions at discovery|full instructions loaded at discovery|disclosure violated by loading early",
        "guard": r"progressive disclosure|discovery loads only name and description|loaded on demand",
    },
    "resources_unbundled": {
        "description": "A skill whose needed scripts or references are not bundled, so it cannot run standalone",
        "affirm": r"skill with unbundled resources|resources not bundled|skill missing its scripts",
        "guard": r"resources bundled|scripts bundled|skill self-contained",
    },
    "portability_broken": {
        "description": "A skill that is not portable across agents, so it cannot be reused",
        "affirm": r"skill not portable across agents|portability broken|skill tied to one agent",
        "guard": r"skill portable across agents|portable skill|reusable across agents",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

DISCLOSURE_STAGES = ("discovery", "activation", "application")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_PORTABILITY, ("portable", "portability", "reuse across", "version-controlled folder", "cross-agent")),
    (AREA_RESOURCES, ("resource", "resources", "scripts", "script file", "bundled script", "reference", "template")),
    (AREA_FRONTMATTER, ("frontmatter", "yaml metadata", "metadata block", "name and description")),
    (AREA_DISCLOSURE, ("progressive disclosure", "disclosure", "discovery", "activation", "loaded on demand")),
    (AREA_STRUCTURE, ("skill folder", "skill.md", "folder structure", "self-contained", "package a skill")),
    (AREA_METADATA, ("metadata", "name", "description", "trigger", "discover the skill")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into an Agent Skills Standard area, most-specific first.

    Defaults to ``metadata`` — the foundational discovery contract — when
    no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_METADATA


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_METADATA])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def skill_structure_decision(has_skill_md: bool, has_metadata: bool) -> Dict[str, object]:
    """Decide the Agent Skills Standard structure decision.

    Mirrors the standard: a skill is a folder with a required
    SKILL.md holding metadata and instructions.

    Args:
        has_skill_md: whether a SKILL.md is present.
        has_metadata: whether the SKILL.md has metadata.

    Returns:
        A dict: ``{"valid", "reason"}``.
    """
    if not has_skill_md:
        return {"valid": False,
                "reason": "no SKILL.md; the skill folder is not a valid skill"}
    if not has_metadata:
        return {"valid": False,
                "reason": "SKILL.md present but metadata is missing"}
    return {"valid": True,
            "reason": "folder with a SKILL.md containing metadata and instructions"}


def disclosure_stage_decision(loaded: str) -> Dict[str, object]:
    """Decide the progressive-disclosure stage.

    Mirrors the standard's three stages: discovery (name+description
    only), activation (full SKILL.md instructions), application (the
    skill's resources in use).

    Args:
        loaded: the disclosure stage or what is loaded.

    Returns:
        A dict: ``{"stage", "reason"}``.
    """
    l = str(loaded or "").strip().lower()
    if "discover" in l or "name and description" in l:
        return {"stage": "discovery",
                "reason": "discovery: only the name and description are loaded"}
    if "activ" in l or "full instructions" in l or "skill.md instructions" in l:
        return {"stage": "activation",
                "reason": "activation: the full SKILL.md instructions are loaded"}
    if "applic" in l or "resource" in l or "in use" in l:
        return {"stage": "application",
                "reason": "application: the skill's resources are loaded and used"}
    return {"stage": "discovery",
            "reason": "unrecognized load; defaulting to discovery (name and description only)"}


def metadata_decision(name: str, description: str) -> Dict[str, object]:
    """Decide the metadata decision.

    Mirrors the standard: a skill needs at minimum a name and a
    description.

    Args:
        name: the skill name.
        description: the skill description.

    Returns:
        A dict: ``{"complete", "reason"}``.
    """
    missing = []
    if not str(name or "").strip():
        missing.append("name")
    if not str(description or "").strip():
        missing.append("description")
    if missing:
        return {"complete": False,
                "reason": f"metadata incomplete: missing {', '.join(missing)}"}
    return {"complete": True,
            "reason": "skill has the required name and description metadata"}


def description_quality_decision(description: str) -> Dict[str, object]:
    """Decide the description-quality decision.

    Mirrors the standard: the description must be a clear trigger that
    lets an agent know when the skill is relevant.

    Args:
        description: the skill description.

    Returns:
        A dict: ``{"triggers", "reason"}``.
    """
    d = str(description or "").strip()
    if not d:
        return {"triggers": False, "reason": "no description; the skill cannot be triggered"}
    if len(d) < 20:
        return {"triggers": False,
                "reason": "description too short to be a clear trigger"}
    return {"triggers": True,
            "reason": "description is detailed enough to trigger the skill"}


def frontmatter_decision(text: str) -> Dict[str, object]:
    """Decide the frontmatter decision.

    Mirrors the standard: SKILL.md begins with a YAML frontmatter block
    holding the metadata.

    Args:
        text: the SKILL.md content.

    Returns:
        A dict: ``{"valid", "reason"}``.
    """
    t = str(text or "")
    if t.lstrip().startswith("---"):
        close = t.find("---", 3)
        if close > 0:
            return {"valid": True,
                    "reason": "SKILL.md has a well-formed YAML frontmatter block"}
    return {"valid": False,
            "reason": "SKILL.md has no valid frontmatter block; metadata cannot be parsed"}


def portability_decision(self_contained: bool) -> Dict[str, object]:
    """Decide the portability decision.

    Mirrors the standard: a skill is a portable, version-controlled
    folder reusable across agents.

    Args:
        self_contained: whether the skill is self-contained.

    Returns:
        A dict: ``{"portable", "reason"}``.
    """
    if self_contained:
        return {"portable": True,
                "reason": "skill is a self-contained, portable folder reusable across agents"}
    return {"portable": False,
            "reason": "skill is not self-contained; portability is broken"}


def bundled_resource_decision(has_resources: bool) -> Dict[str, object]:
    """Decide the bundled-resource decision.

    Mirrors the standard: a skill can bundle scripts, reference
    materials, templates, and other resources alongside SKILL.md.

    Args:
        has_resources: whether the skill bundles supporting resources.

    Returns:
        A dict: ``{"bundled", "reason"}``.
    """
    if has_resources:
        return {"bundled": True,
                "reason": "skill bundles scripts, references and templates alongside SKILL.md"}
    return {"bundled": False,
            "reason": "skill bundles no supporting resources; only SKILL.md is present"}


def instruction_decision(has_instructions: bool) -> Dict[str, object]:
    """Decide the SKILL.md instruction decision.

    Mirrors the standard: SKILL.md holds the instructions that tell an
    agent how to perform the task.

    Args:
        has_instructions: whether SKILL.md contains task instructions.

    Returns:
        A dict: ``{"instructed", "reason"}``.
    """
    if has_instructions:
        return {"instructed": True,
                "reason": "SKILL.md carries the instructions for performing the task"}
    return {"instructed": False,
            "reason": "SKILL.md carries no instructions; the agent has no task guidance"}


def name_decision(name: str) -> Dict[str, object]:
    """Decide the skill-name decision.

    Mirrors the standard: the skill name is a required metadata field.

    Args:
        name: the skill name.

    Returns:
        A dict: ``{"named", "reason"}``.
    """
    n = str(name or "").strip()
    if not n:
        return {"named": False, "reason": "no skill name; the required name metadata is missing"}
    return {"named": True, "reason": f"skill named {n!r}; the required name metadata is present"}


def disclosure_progression_decision(progressed: bool) -> Dict[str, object]:
    """Decide the progressive-disclosure progression decision.

    Mirrors the standard's progressive disclosure: the skill is
    loaded in stages, progressing from discovery to activation to
    full application as the task demands.

    Args:
        progressed: whether the disclosure progresses through stages.

    Returns:
        A dict: ``{"progressed", "reason"}``.
    """
    if progressed:
        return {"progressed": True,
                "reason": "skill progresses through disclosure stages as the task demands"}
    return {"progressed": False,
            "reason": "skill is not progressively disclosed; the full skill is always loaded"}


def version_control_decision(versioned: bool) -> Dict[str, object]:
    """Decide the skill version-control decision.

    Mirrors the standard: a skill is a version-controlled folder, so
    changes are tracked and the skill can be rolled back.

    Args:
        versioned: whether the skill is version-controlled.

    Returns:
        A dict: ``{"versioned", "reason"}``.
    """
    if versioned:
        return {"versioned": True,
                "reason": "skill version-controlled; changes are tracked and rollback is possible"}
    return {"versioned": False,
            "reason": "skill not version-controlled; changes are not tracked"}


def activation_decision(activated: bool) -> Dict[str, object]:
    """Decide the skill-activation decision.

    Mirrors the standard's activation stage: the skill activates when
    the agent determines it is relevant to the task.

    Args:
        activated: whether the skill activates on relevance.

    Returns:
        A dict: ``{"activated", "reason"}``.
    """
    if activated:
        return {"activated": True,
                "reason": "skill activates when relevant; it is loaded on demand"}
    return {"activated": False,
            "reason": "skill does not activate on relevance; it is not loaded on demand"}


def folder_layout_decision(has_skill_md: bool, has_subdirs: bool) -> Dict[str, object]:
    """Decide the Agent Skills Standard folder-layout decision.

    Mirrors the Agent Skills format: a skill is a folder containing a
    ``SKILL.md`` at its root, plus optional ``scripts/``, ``assets/``,
    and ``references/`` subdirectories.

    Args:
        has_skill_md: whether the folder contains a SKILL.md.
        has_subdirs: whether the folder has optional subdirectories.

    Returns:
        A dict: ``{"layout", "reason"}``.
    """
    if has_skill_md and has_subdirs:
        return {"layout": "complete",
                "reason": "SKILL.md present with optional subdirectories; the layout is complete"}
    if has_skill_md:
        return {"layout": "minimal",
                "reason": "SKILL.md present without optional subdirectories; the layout is minimal"}
    return {"layout": "invalid",
            "reason": "no SKILL.md; the folder is not a valid skill layout"}


def metadata_fields_decision(name: str, description: str) -> Dict[str, object]:
    """Decide the Agent Skills Standard metadata-fields decision.

    Mirrors the Agent Skills format: the SKILL.md frontmatter requires
    ``name`` and ``description`` as the minimum metadata.

    Args:
        name: the skill name.
        description: the skill description.

    Returns:
        A dict: ``{"fields", "reason"}``.
    """
    if name and description:
        return {"fields": "complete",
                "reason": "name and description present; the required metadata fields are met"}
    if name:
        return {"fields": "partial",
                "reason": "name present but description missing; the metadata is partial"}
    return {"fields": "incomplete",
            "reason": "name missing; the required metadata fields are not met"}


def portable_expertise_decision(extends: bool) -> Dict[str, object]:
    """Decide the Agent Skills Standard portable-expertise decision.

    Mirrors the Agent Skills format: skills are a lightweight, open
    format for extending AI agent capabilities with specialized
    knowledge and workflows that are portable across agents.

    Args:
        extends: whether the skill extends agent capabilities.

    Returns:
        A dict: ``{"portable", "reason"}``.
    """
    if extends:
        return {"portable": True,
                "reason": "skill extends capabilities with portable expertise across agents"}
    return {"portable": False,
            "reason": "skill does not extend capabilities; the expertise is not portable"}


def discovery_stage_decision(discovered: bool) -> Dict[str, object]:
    """Decide the Agent Skills Standard discovery-stage decision.

    Mirrors Agent Skills' progressive disclosure: at the discovery
    stage, agents load only the name and description of each skill,
    just enough to know when it might be relevant.

    Args:
        discovered: whether the discovery stage (name + description only) is used.

    Returns:
        A dict: ``{"discovered", "reason"}``.
    """
    if discovered:
        return {"discovered": True,
                "reason": "discovery stage; only name and description are loaded"}
    return {"discovered": False,
            "reason": "discovery stage not used; full instructions are loaded eagerly"}


def execution_stage_decision(executed: bool) -> Dict[str, object]:
    """Decide the Agent Skills Standard execution-stage decision.

    Mirrors Agent Skills' progressive disclosure: at the execution
    stage, the agent follows the instructions, optionally executing
    bundled code or loading referenced files as needed.

    Args:
        executed: whether the execution stage is reached.

    Returns:
        A dict: ``{"executed", "reason"}``.
    """
    if executed:
        return {"executed": True,
                "reason": "execution stage; the agent follows instructions and runs bundled code"}
    return {"executed": False,
            "reason": "execution stage not reached; the skill is not being followed"}


def context_footprint_decision(small: bool) -> Dict[str, object]:
    """Decide the Agent Skills Standard context-footprint decision.

    Mirrors Agent Skills' design: full instructions load only when a
    task calls for them, so agents keep many skills on hand with only
    a small context footprint.

    Args:
        small: whether the context footprint stays small.

    Returns:
        A dict: ``{"small_footprint", "reason"}``.
    """
    if small:
        return {"small_footprint": True,
                "reason": "context footprint is small; full instructions load only on demand"}
    return {"small_footprint": False,
            "reason": "context footprint is large; full instructions are loaded eagerly"}


def client_support_decision(supported: bool) -> Dict[str, object]:
    """Decide the client_support_decision decision.

Mirrors the Agent Skills standard: the format is supported across many
agent clients.

    Args:
        supported: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if supported:
        return {"supported": True,
                "reason": "skill format supported across many agent clients"}
    return {"supported": False,
            "reason": "skill format not broadly supported by clients"}



def spec_conformance_decision(conformant: bool) -> Dict[str, object]:
    """Decide the spec_conformance_decision decision.

Mirrors the Agent Skills standard: a skill conforms to the published
specification.

    Args:
        conformant: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if conformant:
        return {"conformant": True,
                "reason": "skill conforms to the Agent Skills specification"}
    return {"conformant": False,
            "reason": "skill does not conform to the specification"}



def progressive_budget_decision(budget: str) -> Dict[str, object]:
    """Decide the progressive_budget_decision decision.

Mirrors the Agent Skills standard's progressive disclosure: each of the
three stages loads a different amount of context.

    Args:
        budget: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "discovery": "discovery loads only name and description",
        "activation": "activation loads the full SKILL.md instructions",
        "execution": "execution loads bundled code and referenced files",
    }
    key = budget.strip().lower()
    return {"budget": key,
            "reason": choices.get(key, "unrecognised disclosure stage; discovery default")}


def skill_adoption_decision(adopted: bool) -> Dict[str, object]:
    """Decide the skill_adoption_decision decision.

Mirrors the Agent Skills standard: the format is adopted by a growing
ecosystem of agent products.

    Args:
        adopted: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if adopted:
        return {"adopted": True,
                "reason": "skill format adopted by a growing ecosystem of agent products"}
    return {"adopted": False,
            "reason": "skill format not broadly adopted"}



def open_contribution_decision(open: bool) -> Dict[str, object]:
    """Decide the open_contribution_decision decision.

Mirrors the Agent Skills standard: the standard is open to
contributions.

    Args:
        open: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if open:
        return {"open": True,
                "reason": "the standard is open to contributions"}
    return {"open": False,
            "reason": "contributions not open; closed standard"}



def client_showcase_decision(showcased: bool) -> Dict[str, object]:
    """Decide the client_showcase_decision decision.

Mirrors the Agent Skills standard: a client showcase lists supporting
tools.

    Args:
        showcased: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if showcased:
        return {"showcased": True,
                "reason": "client showcase lists supporting agent tools"}
    return {"showcased": False,
            "reason": "no client showcase; support unlisted"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class AgentSkillsStandardReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agentskills_standard_code(text: str) -> AgentSkillsStandardReview:
    """Review an Agent Skills Standard concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return AgentSkillsStandardReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: AgentSkillsStandardReview) -> str:
    """Render an AgentSkillsStandardReview as a short deterministic report."""
    lines = [f"Agent Skills Standard review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
