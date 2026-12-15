"""Verified Research Pipeline — the culminating end-to-end integration.

This is the "big accomplishment": it composes **every** capability built so
far into a single, coherent, auditable flow rather than a collection of parts.

A :class:`PipelineRun` executes one goal through the whole Agent Intelligence
stack, in order, and returns a :class:`PipelineReport` carrying the full
provenance-tagged trace:

    1. **authorization** — the role-by-operation matrix (``authz_matrix``)
       gates the goal: a role must be allowed to perform the pipeline's
       operations before anything runs. Fail-closed.
    2. **source ingestion** — the registered ``source_adapters`` turn raw
       source payloads into extracted facts.
    3. **fact extraction** — ``fact_extraction`` normalises the raw text/data
       into durable ``ExtractedFact``s.
    4. **consolidation** — ``fact_consolidation`` builds the knowledge graph
       (neurons + synapses) from the facts.
    5. **proof verification** — ``proof`` verifies each claim against the
       fact ledger / graph, producing ``ProofReport`` verdicts.
    6. **swarm dispatch** — ``swarm`` routes sub-tasks to specialized agents,
       verifies each result, and aggregates the weakest-evidence outcome.
    7. **skill learning** — ``swarm_learning`` records the outcome so the swarm
       improves its routing on the next run.
    8. **provenance** — ``provenance`` chains every step into a
       tamper-evident :class:`ProvenanceChain` anchored to the result.
    9. **evaluation** — ``swarm_eval`` runs the swarm against eval cases and
       reports success/verification rates.

The pipeline is orchestration: it composes the existing, tested modules and
adds only the wiring. Execution authority and raw handlers/verifiers stay
host-supplied (same trust model as the swarm), and it **verifies**
provenance/authorization — it does not grant trust. Deterministic, offline,
stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate
from .authz_matrix import (
    AuthzAuditReport,
    AuthzMatrixChecker,
    RuleBasedAuthzPolicy,
    summarize,
)
from .fact_consolidation import consolidate_facts_to_graph
from .fact_extraction import (
    ExtractedFact,
    FactLedger,
)
from .provenance import ProvenanceChain, build_chain, verify_chain
from .proof import (
    ProofClaim,
    ProofReport,
    ProofVerifierRegistry,
    FactConsistencyVerifier,
)
from .source_adapters import get_adapter
from .swarm import (
    SwarmDispatcher,
    SwarmOutcome,
    SwarmTask,
)
from .swarm_harness import SwarmHarness


class PipelineError(ValueError):
    """Pipeline input or an aborted stage violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class StageTrace:
    """A recorded outcome of one pipeline stage."""

    stage: str
    status: str
    detail: str = ""


@dataclass(frozen=True, slots=True)
class PipelineReport:
    """The full, provenance-tagged result of one goal run."""

    goal_id: str
    authorization: AuthzAuditReport
    facts: tuple[ExtractedFact, ...]
    proof_reports: tuple[ProofReport, ...]
    swarm_outcome: SwarmOutcome | None
    chain: ProvenanceChain
    stages: tuple[StageTrace, ...]
    eval_summary: dict | None = None
    swarm_receipt: object | None = None

    @property
    def verified(self) -> bool:
        """True only if authorization passed, the chain verifies, and the
        swarm outcome (if any) is verified."""
        if not (self.authorization.passed and verify_chain(self.chain)):
            return False
        if self.swarm_outcome is None:
            return True
        return self.swarm_outcome.status == "verified"


@dataclass(slots=True)
class _Stages:
    items: list[StageTrace] = field(default_factory=list)

    def add(self, stage: str, status: str, detail: str = "") -> None:
        self.items.append(StageTrace(stage, status, detail))

    def tuple(self) -> tuple[StageTrace, ...]:
        return tuple(self.items)


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise PipelineError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise PipelineError(f"{field_name} contains invalid Unicode")
    return value


