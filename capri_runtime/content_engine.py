"""Content engine quality gate - the content checker, made deterministic.

ECC's ``content-engine`` skill builds platform-native content without
flattening the author's voice into platform slop. Its **quality gate** is the
buildable core: before delivering any draft, it checks that every draft
contains a real claim, that no **generic hype language** remains (a fixed ban
list), that there is no fake engagement bait, and that copy is not duplicated
across platforms. The gate is a deterministic pass/fail over a draft's text and
its atomic claims.

This module turns that gate into a deterministic, count-backed checker.
`BANNED_PHRASES` is the fixed ban list of generic hype language. `ContentDraft`
captures one draft with its platform, body text, and atomic claims.
`check_draft` runs the gate - flagging any banned phrase present (case-
insensitively), reporting the claim count against the one-claim-per-post rule,
and detecting trailing engagement-bait questions - returning a `GateReport` with
its findings and an overall pass. `check_campaign` runs the gate over a batch
and additionally flags copy duplicated across platforms.

The point is that "is this content ready to publish?" becomes a computed,
checkable answer against explicit rules, not a subjective read. Deterministic,
offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ContentEngineError(ValueError):
    """Content-engine input violates the bounded contract."""


#: The fixed ban list of generic hype language the quality gate rejects.
BANNED_PHRASES = frozenset((
    "in today's rapidly evolving landscape",
    "game-changer",
    "revolutionary",
    "cutting-edge",
    "here's why this matters",
))

#: Platforms the engine adapts for.
PLATFORMS = frozenset(("x", "linkedin", "short_video", "youtube", "newsletter"))


@dataclass(frozen=True, slots=True)
class ContentDraft:
    """One content draft: a platform, its body text, and its atomic claims."""

    platform: str
    body: str
    claims: tuple = ()

    def __post_init__(self) -> None:
        if type(self.platform) is not str or not self.platform.strip() \
                or len(self.platform) > 64:
            raise ContentEngineError("platform is invalid")
        if self.platform.lower() not in PLATFORMS:
            raise ContentEngineError(f"platform must be one of {sorted(PLATFORMS)}")
        if type(self.body) is not str or len(self.body) > 8192:
            raise ContentEngineError("body is invalid")
        if contains_surrogate(self.body):
            raise ContentEngineError("body contains invalid Unicode")
        if type(self.claims) is not tuple or any(
                type(c) is not str or not c.strip() for c in self.claims):
            raise ContentEngineError("claims must be a tuple of non-empty str")


@dataclass(frozen=True, slots=True)
class QualityFinding:
    """One quality-gate finding: a kind and its detail."""

    kind: str
    detail: str

    def __post_init__(self) -> None:
        if type(self.kind) is not str or not self.kind.strip():
            raise ContentEngineError("kind is invalid")
        if type(self.detail) is not str or len(self.detail) > 512:
            raise ContentEngineError("detail is invalid")


@dataclass(frozen=True, slots=True)
class GateReport:
    """The quality-gate verdict over a single draft."""

    platform: str
    passed: bool
    claim_count: int
    banned_phrases: tuple
    findings: tuple

    def __post_init__(self) -> None:
        if type(self.banned_phrases) is not tuple or any(
                type(p) is not str for p in self.banned_phrases):
            raise ContentEngineError("banned_phrases must be a tuple of str")
        if type(self.findings) is not tuple or any(
                type(f) is not QualityFinding for f in self.findings):
            raise ContentEngineError("findings must be a tuple of QualityFinding")


@dataclass(frozen=True, slots=True)
class CampaignReport:
    """The quality-gate verdict over a campaign of drafts."""

    drafts_checked: int
    draft_reports: tuple
    duplicates: tuple
    passed: bool

    def __post_init__(self) -> None:
        if type(self.draft_reports) is not tuple or any(
                type(r) is not GateReport for r in self.draft_reports):
            raise ContentEngineError("draft_reports must be a tuple of GateReport")
        if type(self.duplicates) is not tuple or any(
                type(d) is not str for d in self.duplicates):
            raise ContentEngineError("duplicates must be a tuple of str")


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def check_draft(draft: ContentDraft) -> GateReport:
    """Run the quality gate over one draft.

    Flags any banned phrase present, reports the claim count against the
    one-claim-per-post rule, and detects a trailing engagement-bait question.
    """
    if type(draft) is not ContentDraft:
        raise ContentEngineError("draft must be a ContentDraft")

    normalized = _normalize(draft.body)
    findings = []

    present = tuple(sorted(p for p in BANNED_PHRASES if _normalize(p) in normalized))
    for phrase in present:
        findings.append(QualityFinding("banned_phrase", f"banned phrase present: {phrase}"))

    claim_count = len(draft.claims)
    if claim_count == 0:
        findings.append(QualityFinding("no_claim", "draft carries no atomic claim"))
    elif claim_count > 1:
        findings.append(QualityFinding(
            "multiple_claims",
            f"draft carries {claim_count} claims; one post should carry one claim"))

    stripped = draft.body.rstrip()
    if stripped.endswith("?"):
        findings.append(QualityFinding(
            "engagement_bait", "draft ends with a question (potential engagement bait)"))

    return GateReport(draft.platform, not findings, claim_count, present,
                      tuple(findings))


def check_campaign(drafts) -> CampaignReport:
    """Run the gate over a campaign and flag copy duplicated across platforms."""
    if type(drafts) is not tuple or any(type(d) is not ContentDraft for d in drafts):
        raise ContentEngineError("drafts must be a tuple of ContentDraft")

    reports = tuple(check_draft(d) for d in drafts)

    seen: dict = {}
    duplicates = []
    for draft in drafts:
        key = _normalize(draft.body)
        if key in seen and seen[key] != draft.platform:
            duplicates.append(draft.platform)
        seen.setdefault(key, draft.platform)

    passed = all(r.passed for r in reports) and not duplicates
    return CampaignReport(len(drafts), reports, tuple(sorted(duplicates)), passed)
