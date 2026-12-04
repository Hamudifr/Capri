"""Click CLI patterns core (S817).

Deterministic, stdlib-only model of the Click Python package for creating
beautiful command line interfaces. Click builds CLIs **composably** around
**commands** and nested **groups**, with **options** and **arguments**,
**prompts** for interactive input, automatic **help** generation, a
**context** that threads state through the command tree, and lazy loading of
subcommands at runtime.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Click area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented Click anti-patterns;
* ``ClickReview`` / ``format_review(review)`` -> render a deterministic
  review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_COMMANDS",
    "AREA_GROUPS",
    "AREA_OPTIONS",
    "AREA_ARGUMENTS",
    "AREA_PROMPTS",
    "AREA_HELP",
    "AREA_CONTEXT",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_command_kind",
    "select_group_kind",
    "select_option_kind",
    "select_argument_kind",
    "select_prompt_kind",
    "select_help_kind",
    "select_context_kind",
    "detect_anti_pattern",
    "click_commands_decision",
    "click_groups_decision",
    "click_options_decision",
    "click_arguments_decision",
    "click_prompts_decision",
    "click_help_decision",
    "click_context_decision",
    "click_anti_command_without_help_decision",
    "click_anti_group_without_subcommand_decision",
    "click_anti_option_without_default_decision",
    "click_anti_unvalidated_input_decision",
    "click_anti_inconsistent_option_names_decision",
    "click_anti_unhandled_abort_decision",
    "ClickReview",
    "format_review",
    "ClickPlan",
    "plan_cli",
    "format_plan",
]

AREA_COMMANDS = "commands"
AREA_GROUPS = "groups"
AREA_OPTIONS = "options"
AREA_ARGUMENTS = "arguments"
AREA_PROMPTS = "prompts"
AREA_HELP = "help"
AREA_CONTEXT = "context"

PATTERN_AREAS: Dict[str, str] = {
    AREA_COMMANDS: "Define commands that perform a single action",
    AREA_GROUPS: "Compose commands into nestable groups",
    AREA_OPTIONS: "Add flags and options with defaults and types",
    AREA_ARGUMENTS: "Declare positional arguments with types",
    AREA_PROMPTS: "Prompt for interactive input with confirmation",
    AREA_HELP: "Generate help text and usage automatically",
    AREA_CONTEXT: "Thread state through the command tree with context",
}

IDIOMS: Dict[str, str] = {
    AREA_COMMANDS: "Write one command per action with a clear docstring",
    AREA_GROUPS: "Group related commands and nest groups for organization",
    AREA_OPTIONS: "Give every option a type, default, and help text",
    AREA_ARGUMENTS: "Type and validate positional arguments explicitly",
    AREA_PROMPTS: "Prompt with a default and confirmation for sensitive input",
    AREA_HELP: "Let Click generate help and keep docstrings in sync",
    AREA_CONTEXT: "Store shared state on the context, not in globals",
}

_CLASSIFY_SIGNALS = {
    AREA_COMMANDS: ("command", "@click.command", "cli command", "command function", "entry command"),
    AREA_GROUPS: ("group", "@click.group", "nested group", "command group", "subcommand group"),
    AREA_OPTIONS: ("option", "@click.option", "flag", "option default", "option type"),
    AREA_ARGUMENTS: ("argument", "@click.argument", "positional", "positional argument"),
    AREA_PROMPTS: ("prompt", "@click.prompt", "confirmation", "interactive input", "prompt default"),
    AREA_HELP: ("help", "help text", "usage", "help generation", "docstring help"),
    AREA_CONTEXT: ("context", "@click.pass_context", "click context", "context state", "ctx"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "command_without_help": "a command lacks a help docstring",
    "group_without_subcommand": "a group has no subcommands registered",
    "option_without_default": "an option is declared without a default or required flag",
    "unvalidated_input": "user input is used without validation",
    "inconsistent_option_names": "option names are inconsistent across commands",
    "unhandled_abort": "an abort or error is raised without handling",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a Click concern into a Click pattern area."""
    c = concern.strip().lower()
    for area in (AREA_COMMANDS, AREA_GROUPS, AREA_OPTIONS, AREA_ARGUMENTS,
                 AREA_PROMPTS, AREA_HELP, AREA_CONTEXT):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_COMMANDS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a Click area."""
    return IDIOMS.get(area, IDIOMS[AREA_COMMANDS])


def select_command_kind(kind: str) -> str:
    """Select a command kind (run/query/mutate/utility)."""
    k = kind.strip().lower()
    if "query" in k or "read" in k or "list" in k:
        return "query"
    if "mutat" in k or "write" in k or "create" in k:
        return "mutate"
    if "util" in k or "helper" in k:
        return "utility"
    return "run"


def select_group_kind(kind: str) -> str:
    """Select a group kind (root/domain/sub/lazy)."""
    k = kind.strip().lower()
    if "root" in k or "main" in k:
        return "root"
    if "lazy" in k:
        return "lazy"
    if "sub" in k or "nested" in k:
        return "sub"
    return "domain"


def select_option_kind(kind: str) -> str:
    """Select an option kind (flag/value/mutually_exclusive/count)."""
    k = kind.strip().lower()
    if "flag" in k or "bool" in k:
        return "flag"
    if "count" in k:
        return "count"
    if "exclusive" in k or "conflict" in k:
        return "mutually_exclusive"
    return "value"


def select_argument_kind(kind: str) -> str:
    """Select an argument kind (required/optional/variadic/multiple)."""
    k = kind.strip().lower()
    if "variadic" in k or "multiple" in k or "many" in k:
        return "variadic"
    if "optional" in k:
        return "optional"
    if "required" in k:
        return "required"
    return "single"


def select_prompt_kind(kind: str) -> str:
    """Select a prompt kind (text/confirm/choice/secret)."""
    k = kind.strip().lower()
    if "confirm" in k or "yes" in k:
        return "confirm"
    if "choice" in k or "select" in k:
        return "choice"
    if "secret" in k or "password" in k:
        return "secret"
    return "text"


def select_help_kind(kind: str) -> str:
    """Select a help kind (short/long/usage/example)."""
    k = kind.strip().lower()
    if "long" in k or "detail" in k:
        return "long"
    if "usage" in k:
        return "usage"
    if "example" in k:
        return "example"
    return "short"


def select_context_kind(kind: str) -> str:
    """Select a context kind (shared/per_command/parent/ensure)."""
    k = kind.strip().lower()
    if "per_command" in k or "local" in k:
        return "per_command"
    if "parent" in k:
        return "parent"
    if "ensure" in k:
        return "ensure"
    return "shared"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "command_without_help": {
        "affirm": ("command without a help docstring", "command lacks a help", "command missing a docstring", "no help on the command"),
        "guard": ("command has a docstring", "help docstring set", "command documented", "docstring present"),
    },
    "group_without_subcommand": {
        "affirm": ("group without subcommands", "group has no subcommands", "group with no commands", "group missing subcommands"),
        "guard": ("group has subcommands", "subcommands registered", "group with commands", "subcommands present"),
    },
    "option_without_default": {
        "affirm": ("option without a default", "option declared without a default", "option missing a default", "option no default or required"),
        "guard": ("option has a default", "default set on option", "option with a default", "option configured"),
    },
    "unvalidated_input": {
        "affirm": ("input used without validation", "unvalidated input", "user input not validated", "input processed unvalidated"),
        "guard": ("input validated", "input checked", "user input validated", "input validated by type"),
    },
    "inconsistent_option_names": {
        "affirm": ("option names inconsistent", "inconsistent option names", "option naming inconsistent", "options named inconsistently"),
        "guard": ("option names consistent", "consistent option names", "option naming consistent", "options named consistently"),
    },
    "unhandled_abort": {
        "affirm": ("abort raised without handling", "unhandled abort", "abort not handled", "error abort unhandled"),
        "guard": ("abort handled", "abort caught", "error handled", "abort handled by command"),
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


def click_commands_decision(ok: bool) -> dict:
    """Decide the commands decision.

    Grounded in the Click idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"commands": bool, "reason": str}``.
    """
    if ok:
        return {"commands": True, "reason": "Write one command per action with a clear docstring"}
    return {"commands": False, "reason": "the commands idiom is not satisfied"}


def click_groups_decision(ok: bool) -> dict:
    """Decide the groups decision.

    Grounded in the Click idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"groups": bool, "reason": str}``.
    """
    if ok:
        return {"groups": True, "reason": "Group related commands and nest groups for organization"}
    return {"groups": False, "reason": "the groups idiom is not satisfied"}


def click_options_decision(ok: bool) -> dict:
    """Decide the options decision.

    Grounded in the Click idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"options": bool, "reason": str}``.
    """
    if ok:
        return {"options": True, "reason": "Give every option a type, default, and help text"}
    return {"options": False, "reason": "the options idiom is not satisfied"}


def click_arguments_decision(ok: bool) -> dict:
    """Decide the arguments decision.

    Grounded in the Click idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"arguments": bool, "reason": str}``.
    """
    if ok:
        return {"arguments": True, "reason": "Type and validate positional arguments explicitly"}
    return {"arguments": False, "reason": "the arguments idiom is not satisfied"}


def click_prompts_decision(ok: bool) -> dict:
    """Decide the prompts decision.

    Grounded in the Click idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"prompts": bool, "reason": str}``.
    """
    if ok:
        return {"prompts": True, "reason": "Prompt with a default and confirmation for sensitive input"}
    return {"prompts": False, "reason": "the prompts idiom is not satisfied"}


def click_help_decision(ok: bool) -> dict:
    """Decide the help decision.

    Grounded in the Click idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"help": bool, "reason": str}``.
    """
    if ok:
        return {"help": True, "reason": "Let Click generate help and keep docstrings in sync"}
    return {"help": False, "reason": "the help idiom is not satisfied"}


def click_context_decision(ok: bool) -> dict:
    """Decide the context decision.

    Grounded in the Click idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"context": bool, "reason": str}``.
    """
    if ok:
        return {"context": True, "reason": "Store shared state on the context, not in globals"}
    return {"context": False, "reason": "the context idiom is not satisfied"}


def click_anti_command_without_help_decision(clean: bool) -> dict:
    """Decide the click anti-command_without_help decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a command lacks a help docstring"}
    return {"clean": False, "reason": "anti-pattern present: a command lacks a help docstring"}


