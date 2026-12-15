"""Cursor plugins patterns core (S805).

Deterministic, stdlib-only model of cursor/plugins — the official Cursor
plugin marketplace: a collection of standalone agent plugins (scaffolding,
code review, agent compatibility, CLI design, parallel orchestration,
advisor consultation, thermo-nuclear review) each with a
``.cursor-plugin/plugin.json`` manifest and a composable skill/agent/rule
structure. The adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, review, and executable
distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (manifest_invalid, scope_unfocused, compatibility_unweighted,
  cli_interactive_block, orchestrate_crosstalk, review_rubber_stamp);
* the scaffold, submission-review, compatibility-scoring, CLI-design,
  orchestrate role, advisor-consult and thermo-nuclear-review distillations
  below;
* ``PluginsReview`` / ``review_plugins_code(text)`` -> a deterministic
  review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/plugins/``): README.md,
create-plugin/skills/create-plugin-scaffold/SKILL.md,
create-plugin/skills/review-plugin-submission/SKILL.md,
agent-compatibility/skills/check-agent-compatibility/SKILL.md,
cli-for-agent/skills/cli-for-agents/SKILL.md,
orchestrate/skills/orchestrate/SKILL.md, advisor/skills/advisor/SKILL.md,
thermos/skills/thermo-nuclear-code-quality-review/SKILL.md.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCAFFOLD", "AREA_REVIEW", "AREA_COMPAT", "AREA_CLI",
    "AREA_ORCH", "AREA_ADVISOR", "AREA_THERMOS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "PLUGIN_COMPONENTS", "ORCH_ROLES",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "plugin_name_decision", "scaffold_decision", "marketplace_entry_decision",
    "plugin_scope_decision",
    "submission_review_decision",
    "compatibility_workflow_decision", "compatibility_score_decision",
    "cli_noninteractive_decision", "cli_help_decision",
    "orchestrate_role_decision", "orchestrate_handoff_decision",
    "advisor_consult_decision",
    "thermos_review_decision", "file_size_guard_decision",
    "PluginsReview", "review_plugins_code", "format_review",
]

AREA_SCAFFOLD = "scaffold"
AREA_REVIEW = "review"
AREA_COMPAT = "compatibility"
AREA_CLI = "cli"
AREA_ORCH = "orchestrate"
AREA_ADVISOR = "advisor"
AREA_THERMOS = "thermos"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCAFFOLD: "Scaffold: creating a plugin directory, manifest and component set with valid frontmatter",
    AREA_REVIEW: "Review: auditing a plugin for marketplace readiness before submission",
    AREA_COMPAT: "Compatibility: the weighted scanner + behavioral score that measures how agent-friendly a repo is",
    AREA_CLI: "CLI: designing CLIs that coding agents can run reliably (flags, help, pipelines, errors)",
    AREA_ORCH: "Orchestrate: fanning a goal out across parallel cloud agents with structured handoffs",
    AREA_ADVISOR: "Advisor: consulting a stronger model at key checkpoints without it editing files",
    AREA_THERMOS: "Thermos: an extremely strict maintainability review for abstraction and file-size health",
}

IDIOMS: Dict[str, str] = {
    AREA_SCAFFOLD: "Scaffold one focused plugin with a valid manifest, relative component paths and valid frontmatter.",
    AREA_REVIEW: "Audit the manifest, component metadata, discovery paths and docs before submission.",
    AREA_COMPAT: "Weight the deterministic scanner 0.7 and the behavioral workflow score 0.3, and report one score.",
    AREA_CLI: "Make every input a flag, put examples in --help, and fail fast with actionable errors.",
    AREA_ORCH: "Keep planners, workers and verifiers isolated, propagating handoffs upward with no sibling crosstalk.",
    AREA_ADVISOR: "Consult the advisor at checkpoints only; the main model still makes the final call.",
    AREA_THERMOS: "Push for structural simplification and code judo, and flag files crossing the size threshold.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "manifest_invalid": {
        "description": "A plugin manifest is missing or malformed, so the plugin cannot be discovered or submitted",
        "affirm": r"manifest missing or malformed|plugin.json invalid|manifest does not parse",
        "guard": r"manifest valid|plugin.json parses|manifest exists and is well formed",
    },
    "scope_unfocused": {
        "description": "A plugin covers more than one use case, so it does not belong as a single plugin",
        "affirm": r"plugin (covers|covering) more than one use case|plugin scope is unfocused|plugin bundles unrelated scope",
        "guard": r"plugin focused on one use case|plugin scope is clear and focused|single focused plugin",
    },
    "compatibility_unweighted": {
        "description": "The agent-compatibility score is computed without the 0.7/0.3 weighting, so it misstates readiness",
        "affirm": r"compatibility score computed without weighting|score not weighted by scanner and workflow|unweighted compatibility score",
        "guard": r"score weighted 0.7 scanner 0.3 workflow|weighted compatibility score|weighted by deterministic and behavioral",
    },
    "cli_interactive_block": {
        "description": "A CLI requires interactive prompts before flags, blocking agents that run headlessly",
        "affirm": r"cli (requires|requiring) interactive prompts before flags|cli blocks headless agents|arrow-key prompt before a flag",
        "guard": r"every input is a flag|flags first, interactive fallback|non-interactive by default",
    },
    "orchestrate_crosstalk": {
        "description": "Orchestrate workers communicate across siblings instead of through structured handoffs",
        "affirm": r"workers communicate across siblings|cross-talk between sibling agents|shared state between planner levels",
        "guard": r"workers isolated with handoffs|propagation not synchronization|no cross-talk between siblings",
    },
    "review_rubber_stamp": {
        "description": "A thermo-nuclear review rubber-stamps working code without pushing structural simplification",
        "affirm": r"review (that |)rubber stamps working code|review accepts without structural simplification|review skips code judo",
        "guard": r"review pushes structural simplification|code judo pursued|ambitious structural review",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

PLUGIN_COMPONENTS = ("rules", "skills", "agents", "commands", "hooks", "mcpServers")
ORCH_ROLES = ("dispatcher", "planner", "subplanner", "worker", "verifier")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_THERMOS, ("thermo", "thermos", "thermo-nuclear", "code judo", "file size", "spaghetti", "maintainability")),
    (AREA_ADVISOR, ("advisor", "consult", "second opinion", "stronger model", "checkpoint")),
    (AREA_ORCH, ("orchestrate", "orchestration", "planner", "worker", "verifier", "handoff", "parallel cloud")),
    (AREA_CLI, ("cli", "flag", "--help", "non-interactive", "pipeline", "stdin", "dry-run", "idempotency")),
    (AREA_COMPAT, ("compatibility", "scanner score", "startup", "validation loop", "docs reliability", "agent compatibility")),
    (AREA_REVIEW, ("review", "submission", "marketplace readiness", "audit a plugin", "checklist")),
    (AREA_SCAFFOLD, ("scaffold", "manifest", "plugin.json", "component", "frontmatter", "marketplace.json", "kebab-case")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Cursor plugins pattern area, most-specific first.

    Defaults to ``scaffold`` — the plugin-creation foundation — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_SCAFFOLD


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SCAFFOLD])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def plugin_name_decision(name: str) -> Dict[str, object]:
    """Decide the Cursor plugins plugin-name decision.

    Mirrors create-plugin-scaffold: a plugin name must be lowercase
    kebab-case, starting and ending with an alphanumeric character.

    Args:
        name: the proposed plugin name.

    Returns:
        A dict: ``{"valid", "reason"}``.
    """
    key = str(name or "").strip().lower()
    if re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key):
        return {"valid": True,
                "reason": "plugin name is valid lowercase kebab-case, starting and ending alphanumeric"}
    return {"valid": False,
            "reason": "plugin name is not lowercase kebab-case or does not start/end alphanumeric"}


def scaffold_decision(components) -> Dict[str, object]:
    """Decide the Cursor plugins scaffold decision.

    Mirrors create-plugin-scaffold: a scaffold declares a component set
    (rules, skills, agents, commands, hooks, mcpServers) and creates each
    with valid frontmatter and relative discovery paths.

    Args:
        components: the list of components to scaffold.

    Returns:
        A dict: ``{"components", "reason"}``.
    """
    comps = tuple(components or [])
    valid = [c for c in comps if c in PLUGIN_COMPONENTS]
    return {"components": list(comps),
            "reason": ("scaffold creates a valid component set with frontmatter and relative paths"
                       if valid else "no recognized components declared for the scaffold")}


def marketplace_entry_decision(registered: bool) -> Dict[str, object]:
    """Decide the Cursor plugins marketplace-entry decision.

    Mirrors create-plugin-scaffold: in a multi-plugin marketplace repo the
    plugin is registered in ``.cursor-plugin/marketplace.json`` with name,
    source and optional metadata so it is discoverable.

    Args:
        registered: whether the marketplace entry exists.

    Returns:
        A dict: ``{"registered", "reason"}``.
    """
    if registered:
        return {"registered": True,
                "reason": "plugin registered in marketplace.json with name, source and metadata"}
    return {"registered": False,
            "reason": "no marketplace.json entry; the plugin is not discoverable in a multi-plugin repo"}


def plugin_scope_decision(focused: bool) -> Dict[str, object]:
    """Decide the Cursor plugins plugin-scope decision.

    Mirrors create-plugin-scaffold's guardrail: a plugin stays focused on
    one use case, with concise actionable skill and rule text.

    Args:
        focused: whether the plugin is focused on a single use case.

    Returns:
        A dict: ``{"focused", "reason"}``.
    """
    if focused:
        return {"focused": True,
                "reason": "plugin focused on one use case with concise actionable skill/rule text"}
    return {"focused": False,
            "reason": "plugin spans more than one use case; it should be split into separate plugins"}


def submission_review_decision(passes: bool) -> Dict[str, object]:
    """Decide the Cursor plugins submission-review decision.

    Mirrors review-plugin-submission: a plugin is audited for manifest
    validity, component discoverability, component metadata, repository
    integration and documentation quality before submission.

    Args:
        passes: whether the submission passes the review checklist.

    Returns:
        A dict: ``{"passes", "reason"}``.
    """
    if passes:
        return {"passes": True,
                "reason": "submission passes the manifest, component, integration and docs review checklist"}
    return {"passes": False,
            "reason": "submission fails one or more review checks; fix the prioritized list before submitting"}


def compatibility_workflow_decision(startup: int, validation: int, docs: int) -> Dict[str, object]:
    """Decide the Cursor plugins compatibility-workflow decision.

    Mirrors check-agent-compatibility: the internal workflow score is the
    rounded average of the Startup Compatibility, Validation Loop and Docs
    Reliability scores.

    Args:
        startup: startup compatibility score.
        validation: validation-loop score.
        docs: docs-reliability score.

    Returns:
        A dict: ``{"workflow_score", "reason"}``.
    """
    workflow = round((startup + validation + docs) / 3)
    return {"workflow_score": workflow,
            "reason": "workflow score is the rounded average of startup, validation-loop and docs-reliability scores"}


def compatibility_score_decision(deterministic: int, workflow: int) -> Dict[str, object]:
    """Decide the Cursor plugins compatibility-score decision.

    Mirrors check-agent-compatibility: the Agent Compatibility Score is
    ``round((deterministic * 0.7) + (workflow * 0.3))``, weighted toward
    the deterministic scanner.

    Args:
        deterministic: the deterministic scanner score.
        workflow: the behavioral workflow score.

    Returns:
        A dict: ``{"score", "reason"}``.
    """
    score = round((deterministic * 0.7) + (workflow * 0.3))
    return {"score": score,
            "reason": "agent compatibility score weights the deterministic scanner 0.7 and the workflow score 0.3"}


def cli_noninteractive_decision(flags_only: bool) -> Dict[str, object]:
    """Decide the Cursor plugins CLI non-interactive decision.

    Mirrors cli-for-agents: every input should be expressible as a flag or
    flag value; interactive mode is the fallback, never the first resort,
    so agents can run the CLI headlessly.

    Args:
        flags_only: whether all inputs are flags with no required prompts.

    Returns:
        A dict: ``{"noninteractive", "reason"}``.
    """
    if flags_only:
        return {"noninteractive": True,
                "reason": "every input is a flag; interactive mode is only a fallback, so agents run headless"}
    return {"noninteractive": False,
            "reason": "the CLI prompts interactively before flags; agents running headless are blocked"}


def cli_help_decision(has_examples: bool) -> Dict[str, object]:
    """Decide the Cursor plugins CLI help decision.

    Mirrors cli-for-agents: every subcommand owns its ``--help`` and every
    ``--help`` includes Examples with real invocations, because examples
    do more than prose for agent pattern-matching.

    Args:
        has_examples: whether the help includes copy-pasteable examples.

    Returns:
        A dict: ``{"helpful", "reason"}``.
    """
    if has_examples:
        return {"helpful": True,
                "reason": "--help includes Examples with real invocations, which agents pattern-match on"}
    return {"helpful": False,
            "reason": "--help lacks Examples; agents cannot copy-paste a correct invocation"}


def orchestrate_role_decision(role: str) -> Dict[str, object]:
    """Decide the Cursor plugins orchestrate-role decision.

    Mirrors orchestrate: the tree has a dispatcher, a (root or sub) planner
    that owns a scope and publishes tasks, a worker that runs one task
    isolated, and a verifier that judges acceptance criteria.

    Args:
        role: the orchestrate role.

    Returns:
        A dict: ``{"role", "reason"}``.
    """
    choices = {
        "dispatcher": "dispatcher: kicks off the cloud root planner and returns its URL; one-shot, not the planner",
        "planner": "planner: owns a scope, publishes tasks, reads handoffs, decides what comes next",
        "subplanner": "subplanner: a recursive planner that fully owns one slice of the parent's scope",
        "worker": "worker: runs one concrete task isolated, one handoff when done",
        "verifier": "verifier: judges one target's acceptance criteria and returns a verdict handoff",
    }
    key = str(role or "").strip().lower()
    return {"role": key,
            "reason": choices.get(key, "unrecognised role; use dispatcher, planner, subplanner, worker or verifier")}


def orchestrate_handoff_decision(propagation: bool) -> Dict[str, object]:
    """Decide the Cursor plugins orchestrate-handoff decision.

    Mirrors orchestrate's core principle: propagation, not synchronization —
    no cross-talk between siblings, no shared state between levels, each
    level sees only its children's handoffs, so the tree self-converges.

    Args:
        propagation: whether handoffs propagate upward with no sibling crosstalk.

    Returns:
        A dict: ``{"converging", "reason"}``.
    """
    if propagation:
        return {"converging": True,
                "reason": "handoffs propagate upward with no sibling crosstalk; the tree self-converges"}
    return {"converging": False,
            "reason": "siblings share state or cross-talk; coordination drifts instead of converging"}


def advisor_consult_decision(enabled: bool, checkpoint: str) -> Dict[str, object]:
    """Decide the Cursor plugins advisor-consult decision.

    Mirrors advisor: advisor mode is enabled explicitly (never on its own),
    and the stronger model is consulted at key checkpoints — before major
    decisions, when stuck, and before declaring done — but never edits
    files; the main model makes the final call.

    Args:
        enabled: whether advisor mode is enabled.
        checkpoint: the checkpoint being consulted.

    Returns:
        A dict: ``{"consulted", "reason"}``.
    """
    if not enabled:
        return {"consulted": False,
                "reason": "advisor mode is off; no stronger-model consult at the checkpoint"}
    return {"consulted": True,
            "reason": f"advisor consulted at the {checkpoint} checkpoint; it advises, the main model decides"}


def thermos_review_decision(ambitious: bool) -> Dict[str, object]:
    """Decide the Cursor plugins thermo-nuclear-review decision.

    Mirrors thermo-nuclear-code-quality-review: the review must be
    ambitious about structural simplification, pursuing "code judo" moves
    that delete complexity rather than rearrange it, not merely flag local
    cleanups.

    Args:
        ambitious: whether the review pursues structural simplification.

    Returns:
        A dict: ``{"ambitious", "reason"}``.
    """
    if ambitious:
        return {"ambitious": True,
                "reason": "review pursues structural simplification and code judo over local cleanup"}
    return {"ambitious": False,
            "reason": "review stops at local cleanup; it does not push for structural simplification"}


def file_size_guard_decision(lines: int) -> Dict[str, object]:
    """Decide the Cursor plugins file-size-guard decision.

    Mirrors thermo-nuclear-code-quality-review: a PR must not push a file
    from under 1000 lines to over 1000 lines without a very strong reason;
    crossing the threshold is a strong code-quality smell by default.

    Args:
        lines: the file's line count.

    Returns:
        A dict: ``{"guarded", "reason"}``.
    """
    if lines > 1000:
        return {"guarded": False,
                "reason": f"file at {lines} lines crosses the 1000-line threshold; flag decomposition unless justified"}
    return {"guarded": True,
            "reason": f"file at {lines} lines is within the 1000-line threshold"}


def component_frontmatter_decision(component: str) -> Dict[str, object]:
    """Decide the Cursor plugins component-frontmatter decision.

    Mirrors create-plugin-scaffold: each component type carries specific
    frontmatter — Rules as .mdc with description/alwaysApply/globs, Skills
    with name/description, Agents with name/description, Commands with
    name/description.

    Args:
        component: the component type.

    Returns:
        A dict: ``{"component", "reason"}``.
    """
    choices = {
        "rules": "rules: .mdc with description, alwaysApply and optional globs",
        "skills": "skills: skills/<name>/SKILL.md with name and description",
        "agents": "agents: agents/*.md with name and description",
        "commands": "commands: commands/*.(md|txt) with name and description",
        "hooks": "hooks: hooks/hooks.json",
        "mcp": "mcpServers: mcp.json or mcpServers override",
    }
    key = str(component or "").strip().lower()
    return {"component": key,
            "reason": choices.get(key, "unrecognised component; each carries its own valid frontmatter")}

def cli_actionable_error_decision(actionable: bool) -> Dict[str, object]:
    """Decide the Cursor plugins CLI-actionable-error decision.

    Mirrors cli-for-agents: on missing required flags, exit immediately with
    a clear message and a correct example invocation, not a hang; errors
    must be fast and actionable.

    Args:
        actionable: whether errors exit fast with a correct example.

    Returns:
        A dict: ``{"actionable", "reason"}``.
    """
    if actionable:
        return {"actionable": True,
                "reason": "errors exit fast with a clear message and a correct example invocation, not a hang"}
    return {"actionable": False,
            "reason": "errors hang or lack a correct example; agents cannot recover headlessly"}

def orchestrate_node_decision(node: str) -> Dict[str, object]:
    """Decide the Cursor plugins orchestrate-node decision.

    Mirrors orchestrate: the tree is made of node types — Planner (runs
    the loop, entire goal), Subplanner (recursive, one slice), Worker
    isolated one task, Verifier one acceptance criteria, Git the shared
    medium of branches and handoffs.

    Args:
        node: the orchestrate node type.

    Returns:
        A dict: ``{"node", "reason"}``.
    """
    choices = {
        "planner": "planner: runs the loop over the entire user goal, outputs a user-facing message plus optional PR",
        "subplanner": "subplanner: a recursive planner owning one slice of the parent's scope",
        "worker": "worker: isolated, one concrete task, one handoff when done",
        "verifier": "verifier: judges one target's acceptance criteria, returns a verdict handoff",
        "git": "git: the shared medium of branches (code) and handoffs (meaning)",
    }
    key = str(node or "").strip().lower()
    return {"node": key,
            "reason": choices.get(key, "unrecognised node; use planner, subplanner, worker, verifier or git")}

def path_safety_decision(safe: bool) -> Dict[str, object]:
    """Decide the Cursor plugins path-safety decision.

    Mirrors create-plugin-scaffold: all manifest paths must be relative,
    valid, and do not use absolute paths or parent traversal, and the
    plugin is saved under ``~/.cursor/plugins/local/`` unless the user
    specifies otherwise.

    Args:
        safe: whether all paths are relative and traversal-free.

    Returns:
        A dict: ``{"safe", "reason"}``.
    """
    if safe:
        return {"safe": True,
                "reason": "all manifest paths are relative and valid, with no absolute paths or parent traversal"}
    return {"safe": False,
            "reason": "a manifest path is absolute or uses parent traversal; the plugin is not safe to install"}

def compat_subagent_decision(per_task: bool) -> Dict[str, object]:
    """Decide the Cursor plugins compatibility-subagent decision.

    Mirrors check-agent-compatibility: use one subagent per task and do
    not collapse the startup, validation and docs checks into one agent
    prompt, so each check is independent and parallel.

    Args:
        per_task: whether one subagent is used per compatibility check.

    Returns:
        A dict: ``{"per_task", "reason"}``.
    """
    if per_task:
        return {"per_task": True,
                "reason": "one subagent per compatibility check; the checks are not collapsed into one prompt"}
    return {"per_task": False,
            "reason": "compatibility checks collapsed into one agent prompt; the checks are not independent"}

def advisor_model_resolution_decision(resolved: bool) -> Dict[str, object]:
    """Decide the Cursor plugins advisor-model-resolution decision.

    Mirrors advisor: the model request is resolved against subagent slugs
    — an exact slug is used as-is, a family/version name resolves to that
    family's latest model at its highest reasoning tier, and no match
    names close options and keeps the current model without blocking the
    consult.

    Args:
        resolved: whether the model request resolved to a usable slug.

    Returns:
        A dict: ``{"resolved", "reason"}``.
    """
    if resolved:
        return {"resolved": True,
                "reason": "model request resolved to a subagent slug (exact, or family latest at highest tier)"}
    return {"resolved": False,
            "reason": "model request had no match; close options named and the current model kept, without blocking the consult"}

# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class PluginsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_plugins_code(text: str) -> PluginsReview:
    """Review a Cursor plugins concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return PluginsReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: PluginsReview) -> str:
    """Render a PluginsReview as a short deterministic report."""
    lines = [f"Cursor plugins review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
