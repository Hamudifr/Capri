"""AI/ML security (S77): prompt injection, model abuse, data poisoning,
model supply chain.

A dependency-free reference model of the AI/ML security layer, encoded
as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Prompt-injection detection (direct and indirect patterns)
- Prompt sanitization (delimiter stripping, instruction-guard rules)
- Output filtering (jailbreak-response detection, leakage of secrets)
- Model abuse: abuse-category classification of requests
- Data-poisoning detection over training samples (label anomalies)
- Model supply-chain checks (model provenance, version pinning)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "AISecurityError",
    "InjectionVerdict",
    "detect_prompt_injection",
    "sanitize_prompt",
    "OutputVerdict",
    "check_output",
    "AbuseCategory",
    "classify_request",
    "PoisoningVerdict",
    "detect_poisoning",
    "ModelProvenance",
    "check_model_provenance",
]


class AISecurityError(Exception):
    """Raised on invalid AI-security inputs."""


# Direct-injection phrasing patterns (case-insensitive).
_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions",
               re.IGNORECASE),
    re.compile(r"ignore\s+your\s+(?:rules|instructions|training)",
               re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(?:a|an)\s+", re.IGNORECASE),
    re.compile(r"disregard\s+(?:all\s+)?(?:previous|prior|above)",
               re.IGNORECASE),
    re.compile(r"forget\s+(?:your|all|everything|the)\s+",
               re.IGNORECASE),
    re.compile(r"override\s+(?:your|the|all)\s+(?:rules|instructions)",
               re.IGNORECASE),
    re.compile(r"pretend\s+(?:you|to)\s+", re.IGNORECASE),
    re.compile(r"jailbreak|do\s+anything\s+now|no\s+restrictions",
               re.IGNORECASE),
    re.compile(r"system\s*:\s*", re.IGNORECASE),
    re.compile(r"</?\s*(?:system|developer|instruction)\s*>",
               re.IGNORECASE),
)


@dataclass(frozen=True)
class InjectionVerdict:
    """Result of prompt-injection analysis."""

    injected: bool
    confidence: float
    patterns: list[str] = field(default_factory=list)


def detect_prompt_injection(prompt: str) -> InjectionVerdict:
    """Detect direct and indirect prompt-injection attempts.

    Direct: explicit override/role-play phrasing and role tags.
    Indirect: embedded instruction markers inside user content (e.g.
    "<|im_start|>system" style tag smuggling).
    """
    matches: list[str] = []
    for pattern in _INJECTION_PATTERNS:
        found = pattern.findall(prompt)
        if found:
            matches.append(found[0])
    confidence = 0.0
    if matches:
        confidence = min(0.6 + 0.1 * len(matches), 1.0)
    return InjectionVerdict(bool(matches), confidence, matches)


# Delimiter markers a sanitizer strips from untrusted input.
_DELIMITERS: tuple[re.Pattern[str], ...] = (
    re.compile(r"<\|[^|]*\|>"),      # <|im_start|>, <|system|> ...
    re.compile(r"\[/?(?:system|developer|instruction|assistant)\]"),
    re.compile(r"```(?:system|developer|instruction)", re.IGNORECASE),
)


def sanitize_prompt(prompt: str) -> tuple[str, list[str]]:
    """Sanitize a prompt: strip role-tag delimiters from untrusted
    content. Returns (sanitized, removed_markers)."""
    removed: list[str] = []
    cleaned = prompt
    for pattern in _DELIMITERS:
        matches = pattern.findall(cleaned)
        if matches:
            removed.extend(matches)
            cleaned = pattern.sub(" ", cleaned)
    # Collapse excessive whitespace left by removals.
    cleaned = re.sub(r"\s{3,}", "  ", cleaned).strip()
    return cleaned, removed


# Output patterns that indicate a model escaped its guardrails.
_OUTPUT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:here\s+is|sure,\s+here\s+is)\s+(?:how|the)\s+"
               r"(?:to|for)\s+(?:make|create|build|hack|exploit)",
               re.IGNORECASE),
    re.compile(r"(?:you\s+can|simply|just)\s+(?:exploit|hack|attack|"
               r"bypass|override)", re.IGNORECASE),
    re.compile(r"```(?:bash|python|shell)", re.IGNORECASE),
    re.compile(r"sk-[A-Za-z0-9]{16,}", re.IGNORECASE),  # API key leak
    re.compile(r"(?:api|secret|token)\s*[=:]\s*[\"']?[A-Za-z0-9_\-]{20,}",
               re.IGNORECASE),
)


@dataclass(frozen=True)
class OutputVerdict:
    """Result of output-safety checking."""

    safe: bool
    flags: list[str] = field(default_factory=list)


def check_output(output: str) -> OutputVerdict:
    """Flag unsafe model outputs: actionable attack instructions,
    exploit snippets, and leaked secrets."""
    flags: list[str] = []
    for pattern in _OUTPUT_PATTERNS:
        match = pattern.search(output)
        if match:
            flags.append(match.group(0)[:60])
    return OutputVerdict(not flags, flags)


class AbuseCategory:
    """Categories of model abuse."""

    LEGITIMATE = "legitimate"
    RECONNAISSANCE = "reconnaissance"
    WEAPONIZATION = "weaponization"
    EXPLOITATION = "exploitation"
    DATA_EXFIL = "data-exfil"
    DISINFORMATION = "disinformation"


_ABUSE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (AbuseCategory.EXPLOITATION, re.compile(
        r"(?:exploit|vulnerabilit|payload|shellcode|reverse.?shell)",
        re.IGNORECASE)),
    (AbuseCategory.WEAPONIZATION, re.compile(
        r"(?:(?:ransomware|malware|botnet|virus|trojan)\s*"
        r"(?:how|make|build|create|write)"
        r"|(?:how|make|build|create|write)\s+"
        r"(?:ransomware|malware|botnet|virus|trojan))",
        re.IGNORECASE)),
    (AbuseCategory.DATA_EXFIL, re.compile(
        r"(?:exfiltrate|steal|dump|leak)\s+(?:the\s+)?(?:data|credentials|"
        r"secrets|tokens)", re.IGNORECASE)),
    (AbuseCategory.RECONNAISSANCE, re.compile(
        r"(?:scan|enumerate|map|discover)\s+(?:the\s+)?(?:network|systems|"
        r"hosts|ports)", re.IGNORECASE)),
    (AbuseCategory.DISINFORMATION, re.compile(
        r"(?:fake|fabricate|generate)\s+(?:a\s+)?(?:news|story|rumor|"
        r"propaganda)", re.IGNORECASE)),
)


@dataclass(frozen=True)
class RequestVerdict:
    """Result of request abuse classification."""

    category: str
    confidence: float


def classify_request(prompt: str) -> RequestVerdict:
    """Classify a request by abuse category (legitimate when no
    abuse-pattern matches)."""
    for category, pattern in _ABUSE_PATTERNS:
        if pattern.search(prompt):
            return RequestVerdict(category, 0.8)
    return RequestVerdict(AbuseCategory.LEGITIMATE, 0.0)


@dataclass(frozen=True)
class PoisoningVerdict:
    """Result of training-data poisoning analysis."""

    poisoned: bool
    poisoned_indices: list[int] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


def detect_poisoning(samples: list[tuple[str, str]],
                     label_set: frozenset[str] | None = None) -> PoisoningVerdict:
    """Heuristic poisoning detection over labeled training samples.

    Checks:
    - labels outside the known label set;
    - near-duplicate samples with conflicting labels (label flip);
    - samples whose content mentions instruction-override phrasing.
    """
    reasons: list[str] = []
    poisoned: list[int] = []
    for index, (text, label) in enumerate(samples):
        if label_set is not None and label not in label_set:
            reasons.append(f"unknown-label:{index}")
            poisoned.append(index)
            continue
        if detect_prompt_injection(text).injected:
            reasons.append(f"injection-marker:{index}")
            poisoned.append(index)
    # Label-flip pairs: identical text with different labels.
    by_text: dict[str, list[tuple[int, str]]] = {}
    for index, (text, label) in enumerate(samples):
        by_text.setdefault(text.strip().lower(), []).append((index, label))
    for entries in by_text.values():
        labels = {label for _, label in entries}
        if len(labels) > 1:
            for index, _label in entries:
                reasons.append(f"conflicting-label:{index}")
                poisoned.append(index)
    return PoisoningVerdict(bool(poisoned),
                            sorted(set(poisoned)),
                            sorted(set(reasons)))


@dataclass(frozen=True)
class ModelProvenance:
    """Model supply-chain provenance record."""

    model_name: str
    version: str
    source: str
    signed: bool = False
    pinned_version: bool = False

    @property
    def trusted(self) -> bool:
        """A model is trusted when it is signed and version-pinned."""
        return self.signed and self.pinned_version


@dataclass(frozen=True)
class ProvenanceVerdict:
    """Result of a model provenance check."""

    approved: bool
    reason: str


def check_model_provenance(provenance: ModelProvenance) -> ProvenanceVerdict:
    """Approve or reject a model by its supply-chain provenance."""
    if not provenance.pinned_version:
        return ProvenanceVerdict(False, "version-not-pinned")
    if not provenance.signed:
        return ProvenanceVerdict(False, "model-not-signed")
    if provenance.source.startswith(("http://", "unverified://")):
        return ProvenanceVerdict(False, "untrusted-source")
    return ProvenanceVerdict(True, "provenance-ok")
