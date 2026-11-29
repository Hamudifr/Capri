"""Social-engineering defense (S60): pretext detection, BEC, red flags,
awareness.

A dependency-free reference model of the social-engineering defense
layer, encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Pretext analysis: claimed identity plausibility (domain, tone,
  specificity, urgency, pressure)
- Red-flag scoring: the behavioral and content signals of manipulation
- Business Email Compromise (BEC) detection: executive impersonation,
  payment-redirection patterns
- Awareness-training model: staff risk profiles and training efficacy
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class SocialEngineeringError(ValueError):
    """Raised for invalid social-engineering inputs."""


# ---------------------------------------------------------------------------
# Pretext analysis
# ---------------------------------------------------------------------------

_URGENCY_PATTERNS = re.compile(
    r"(urgent|immediately|asap|right away|deadline|today only|"
    r"act now|final notice|account will be)",
    re.IGNORECASE,
)
_THREAT_PATTERNS = re.compile(
    r"(suspend|terminate|terminate your account|legal action|"
    r"verification required|confirm your identity|account locked)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Pretext:
    """A claimed identity and the message it carries."""

    claimed_role: str
    claimed_domain: str
    message: str


@dataclass
class PretextReport:
    """Analysis of a pretext: red flags found and a risk verdict."""

    red_flags: list[str] = field(default_factory=list)

    @property
    def risk_score(self) -> int:
        return len(self.red_flags) * 20

    @property
    def suspicious(self) -> bool:
        return self.risk_score >= 40


def analyze_pretext(pretext: Pretext, known_domains: set[str]) -> PretextReport:
    """Analyze a pretext for red flags.

    Flags: unknown claimed domain, urgency language, threat language,
    vague specificity (no concrete reference), and impersonation of
    authority roles.
    """
    flags: list[str] = []
    if pretext.claimed_domain not in known_domains:
        flags.append(f"unknown claimed domain {pretext.claimed_domain!r}")
    if _URGENCY_PATTERNS.search(pretext.message):
        flags.append("urgency pressure language")
    if _THREAT_PATTERNS.search(pretext.message):
        flags.append("threat/coercion language")
    if pretext.claimed_role.lower() in ("executive", "ceo", "cfo", "director",
                                        "boss", "it admin"):
        flags.append(f"impersonation of authority role {pretext.claimed_role!r}")
    # Vague specificity: no digits, no ticket, no reference numbers.
    if not re.search(r"[0-9]", pretext.message):
        flags.append("vague — no concrete reference numbers")
    return PretextReport(flags)


# ---------------------------------------------------------------------------
# BEC (Business Email Compromise) detection
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BECSignals:
    """The signals that indicate a BEC attempt."""

    payment_redirection: bool = False   # new wire instructions, changed bank details
    executive_impersonation: bool = False
    external_sender: bool = False
    secrecy_demand: bool = False        # "keep this confidential"

    @property
    def bec_likely(self) -> bool:
        """BEC is likely when payment redirection or executive
        impersonation is combined with secrecy or an external sender."""
        core = self.payment_redirection or self.executive_impersonation
        return core and (self.secrecy_demand or self.external_sender)


@dataclass(frozen=True)
class BECReport:
    """A BEC analysis verdict."""

    signals: BECSignals
    verdict: str  # "benign" | "suspicious" | "bec_likely"


def detect_bec(signals: BECSignals) -> BECReport:
    """Classify BEC signals into a verdict."""
    if signals.bec_likely:
        return BECReport(signals, "bec_likely")
    if signals.payment_redirection or signals.executive_impersonation:
        return BECReport(signals, "suspicious")
    return BECReport(signals, "benign")


_SECRECY_RE = re.compile(
    r"(keep this confidential|do not tell|don't inform|between us only|"
    r"no one else should know)",
    re.IGNORECASE,
)


def bec_signals_from_message(message: str, sender_external: bool) -> BECSignals:
    """Derive BEC signals from message content."""
    return BECSignals(
        payment_redirection=bool(re.search(
            r"(wire|bank account|new account|update.*account|transfer funds)",
            message, re.IGNORECASE)),
        executive_impersonation=bool(re.search(
            r"(ceo|cfo|president|executive|director)", message, re.IGNORECASE)),
        external_sender=sender_external,
        secrecy_demand=bool(_SECRECY_RE.search(message)),
    )


# ---------------------------------------------------------------------------
# Awareness training
# ---------------------------------------------------------------------------

@dataclass
class StaffProfile:
    """A staff member's social-engineering risk profile."""

    name: str
    risk_score: int = 0  # 0..100, higher = more susceptible
    training_level: int = 0  # 0..3

    @property
    def susceptibility(self) -> str:
        """Risk classification from score adjusted by training."""
        adjusted = max(0, self.risk_score - self.training_level * 15)
        if adjusted >= 70:
            return "high"
        if adjusted >= 40:
            return "medium"
        return "low"


@dataclass
class TrainingProgram:
    """An awareness-training program with efficacy tracking."""

    profiles: list[StaffProfile] = field(default_factory=list)

    def add(self, profile: StaffProfile) -> None:
        self.profiles.append(profile)

    def train(self, level: int) -> None:
        """Advance all staff to a training level (0..3)."""
        for profile in self.profiles:
            profile.training_level = min(3, max(profile.training_level, level))

    def high_risk_staff(self) -> list[StaffProfile]:
        """Staff still classified high-susceptibility after training."""
        return [p for p in self.profiles if p.susceptibility == "high"]

    def average_susceptibility(self) -> float:
        """The average adjusted risk score across staff."""
        if not self.profiles:
            return 0.0
        return sum(
            max(0, p.risk_score - p.training_level * 15) for p in self.profiles
        ) / len(self.profiles)
