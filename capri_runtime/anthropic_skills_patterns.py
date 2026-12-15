"""Anthropic Skills patterns core (S788).

Deterministic, stdlib-only model of anthropics/skills — Anthropic's
implementation of skills for Claude: folders of instructions, scripts,
and resources that Claude loads dynamically to improve performance on
specialized tasks. Each skill is self-contained in its own folder with
a ``SKILL.md`` holding instructions and metadata. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, review, and executable distillation**
machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (skill_not_self_contained, instructions_vague,
  composition_ignored, resource_missing, trigger_unspecified,
  purpose_unclear);
* ``skill_kind_decision(kind)`` -> the Anthropic skill kind;
* ``self_contained_decision(self_contained)`` -> the self-containment
  decision;
* ``composition_decision(composes)`` -> the composition decision;
* ``instruction_decision(specific)`` -> the instruction decision;
* ``resource_decision(has_resource)`` -> the resource decision;
* ``purpose_decision(purpose)`` -> the purpose decision;
* ``AnthropicSkillsReview`` / ``review_anthropic_skills_code(text)`` ->
  a deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/anthropic-skills/``):
README, spec, sample-skill.md. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_KINDS", "AREA_SELF_CONTAINED", "AREA_COMPOSITION",
    "AREA_INSTRUCTIONS", "AREA_RESOURCES", "AREA_PURPOSE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "SKILL_KINDS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "skill_kind_decision", "self_contained_decision", "composition_decision",
    "instruction_decision", "resource_decision", "purpose_decision",
    "trigger_decision", "loading_decision", "repeatable_step_decision",
    "task_alignment_decision", "guidance_decision", "asset_decision",
    "stop_check_decision", "trigger_phrase_decision", "when_not_use_decision",
    "frontmatter_metadata_decision", "dynamic_discovery_decision", "procedural_knowledge_decision",
    "AnthropicSkillsReview", "review_anthropic_skills_code",
    "format_review",
    "content_kind_decision",
    "strong_match_decision",
    "silence_decision",
    "answer_first_decision",
    "brief_suggestion_decision",
    "resource_library_decision",
]

AREA_KINDS = "kinds"
AREA_SELF_CONTAINED = "self_contained"
AREA_COMPOSITION = "composition"
AREA_INSTRUCTIONS = "instructions"
AREA_RESOURCES = "resources"
AREA_PURPOSE = "purpose"

PATTERN_AREAS: Dict[str, str] = {
    AREA_KINDS: "Kinds: the skill categories — creative, technical, enterprise workflows, and document creation",
    AREA_SELF_CONTAINED: "Self-contained: each skill in its own folder, complete on its own",
    AREA_COMPOSITION: "Composition: a skill that composes with other skills to build on their outputs",
    AREA_INSTRUCTIONS: "Instructions: the repeatable step-by-step instructions in SKILL.md",
    AREA_RESOURCES: "Resources: the scripts and assets a skill bundles to perform its task",
    AREA_PURPOSE: "Purpose: the clear purpose and when to use the skill",
}

IDIOMS: Dict[str, str] = {
    AREA_KINDS: "Categorize the skill by its task kind (creative, technical, workflow, document).",
    AREA_SELF_CONTAINED: "Keep each skill self-contained in its own folder so it works standalone.",
    AREA_COMPOSITION: "Design skills to compose with others, building on their outputs.",
    AREA_INSTRUCTIONS: "Write repeatable, step-by-step instructions the agent follows consistently.",
    AREA_RESOURCES: "Bundle the scripts and assets the skill needs to perform its task.",
    AREA_PURPOSE: "State a clear purpose and exactly when to use the skill.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "skill_not_self_contained": {
        "description": "A skill that depends on external state, so it does not work standalone",
        "affirm": r"skill that depends on external state|skill not self-contained|skill requiring external context",
        "guard": r"skill self-contained|self-contained skill|skill works standalone",
    },
    "instructions_vague": {
        "description": "A skill with vague instructions, so the agent cannot follow it consistently",
        "affirm": r"skill with vague instructions|instructions too vague|unclear instructions in the skill",
        "guard": r"repeatable instructions|step-by-step instructions|clear instructions",
    },
    "composition_ignored": {
        "description": "A skill that ignores composition with other skills, so it cannot build on their outputs",
        "affirm": r"skill that ignores composition|composition ignored|skill that does not compose",
        "guard": r"skill composes|composes with other skills|composition designed",
    },
    "resource_missing": {
        "description": "A skill missing the script or asset it needs to perform its task",
        "affirm": r"skill missing the script|resource missing from the skill|skill without its asset",
        "guard": r"script bundled|resource present|asset bundled",
    },
    "trigger_unspecified": {
        "description": "A skill with no specified trigger, so the agent does not know when to use it",
        "affirm": r"skill with no specified trigger|trigger not specified|when to use not defined",
        "guard": r"trigger specified|when to use defined|trigger defined",
    },
    "purpose_unclear": {
        "description": "A skill with an unclear purpose, so the agent cannot tell what it is for",
        "affirm": r"skill with unclear purpose|purpose unclear|what the skill is for not stated",
        "guard": r"purpose stated|purpose is clear|purpose defined",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

SKILL_KINDS = ("creative", "technical", "workflow", "document", "learning")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_PURPOSE, ("purpose", "when to use", "what the skill is for", "use the skill")),
    (AREA_RESOURCES, ("resource", "resources", "script", "asset", "bundled file")),
    (AREA_COMPOSITION, ("compos", "composition", "compose with", "builds on", "other skills")),
    (AREA_INSTRUCTIONS, ("instruction", "instructions", "step-by-step", "repeatable", "workflow steps")),
    (AREA_SELF_CONTAINED, ("self-contained", "own folder", "standalone", "self contained")),
    (AREA_KINDS, ("kind", "category", "creative", "technical", "workflow", "document", "skill kind")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into an Anthropic Skills area, most-specific first.

    Defaults to ``kinds`` — the skill categorization — when no keyword
    matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_KINDS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_KINDS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def skill_kind_decision(kind: str) -> str:
    """Decide the Anthropic skill kind.

    Mirrors Anthropic's skill categories: creative, technical,
    workflow, document, learning.

    Args:
        kind: the skill kind description.

    Returns:
        One of the skill kinds, defaulting to ``technical``.
    """
    k = str(kind or "").strip().lower()
    if "creative" in k or "art" in k or "design" in k or "music" in k:
        return {"skill_kind": "creative", "reason": "Decide the Anthropic skill kind."}
    if "document" in k or "docx" in k or "pdf" in k or "pptx" in k or "xlsx" in k:
        return {"skill_kind": "document", "reason": "Decide the Anthropic skill kind."}
    if "workflow" in k or "communication" in k or "brand" in k or "enterprise" in k:
        return {"skill_kind": "workflow", "reason": "Decide the Anthropic skill kind."}
    if "learn" in k or "guide" in k or "course" in k:
        return {"skill_kind": "learning", "reason": "Decide the Anthropic skill kind."}
    return {"skill_kind": "technical", "reason": "Decide the Anthropic skill kind."}


def self_contained_decision(self_contained: bool) -> Dict[str, object]:
    """Decide the self-containment decision.

    Mirrors Anthropic's skills: each skill is self-contained in its own
    folder.

    Args:
        self_contained: whether the skill is self-contained.

    Returns:
        A dict: ``{"self_contained", "reason"}``.
    """
    if self_contained:
        return {"self_contained": True,
                "reason": "skill is self-contained in its own folder; works standalone"}
    return {"self_contained": False,
            "reason": "skill depends on external state; not self-contained"}


def composition_decision(composes: bool) -> Dict[str, object]:
    """Decide the composition decision.

    Mirrors Anthropic's composable skills: a skill can compose with
    other skills, building on their outputs.

    Args:
        composes: whether the skill composes with others.

    Returns:
        A dict: ``{"composes", "reason"}``.
    """
    if composes:
        return {"composes": True,
                "reason": "skill composes with other skills, building on their outputs"}
    return {"composes": False,
            "reason": "skill does not compose with others; it stands alone"}


def instruction_decision(specific: bool) -> Dict[str, object]:
    """Decide the instruction decision.

    Mirrors Anthropic's repeatable, step-by-step instructions.

    Args:
        specific: whether the instructions are specific and repeatable.

    Returns:
        A dict: ``{"repeatable", "reason"}``.
    """
    if specific:
        return {"repeatable": True,
                "reason": "instructions are specific and repeatable; the agent follows them consistently"}
    return {"repeatable": False,
            "reason": "instructions are vague; the agent cannot follow them consistently"}


def resource_decision(has_resource: bool) -> Dict[str, object]:
    """Decide the resource decision.

    Mirrors Anthropic's bundled scripts and assets.

    Args:
        has_resource: whether the skill bundles its needed resource.

    Returns:
        A dict: ``{"bundled", "reason"}``.
    """
    if has_resource:
        return {"bundled": True,
                "reason": "the scripts and assets the skill needs are bundled"}
    return {"bundled": False,
            "reason": "the resource the skill needs is missing"}


def purpose_decision(purpose: str) -> Dict[str, object]:
    """Decide the purpose decision.

    Mirrors Anthropic's clear purpose and when-to-use.

    Args:
        purpose: the skill purpose.

    Returns:
        A dict: ``{"clear", "reason"}``.
    """
    p = str(purpose or "").strip()
    if not p:
        return {"clear": False, "reason": "no purpose stated; the agent cannot tell what the skill is for"}
    return {"clear": True, "reason": f"purpose stated: {p!r}"}


def trigger_decision(has_trigger: bool) -> Dict[str, object]:
    """Decide the Anthropic skill trigger decision.

    Mirrors Anthropic's clear purpose with a trigger: the skill states
    when it should be used so the agent activates it correctly.

    Args:
        has_trigger: whether the skill states a trigger.

    Returns:
        A dict: ``{"triggered", "reason"}``.
    """
    if has_trigger:
        return {"triggered": True,
                "reason": "skill states when to use it; the agent activates it on the trigger"}
    return {"triggered": False,
            "reason": "skill states no trigger; the agent cannot decide when to activate it"}


def loading_decision(dynamic: bool) -> Dict[str, object]:
    """Decide the Anthropic skill-loading decision.

    Mirrors Anthropic's dynamic skill loading: skills are folders that
    Claude loads dynamically to improve performance on specialized tasks.

    Args:
        dynamic: whether the skill is loaded dynamically.

    Returns:
        A dict: ``{"loaded", "reason"}``.
    """
    if dynamic:
        return {"loaded": True,
                "reason": "skill loaded dynamically to improve performance on the task"}
    return {"loaded": False,
            "reason": "skill not loaded dynamically; the specialized guidance is absent"}


def repeatable_step_decision(steps: int) -> Dict[str, object]:
    """Decide the Anthropic repeatable-step decision.

    Mirrors Anthropic's repeatable, step-by-step instructions: the
    number of enumerated steps shows the skill is reproducible.

    Args:
        steps: the number of enumerated steps.

    Returns:
        A dict: ``{"reproducible", "reason"}``.
    """
    if steps <= 0:
        return {"reproducible": False,
                "reason": "no enumerated steps; the skill is not reproducible"}
    return {"reproducible": True,
            "reason": f"{steps} enumerated step(s); the skill is reproducible"}


def task_alignment_decision(aligned: bool) -> Dict[str, object]:
    """Decide the Anthropic skill task-alignment decision.

    Mirrors Anthropic's skills: a skill is aligned to a specific
    specialized task and teaches the agent how to complete it.

    Args:
        aligned: whether the skill is aligned to a specific task.

    Returns:
        A dict: ``{"aligned", "reason"}``.
    """
    if aligned:
        return {"aligned": True,
                "reason": "skill aligned to a specific specialized task; it teaches that task"}
    return {"aligned": False,
            "reason": "skill is not aligned to a specific task; it is too generic"}


def guidance_decision(guided: bool) -> Dict[str, object]:
    """Decide the Anthropic skill guidance decision.

    Mirrors Anthropic's skills: the skill provides clear guidance that
    improves the agent's performance on the specialized task.

    Args:
        guided: whether the skill provides clear guidance.

    Returns:
        A dict: ``{"guided", "reason"}``.
    """
    if guided:
        return {"guided": True,
                "reason": "skill provides clear guidance; the agent's performance improves"}
    return {"guided": False,
            "reason": "skill provides no clear guidance; the agent's performance does not improve"}


def asset_decision(has_assets: bool) -> Dict[str, object]:
    """Decide the Anthropic skill asset decision.

    Mirrors Anthropic's skills: a skill bundles the scripts and
    supporting assets it needs, keeping it self-contained.

    Args:
        has_assets: whether the skill bundles its supporting assets.

    Returns:
        A dict: ``{"assets", "reason"}``.
    """
    if has_assets:
        return {"assets": True,
                "reason": "skill bundles its supporting assets; it is self-contained"}
    return {"assets": False,
            "reason": "skill bundles no supporting assets; it depends on external files"}


def stop_check_decision(checks: bool) -> Dict[str, object]:
    """Decide the Anthropic Skills stop-check decision.

    Mirrors Anthropic Skills' pattern: a skill recommends stopping and
    checking before finishing a reply, so the skill is consulted before
    the response is finalized.

    Args:
        checks: whether the skill recommends stopping and checking.

    Returns:
        A dict: ``{"checked", "reason"}``.
    """
    if checks:
        return {"checked": True,
                "reason": "skill recommends stopping and checking; it is consulted before finishing"}
    return {"checked": False,
            "reason": "skill does not recommend stopping and checking; it is not consulted first"}


def trigger_phrase_decision(has_triggers: bool) -> Dict[str, object]:
    """Decide the Anthropic Skills trigger-phrase decision.

    Mirrors Anthropic Skills' sample skills: a skill lists explicit
    trigger phrases (for example "how do I", "getting started with")
    that activate it.

    Args:
        has_triggers: whether the skill has explicit trigger phrases.

    Returns:
        A dict: ``{"triggers", "reason"}``.
    """
    if has_triggers:
        return {"triggers": True,
                "reason": "skill has explicit trigger phrases; it activates on matching input"}
    return {"triggers": False,
            "reason": "skill has no explicit trigger phrases; activation is implicit"}


def when_not_use_decision(scoped: bool) -> Dict[str, object]:
    """Decide the Anthropic Skills when-not-use decision.

    Mirrors Anthropic Skills' sample skills: a skill scopes its use,
    specifying when to use it and when not to (for example, use it when
    the user is learning a feature, not otherwise).

    Args:
        scoped: whether the skill scopes when to use and not to use it.

    Returns:
        A dict: ``{"scoped", "reason"}``.
    """
    if scoped:
        return {"scoped": True,
                "reason": "skill scopes when to use and not to use it; its applicability is bounded"}
    return {"scoped": False,
            "reason": "skill does not scope when to use it; its applicability is unbounded"}


def frontmatter_metadata_decision(has_frontmatter: bool) -> Dict[str, object]:
    """Decide the Anthropic Skills frontmatter-metadata decision.

    Mirrors Anthropic Skills' spec: a skill's SKILL.md frontmatter
    carries its name and description, the metadata that gates loading.

    Args:
        has_frontmatter: whether the skill has frontmatter metadata.

    Returns:
        A dict: ``{"frontmatter", "reason"}``.
    """
    if has_frontmatter:
        return {"frontmatter": True,
                "reason": "frontmatter metadata present; name and description gate loading"}
    return {"frontmatter": False,
            "reason": "no frontmatter metadata; the skill's loading metadata is missing"}


def dynamic_discovery_decision(dynamic: bool) -> Dict[str, object]:
    """Decide the Anthropic Skills dynamic-discovery decision.

    Mirrors Anthropic Skills' dynamic loading: skills are discovered
    and loaded dynamically rather than being baked into the agent.

    Args:
        dynamic: whether skills are discovered and loaded dynamically.

    Returns:
        A dict: ``{"dynamic", "reason"}``.
    """
    if dynamic:
        return {"dynamic": True,
                "reason": "skills discovered and loaded dynamically; they are not baked in"}
    return {"dynamic": False,
            "reason": "skills not loaded dynamically; they are fixed in the agent"}


def procedural_knowledge_decision(procedural: bool) -> Dict[str, object]:
    """Decide the Anthropic Skills procedural-knowledge decision.

    Mirrors Anthropic Skills' purpose: a skill packages procedural
    knowledge and context into instructions an agent follows.

    Args:
        procedural: whether the skill packages procedural knowledge.

    Returns:
        A dict: ``{"procedural", "reason"}``.
    """
    if procedural:
        return {"procedural": True,
                "reason": "skill packages procedural knowledge; it is instructions to follow"}
    return {"procedural": False,
            "reason": "skill does not package procedural knowledge; it is not procedural"}


def content_kind_decision(kind: str) -> Dict[str, object]:
    """Decide the content_kind_decision decision.

