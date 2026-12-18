"""Bot & automation defense (S136): bot detection, automation
signals, credential-stuffing and scraping defense, and bot-risk
scoring.

A dependency-free reference model of the bot-defense layer, encoded
as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Bot profiles: detected bots with class and confidence
- Behavior signals: request-rate, velocity, and pattern signals
- Bot detection: rate, behavior, and header-based detection
- Challenge policy: CAPTCHA/challenge escalation policy
- Scraping detection: content-access pattern detection
- Bot risk scoring: signal combination and verdicts
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "BotDefenseError",
    "BotProfile",
    "BotDetector",
    "DetectionVerdict",
    "detect_bot",
    "ChallengePolicy",
    "ChallengeVerdict",
    "apply_challenge",
    "ScrapingVerdict",
    "detect_scraping",
    "BotRisk",
    "score_bot_risk",
]


class BotDefenseError(Exception):
    """Raised on invalid bot-defense inputs."""


@dataclass
class BotProfile:
    """A detected bot profile."""

    source: str
    bot_class: str = "unknown"   # scraper, credential-stuff, scanner, crawler
    confidence: float = 0.0

    def __post_init__(self) -> None:
        if self.bot_class not in ("unknown", "scraper",
                                  "credential-stuff", "scanner", "crawler"):
            raise BotDefenseError(f"unknown bot class: {self.bot_class}")
        if not 0.0 <= self.confidence <= 1.0:
            raise BotDefenseError("confidence out of range")


@dataclass
class BotDetector:
    """A bot detector over request signals."""

    requests: list[float] = field(default_factory=list)      # timestamps
    headers: dict[str, str] = field(default_factory=dict)

    def add_request(self, timestamp: float) -> None:
        self.requests.append(timestamp)

    def request_rate(self, window: float = 60.0) -> float:
        """Requests per minute within the recent window."""
        if not self.requests:
            return 0.0
        recent = [t for t in self.requests if t >= self.requests[-1] - window]
        if len(recent) < 2:
            return 0.0
        duration = recent[-1] - recent[0]
        if duration <= 0:
            return 0.0
        return len(recent) / duration * 60.0


@dataclass
class DetectionVerdict:
    """Result of bot detection."""

    bot: bool
    reasons: list[str] = field(default_factory=list)


def detect_bot(detector: BotDetector, rate_threshold: float = 120.0
               ) -> DetectionVerdict:
    """Detect bot activity from request rates and headers."""
    reasons: list[str] = []
    rate = detector.request_rate()
    if rate > rate_threshold:
        reasons.append("high-request-rate")
    if detector.headers.get("user-agent", "").lower() in ("", "bot",
                                                          "crawler"):
        reasons.append("bot-user-agent")
    if not detector.headers.get("accept-language", ""):
        reasons.append("missing-language-header")
    return DetectionVerdict(bool(reasons), reasons)


@dataclass
class ChallengePolicy:
    """A challenge escalation policy."""

    name: str
    threshold: float = 0.5       # confidence threshold to challenge
    challenge_type: str = "captcha"


@dataclass
class ChallengeVerdict:
    """Result of challenge application."""

    challenged: bool
    reason: str


def apply_challenge(profile: BotProfile, policy: ChallengePolicy
                    ) -> ChallengeVerdict:
    """Apply a challenge policy to a bot profile."""
    if profile.confidence >= policy.threshold:
        return ChallengeVerdict(True, f"challenge:{policy.challenge_type}")
    return ChallengeVerdict(False, "below-threshold")


@dataclass
class ScrapingVerdict:
    """Result of scraping detection."""

    scraping: bool
    reasons: list[str] = field(default_factory=list)


def detect_scraping(paths: list[str], min_paths: int = 20
                    ) -> ScrapingVerdict:
    """Detect scraping from repeated content-path access."""
    reasons: list[str] = []
    if len(paths) >= min_paths:
        unique = len(set(paths))
        if unique / len(paths) < 0.5:
            reasons.append("repeated-path-access")
    if len(paths) >= min_paths:
        reasons.append("high-path-volume")
    return ScrapingVerdict(bool(reasons), reasons)


@dataclass
class BotRisk:
    """A bot-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_bot_risk(verdict: DetectionVerdict,
                   scraping: ScrapingVerdict,
                   confidence: float = 0.0) -> BotRisk:
    """Score bot risk from detection, scraping, and confidence."""
    score = 0.0
    factors: list[str] = []
    if verdict.bot:
        score += 40.0
        factors.extend(verdict.reasons)
    if scraping.scraping:
        score += 30.0
        factors.extend(scraping.reasons)
    score += confidence * 30.0
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return BotRisk(score, level, factors)
