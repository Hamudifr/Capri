"""GateGuard - the fact-forcing PreToolUse gate, made deterministic.

ECC's ``gateguard`` skill is a PreToolUse hook that forces investigation
before editing: instead of self-evaluation ("are you sure?"), it demands
concrete facts, because the act of investigation creates awareness that
self-evaluation never does. Its core is a **three-stage gate**:

1. DENY  - block the first Edit/Write/Bash attempt to a target
2. FORCE - tell the model exactly which facts to gather
3. ALLOW - permit retry once the facts have been presented

Its buildable core is that **gate**: a `GateGuard` tracks which targets have
been cleared (facts presented), and `evaluate` decides a tool call's verdict -
ALLOW if the tool is not gated, the target is already cleared, or the caller
presents the facts (which clears the target); otherwise DENY with the required
questions. The required questions depend on the target's class (instruction,
test, data, or code), which `classify_target` determines from the path.

This module turns that into a deterministic, offline evaluator (the facts and
the tool call are passed in - no filesystem access). The point is that "may this
tool call proceed?" becomes a computed gate that demands evidence rather than
trusting self-reported confidence. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class GateGuardError(ValueError):
    """GateGuard input violates the contract."""


class GateAction:
    ALLOW = "allow"
    DENY = "deny"


class TargetClass:
    INSTRUCTION = "instruction"
    TEST = "test"
    DATA = "data"
    CODE = "code"
    OTHER = "other"


# Tools the gate intercepts on first touch.
GATED_TOOLS = frozenset(("edit", "write", "bash", "multiedit", "notebookedit"))

_INSTRUCTION_NAMES = frozenset((
    "claude.md", "agents.md", "agent.md", "gemini.md", "skill.md",
    "copilot-instructions.md", ".cursorrules", ".windsurfrules"))
_INSTRUCTION_DIRS = frozenset((
    ".claude", "agents", "commands", "skills", "rules", "hooks",
    ".cursor", ".codex", ".opencode"))
_DATA_EXTS = frozenset((
    "json", "csv", "yaml", "yml", "toml", "sql", "xml", "proto", "avro"))
_CODE_EXTS = frozenset((
    "js", "mjs", "cjs", "jsx", "ts", "tsx", "mts", "cts", "py", "pyi", "go",
    "rs", "java", "kt", "kts", "cs", "c", "h", "cc", "cpp", "cxx", "hpp",
    "hh", "hxx", "sh", "bash", "zsh", "ps1", "psm1", "bat", "cmd"))


def _ext(path: str) -> str:
    base = path.rsplit("/", 1)[-1]
    if "." in base:
        return base.rsplit(".", 1)[-1].lower()
    return ""


def _basename(path: str) -> str:
    return path.rsplit("/", 1)[-1].lower()


def _segments(path: str) -> list:
    return [s for s in path.lower().split("/") if s]


def classify_target(path: str) -> str:
    """Classify a target path into instruction/test/data/code/other."""
    if type(path) is not str or not path.strip():
        raise GateGuardError("target path is invalid")
    if contains_surrogate(path):
        raise GateGuardError("target path contains invalid Unicode")
    segments = _segments(path)
    base = segments[-1] if segments else ""
    name = base

    # Instruction targets.
    if name in _INSTRUCTION_NAMES or name.endswith(".mdc"):
        return TargetClass.INSTRUCTION
    if name.endswith((".md", ".mdx", ".txt")):
        dirs = set(segments[:-1])
        if dirs & _INSTRUCTION_DIRS:
            return TargetClass.INSTRUCTION
        if "instructions" in name and ".github" in dirs:
            return TargetClass.INSTRUCTION

    # Test targets.
    ext = _ext(path)
    if ".test." in base or ".spec." in base or base.startswith("test_") \
            or base.endswith("_test.py"):
        return TargetClass.TEST

    # Data targets.
    if ext in _DATA_EXTS:
        return TargetClass.DATA

    # Code targets.
    if ext in _CODE_EXTS:
        return TargetClass.CODE

    return TargetClass.OTHER


# Required questions by target class (the fact-forcing demands).
_QUESTIONS = {
    TargetClass.CODE: (
        "importers",
        "public-api",
        "data-schema",
        "quote-instruction",
    ),
    TargetClass.DATA: (
        "data-schema",
        "quote-instruction",
    ),
    TargetClass.TEST: (
        "quote-instruction",
    ),
    TargetClass.INSTRUCTION: (
        "quote-instruction",
    ),
    TargetClass.OTHER: (
        "quote-instruction",
    ),
}


@dataclass(frozen=True, slots=True)
class GateVerdict:
    """The verdict of the fact-forcing gate."""

    action: str
    target: str
    reason: str
    questions: tuple

    @property
    def allowed(self) -> bool:
        return self.action == GateAction.ALLOW


@dataclass(slots=True)
class GateGuard:
    """A fact-forcing gate tracking which targets have been cleared."""

    max_cleared: int = 256
    _cleared: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.max_cleared, bool) or not isinstance(self.max_cleared, int) \
                or not 1 <= self.max_cleared <= 1024:
            raise GateGuardError("max_cleared must be an integer from 1 through 1024")

    @property
    def cleared(self) -> frozenset:
        return frozenset(self._cleared)

    def clear(self, target: str) -> None:
        """Mark a target as investigated (facts presented)."""
        if type(target) is not str or not target.strip():
            raise GateGuardError("target is invalid")
        if contains_surrogate(target):
            raise GateGuardError("target contains invalid Unicode")
        self._cleared[target] = True
        if len(self._cleared) > self.max_cleared:
            # drop the oldest-insertion entry to bound memory
            self._cleared.pop(next(iter(self._cleared)), None)

    def required_questions(self, target: str) -> tuple:
        """The fact questions required for a target, by its class."""
        return _QUESTIONS[classify_target(target)]

    def evaluate(self, tool: str, target: str, facts_presented: bool = False) -> GateVerdict:
        """Decide a tool call: DENY on first un-cleared gated touch, ALLOW otherwise.

        A non-gated tool is always allowed. A gated tool is allowed if the
        target is already cleared or the caller presents the facts (which
        clears the target); otherwise it is denied with the required questions.
        """
        if type(tool) is not str or not tool.strip():
            raise GateGuardError("tool is invalid")
        if type(target) is not str or not target.strip():
            raise GateGuardError("target is invalid")
        tool_norm = tool.strip().lower()

        if tool_norm not in GATED_TOOLS:
            return GateVerdict(GateAction.ALLOW, target,
                               "tool is not gated", ())

        if target in self._cleared:
            return GateVerdict(GateAction.ALLOW, target,
                               "target already cleared", ())

        if facts_presented:
            self._cleared[target] = True
            return GateVerdict(GateAction.ALLOW, target,
                               "facts presented, target cleared", ())

        return GateVerdict(GateAction.DENY, target,
                           "first touch: present the required facts",
                           self.required_questions(target))
