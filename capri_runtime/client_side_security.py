"""Client-side / browser security (S97): content-security policy
evaluation, sandboxing, web-storage risks, framing, and DOM
sink/source analysis.

A dependency-free reference model of the client-side defense layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Content Security Policy: directive parsing and evaluation
- Sandboxing: sandbox flags and escape checks
- Web storage: localStorage/sessionStorage risk modeling
- Framing: clickjacking and framing-policy checks
- DOM sinks/sources: dangerous sink and source classification
- Third-party scripts: script-origin trust evaluation
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "ClientSideError",
    "CSPDirective",
    "CSPPolicy",
    "CSPVerdict",
    "evaluate_csp",
    "SandboxFlags",
    "SandboxVerdict",
    "check_sandbox",
    "WebStorage",
    "StorageVerdict",
    "evaluate_storage",
    "FramingPolicy",
    "FramingVerdict",
    "check_framing",
    "DomSink",
    "DomSource",
    "DomAnalysis",
    "analyze_dom",
    "ScriptTrust",
    "ScriptVerdict",
    "evaluate_scripts",
]


class ClientSideError(Exception):
    """Raised on invalid client-side security inputs."""


@dataclass
class CSPDirective:
    """A single CSP directive (e.g. script-src 'self')."""

    name: str          # script-src, object-src, frame-src, ...
    values: tuple[str, ...] = ()


@dataclass
class CSPPolicy:
    """A content security policy: a set of directives."""

    directives: dict[str, CSPDirective] = field(default_factory=dict)

    def add(self, directive: CSPDirective) -> None:
        self.directives[directive.name] = directive


@dataclass
class CSPVerdict:
    """Result of evaluating content against a CSP."""

    allowed: bool
    reason: str
    violated_directive: str = ""


def evaluate_csp(policy: CSPPolicy, resource_type: str,
                 source: str, inline: bool = False) -> CSPVerdict:
    """Evaluate a resource load against a CSP.

    resource_type maps to the CSP directive that governs it.
    ``inline`` marks inline scripts/styles, which are only allowed if
    a nonce/unsafe-inline applies.
    """
    type_to_directive = {
        "script": "script-src",
        "style": "style-src",
        "image": "img-src",
        "frame": "frame-src",
        "object": "object-src",
        "font": "font-src",
        "connect": "connect-src",
    }
    directive_name = type_to_directive.get(resource_type)
    if directive_name is None:
        return CSPVerdict(True, "no-directive-governs-type")
    directive = policy.directives.get(directive_name)
    if directive is None:
        return CSPVerdict(False, "directive-missing", directive_name)
    values = directive.values
    if inline:
        if "'unsafe-inline'" not in values and "'unsafe-hashes'" not in values:
            return CSPVerdict(False, "inline-blocked", directive_name)
        return CSPVerdict(True, "inline-allowed-by-unsafe-inline")
    if "*" in values or source in values:
        return CSPVerdict(True, "source-allowed")
    if "'self'" in values and source.endswith(("example.com", "app.example.com")):
        return CSPVerdict(True, "source-allowed-by-self")
    return CSPVerdict(False, "source-blocked", directive_name)


@dataclass
class SandboxFlags:
    """A sandbox configuration for an iframe/embed."""

    allow_scripts: bool = False
    allow_same_origin: bool = False
    allow_popups: bool = False
    allow_forms: bool = False

    def has_any(self) -> bool:
        return any([self.allow_scripts, self.allow_same_origin,
                    self.allow_popups, self.allow_forms])


@dataclass
class SandboxVerdict:
    """Result of a sandbox check."""

    sandboxed: bool
    reason: str


def check_sandbox(flags: SandboxFlags) -> SandboxVerdict:
    """Check whether a sandbox configuration is applied.

    An empty sandbox blocks everything; an unsafe combination (scripts
    + same-origin) is flagged as the classic sandbox-escape risk.
    """
    if not flags.has_any():
        return SandboxVerdict(True, "fully-sandboxed")
    if flags.allow_scripts and flags.allow_same_origin:
        return SandboxVerdict(True, "sandboxed-but-escape-risk")
    return SandboxVerdict(True, "sandboxed-with-permissions")


@dataclass
class WebStorage:
    """A web-storage usage model."""

    kind: str          # localStorage, sessionStorage
    entries: dict[str, str] = field(default_factory=dict)

    def add(self, key: str, value: str) -> None:
        self.entries[key] = value

    def contains_sensitive(self, sensitive_keys: set[str]) -> list[str]:
        return [k for k in self.entries if k in sensitive_keys]


@dataclass
class StorageVerdict:
    """Result of a storage risk evaluation."""

    risky: bool
    sensitive_keys: list[str] = field(default_factory=list)


def evaluate_storage(storage: WebStorage,
                     sensitive_keys: set[str]) -> StorageVerdict:
    """Evaluate web storage for sensitive-data exposure."""
    found = storage.contains_sensitive(sensitive_keys)
    # localStorage persists; sessionStorage does not.
    risky = bool(found) and storage.kind == "localStorage"
    return StorageVerdict(risky, found)


@dataclass
class FramingPolicy:
    """A framing policy configuration."""

    allow_framing: bool = False
    allowed_origins: frozenset[str] = frozenset()
    x_frame_options: str = ""   # DENY, SAMEORIGIN, ALLOW-FROM


@dataclass
class FramingVerdict:
    """Result of a framing check."""

    safe: bool
    reason: str


def check_framing(policy: FramingPolicy,
                  embedder: str) -> FramingVerdict:
    """Check whether a page may be framed by an embedder."""
    if not policy.allow_framing:
        return FramingVerdict(True, "framing-denied")
    if policy.x_frame_options == "DENY":
        return FramingVerdict(False, "x-frame-options-deny")
    if policy.x_frame_options == "SAMEORIGIN":
        if not embedder.endswith(("example.com", "app.example.com")):
            return FramingVerdict(False, "x-frame-options-sameorigin")
        return FramingVerdict(True, "same-origin-allowed")
    if embedder not in policy.allowed_origins:
        return FramingVerdict(False, "embedder-not-allowlisted")
    return FramingVerdict(True, "embedder-allowed")


# DOM sinks (where untrusted data flows to) and sources (where it
# comes from).
_DANGEROUS_SINK_PATTERNS = (
    "innerHTML", "document.write", "location.href", "eval",
    "setTimeout(str)", "postMessage",
)
_SAFE_SINK_PATTERNS = (
    "textContent", "innerText", "createTextNode",
)


@dataclass
class DomSink:
    """A DOM sink: a dangerous code/data destination."""

    name: str
    unsafe: bool


@dataclass
class DomSource:
    """A DOM source: where untrusted data enters."""

    name: str
    untrusted: bool


@dataclass
class DomAnalysis:
    """Result of DOM sink/source analysis."""

    dangerous_sinks: list[str] = field(default_factory=list)
    untrusted_sources: list[str] = field(default_factory=list)
    risky: bool = False


def analyze_dom(code: str) -> DomAnalysis:
    """Analyze code for dangerous sinks and untrusted sources.

    A sink is dangerous if it is a known unsafe destination AND the
    code also references an untrusted source (data flow).
    """
    found_sinks = [p for p in _DANGEROUS_SINK_PATTERNS if p in code]
    sources = {
        "location.search": "query-param",
        "location.hash": "hash-param",
        "document.cookie": "cookie",
        "localStorage": "storage",
        "postMessage": "message",
    }
    found_sources = [name for name in sources if name in code]
    dangerous = [s for s in found_sinks]
    risky = bool(dangerous) and bool(found_sources)
    return DomAnalysis(dangerous, found_sources, risky)


@dataclass
class ScriptTrust:
    """A third-party script's trust configuration."""

    url: str
    origin: str
    allowed: bool = False
    sri_hash: str = ""       # subresource integrity hash


@dataclass
class ScriptVerdict:
    """Result of a script trust evaluation."""

    trusted: bool
    reason: str


def evaluate_scripts(script: ScriptTrust,
                     allowed_origins: frozenset[str]) -> ScriptVerdict:
    """Evaluate a third-party script's trust.

    Trust requires: origin allowlisted AND an SRI hash present
    (integrity verification), or an explicit allowlist entry.
    """
    if script.allowed and script.origin in allowed_origins:
        if script.sri_hash:
            return ScriptVerdict(True, "allowlisted-with-sri")
        return ScriptVerdict(True, "allowlisted-without-sri")
    if script.origin not in allowed_origins:
        return ScriptVerdict(False, "origin-not-allowlisted")
    if not script.sri_hash:
        return ScriptVerdict(False, "missing-sri-hash")
    return ScriptVerdict(True, "sri-verified")
