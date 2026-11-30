"""Message queue & event-stream security (S142): broker modeling,
topic/subscription access checks, poison-message and dead-letter
handling, consumer posture, and stream-risk scoring.

A dependency-free reference model of the message-queue security
layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Brokers: message-queue brokers with encryption and ACL posture
- Topics: stream topics with retention and sensitivity
- Subscriptions: consumer subscriptions with access levels
- Access checks: subscription-vs-topic permission validation
- Poison messages: messages that exceed retry limits
- Dead letters: messages moved to dead-letter queues
- Stream risk scoring: broker, access, and poison factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "StreamSecurityError",
    "MessageBroker",
    "StreamTopic",
    "Subscription",
    "AccessVerdict",
    "check_subscription_access",
    "PoisonMessage",
    "PoisonVerdict",
    "detect_poison_message",
    "DeadLetterVerdict",
    "check_dead_letter",
    "StreamRisk",
    "score_stream_risk"
]


class StreamSecurityError(Exception):
    """Raised on invalid stream-security inputs."""


@dataclass
class MessageBroker:
    """A message-queue broker."""

    name: str
    encrypted_at_rest: bool = False
    encrypted_in_transit: bool = False
    acl_enforced: bool = False

    def __post_init__(self) -> None:
        if not self.name:
            raise StreamSecurityError("broker requires a name")


@dataclass
class StreamTopic:
    """A stream topic (queue/channel)."""

    name: str
    sensitivity: str = "internal"     # public, internal, confidential
    retention_hours: float = 168.0

    def __post_init__(self) -> None:
        if self.sensitivity not in ("public", "internal", "confidential"):
            raise StreamSecurityError(f"unknown sensitivity: {self.sensitivity}")


@dataclass
class Subscription:
    """A consumer subscription to a topic."""

    consumer_id: str
    topic_name: str
    access_level: str = "read"        # read, write, admin

    def __post_init__(self) -> None:
        if self.access_level not in ("read", "write", "admin"):
            raise StreamSecurityError(f"unknown access level: {self.access_level}")


@dataclass
class AccessVerdict:
    """Result of a subscription access check."""

    allowed: bool
    reason: str


def check_subscription_access(sub: Subscription,
                              topic: StreamTopic) -> AccessVerdict:
    """Check a subscription against topic access requirements."""
    required = {"public": "read", "internal": "read",
                "confidential": "read"}
    if sub.topic_name != topic.name:
        return AccessVerdict(False, "topic-mismatch")
    level_rank = {"read": 1, "write": 2, "admin": 3}
    if level_rank[sub.access_level] >= level_rank[required[topic.sensitivity]]:
        return AccessVerdict(True, "access-granted")
    return AccessVerdict(False, "access-below-requirement")


@dataclass
class PoisonMessage:
    """A message that repeatedly fails processing."""

    message_id: str
    topic_name: str
    attempts: int = 0
    max_attempts: int = 3


@dataclass
class PoisonVerdict:
    """Result of a poison-message check."""

    poisoned: bool
    reasons: list[str] = field(default_factory=list)


def detect_poison_message(message: PoisonMessage) -> PoisonVerdict:
    """Detect a poison message that exceeded retry limits."""
    if message.attempts > message.max_attempts:
        return PoisonVerdict(True, ["retry-limit-exceeded"])
    return PoisonVerdict(False, ["within-retry-limits"])


@dataclass
class DeadLetterVerdict:
    """Result of a dead-letter check."""

    resolvable: bool
    reasons: list[str] = field(default_factory=list)


def check_dead_letter(topic: StreamTopic,
                      dead_letter_size: int = 0,
                      inspected: bool = False) -> DeadLetterVerdict:
    """Check dead-letter queue health for a topic."""
    reasons: list[str] = []
    if dead_letter_size > 100:
        reasons.append("dead-letter-backlog")
    if not inspected and dead_letter_size > 0:
        reasons.append("dead-letter-uninspected")
    if not reasons:
        return DeadLetterVerdict(True, ["dead-letter-healthy"])
    return DeadLetterVerdict(False, reasons)


@dataclass
class StreamRisk:
    """A stream-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_stream_risk(broker: MessageBroker,
                      access: AccessVerdict,
                      poison: PoisonVerdict,
                      dead_letter: DeadLetterVerdict,
                      topic: StreamTopic) -> StreamRisk:
    """Score stream risk from broker posture, access, and messages."""
    score = 0.0
    factors: list[str] = []
    if not broker.encrypted_at_rest:
        score += 25.0
        factors.append("broker-not-encrypted-at-rest")
    if not broker.encrypted_in_transit:
        score += 20.0
        factors.append("broker-not-encrypted-in-transit")
    if not broker.acl_enforced:
        score += 20.0
        factors.append("broker-acl-not-enforced")
    if not access.allowed:
        score += 20.0
        factors.append(f"access:{access.reason}")
    if poison.poisoned:
        score += 15.0
        factors.extend(poison.reasons)
    if not dead_letter.resolvable:
        score += 10.0
        factors.extend(dead_letter.reasons)
    if topic.sensitivity == "confidential" and topic.retention_hours > 720.0:
        score += 10.0
        factors.append("confidential-retention-excessive")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return StreamRisk(score, level, factors)
