"""Hookify rule engine (S343).

Deterministic, offline, stdlib-only model of ECC's hookify-rules skill: rules
are declarations that match bash, file, prompt, or stop events by a regex
pattern or by a set of conditions, and when they match they show a warn or
block message to the agent.

The buildable core is the matching engine:

* a rule has an event, an action (``warn``/``block``), a message, and either a
  single ``pattern`` (matched against the event's primary payload field) or a
  list of ``conditions`` (field + operator + pattern, all of which must match);
* the supported operators are ``regex_match``, ``contains``, ``equals``,
  ``not_contains``, ``starts_with``, ``ends_with``;
* patterns are validated against the common catastrophic-backtracking shapes
  (nested quantifiers such as ``(a+)+``) before they are accepted, because the
  hook path evaluates them synchronously;
* an disabled rule never triggers, and a rule that does not match its context
  is simply not triggered.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Mapping, Optional, Tuple

__all__ = [
    "HookifyError",
    "OPERATORS",
    "EVENT_TYPES",
    "ACTIONS",
    "Condition",
    "HookRule",
    "TriggerResult",
    "primary_field",
    "is_catastrophic",
    "validate_pattern",
    "parse_rule",
    "matches_condition",
    "evaluate_rule",
    "parse_markdown_rule",
]

# The six operators a condition can use.
OPERATORS = (
    "regex_match",
    "contains",
    "equals",
    "not_contains",
    "starts_with",
    "ends_with",
)

# Events a rule can be bound to.
EVENT_TYPES = ("bash", "file", "stop", "prompt", "all")

# Actions a matching rule can take.
ACTIONS = ("warn", "block")


class HookifyError(Exception):
    """Raised when a hookify rule is invalid or malformed."""


def primary_field(event: str) -> Optional[str]:
    """The context field a single-pattern rule is matched against.

    ``bash`` matches the ``command``; ``file`` matches the ``new_text`` being
    written; ``prompt`` matches the ``user_prompt``; ``stop`` has no payload
    (so a ``.*`` pattern matches the empty string); ``all`` has no single field
    and a pattern is matched against the concatenation of the context.
    """
    if event not in EVENT_TYPES:
        raise HookifyError(f"unknown event: {event!r}")
    if event == "bash":
        return "command"
    if event == "file":
        return "new_text"
    if event == "prompt":
        return "user_prompt"
    return None


# A group that contains a quantifier, immediately followed by a quantifier, is
# the classic catastrophic-backtracking shape (e.g. ``(a+)+``, ``(a*)*``). The
# hook path evaluates rules synchronously, so these shapes are rejected up front.
_CATASTROPHIC_SHAPES = (
    r"\([^)]*[+*][^)]*\)\s*[+*]",
    r"\([^)]*[+*][^)]*\)\s*\{",
)


def is_catastrophic(pattern: str) -> bool:
    """Return True if the pattern has a common catastrophic-backtracking shape."""
    return any(re.search(shape, pattern) for shape in _CATASTROPHIC_SHAPES)


def validate_pattern(pattern: str) -> None:
    """Validate a regex pattern, raising ``HookifyError`` if it is unsafe."""
    if not isinstance(pattern, str):
        raise HookifyError("pattern must be a string")
    if is_catastrophic(pattern):
        raise HookifyError(
            f"pattern {pattern!r} has a nested-quantifier shape that could "
            "cause catastrophic backtracking"
        )
    try:
        re.compile(pattern)
    except re.error as exc:
        raise HookifyError(f"invalid regex pattern {pattern!r}: {exc}") from exc


@dataclass(frozen=True)
class Condition:
    """A single field/operator/pattern condition on an event context."""

    field: str
    operator: str
    pattern: str

    def __post_init__(self) -> None:
        if self.operator not in OPERATORS:
            raise HookifyError(
                f"unknown operator {self.operator!r}; expected one of {OPERATORS}"
            )
        if not self.field:
            raise HookifyError("condition field must be a non-empty string")


@dataclass(frozen=True)
class HookRule:
    """A parsed hookify rule."""

    name: str
    enabled: bool
    event: str
    action: str
    message: str
    pattern: Optional[str] = None
    conditions: Tuple[Condition, ...] = ()

    def __post_init__(self) -> None:
        if not self.name:
            raise HookifyError("rule name must be a non-empty string")
        if not self.name.replace("-", "").replace("_", "").isalnum():
            raise HookifyError(
                f"rule name {self.name!r} must be kebab-case (verb-first)"
            )
        if self.event not in EVENT_TYPES:
            raise HookifyError(
                f"unknown event {self.event!r}; expected one of {EVENT_TYPES}"
            )
        if self.action not in ACTIONS:
            raise HookifyError(
                f"unknown action {self.action!r}; expected one of {ACTIONS}"
            )
        if not self.message:
            raise HookifyError("rule message must be a non-empty string")
        if self.pattern is not None:
            validate_pattern(self.pattern)
        elif not self.conditions:
            raise HookifyError(
                f"rule {self.name!r} needs a pattern or at least one condition"
            )
        for cond in self.conditions:
            validate_pattern(cond.pattern) if cond.operator == "regex_match" else None


@dataclass(frozen=True)
class TriggerResult:
    """Outcome of evaluating a rule against an event context."""

    triggered: bool
    action: str
    message: str


def _apply_operator(value: str, operator: str, pattern: str) -> bool:
    if operator == "regex_match":
        return re.search(pattern, value) is not None
    if operator == "contains":
        return pattern in value
    if operator == "equals":
        return value == pattern
    if operator == "not_contains":
        return pattern not in value
    if operator == "starts_with":
        return value.startswith(pattern)
    if operator == "ends_with":
        return value.endswith(pattern)
    raise HookifyError(f"unknown operator {operator!r}")


def matches_condition(value: Optional[str], condition: Condition) -> bool:
    """Apply a condition's operator to a field value.

    A missing field value (``None``) never matches - the condition is treated
    as unmet so that a rule requiring a field it does not have is not triggered.
    """
    if value is None:
        return False
    return _apply_operator(value, condition.operator, condition.pattern)


def parse_rule(
    name: str,
    enabled: bool,
    event: str,
    action: str,
    message: str,
    pattern: Optional[str] = None,
    conditions: Tuple[Condition, ...] = (),
) -> HookRule:
    """Build and validate a ``HookRule``."""
    return HookRule(
        name=name,
        enabled=enabled,
        event=event,
        action=action,
        message=message,
        pattern=pattern,
        conditions=tuple(conditions),
    )


def evaluate_rule(rule: HookRule, context: Mapping[str, str]) -> TriggerResult:
    """Evaluate a rule against an event context.

    A disabled rule never triggers. A pattern rule is matched against the
    event's primary field (or the concatenation of the context for ``all``).
    A condition rule triggers only when every condition matches its field.
    """
    if not rule.enabled:
        return TriggerResult(False, rule.action, rule.message)

    if rule.conditions:
        for cond in rule.conditions:
            if not matches_condition(context.get(cond.field), cond):
                return TriggerResult(False, rule.action, rule.message)
        triggered = True
    else:
        target = _pattern_target(rule.event, context)
        triggered = re.search(rule.pattern or "", target) is not None

    return TriggerResult(triggered, rule.action, rule.message)


def _pattern_target(event: str, context: Mapping[str, str]) -> str:
    if event == "all":
        return "".join(str(v) for v in context.values())
    field = primary_field(event)
    if field is None:
        return ""
    return str(context.get(field, ""))


def parse_markdown_rule(text: str) -> HookRule:
    """Parse a hookify rule from its markdown-with-frontmatter text.

    Supports the scalar fields (``name``, ``enabled``, ``event``, ``action``,
    ``pattern``) and the ``conditions`` list (each condition a ``field``, an
    ``operator``, and a ``pattern``). Parses only the frontmatter block; the
    body is the rule message.
    """
    if not isinstance(text, str):
        raise HookifyError("rule text must be a string")

    lines = text.splitlines()
    # Locate the frontmatter block delimited by leading '---' lines.
    if not lines or lines[0].strip() != "---":
        raise HookifyError("rule must start with a '---' frontmatter delimiter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise HookifyError("rule frontmatter is not closed by a '---' line") from exc

    fields: Dict[str, str] = {}
    conditions: list[Condition] = []
    current: Optional[Dict[str, str]] = None
    in_conditions = False

    for raw in lines[1:end]:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line == "conditions:":
            in_conditions = True
            continue
        if in_conditions and line.startswith("- "):
            if current is not None:
                conditions.append(_build_condition(current))
            current = {"_raw": line[2:].strip()}
            # allow "- field: value" inline
            inline = line[2:].strip()
            if ":" in inline:
                key, _, val = inline.partition(":")
                current[key.strip()] = val.strip()
            continue
        if in_conditions:
            if current is None:
                continue
            if ":" in line:
                key, _, val = line.partition(":")
                current[key.strip()] = val.strip()
            continue
        if ":" in line:
            key, _, val = line.partition(":")
            fields[key.strip()] = val.strip()

    if current is not None:
        conditions.append(_build_condition(current))

    message = "\n".join(lines[end + 1:]).strip()

    if "name" not in fields:
        raise HookifyError("rule is missing the required 'name' field")
    if "enabled" not in fields:
        raise HookifyError("rule is missing the required 'enabled' field")
    if "event" not in fields:
        raise HookifyError("rule is missing the required 'event' field")

    enabled_raw = fields["enabled"].strip().lower()
    if enabled_raw not in ("true", "false"):
        raise HookifyError(f"enabled must be true or false, got {enabled_raw!r}")

    action = fields.get("action", "warn")
    pattern = fields.get("pattern")
    if pattern is None and not conditions:
        raise HookifyError(
            f"rule {fields['name']!r} needs a pattern or a conditions list"
        )

    return parse_rule(
        name=fields["name"],
        enabled=enabled_raw == "true",
        event=fields["event"],
        action=action,
        message=message or fields["name"],
        pattern=pattern,
        conditions=tuple(conditions),
    )


def _build_condition(raw: Mapping[str, str]) -> Condition:
    field = raw.get("field")
    operator = raw.get("operator")
    pattern = raw.get("pattern")
    if not field:
        raise HookifyError("each condition needs a 'field'")
    if operator is None:
        raise HookifyError(f"condition on {field!r} needs an 'operator'")
    if pattern is None:
        raise HookifyError(f"condition on {field!r} needs a 'pattern'")
    return Condition(field=field, operator=operator, pattern=pattern)