Mirrors the Anthropic skill sample: Academy content is courses,
tutorials or use cases.

    Args:
        kind: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "course": "Courses are structured multi-lesson learning paths",
        "tutorial": "Tutorials are short guides to a single feature",
        "use_case": "Use cases are worked examples with a prompt to try",
    }
    key = kind.strip().lower()
    return {"kind": key,
            "reason": choices.get(key, "unrecognised content kind; no recommendation")}



def strong_match_decision(strong: bool) -> Dict[str, object]:
    """Decide the strong_match_decision decision.

Mirrors the Anthropic skill sample: a recommendation is made only on a
strong intent match.

    Args:
        strong: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if strong:
        return {"strong": True,
                "reason": "recommend only on a strong intent match"}
    return {"strong": False,
            "reason": "weak or tangential match; no recommendation made"}



def silence_decision(silent: bool) -> Dict[str, object]:
    """Decide the silence_decision decision.

Mirrors the Anthropic skill sample: silence is better than a weak
recommendation.

    Args:
        silent: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if silent:
        return {"silent": True,
                "reason": "silence is better than a weak recommendation"}
    return {"silent": False,
            "reason": "a grounded recommendation is made instead of silence"}


def answer_first_decision(answered: bool) -> Dict[str, object]:
    """Decide the answer_first_decision decision.

Mirrors the Anthropic skill sample: the question is answered first,
with any suggestion as a supplement.

    Args:
        answered: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if answered:
        return {"answered": True,
                "reason": "the question is answered first; suggestion is a supplement"}
    return {"answered": False,
            "reason": "suggestion leads; the direct answer is not given first"}



def brief_suggestion_decision(brief: bool) -> Dict[str, object]:
    """Decide the brief_suggestion_decision decision.

Mirrors the Anthropic skill sample: the suggestion is kept brief and
natural.

    Args:
        brief: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if brief:
        return {"brief": True,
                "reason": "the suggestion is kept brief and natural"}
    return {"brief": False,
            "reason": "the suggestion is verbose, not brief"}



def resource_library_decision(grounded: bool) -> Dict[str, object]:
    """Decide the resource_library_decision decision.

Mirrors the Anthropic skill sample: only resources from the fetched
catalog or resources library are shared.

    Args:
        grounded: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if grounded:
        return {"grounded": True,
                "reason": "only resources from the fetched catalog or library are shared"}
    return {"grounded": False,
            "reason": "a resource is shared outside the fetched catalog or library"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class AnthropicSkillsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_anthropic_skills_code(text: str) -> AnthropicSkillsReview:
    """Review an Anthropic Skills concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return AnthropicSkillsReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: AnthropicSkillsReview) -> str:
    """Render an AnthropicSkillsReview as a short deterministic report."""
    lines = [f"Anthropic Skills review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
