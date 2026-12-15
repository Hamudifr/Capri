"""Security boundary validators — the trust-boundary primitives, made enforced.

ECC's ``agent-security-hardening`` skill hardens the boundaries where an agent
turns untrusted data (model output, retrieved content, tool output, memory,
cross-agent messages) into filesystem, network, or credential actions. Its
buildable core is a set of **validators that run at the action boundary**:
validate identifiers, reject missing env values, contain filesystem access, and
validate outbound URLs — failing closed before any side effect.

This module turns those primitives into deterministic, enforced functions:

* ``require_agent_id`` — allowlist an identifier that becomes a filename, key,
  selector, or command argument, with a hard maximum length.
* ``require_env`` — reject missing or whitespace-only environment values before
  a client is constructed.
* ``workspace_path`` — contain filesystem access: reject absolute paths,
  traversal components, and Windows-unsafe components, then prove the resolved
  path stays inside the workspace.
* ``validate_url`` — allow only permitted schemes, require a host, reject
  embedded credentials, and block private-network destinations.

A checklist without enforcement evidence is incomplete; these functions are the
enforcement. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlsplit

from capri_core.validation import contains_surrogate


class SecurityBoundaryError(ValueError):
    """Security boundary validation failed (fail closed)."""


SAFE_AGENT_ID_CHARS = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]*$")
HARD_MAX_AGENT_ID_LENGTH = 64

WINDOWS_RESERVED_NAME = re.compile(
    r"(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(\..*)?",
    re.IGNORECASE,
)


def require_agent_id(value: object, *, max_length: int = HARD_MAX_AGENT_ID_LENGTH) -> str:
    """Validate an identifier that becomes a filename/key/selector/argv.

    Enforces an allowlist of characters and a hard maximum length. The
    configured ``max_length`` must itself be within the hard bound; a stricter
    deployment limit is allowed, but the boundary cannot be raised.
    """
    if (
        isinstance(max_length, bool)
        or not isinstance(max_length, int)
        or not 1 <= max_length <= HARD_MAX_AGENT_ID_LENGTH
    ):
        raise SecurityBoundaryError("configured agent ID limit must be between 1 and 64")
    if (
        not isinstance(value, str)
        or len(value) > max_length
        or not SAFE_AGENT_ID_CHARS.fullmatch(value)
    ):
        raise SecurityBoundaryError("invalid agent identifier")
    if contains_surrogate(value):
        raise SecurityBoundaryError("invalid agent identifier")
    return value


def require_env(name: str, environ) -> str:
    """Return a required environment value, rejecting missing/whitespace."""
    if type(name) is not str or not name.strip():
        raise SecurityBoundaryError("env name is invalid")
    value = environ.get(name)
    if value is None or not value.strip():
        raise SecurityBoundaryError(f"{name} is required")
    return value


def workspace_path(workspace, requested: str) -> Path:
    """Contain a requested path inside ``workspace``, failing closed.

    Rejects absolute paths, traversal components, and Windows-unsafe components
    (reserved device names, trailing dots/spaces, drive-relative ``:`` syntax),
    then resolves both the workspace root and the candidate and proves the
    candidate stays inside the root. Symlink races are not eliminated by this
    check; sensitive writes should additionally open relative to a trusted
    directory handle.
    """
    if not isinstance(workspace, Path):
        raise SecurityBoundaryError("workspace must be a Path")
    if not isinstance(requested, str):
        raise SecurityBoundaryError("requested path must be a string")
    if contains_surrogate(requested):
        raise SecurityBoundaryError("requested path contains invalid Unicode")
    # Treat both platform separators consistently before checking components.
    relative = Path(requested.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts:
        raise SecurityBoundaryError("path must be workspace-relative")
    for part in relative.parts:
        if ":" in part or part.endswith((".", " ")) or WINDOWS_RESERVED_NAME.fullmatch(part):
            raise SecurityBoundaryError("path component is not portable")
    root = workspace.resolve(strict=True)
    candidate = (root / relative).resolve(strict=False)
    if not candidate.is_relative_to(root):
        raise SecurityBoundaryError("path escapes workspace")
    return candidate


def validate_url(url: str, *, allowed_schemes=("https",)) -> str:
    """Validate an outbound URL, failing closed before any connection.

    Allows only the permitted schemes, requires a host, rejects embedded
    credentials, and blocks private-network destinations (so an attacker-
    controlled URL cannot direct a credential-bearing request to an internal
    host). Returns the URL unchanged on success.
    """
    if not isinstance(url, str) or not url.strip():
        raise SecurityBoundaryError("url is invalid")
    if contains_surrogate(url):
        raise SecurityBoundaryError("url contains invalid Unicode")
    allowed = tuple(s.lower() for s in allowed_schemes)
    if not allowed:
        raise SecurityBoundaryError("allowed_schemes must not be empty")
    parts = urlsplit(url)
    if parts.scheme.lower() not in allowed:
        raise SecurityBoundaryError("url scheme is not allowed")
    if not parts.hostname:
        raise SecurityBoundaryError("url must have a host")
    if parts.username or parts.password:
        raise SecurityBoundaryError("url must not contain embedded credentials")
    host = parts.hostname.lower()
    if host in ("localhost",) or host.endswith(".localhost"):
        raise SecurityBoundaryError("private-network destination is blocked")
    # Block obvious private / link-local / loopback ranges by hostname shape.
    if host.startswith(("127.", "10.", "192.168.", "169.254.")):
        raise SecurityBoundaryError("private-network destination is blocked")
    if host == "0.0.0.0" or host.startswith("0."):
        raise SecurityBoundaryError("private-network destination is blocked")
    # IPv6 loopback / link-local / unspecified (urlsplit strips the brackets).
    if host == "::1" or host.startswith("fe80:") or host == "::":
        raise SecurityBoundaryError("private-network destination is blocked")
    return url
