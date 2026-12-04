"""CLI-Anything patterns core (S805).

Deterministic, stdlib-only model of HKUDS/CLI-Anything — the framework that
makes any software agent-native by building a stateful CLI harness around
its backend engine: a standard SOP (analyze the codebase, design the CLI
architecture, implement the data layer, wrap the real backend, add session
management and a unified REPL), with a JSON+human output contract, session
file locking, auto-save/dry-run, a producer/consumer preview protocol and
SKILL.md generation. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, review, and
executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (harness_skips_backend, session_unlocked, dry_run_missing,
  preview_role_confused, skill_metadata_missing, mutate_before_probe);
* the harness-SOP, interaction-model, state-model, backend-integration,
  session-lock, dry-run, preview-role, preview-layer, skill-frontmatter,
  probe-before-mutate and validation distillations below;
* ``CliAnythingReview`` / ``review_cli_anything_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/CLI-Anything/``): README.md,
cli-anything-plugin/HARNESS.md, QUICKSTART.md, guides/preview-methodology.md,
guides/session-locking.md, guides/skill-generation.md,
guides/auto-save-dry-run.md, blender/agent-harness/BLENDER.md,
blender/agent-harness/cli_anything/blender/skills/SKILL.md.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SOP", "AREA_ARCH", "AREA_SESSION", "AREA_PREVIEW", "AREA_SKILL", "AREA_COMMANDS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "INTERACTION_MODELS", "PREVIEW_LAYERS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "backend_engine_decision", "interaction_model_decision", "command_group_decision",
    "state_model_decision", "output_format_decision", "backend_integration_decision",
    "session_lock_decision", "dry_run_decision", "preview_role_decision",
    "preview_layer_decision", "skill_frontmatter_decision", "probe_before_mutate_decision",
    "harness_validation_decision",
    "CliAnythingReview", "review_cli_anything_code", "format_review",
]

AREA_SOP = "sop"
AREA_ARCH = "architecture"
AREA_SESSION = "session"
AREA_PREVIEW = "preview"
AREA_SKILL = "skill"
AREA_COMMANDS = "commands"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOP: "SOP: the three-phase harness procedure that turns a GUI app into an agent-usable CLI",
    AREA_ARCH: "Architecture: interaction model, command groups, state model and output format design",
    AREA_SESSION: "Session: state persistence, session file locking, auto-save and dry-run",
    AREA_PREVIEW: "Preview: the producer/consumer protocol and the bundle/session/trajectory layer model",
    AREA_SKILL: "Skill: SKILL.md generation and frontmatter for agent discovery",
    AREA_COMMANDS: "Commands: the cli-anything plugin command surface (build, list, test, refine, validate)",
}

IDIOMS: Dict[str, str] = {
    AREA_SOP: "Analyze the backend engine, map GUI actions to API calls, then implement the data layer before the backend.",
    AREA_ARCH: "Design a stateful REPL plus subcommand CLI, with JSON+human output and a serialized state model.",
    AREA_SESSION: "Persist state with exclusive file locking, auto-save one-shot mutations, and gate saves with --dry-run.",
    AREA_PREVIEW: "Separate preview production from consumption, and model history as bundle, session and trajectory layers.",
    AREA_SKILL: "Generate a SKILL.md with name/description frontmatter so agents can discover and invoke the CLI.",
    AREA_COMMANDS: "Drive the harness through the cli-anything commands: build, list, test, refine and validate.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "harness_skips_backend": {
        "description": "A harness reimplements the app's logic instead of wrapping the real backend, so it drifts from the software",
        "affirm": r"harness reimplements the backend|harness skips the real backend|logic duplicated instead of wrapping the backend",
        "guard": r"harness wraps the real backend|backend module wraps the real software|real backend integration",
    },
    "session_unlocked": {
        "description": "A session JSON save uses bare open/json.dump without exclusive locking, so concurrent writes corrupt it",
        "affirm": r"session save without file locking|bare open w and json.dump|concurrent writes corrupt the session",
        "guard": r"session save with exclusive locking|locked save json|r+ lock then truncate",
    },
    "dry_run_missing": {
        "description": "A one-shot mutation mutates state but never auto-saves, silently losing changes on exit",
        "affirm": r"mutation never auto-saves|changes silently lost on exit|no dry-run to suppress the save",
        "guard": r"auto-save after mutation|dry-run suppresses the save|auto-save with dry-run gate",
    },
    "preview_role_confused": {
        "description": "Preview production and consumption are not separated, so the consumer renders artifacts it should only inspect",
        "affirm": r"preview consumer renders artifacts|preview roles not separated|consumer synthesizes preview artifacts",
        "guard": r"preview roles separated|producer publishes, consumer inspects|producer and consumer distinct",
    },
    "skill_metadata_missing": {
        "description": "A generated SKILL.md lacks name/description frontmatter, so agents cannot discover or trigger it",
        "affirm": r"skill file (lacks|lacking) frontmatter|skill metadata missing|no name or description in the skill",
        "guard": r"skill has name and description frontmatter|frontmatter present on the skill|valid skill frontmatter",
    },
    "mutate_before_probe": {
        "description": "A harness mutates before offering probe/info commands, so agents modify state they have not inspected",
        "affirm": r"harness (mutates|mutating) before probe commands|mutate before inspect|no probe commands before mutation",
        "guard": r"probe and info commands before mutation|probe before mutating|inspect before modify",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

INTERACTION_MODELS = ("stateful_repl", "subcommand", "both")
PREVIEW_LAYERS = ("bundle", "session", "trajectory")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_PREVIEW, ("preview", "bundle", "trajectory", "producer", "consumer", "inspect", "live preview")),
    (AREA_SKILL, ("skill", "skill.md", "frontmatter", "skill generation", "discoverable")),
    (AREA_SESSION, ("session", "locking", "auto-save", "dry-run", "undo", "redo", "persist", "session file")),
    (AREA_COMMANDS, ("cli-anything", "build", "list", "test", "refine", "validate", "repl", "plugin command")),
    (AREA_ARCH, ("interaction model", "command group", "state model", "output format", "json", "architecture", "repl")),
    (AREA_SOP, ("sop", "backend engine", "codebase analysis", "gui action", "data layer", "harness procedure")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a CLI-Anything pattern area, most-specific first.

    Defaults to ``sop`` — the harness procedure everything is built on —
    when no keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_SOP


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SOP])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def backend_engine_decision(identified: bool) -> Dict[str, object]:
    """Decide the CLI-Anything backend-engine decision.

    Mirrors CLI-Anything's Phase 1 SOP: a harness must first identify the
    app's backend engine (the core library/framework behind the GUI), map
    GUI actions to API calls, and catalog the data model and command/undo
    system before designing the CLI.

    Args:
        identified: whether the backend engine was identified.

    Returns:
        A dict: ``{"identified", "reason"}``.
    """
    if identified:
        return {"identified": True,
                "reason": "backend engine identified, GUI actions mapped to API calls and data model catalogued"}
    return {"identified": False,
            "reason": "no backend engine identified; the harness cannot wrap the real software"}


def interaction_model_decision(model: str) -> Dict[str, object]:
    """Decide the CLI-Anything interaction-model decision.

    Mirrors CLI-Anything's Phase 2: the interaction model is a stateful
    REPL for interactive sessions, a subcommand CLI for one-shot scripting,
    or both (recommended) so the CLI works in both modes.

    Args:
        model: the interaction model.

    Returns:
        A dict: ``{"model", "reason"}``.
    """
    choices = {
        "stateful_repl": "stateful REPL for interactive sessions that maintain context",
        "subcommand": "subcommand CLI for one-shot operations in scripts and pipelines",
        "both": "both a stateful REPL and a subcommand CLI (recommended)",
    }
    key = str(model or "").strip().lower()
    return {"model": key,
            "reason": choices.get(key, "unrecognised interaction model; use stateful_repl, subcommand or both")}


def command_group_decision(group: str) -> Dict[str, object]:
    """Decide the CLI-Anything command-group decision.

    Mirrors CLI-Anything's command-group design: groups match the app's
    logical domains — project management, core operations, import/export,
    configuration and session/state management.

    Args:
        group: the command group.

    Returns:
        A dict: ``{"group", "reason"}``.
    """
    choices = {
        "project": "project management: new, open, save, close",
        "core": "core operations: the app's primary purpose",
        "io": "import/export: file I/O and format conversion",
        "config": "configuration: settings, preferences, profiles",
        "session": "session/state management: undo, redo, history, status",
    }
    key = str(group or "").strip().lower()
    return {"group": key,
            "reason": choices.get(key, "unrecognised command group; map it to the app's logical domains")}


def state_model_decision(persist: bool) -> Dict[str, object]:
    """Decide the CLI-Anything state-model decision.

    Mirrors CLI-Anything's state-model design: state that must persist
    between commands is stored in-memory for the REPL or in a serialized
    JSON session file for the CLI.

    Args:
        persist: whether state is persisted between commands.

    Returns:
        A dict: ``{"persisted", "reason"}``.
    """
    if persist:
        return {"persisted": True,
                "reason": "state persists between commands via in-memory or serialized JSON session files"}
    return {"persisted": False,
            "reason": "state is not persisted between commands; context is lost across invocations"}


def output_format_decision(machine: bool) -> Dict[str, object]:
    """Decide the CLI-Anything output-format decision.

    Mirrors CLI-Anything's output planning: output is human-readable for
    interactive use and machine-readable JSON for agent consumption,
    controlled by a ``--json`` flag.

    Args:
        machine: whether machine-readable JSON output is available.

    Returns:
        A dict: ``{"machine_readable", "reason"}``.
    """
    if machine:
        return {"machine_readable": True,
                "reason": "JSON output available via --json for agent consumption alongside human output"}
    return {"machine_readable": False,
            "reason": "only human-readable output; agents cannot consume structured results"}


def backend_integration_decision(wrapped: bool) -> Dict[str, object]:
    """Decide the CLI-Anything backend-integration decision.

    Mirrors CLI-Anything's Phase 3: a ``utils/<software>_backend.py``
    module wraps the real software's CLI, finding the executable and
    invoking it with proper arguments, raising clear install instructions
    if it is not found.

    Args:
        wrapped: whether the real backend is wrapped.

    Returns:
        A dict: ``{"wrapped", "reason"}``.
    """
    if wrapped:
        return {"wrapped": True,
                "reason": "real backend wrapped in utils/<software>_backend.py with executable discovery and clear errors"}
    return {"wrapped": False,
            "reason": "no backend wrapper; the harness reimplements logic instead of the real software"}


def session_lock_decision(locked: bool) -> Dict[str, object]:
    """Decide the CLI-Anything session-lock decision.

    Mirrors CLI-Anything's session-locking guide: session JSON saves use
    exclusive file locking (open ``r+``, lock, truncate inside the lock)
    because a bare ``open("w")`` truncates before any lock can be acquired.

    Args:
        locked: whether the save is under an exclusive lock.

    Returns:
        A dict: ``{"locked", "reason"}``.
    """
    if locked:
        return {"locked": True,
                "reason": "session save opens r+, locks, then truncates inside the lock to prevent corruption"}
    return {"locked": False,
            "reason": "session save uses bare open/json.dump; concurrent writes can corrupt the file"}


def dry_run_decision(dry_run: bool) -> Dict[str, object]:
    """Decide the CLI-Anything dry-run decision.

    Mirrors CLI-Anything's auto-save/dry-run guide: one-shot mutations
    auto-save on exit, and ``--dry-run`` suppresses the save so agents can
    preview the effect without persisting.

    Args:
        dry_run: whether --dry-run is supported.

    Returns:
        A dict: ``{"dry_run", "reason"}``.
    """
    if dry_run:
        return {"dry_run": True,
                "reason": "--dry-run suppresses the auto-save, so one-shot mutations can be previewed without persisting"}
    return {"dry_run": False,
            "reason": "no --dry-run; one-shot mutations persist immediately with no preview path"}


def preview_role_decision(role: str) -> Dict[str, object]:
    """Decide the CLI-Anything preview-role decision.

    Mirrors CLI-Anything's preview methodology: production and consumption
    are separate roles — the producer (``cli-anything-<software> preview``)
    talks to the real backend and publishes, the consumer
    (``cli-hub previews``) inspects and never renders or synthesizes.

    Args:
        role: the preview role.

    Returns:
        A dict: ``{"role", "reason"}``.
    """
    choices = {
        "producer": "producer: talks to the real backend, computes fingerprints and publishes bundles",
        "consumer": "consumer: reads preview state and provides inspect/html/watch/open, never renders",
    }
    key = str(role or "").strip().lower()
    return {"role": key,
            "reason": choices.get(key, "unrecognised preview role; separate production from consumption")}


def preview_layer_decision(layer: str) -> Dict[str, object]:
    """Decide the CLI-Anything preview-layer decision.

    Mirrors CLI-Anything's three-layer preview model: history is modeled as
    an immutable ``bundle`` snapshot, a ``session`` of bundles, and a
    ``trajectory`` of the agent's actions, rather than treating the latest
    bundle directory as the permanent object.

    Args:
        layer: the preview layer.

    Returns:
        A dict: ``{"layer", "reason"}``.
    """
    choices = {
        "bundle": "bundle: one immutable snapshot of a concrete preview result",
        "session": "session: a session of bundles, the unit of history",
        "trajectory": "trajectory: the ordered record of the agent's actions across the session",
    }
    key = str(layer or "").strip().lower()
    return {"layer": key,
            "reason": choices.get(key, "unrecognised preview layer; use bundle, session or trajectory")}


def skill_frontmatter_decision(has_metadata: bool) -> Dict[str, object]:
    """Decide the CLI-Anything skill-frontmatter decision.

    Mirrors CLI-Anything's skill-generation guide: a generated SKILL.md
    carries YAML frontmatter with ``name`` and ``description`` so agents
    can discover the CLI, understand its commands and generate correct
    invocations.

    Args:
        has_metadata: whether the SKILL.md has name/description frontmatter.

    Returns:
        A dict: ``{"discoverable", "reason"}``.
    """
    if has_metadata:
        return {"discoverable": True,
                "reason": "SKILL.md has name/description frontmatter, so agents can discover and invoke the CLI"}
    return {"discoverable": False,
            "reason": "SKILL.md lacks name/description frontmatter; agents cannot discover the CLI"}


def probe_before_mutate_decision(probe: bool) -> Dict[str, object]:
    """Decide the CLI-Anything probe-before-mutate decision.

    Mirrors CLI-Anything's Phase 3: a harness adds probe/info commands so
    agents can inspect before they modify, then adds one mutation command
    per logical operation.

    Args:
        probe: whether probe/info commands exist before mutations.

    Returns:
        A dict: ``{"probed", "reason"}``.
    """
    if probe:
        return {"probed": True,
                "reason": "probe/info commands let agents inspect state before any mutation"}
    return {"probed": False,
            "reason": "no probe/info commands; agents mutate state they have not inspected"}


def harness_validation_decision(validated: bool) -> Dict[str, object]:
    """Decide the CLI-Anything harness-validation decision.

    Mirrors CLI-Anything's workflow: after implementation the harness writes
    and runs tests, documents results, and installs to PATH so the CLI is
    verified end-to-end before use.

    Args:
        validated: whether the harness was tested and validated.

    Returns:
        A dict: ``{"validated", "reason"}``.
    """
    if validated:
        return {"validated": True,
                "reason": "harness tests written and run, results documented and CLI installed to PATH"}
    return {"validated": False,
            "reason": "harness not tested or validated; the CLI may not work end-to-end"}


def data_layer_first_decision(data_first: bool) -> Dict[str, object]:
    """Decide the CLI-Anything data-layer-first decision.

    Mirrors CLI-Anything's Phase 3: implementation starts with the data
    layer — XML/JSON manipulation of project files — before probe, mutation
    and backend commands are added.

    Args:
        data_first: whether the data layer was built first.

    Returns:
        A dict: ``{"data_first", "reason"}``.
    """
    if data_first:
        return {"data_first": True,
                "reason": "implementation started with the data layer (XML/JSON project manipulation) before commands"}
    return {"data_first": False,
            "reason": "implementation skipped the data layer; mutations operate on unmodelled state"}

def backend_executable_decision(found: bool) -> Dict[str, object]:
    """Decide the CLI-Anything backend-executable decision.

    Mirrors CLI-Anything's backend module: it finds the software executable
    via shutil.which() and invokes it via subprocess.run(), raising clear
    install instructions if the executable is not found.

    Args:
        found: whether the real backend executable was located.

    Returns:
        A dict: ``{"found", "reason"}``.
    """
    if found:
        return {"found": True,
                "reason": "real backend executable located via shutil.which and invoked via subprocess.run"}
    return {"found": False,
            "reason": "backend executable not found; the module raises clear install instructions"}

def bundle_immutable_decision(immutable: bool) -> Dict[str, object]:
    """Decide the CLI-Anything bundle-immutable decision.

    Mirrors CLI-Anything's preview protocol: a bundle directory is one
    concrete preview result and is treated as immutable once published,
    so history is preserved as immutable snapshots rather than overwritten.

    Args:
        immutable: whether the bundle is immutable once published.

    Returns:
        A dict: ``{"immutable", "reason"}``.
    """
    if immutable:
        return {"immutable": True,
                "reason": "bundle directory treated as immutable once published, preserving history as snapshots"}
    return {"immutable": False,
            "reason": "bundle directory is mutated after publication; history is lost"}

def undo_system_decision(catalogued: bool) -> Dict[str, object]:
    """Decide the CLI-Anything undo-system decision.

    Mirrors CLI-Anything's Phase 1 SOP: catalog the app's command/undo
    system — if the app has undo/redo it likely uses a command pattern,
    and those commands are the CLI's operations.

    Args:
        catalogued: whether the command/undo system was catalogued.

    Returns:
        A dict: ``{"catalogued", "reason"}``.
    """
    if catalogued:
        return {"catalogued": True,
                "reason": "command/undo system catalogued; the app's command pattern becomes the CLI's operations"}
    return {"catalogued": False,
            "reason": "no command/undo system catalogued; the CLI operations are not mapped to the app"}

def repl_default_decision(default: bool) -> Dict[str, object]:
    """Decide the CLI-Anything REPL-default decision.

    Mirrors CLI-Anything's harness rule: the REPL MUST be the default
    behavior — use ``invoke_without_command=True`` on the main Click
    group and invoke the ``repl`` command when no subcommand is given.

    Args:
        default: whether the REPL is the default invocation.

    Returns:
        A dict: ``{"default", "reason"}``.
    """
    if default:
        return {"default": True,
                "reason": "REPL is the default behavior via invoke_without_command=True, invoking repl when no subcommand is given"}
    return {"default": False,
            "reason": "REPL is not the default; a no-subcommand invocation does not enter the interactive session"}

def source_fingerprint_decision(fingerprinted: bool) -> Dict[str, object]:
    """Decide the CLI-Anything source-fingerprint decision.

    Mirrors CLI-Anything's preview protocol: the producer computes source
    fingerprints and chooses recipes, and source-fingerprint checks run
    before rendering so stale or unchanged sources are not re-rendered.

    Args:
        fingerprinted: whether source fingerprints are computed before rendering.

    Returns:
        A dict: ``{"fingerprinted", "reason"}``.
    """
    if fingerprinted:
        return {"fingerprinted": True,
                "reason": "source fingerprints computed and checked before rendering, so stale sources are not re-rendered"}
    return {"fingerprinted": False,
            "reason": "no source fingerprint; rendering may re-process unchanged sources"}

# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class CliAnythingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_cli_anything_code(text: str) -> CliAnythingReview:
    """Review a CLI-Anything concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return CliAnythingReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: CliAnythingReview) -> str:
    """Render a CliAnythingReview as a short deterministic report."""
    lines = [f"CLI-Anything review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