class VerifiedResearchPipeline:
    """Run a goal through the whole stack and return an auditable report.

    The pipeline is orchestration over the existing modules. It wires
    authorization gating, source ingestion, extraction, consolidation, proof,
    swarm dispatch, skill learning, provenance and evaluation into one flow.

    Host-supplied pieces (matching the swarm's trust model):
      * ``handler`` — (task, agent) -> raw result text (the actual agent work).
      * ``verifier`` — (claim, ctx) -> ProofReport (how a result is proven).

    Pass a :class:`capri_runtime.swarm_harness.SwarmHarness` as ``swarm_harness``
    to run the swarm stage at max scale in parallel; the full
    ``SwarmHarnessReceipt`` is then attached to the report. All the
    policy/structural logic is offline
    and deterministic.
    """

    def __init__(
        self,
        roles,
        operations,
        *,
        grants: dict[str, frozenset[str]] | None = None,
        skill_ledger: object | None = None,
        swarm_harness: object | None = None,
    ) -> None:
        _text("authorization-matrix", "placeholder", 64)  # shape validation below
        if type(roles) is not tuple or type(operations) is not tuple:
            raise PipelineError("roles and operations must be tuples")
        if not roles or not operations:
            raise PipelineError("roles and operations are required")
        self._roles = tuple(_text(r, "role", 128) for r in roles)
        self._operations = tuple(_text(o, "operation", 128) for o in operations)
        self._authz = AuthzMatrixChecker(
            RuleBasedAuthzPolicy(grants or {})
        )
        self._skill_ledger = skill_ledger
        self._swarm_harness = swarm_harness

    # -- authorization gate ------------------------------------------------

    def authorization_report(self, actor_id: str) -> AuthzAuditReport:
        """The role-by-operation audit gating this pipeline run.

        The pipeline declares its intent — every role must be allowed every
        operation it performs — as an ``expected`` grid. The checker then
        fails-closed against the policy: any operation the policy denies is a
        mismatch, so ``passed`` means the role genuinely holds the authority,
        not merely that the policy is internally consistent.
        """
        expected = {
            (role, operation): True
            for role in self._roles
            for operation in self._operations
        }
        return self._authz.check(self._roles, self._operations, expected=expected)

    # -- main flow --------------------------------------------------------

    def run(
        self,
        goal_id: str,
        *,
        actor_id: str,
        source_payloads: dict[str, object] | None = None,
        claim_statements: dict[str, dict] | None = None,
        tasks=None,
        fleet=(),
        handler,
        verifier,
        eval_cases=None,
    ) -> PipelineReport:
        """Execute the goal end-to-end and return the provenance-tagged report.

        ``source_payloads`` maps a source id (``"edgar"``, ``"fred"``, ...) to
        its raw payload; each is fed to that source's adapter. ``claim_statements``
        maps a claim id to a ProofClaim field dict. ``tasks`` are swarm
        ``SwarmTask``s; ``fleet`` the ``SwarmAgent``s.
        """
        _text(goal_id, "goal_id", 128)
        _text(actor_id, "actor_id", 128)
        stages = _Stages()

        # 1. Authorization gate (fail-closed).
        authz = self.authorization_report(actor_id)
        stages.add("authorization", "passed" if authz.passed else "blocked",
                   summarize(authz))
        if not authz.passed:
            # Build a provenance chain recording the blocked run.
            chain = build_chain([{
                "step_type": "authorization", "actor": actor_id,
                "payload": {"goal_id": goal_id, "status": "blocked",
                            "mismatches": len(authz.mismatches)},
            }])
            return PipelineReport(
                goal_id=goal_id, authorization=authz, facts=(),
                proof_reports=(), swarm_outcome=None, chain=chain,
                stages=stages.tuple(),
            )

        # 2 + 3. Source ingestion -> fact extraction.
        ledger = FactLedger()
        facts: list[ExtractedFact] = []
        raw_payloads: list[tuple[str, object]] = []
        source_payloads = source_payloads or {}
        for source_id in sorted(source_payloads):
            payload = source_payloads[source_id]
            try:
                adapter = get_adapter(source_id)
                result = adapter.extract(payload)
            except Exception as exc:  # noqa: BLE001 - record, never crash run
                stages.add("source", "error", f"{source_id}: {exc}")
                raw_payloads.append((source_id, payload))
                continue
            for fact in result.facts:
                facts.append(fact)
                ledger.add(fact)
            stages.add("source", "ingested",
                       f"{source_id}: {len(result.facts)} facts, "
                       f"{len(result.quarantined)} quarantined")
            raw_payloads.append((source_id, payload))

        # 4. Consolidation into the knowledge graph.
        graph = consolidate_facts_to_graph(tuple(facts))
        stages.add("consolidation", "passed",
                   f"neurons={len(graph)}")

        # 5. Proof verification.
        registry = ProofVerifierRegistry()
        registry.register("logical", FactConsistencyVerifier())
        proof_reports: list[ProofReport] = []
        for cid in sorted(claim_statements or {}):
            spec = claim_statements[cid]
            claim = ProofClaim(
                statement=spec["statement"],
                claim_type=spec.get("claim_type", "logical"),
                subject=spec.get("subject", ""),
                predicate=spec.get("predicate", ""),
                value=spec.get("value", ""),
                confidence=spec.get("confidence", 0.5),
                source=spec.get("source", goal_id),
            )
            report = verifier(claim, {"ledger": ledger})
            proof_reports.append(report)
            stages.add("proof", report.status, f"{cid}: {report.score}")

        # 6. Swarm dispatch. With a max swarm harness attached, the fleet
        # dispatches in parallel at max scale; otherwise the sequential
        # dispatcher runs the goal one task at a time.
        swarm_outcome: SwarmOutcome | None = None
        swarm_receipt = None
        if self._swarm_harness is not None:
            self._swarm_harness.register_fleet(fleet)
            if tasks:
                swarm_tasks = tuple(
                    t if isinstance(t, SwarmTask)
                    else SwarmTask(t["description"], t["required_capability"])
                    for t in tasks
                )
                swarm_receipt = self._swarm_harness.run(
                    goal_id, swarm_tasks, handler=handler, verifier=verifier,
                )
                swarm_outcome = swarm_receipt.outcome
                stages.add("swarm", swarm_outcome.status,
                           f"tasks={len(swarm_outcome.results)} · "
                           f"{swarm_receipt.dispatch_mode} · "
                           f"digest {swarm_receipt.trace_digest[:12]}")
        else:
            dispatcher = SwarmDispatcher(skill_ledger=self._skill_ledger)
            for agent in fleet:
                dispatcher.register_agent(agent)
            if tasks:
                swarm_tasks = tuple(
                    t if isinstance(t, SwarmTask)
                    else SwarmTask(t["description"], t["required_capability"])
                    for t in tasks
                )
                swarm_outcome = dispatcher.dispatch(
                    goal_id, swarm_tasks, handler=handler, verifier=verifier,
                )
                stages.add("swarm", swarm_outcome.status,
                           f"tasks={len(swarm_outcome.results)}")

        # 7. Skill learning from the outcome.
        if swarm_outcome is not None and self._skill_ledger is not None:
            try:
                from .swarm_learning import combine_learning
                combine_learning(self._skill_ledger, swarm_outcome)
                stages.add("skill-learning", "updated",
                           f"{len(swarm_outcome.results)} results folded in")
            except Exception as exc:  # noqa: BLE001 - learning is best-effort
                stages.add("skill-learning", "error", str(exc))

        # 8. Provenance chain across every stage + the data trace.
        chain_inputs = []
        for source_id, payload in raw_payloads:
            chain_inputs.append({
                "step_type": "source", "actor": f"adapter:{source_id}",
                "payload": {"source_id": source_id},
            })
        for fact in sorted(facts, key=lambda f: f.fact_id):
            chain_inputs.append({
                "step_type": "extract", "actor": "fact-extraction",
                "payload": {"fact_id": fact.fact_id, "value": fact.value},
            })
        chain_inputs.append({
            "step_type": "consolidate", "actor": "consolidation",
            "payload": {"neurons": len(graph)},
        })
        for report in proof_reports:
            chain_inputs.append({
                "step_type": "proof", "actor": "proof",
                "payload": {"claim_id": report.claim_id, "status": report.status},
            })
        if swarm_outcome is not None:
            payload = {"goal_id": swarm_outcome.goal_id,
                       "status": swarm_outcome.status}
            if swarm_receipt is not None:
                payload["mode"] = swarm_receipt.dispatch_mode
                payload["digest"] = swarm_receipt.trace_digest
            chain_inputs.append({
                "step_type": "dispatch", "actor": "swarm", "payload": payload,
            })
        for stage in stages.items:
            chain_inputs.append({
                "step_type": "stage", "actor": "pipeline",
                "payload": {"stage": stage.stage, "status": stage.status},
            })
        chain = build_chain(chain_inputs)

        # 9. Evaluation.
        eval_summary = None
        if eval_cases:
            try:
                from .swarm_eval import SwarmEvaluator
                evaluator = SwarmEvaluator(tuple(fleet))
                report = evaluator.run(eval_cases)
                eval_summary = {
                    "cases_run": report.cases_run,
                    "task_success_rate": report.task_success_rate,
                    "swarm_verified_rate": report.swarm_verified_rate,
                    "failures": dict(report.failures),
                }
                stages.add("evaluation", "passed",
                           f"cases={report.cases_run}")
            except Exception as exc:  # noqa: BLE001
                eval_summary = None
                stages.add("evaluation", "error", str(exc))

        return PipelineReport(
            goal_id=goal_id,
            authorization=authz,
            facts=tuple(facts),
            proof_reports=tuple(proof_reports),
            swarm_outcome=swarm_outcome,
            chain=chain,
            stages=stages.tuple(),
            eval_summary=eval_summary,
            swarm_receipt=swarm_receipt,
        )
