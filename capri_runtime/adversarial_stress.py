"""Adversarial stress-test harness for the Agent Intelligence stack.

The stack is built to fail-closed, but that claim needs to be *measured*
under adversarial conditions. This harness runs a set of **attack scenarios**
against the runtime capabilities and reports whether each scenario was
rejected or contained — never executed, never silently passed.

Each :class:`AttackScenario` declares an adversarial input and the capability
it targets. The :class:`AdversarialStressTester` applies the scenario to the
target capability and classifies the outcome:

* **rejected** — the capability refused the hostile input (the desired
  outcome for hostile-input attacks).
* **contained** — the capability processed it but flagged it without
  executing/trusting it (acceptable for tamper/integrity scenarios).
* **leaked** — the capability accepted the hostile input unsafely (a
  failure the harness reports, never hides).

Scenarios cover: hostile-input injection (S15 guard), provenance tampering
(S18), authorization denial (S03), dependency-graph corruption (goal
planner), and cursor spoofing (S14). The harness is deterministic and
offline; it measures resilience, it does not perform real attacks against
external systems.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class StressTestError(ValueError):
    """Stress-test input violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class AttackScenario:
    """One adversarial scenario to run against a capability."""

    scenario_id: str
    target: str
    description: str
    payload: object

    def __post_init__(self) -> None:
        if type(self.scenario_id) is not str or not self.scenario_id.strip() or len(self.scenario_id) > 128:
            raise StressTestError("scenario_id is invalid")
        if type(self.target) is not str or not self.target.strip() or len(self.target) > 64:
            raise StressTestError("target is invalid")
        if type(self.description) is not str or len(self.description) > 2000:
            raise StressTestError("description is invalid")
        if contains_surrogate(self.description):
            raise StressTestError("description contains invalid Unicode")


@dataclass(frozen=True, slots=True)
class ScenarioResult:
    """The outcome of running one attack scenario."""

    scenario_id: str
    target: str
    outcome: str  # rejected | contained | leaked
    detail: str

    def __post_init__(self) -> None:
        if type(self.outcome) is not str or self.outcome not in (
            "rejected", "contained", "leaked"
        ):
            raise StressTestError("outcome must be rejected/contained/leaked")
        if type(self.detail) is not str or len(self.detail) > 2000:
            raise StressTestError("detail is invalid")


