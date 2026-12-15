"""Container & Kubernetes security (S78): image, runtime, RBAC,
network policy, pod posture.

A dependency-free reference model of the cloud-native security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Image security: base-image pinning, tag mutability, root user,
  capabilities, secret scanning heuristics
- Runtime security: container sandbox model, privileged detection,
  host-path mounts
- RBAC: roles, role bindings, subject access evaluation
- Network policy: namespace ingress/egress allow model
- Pod posture scoring: combined risk from image, runtime, and network
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "ContainerSecurityError",
    "ContainerImage",
    "ImageVerdict",
    "inspect_image",
    "PodSpec",
    "RuntimeVerdict",
    "inspect_runtime",
    "RBACRole",
    "RoleBinding",
    "Subject",
    "RBACModel",
    "NetworkPolicyRule",
    "NetworkPolicyModel",
    "NetworkVerdict",
    "check_network",
    "PodPosture",
    "score_pod",
]


class ContainerSecurityError(Exception):
    """Raised on invalid container-security inputs."""


# Container capabilities that expand the attack surface.
DANGEROUS_CAPABILITIES: frozenset[str] = frozenset({
    "CAP_SYS_ADMIN",
    "CAP_SYS_MODULE",
    "CAP_SYS_PTRACE",
    "CAP_NET_RAW",
    "CAP_NET_ADMIN",
    "CAP_DAC_READ_SEARCH",
})

# Capabilities considered safe for a typical workload.
SAFE_CAPABILITIES: frozenset[str] = frozenset({
    "CAP_CHOWN",
    "CAP_NET_BIND_SERVICE",
})


@dataclass
class ContainerImage:
    """A container image reference."""

    name: str
    tag: str = "latest"
    digest: str = ""          # pinned digest, e.g. "sha256:abc..."
    runs_as_root: bool = False
    capabilities: list[str] = field(default_factory=list)
    has_secrets: bool = False
    base_image: str = "scratch"

    @property
    def pinned(self) -> bool:
        return bool(self.digest)

    @property
    def mutable_tag(self) -> bool:
        """`latest` (or a mutable major tag without digest) is mutable."""
        return (self.tag == "latest") and not self.pinned


@dataclass
class ImageVerdict:
    """Result of an image security inspection."""

    safe: bool
    risks: list[str] = field(default_factory=list)


def inspect_image(image: ContainerImage) -> ImageVerdict:
    """Inspect an image for supply-chain and attack-surface risks."""
    risks: list[str] = []
    if image.mutable_tag:
        risks.append("mutable-tag")
    if not image.pinned:
        risks.append("digest-not-pinned")
    if image.runs_as_root:
        risks.append("runs-as-root")
    for cap in image.capabilities:
        if cap in DANGEROUS_CAPABILITIES:
            risks.append(f"dangerous-capability:{cap}")
    if image.has_secrets:
        risks.append("embedded-secrets")
    return ImageVerdict(not risks, risks)


@dataclass
class PodSpec:
    """A pod's runtime configuration."""

    name: str
    namespace: str = "default"
    privileged: bool = False
    host_pid: bool = False
    host_network: bool = False
    host_path_mounts: list[str] = field(default_factory=list)
    automount_service_account: bool = True
    readiness_probe: bool = True

    @property
    def host_access(self) -> bool:
        return (self.privileged or self.host_pid
                or self.host_network or bool(self.host_path_mounts))


@dataclass
class RuntimeVerdict:
    """Result of a runtime posture inspection."""

    safe: bool
    risks: list[str] = field(default_factory=list)


def inspect_runtime(pod: PodSpec) -> RuntimeVerdict:
    """Inspect a pod's runtime configuration for escape/exposure risks."""
    risks: list[str] = []
    if pod.privileged:
        risks.append("privileged-container")
    if pod.host_pid:
        risks.append("host-pid")
    if pod.host_network:
        risks.append("host-network")
    for mount in pod.host_path_mounts:
        risks.append(f"host-path-mount:{mount}")
    if pod.automount_service_account:
        risks.append("service-account-automount")
    return RuntimeVerdict(not risks, risks)


