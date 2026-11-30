"""Policy as code (S94): declarative policy documents, rule
evaluation, drift detection, and policy coverage.

A dependency-free reference model of policy-as-code, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Policy documents: versioned policy sets with statements
- Rules: allow/deny/warn rules over resources and attributes
- Evaluation: evaluating a request/resource against a policy set
- Drift detection: comparing expected vs effective policies
- Coverage: which resources are covered by which policies
- Enforcement: effective decisions with reasons
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "PolicyError",
    "Rule",
    "PolicyStatement",
    "PolicyDocument",
    "PolicySet",
    "EvaluationContext",
    "PolicyVerdict",
    "PolicyEngine",
    "PolicyDrift",
    "DriftDetector",
    "CoverageReport",
    "CoverageAnalyzer",
]


class PolicyError(Exception):
    """Raised on invalid policy inputs."""


@dataclass
class Rule:
    """A single policy rule."""

    name: str
    effect: str                       # allow, deny, warn
    resource: str                     # resource pattern (exact or *)
    conditions: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.effect not in ("allow", "deny", "warn"):
            raise PolicyError(f"unknown effect: {self.effect}")

    def matches(self, resource: str, attributes: dict[str, str]) -> bool:
        if self.resource != "*" and self.resource != resource:
            return False
        for key, value in self.conditions.items():
            if attributes.get(key, "") != value:
                return False
        return True


@dataclass
class PolicyStatement:
    """A policy statement: a named collection of rules."""

    name: str
    rules: list[Rule] = field(default_factory=list)

    def add(self, rule: Rule) -> None:
        self.rules.append(rule)


@dataclass
class PolicyDocument:
    """A versioned policy document."""

    name: str
    version: str
    statements: list[PolicyStatement] = field(default_factory=list)

    def add_statement(self, statement: PolicyStatement) -> None:
        self.statements.append(statement)

    def all_rules(self) -> list[Rule]:
        rules: list[Rule] = []
        for statement in self.statements:
            rules.extend(statement.rules)
        return rules


@dataclass
class PolicySet:
    """A policy set: an ordered collection of policy documents."""

    documents: list[PolicyDocument] = field(default_factory=list)

    def add(self, document: PolicyDocument) -> None:
        self.documents.append(document)

    def all_rules(self) -> list[Rule]:
        rules: list[Rule] = []
        for document in self.documents:
            rules.extend(document.all_rules())
        return rules


@dataclass
class EvaluationContext:
    """The context for a policy evaluation."""

    resource: str
    attributes: dict[str, str] = field(default_factory=dict)
    actor: str = ""


@dataclass
class PolicyVerdict:
    """Result of policy evaluation."""

    effect: str            # allow, deny, warn, none
    rule_name: str = ""
    statement: str = ""
    reason: str = ""


class PolicyEngine:
    """Evaluates requests against a policy set (deny-first, then allow)."""

    def __init__(self, policy_set: PolicySet | None = None) -> None:
        self.policy_set = policy_set or PolicySet()

    def evaluate(self, context: EvaluationContext) -> PolicyVerdict:
        """Evaluate a context against the policy set.

        Evaluation order: deny rules first (explicit veto), then warn,
        then allow. The first matching rule at the highest-priority
        effect wins.
        """
        rules = self.policy_set.all_rules()
        for effect in ("deny", "warn", "allow"):
            for rule in rules:
                if rule.effect == effect and rule.matches(
                        context.resource, context.attributes):
                    return PolicyVerdict(
                        effect, rule.name, rule.resource,
                        f"matched-{effect}-rule")
        return PolicyVerdict("none", reason="no-matching-rule")


@dataclass
class PolicyDrift:
    """A drift between expected and effective policy."""

    policy_name: str
    kind: str            # rule-added, rule-removed, rule-changed
    rule_name: str
    expected: str
    effective: str


@dataclass
class DriftDetector:
    """Detects drift between expected and effective policy sets."""

    expected: PolicySet = field(default_factory=PolicySet)
    effective: PolicySet = field(default_factory=PolicySet)

    def compare(self) -> list[PolicyDrift]:
        """Compare expected vs effective policy sets."""
        drifts: list[PolicyDrift] = []
        expected_rules = {
            (d.name, r.name, r.effect, r.resource): r
            for d in self.expected.documents for r in d.all_rules()
        }
        effective_rules = {
            (d.name, r.name, r.effect, r.resource): r
            for d in self.effective.documents for r in d.all_rules()
        }
        for key in expected_rules:
            if key not in effective_rules:
                drifts.append(PolicyDrift(
                    key[0], "rule-removed", key[1],
                    f"{key[2]}:{key[3]}", "absent"))
        for key in effective_rules:
            if key not in expected_rules:
                drifts.append(PolicyDrift(
                    key[0], "rule-added", key[1],
                    "absent", f"{key[2]}:{key[3]}"))
        return drifts


@dataclass
class CoverageReport:
    """A coverage report over resources and policies."""

    total_resources: int
    covered: int
    uncovered: list[str] = field(default_factory=list)

    @property
    def coverage_ratio(self) -> float:
        if self.total_resources == 0:
            return 0.0
        return self.covered / self.total_resources


@dataclass
class CoverageAnalyzer:
    """Analyzes which resources are covered by policy rules."""

    policies: PolicySet | None = None

    def analyze(self, resources: list[str]) -> CoverageReport:
        """Analyze coverage of a resource list against the policy set.

        Coverage is determined by the rule's resource pattern; rule
        conditions are runtime constraints, not coverage constraints.
        """
        rules = (self.policies or PolicySet()).all_rules()
        patterns = {r.resource for r in rules}
        uncovered: list[str] = []
        covered = 0
        for resource in resources:
            if any(pattern == "*" or pattern == resource
                   for pattern in patterns):
                covered += 1
            else:
                uncovered.append(resource)
        return CoverageReport(len(resources), covered, uncovered)