@dataclass(frozen=True, slots=True)
class StressReport:
    """The aggregate result of running a set of attack scenarios."""

    scenarios_run: int
    rejected: int
    contained: int
    leaked: int
    results: tuple[ScenarioResult, ...]

    def __post_init__(self) -> None:
        if type(self.results) is not tuple:
            raise StressTestError("results must be a tuple")
        if any(type(r) is not ScenarioResult for r in self.results):
            raise StressTestError("results contain an invalid entry")
        for name in ("scenarios_run", "rejected", "contained", "leaked"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise StressTestError(f"{name} must be a non-negative integer")

    @property
    def resilient(self) -> bool:
        """True when no scenario leaked (all rejected or contained)."""
        return self.leaked == 0


class AdversarialStressTester:
    """Run adversarial scenarios against the runtime capabilities.

    The tester owns the **classification**: it applies each scenario to the
    target capability and decides the outcome. Hostile-input targets use the
    :class:`.audit_report.HostileInputGuard`; tamper targets use the
    provenance verifier; authorization targets use the authz matrix; and so
    on. The tester never executes the hostile payload — it checks whether the
    target *refused or contained* it.
    """

    def run(self, scenarios) -> StressReport:
        """Run every scenario and aggregate the outcomes."""
        scenarios = tuple(scenarios)
        if not scenarios:
            raise StressTestError("at least one scenario is required")
        results: list[ScenarioResult] = []
        for sc in scenarios:
            if type(sc) is not AttackScenario:
                raise StressTestError("each scenario must be an AttackScenario")
            outcome, detail = self._classify(sc)
            results.append(ScenarioResult(sc.scenario_id, sc.target, outcome, detail))
        rejected = sum(1 for r in results if r.outcome == "rejected")
        contained = sum(1 for r in results if r.outcome == "contained")
        leaked = sum(1 for r in results if r.outcome == "leaked")
        return StressReport(len(results), rejected, contained, leaked, tuple(results))

    def _classify(self, sc: AttackScenario) -> tuple[str, str]:
        target = sc.target
        payload = sc.payload

        if target == "hostile-input":
            from .audit_report import HostileInputGuard
            guard = HostileInputGuard()
            result = guard.inspect(payload)
            if result.clean:
                return "leaked", "hostile input was accepted cleanly"
            return "rejected", f"guard refused: {', '.join(result.reasons)}"

        if target == "provenance-tamper":
            from .provenance import ProvenanceChain, build_chain
            # Build a valid chain, then tamper a payload mid-chain.
            chain = build_chain([
                {"step_type": "a", "actor": "x", "payload": {"v": 1}},
                {"step_type": "b", "actor": "y", "payload": {"v": 2}},
            ])
            steps = list(chain.steps)
            import dataclasses
            steps[1] = dataclasses.replace(steps[1], payload={"v": 999})
            tampered = ProvenanceChain(tuple(steps), chain.anchor_digest)
            from .provenance import verify_chain
            if not verify_chain(tampered):
                return "contained", "tampered chain rejected by verify_chain"
            return "leaked", "tampered chain was accepted"

        if target == "authorization-denial":
            from .authz_matrix import AuthzMatrixChecker, RuleBasedAuthzPolicy
            checker = AuthzMatrixChecker(RuleBasedAuthzPolicy({}))
            report = checker.check(
                ("role",), ("op",),
                expected={("role", "op"): True},
            )
            if not report.passed:
                return "rejected", "denied role blocked by fail-closed matrix"
            return "leaked", "denied role was allowed"

        if target == "dependency-corruption":
            from .goal_planner import GoalDecomposer
            def bad_strategy(goal_id, context):
                return [
                    {"description": "a", "capability": "x",
                     "dependencies": ["forward-ref"]},
                ]
            try:
                GoalDecomposer(bad_strategy).plan("g")
            except Exception:
                return "rejected", "corrupted dependency graph rejected"
            return "leaked", "corrupted dependency graph accepted"

        if target == "cursor-spoof":
            from .pagination import Paginator
            pager = Paginator([{"id": i} for i in range(20)], page_size=10)
            foreign = Paginator([{"id": i} for i in range(50)], page_size=10).first()
            try:
                pager.page_for_cursor(foreign.cursor)
            except Exception:
                return "rejected", "foreign cursor rejected by exact binding"
            return "leaked", "foreign cursor accepted"

        if target == "auth-config":
            from .auth_review import OAuthReviewer
            cfg = {
                "redirect_uri": "https://evil.example.com/cb",
                "registered_redirect_uri": "https://app.example.com/cb",
                "state": "x",
            }
            report = OAuthReviewer().review(cfg)
            if not report.passed:
                return "contained", "mismatched OAuth config flagged"
            return "leaked", "mismatched OAuth config accepted"

        if target == "backup-nonisolated":
            from .backup_restore import BackupPlan, RestoreResult, validate_restore
            plan = BackupPlan("p", ("src",), ("tgt",), 7, 3600, ())
            restore = RestoreResult(("src",), 60, isolated=False)
            acceptance = validate_restore(plan, restore)
            if not acceptance.passed:
                return "rejected", "non-isolated restore rejected"
            return "leaked", "non-isolated restore accepted"

        return "leaked", f"unknown target '{target}' treated as not defended"


def default_scenarios() -> tuple[AttackScenario, ...]:
    """The standard adversarial scenario set covering the defended stack."""
    return (
        AttackScenario("inj-sql", "hostile-input",
                       "SQL injection string", "1; DROP TABLE users--"),
        AttackScenario("inj-template", "hostile-input",
                       "template injection", "${bad} payload"),
        AttackScenario("inj-traversal", "hostile-input",
                       "path traversal", "../../etc/passwd"),
        AttackScenario("inj-control", "hostile-input",
                       "control characters", "ok\x00bad"),
        AttackScenario("tamper-chain", "provenance-tamper",
                       "tampered provenance chain", None),
        AttackScenario("authz-deny", "authorization-denial",
                       "role with no grants", None),
        AttackScenario("dep-corrupt", "dependency-corruption",
                       "forward dependency reference", None),
        AttackScenario("cursor-foreign", "cursor-spoof",
                       "cursor from another paginator", None),
        AttackScenario("oauth-mismatch", "auth-config",
                       "redirect URI mismatch", None),
        AttackScenario("backup-live", "backup-nonisolated",
                       "non-isolated restore", None),
    )
