"""MCP dependency review core (S348).

Deterministic, offline, stdlib-only model of ECC's mcp-dependency-review skill:
a static review of MCP configuration for package references that can resolve to
different code after the configuration was approved, without executing any
discovered server.

The buildable core is the static classification and extraction:

* **classify_selector** classifies a package/image selector as ``SAFE`` (an
  exact pin or a full digest), ``HIGH`` (a mutable bare name, scoped name, or
  distribution tag), ``MEDIUM`` (a version range or wildcard), or ``REVIEW``
  (a local path, URL, VCS, editable, or otherwise ambiguous reference);
* **extract_package** isolates the package selector (or image reference) from a
  runner command - ``npx``, ``npm exec``, ``bunx``, ``bun x``, ``pnpm dlx``,
  ``yarn dlx``, ``uvx``/``uv tool run`` (with ``--from``), ``pipx run`` (with
  ``--spec``), and ``docker run`` - without executing it;
* **review_servers** turns a set of configured servers into review findings.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from typing import List, Mapping, Optional, Sequence

__all__ = [
    "DependencyError",
    "SAFE",
    "HIGH",
    "MEDIUM",
    "REVIEW",
    "classify_selector",
    "extract_package",
    "ReviewFinding",
    "review_command",
    "review_servers",
]

SAFE = "SAFE"
HIGH = "HIGH"
MEDIUM = "MEDIUM"
REVIEW = "REVIEW"


class DependencyError(Exception):
    """Raised when a dependency-review operation is invalid."""


# Markers that mean the reference is not a plain package selector.
_REVIEW_MARKERS = ("http://", "https://", "git+", "file:", "ssh:", "://")

# A strict exact version: X, X.Y, or X.Y.Z with optional prerelease/build.
_EXACT_VERSION = re.compile(r"^\d+(?:\.\d+){1,2}(?:-[0-9A-Za-z.]+)?(?:\+[0-9A-Za-z.]+)?$")
# A distribution tag: starts with a letter (latest, beta, next, alpha, ...).
_DIST_TAG = re.compile(r"^[A-Za-z][A-Za-z0-9._-]*$")
# A docker image reference: name/name:tag (no leading scope, no version @).
_DOCKER_IMAGE = re.compile(r"^[\w.-]+(/[\w.-]+)+(:[\w.-]+)?$")
# A plausible package name (npm or python).
_PACKAGE_NAME = re.compile(r"^@?[\w.-]+(/[\w.-]+)?$")

# Python version operators, longest first so '==' wins over '='.
_PY_OPS = ("==", ">=", "<=", "~=", "!=", ">", "<")


def _looks_like_review(selector: str) -> bool:
    lower = selector.lower()
    if any(marker in lower for marker in _REVIEW_MARKERS):
        return True
    # Local / absolute / home paths.
    if selector.startswith((".", "/", "~")):
        return True
    return False


# Python operators that denote a range (always MEDIUM), longest first.
_RANGE_OPS = ("~=", ">=", "<=", "!=", ">", "<")


def _split_name_version(selector: str) -> tuple:
    """Split a selector into (name, version_or_None, operator).

    Handles npm (``name@version``, ``@scope/name@version``) and Python
    (``name==version``, ``name>=1.2,<2``) styles. ``operator`` is ``"@"`` for
    npm, the Python operator used, or ``None`` when there is no version.
    """
    # Scoped npm package: @scope/name@version
    if selector.startswith("@"):
        slash = selector.find("/")
        if slash != -1 and "@" in selector[slash + 1:]:
            at = selector.index("@", slash + 1)
            return selector[:at], selector[at + 1:], "@"
        return selector, None, None
    # npm: name@version (last @ that is not a scope)
    if "@" in selector:
        at = selector.rfind("@")
        if at > 0:
            return selector[:at], selector[at + 1:], "@"
    # Python operators
    for op in _PY_OPS:
        idx = selector.find(op)
        if idx != -1:
            return selector[:idx], selector[idx + len(op):], op
    return selector, None, None


def classify_selector(selector: str) -> str:
    """Classify a package or image selector as SAFE/HIGH/MEDIUM/REVIEW."""
    if not isinstance(selector, str):
        raise DependencyError("selector must be a string")
    s = selector.strip()
    if not s:
        return REVIEW
    if _looks_like_review(s):
        return REVIEW
    # Docker image pinned by a full SHA-256 digest.
    if "@sha256:" in s:
        return SAFE
    # Docker image with a tag or no tag and no digest.
    if _DOCKER_IMAGE.match(s) and not s.startswith("@"):
        return HIGH
    name, version, operator = _split_name_version(s)
    if not _PACKAGE_NAME.match(name):
        return REVIEW
    if version is None:
        return HIGH
    v = version.strip()
    if v == "":
        return HIGH
    # A Python range operator always permits more than one version.
    if operator in _RANGE_OPS:
        return MEDIUM
    if _EXACT_VERSION.match(v):
        return SAFE
    if _DIST_TAG.match(v):
        return HIGH
    return MEDIUM


# --- command extraction ---------------------------------------------

# Runners that take a package selector as their first non-flag argument.
_PACKAGE_RUNNERS = {
    "npx", "npm", "bunx", "bun", "pnpm", "yarn", "uvx", "uv", "pipx",
}
# Runner + subcommand forms: head -> number of tokens to skip before the body.
_SUBCOMMAND_RUNNERS = {
    ("npm", "exec"): 2,
    ("docker", "run"): 2,
    ("docker", "container"): 3,  # docker container run
    ("pnpm", "dlx"): 2,
    ("yarn", "dlx"): 2,
    ("bun", "x"): 2,
    ("uv", "tool"): 2,
    ("pipx", "run"): 2,
}
# Flags that consume a following value (for docker and package runners).
_VALUE_FLAGS = {
    "--package", "-p", "--from", "--spec", "--name", "-e", "--env",
    "-v", "--volume", "-w", "--workdir", "-u", "--user", "-l", "--label",
    "--network", "--env-file", "--mount", "--add-host", "--dns",
    "--pull", "--platform", "--entrypoint", "--with",
}


def _tokenize(command: str) -> List[str]:
    try:
        return shlex.split(command)
    except ValueError as exc:
        raise DependencyError(f"could not parse command {command!r}: {exc}") from exc


def _flag_value(tokens: Sequence[str], index: int, flag: str) -> Optional[str]:
    """Return the value for ``flag`` at ``index`` (``--flag=val`` or next)."""
    if tokens[index] == flag:
        if index + 1 < len(tokens):
            return tokens[index + 1]
        return None
    if tokens[index].startswith(flag + "="):
        return tokens[index][len(flag) + 1:]
    return None


# Flags whose value is the package selector itself.
_PACKAGE_FLAGS = ("--package", "-p", "--from", "--spec")


def _package_flag_value(body: Sequence[str]) -> Optional[str]:
    """Return the value of a package-valued flag (--package/-p/--from/--spec)."""
    for i, tok in enumerate(body):
        for flag in _PACKAGE_FLAGS:
            if tok == flag:
                if i + 1 < len(body):
                    return body[i + 1]
            elif tok.startswith(flag + "="):
                return tok[len(flag) + 1:]
    return None


def extract_package(command: str) -> Optional[str]:
    """Isolate the package selector or image reference from a runner command.

    Returns the selector, or ``None`` if the command is not a recognized
    runner invocation. Never executes the command.
    """
    tokens = _tokenize(command)
    if not tokens:
        return None

    # Normalize a two-token runner + subcommand.
    head = (tokens[0], tokens[1]) if len(tokens) > 1 else (tokens[0], "")
    if head in _SUBCOMMAND_RUNNERS:
        start = _SUBCOMMAND_RUNNERS[head]
        # `uv tool run ...` has an extra 'run' subcommand.
        if head == ("uv", "tool") and len(tokens) > 2 and tokens[2] == "run":
            start = 3
        body = tokens[start:]
        pkg = _package_flag_value(body)
        if pkg is not None:
            return pkg
        return _first_reference(body)
    if tokens[0] in _PACKAGE_RUNNERS:
        body = tokens[1:]
        # A package-valued flag takes precedence over the first positional.
        pkg = _package_flag_value(body)
        if pkg is not None:
            return pkg
        return _first_reference(body)
    return None


def _first_reference(body: Sequence[str]) -> Optional[str]:
    """Find the first package/image reference in a runner's argument body."""
    skip_next = False
    for i, tok in enumerate(body):
        if skip_next:
            skip_next = False
            continue
        if tok.startswith("-"):
            # --flag=value carries its value inline; --flag consumes the next.
            if "=" in tok:
                continue
            if tok in _VALUE_FLAGS:
                skip_next = True
            continue
        # First non-flag token is the package/image reference.
        return tok
    return None