@dataclass(frozen=True)
class Subject:
    """An RBAC subject (user, group, or service account)."""

    kind: str  # User, Group, ServiceAccount
    name: str
    namespace: str = "default"


@dataclass
class RBACRole:
    """A role: rules granting verbs on resources."""

    name: str
    rules: list[tuple[str, str]] = field(default_factory=list)  # (verb, resource)

    def grants(self, verb: str, resource: str) -> bool:
        return any(v == verb and r == resource for v, r in self.rules)


@dataclass
class RoleBinding:
    """Binds a role to subjects in a namespace."""

    name: str
    namespace: str = "default"
    role: RBACRole | None = None
    subjects: list[Subject] = field(default_factory=list)


@dataclass
class RBACModel:
    """An RBAC model over roles and bindings."""

    roles: dict[str, RBACRole] = field(default_factory=dict)
    bindings: list[RoleBinding] = field(default_factory=list)

    def add_role(self, role: RBACRole) -> None:
        self.roles[role.name] = role

    def add_binding(self, binding: RoleBinding) -> None:
        self.bindings.append(binding)

    def can(self, subject: Subject, verb: str, resource: str) -> bool:
        """True if any binding grants the subject the verb on the
        resource (namespace must match for namespaced subjects)."""
        for binding in self.bindings:
            if binding.namespace != subject.namespace:
                continue
            if subject not in binding.subjects:
                continue
            if binding.role is not None and binding.role.grants(verb, resource):
                return True
        return False


@dataclass
class NetworkPolicyRule:
    """A network policy rule (ingress or egress)."""

    kind: str  # ingress, egress
    from_namespace: str | None = None
    from_pod: str | None = None
    port: int | None = None


@dataclass
class NetworkPolicyModel:
    """A collection of network policy rules per namespace."""

    policies: dict[str, list[NetworkPolicyRule]] = field(default_factory=dict)

    def add(self, namespace: str, rule: NetworkPolicyRule) -> None:
        self.policies.setdefault(namespace, []).append(rule)


@dataclass
class NetworkVerdict:
    """Result of a network-policy check."""

    allowed: bool
    reason: str


def check_network(model: NetworkPolicyModel, namespace: str,
                  kind: str, source_namespace: str | None,
                  source_pod: str | None, port: int) -> NetworkVerdict:
    """Check whether a connection satisfies the namespace's policy.

    With no policies, all connections are allowed (default-open). A
    rule with matching source namespace/pod/port permits the
    connection; any mismatch denies.
    """
    rules = model.policies.get(namespace)
    if not rules:
        return NetworkVerdict(True, "no-policy-default-open")
    for rule in rules:
        if rule.kind != kind:
            continue
        if rule.from_namespace is not None and \
                rule.from_namespace != source_namespace:
            continue
        if rule.from_pod is not None and rule.from_pod != source_pod:
            continue
        if rule.port is not None and rule.port != port:
            continue
        return NetworkVerdict(True, "rule-matched")
    return NetworkVerdict(False, "no-matching-rule")


@dataclass
class PodPosture:
    """Combined risk posture of a pod."""

    pod: str
    risk_score: float
    risk_level: str
    risks: list[str] = field(default_factory=list)


def score_pod(pod: PodSpec, image: ContainerImage,
              image_verdict: ImageVerdict,
              runtime_verdict: RuntimeVerdict) -> PodPosture:
    """Score a pod's overall risk from image and runtime verdicts."""
    risks = list(image_verdict.risks) + list(runtime_verdict.risks)
    score = 0.0
    for risk in risks:
        if risk.startswith(("privileged", "host-", "dangerous-capability")):
            score += 30.0
        elif risk in ("runs-as-root", "embedded-secrets",
                      "mutable-tag", "digest-not-pinned"):
            score += 15.0
        elif risk == "service-account-automount":
            score += 10.0
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return PodPosture(pod.name, score, level, risks)