def click_anti_group_without_subcommand_decision(clean: bool) -> dict:
    """Decide the click anti-group_without_subcommand decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a group has no subcommands registered"}
    return {"clean": False, "reason": "anti-pattern present: a group has no subcommands registered"}


def click_anti_option_without_default_decision(clean: bool) -> dict:
    """Decide the click anti-option_without_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an option is declared without a default or required flag"}
    return {"clean": False, "reason": "anti-pattern present: an option is declared without a default or required flag"}


def click_anti_unvalidated_input_decision(clean: bool) -> dict:
    """Decide the click anti-unvalidated_input decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: user input is used without validation"}
    return {"clean": False, "reason": "anti-pattern present: user input is used without validation"}


def click_anti_inconsistent_option_names_decision(clean: bool) -> dict:
    """Decide the click anti-inconsistent_option_names decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: option names are inconsistent across commands"}
    return {"clean": False, "reason": "anti-pattern present: option names are inconsistent across commands"}


def click_anti_unhandled_abort_decision(clean: bool) -> dict:
    """Decide the click anti-unhandled_abort decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: an abort or error is raised without handling"}
    return {"clean": False, "reason": "anti-pattern present: an abort or error is raised without handling"}


@dataclass(frozen=True)
class ClickReview:
    """A deterministic Click review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: ClickReview) -> str:
    """Render the Click review report."""
    lines = ["# Click Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class ClickPlan:
    """A deterministic Click plan."""

    concern: str
    area: str
    command_kind: str
    group_kind: str
    option_kind: str
    argument_kind: str
    prompt_kind: str
    help_kind: str
    context_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_cli(
    concern: str,
    command: str = "",
    group: str = "",
    option: str = "",
    argument: str = "",
    prompt: str = "",
    help_kind: str = "",
    context: str = "",
) -> ClickPlan:
    """Compose a deterministic Click plan from the inputs."""
    area = classify_pattern_area(concern)
    command_text = command or concern
    group_text = group or concern
    option_text = option or concern
    argument_text = argument or concern
    prompt_text = prompt or concern
    help_text = help_kind or concern
    context_text = context or concern
    hits = detect_anti_pattern(concern + " " + option + " " + group)
    return ClickPlan(
        concern=concern,
        area=area,
        command_kind=select_command_kind(command_text),
        group_kind=select_group_kind(group_text),
        option_kind=select_option_kind(option_text),
        argument_kind=select_argument_kind(argument_text),
        prompt_kind=select_prompt_kind(prompt_text),
        help_kind=select_help_kind(help_text),
        context_kind=select_context_kind(context_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: ClickPlan) -> str:
    """Render the Click plan."""
    lines = ["# Click CLI Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- command: {plan.command_kind}")
    lines.append(f"- group: {plan.group_kind}")
    lines.append(f"- option: {plan.option_kind}")
    lines.append(f"- argument: {plan.argument_kind}")
    lines.append(f"- prompt: {plan.prompt_kind}")
    lines.append(f"- help: {plan.help_kind}")
    lines.append(f"- context: {plan.context_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