@dataclass(frozen=True)
class ReviewFinding:
    """A single review finding for a configured MCP server."""

    config: str
    server: str
    package: Optional[str]
    result: str
    reason: str


def review_command(
    command: str, server: str, config: str = ""
) -> ReviewFinding:
    """Classify the package reference in a single server command."""
    selector = extract_package(command)
    if selector is None:
        return ReviewFinding(
            config=config, server=server, package=None,
            result=REVIEW, reason="not a recognized package-runner invocation",
        )
    result = classify_selector(selector)
    return ReviewFinding(
        config=config, server=server, package=selector, result=result,
        reason=_reason_for(selector, result),
    )


def _reason_for(selector: str, result: str) -> str:
    if result == SAFE:
        return "the direct selector is exact or a full digest"
    if result == HIGH:
        return "the selector is mutable (bare name, scoped name, tag, or untagged image)"
    if result == MEDIUM:
        return "the selector permits more than one version"
    return "the reference needs separate source/integrity review"


def review_servers(
    servers: Sequence[Mapping[str, str]], config: str = ""
) -> List[ReviewFinding]:
    """Review a list of configured servers into findings.

    Each server is a mapping with ``name`` and ``command`` (and optionally
    ``config``).
    """
    findings: List[ReviewFinding] = []
    for server in servers:
        name = server.get("name", "")
        command = server.get("command", "")
        cfg = server.get("config", config)
        findings.append(review_command(command, name, cfg))
    return findings
