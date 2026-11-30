"""Serverless / cloud-function security (S109): function
permissions, event triggers, cold-start exposure, and deployment
risks.

A dependency-free reference model of the serverless-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Functions: serverless functions with runtime and timeout
- Permissions: IAM-style permission grants (scope, actions)
- Event triggers: event sources that invoke functions (and their
  trust levels)
- Trigger risk: event-source trust, payload validation, and
  injection surface
- Cold-start exposure: image size and initialization risks
- Deployment risks: configuration risks (public exposure, verbose
  logging, secrets in config)
- Function risk scoring and hardening recommendations
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "ServerlessError",
    "FunctionPermission",
    "ServerlessFunction",
    "EventTrigger",
    "TriggerVerdict",
    "evaluate_trigger",
    "FunctionRisk",
    "score_function",
    "HardeningAction",
    "HardeningPlan",
]


class ServerlessError(Exception):
    """Raised on invalid serverless-security inputs."""


@dataclass
class FunctionPermission:
    """A permission granted to a function."""

    resource: str
    actions: tuple[str, ...]

    def is_write(self) -> bool:
        return any(a.lower() in ("write", "update", "delete", "put",
                                 "post", "remove")
                   for a in self.actions)


@dataclass
class ServerlessFunction:
    """A serverless function."""

    name: str
    runtime: str = "nodejs"
    timeout: float = 30.0
    public: bool = False
    verbose_logging: bool = False
    secrets_in_config: bool = False
    permissions: list[FunctionPermission] = field(default_factory=list)
    triggers: list[EventTrigger] = field(default_factory=list)
    image_mb: float = 50.0

    def add_permission(self, permission: FunctionPermission) -> None:
        self.permissions.append(permission)

    def add_trigger(self, trigger: EventTrigger) -> None:
        self.triggers.append(trigger)

    @property
    def write_permissions(self) -> list[FunctionPermission]:
        return [p for p in self.permissions if p.is_write()]


@dataclass
class EventTrigger:
    """An event trigger invoking a function."""

    source: str        # http, queue, bucket, topic, schedule
    trust: str = "trusted"   # trusted, untrusted
    validates_payload: bool = False

    def __post_init__(self) -> None:
        valid = {"http", "queue", "bucket", "topic", "schedule"}
        if self.source not in valid:
            raise ServerlessError(f"unknown trigger source: {self.source}")
        if self.trust not in ("trusted", "untrusted"):
            raise ServerlessError(f"unknown trust: {self.trust}")


@dataclass
class TriggerVerdict:
    """Result of evaluating a trigger."""

    risky: bool
    reason: str


def evaluate_trigger(trigger: EventTrigger) -> TriggerVerdict:
    """Evaluate an event trigger's risk.

    Untrusted sources without payload validation are risky; HTTP
    triggers are inherently untrusted unless validated.
    """
    if trigger.source == "http":
        if trigger.trust == "untrusted" and not trigger.validates_payload:
            return TriggerVerdict(True, "http-without-validation")
        return TriggerVerdict(False, "http-validated")
    if trigger.trust == "untrusted" and not trigger.validates_payload:
        return TriggerVerdict(True, "untrusted-source-without-validation")
    return TriggerVerdict(False, "trusted-source")


@dataclass
class FunctionRisk:
    """A function's security risk assessment."""

    function: str
    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_function(function: ServerlessFunction) -> FunctionRisk:
    """Score a function's security risk from configuration.

    Penalties: public exposure, verbose logging, secrets in config,
    write permissions, risky triggers, large image (cold-start
    exposure).
    """
    score = 0.0
    factors: list[str] = []
    if function.public:
        score += 25.0
        factors.append("public-exposure")
    if function.verbose_logging:
        score += 10.0
        factors.append("verbose-logging")
    if function.secrets_in_config:
        score += 20.0
        factors.append("secrets-in-config")
    score += min(len(function.write_permissions) * 10.0, 30.0)
    if function.write_permissions:
        factors.append(f"write-permissions:{len(function.write_permissions)}")
    for trigger in function.triggers:
        verdict = evaluate_trigger(trigger)
        if verdict.risky:
            score += 15.0
            factors.append(f"risky-trigger:{verdict.reason}")
            break
    if function.image_mb > 200:
        score += 10.0
        factors.append("large-image-cold-start")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return FunctionRisk(function.name, score, level, factors)


@dataclass
class HardeningAction:
    """A hardening recommendation for a function."""

    function: str
    action: str            # disable-public, reduce-permissions, validate-payload
    description: str = ""


@dataclass
class HardeningPlan:
    """A hardening plan for a function."""

    actions: list[HardeningAction] = field(default_factory=list)

    @classmethod
    def for_function(cls, risk: FunctionRisk) -> "HardeningPlan":
        """Derive hardening actions from a risk assessment."""
        plan = cls()
        if "public-exposure" in risk.factors:
            plan.actions.append(HardeningAction(
                risk.function, "disable-public",
                "make the function non-public"))
        if "write-permissions" in " ".join(risk.factors):
            plan.actions.append(HardeningAction(
                risk.function, "reduce-permissions",
                "scope down write permissions"))
        if any(f.startswith("risky-trigger") for f in risk.factors):
            plan.actions.append(HardeningAction(
                risk.function, "validate-payload",
                "add payload validation for untrusted triggers"))
        if "secrets-in-config" in risk.factors:
            plan.actions.append(HardeningAction(
                risk.function, "move-secrets",
                "move secrets out of configuration"))
        if "verbose-logging" in risk.factors:
            plan.actions.append(HardeningAction(
                risk.function, "reduce-logging",
                "reduce verbose logging"))
        return plan

    @property
    def action_count(self) -> int:
        return len(self.actions)
