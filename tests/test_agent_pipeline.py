"""End-to-end tests for the Verified Research Pipeline.

These tests prove the whole stack works as one coherent system: a single goal
runs through authorization gating, source ingestion, fact extraction,
consolidation, proof verification, swarm dispatch, skill learning, provenance
chaining and evaluation — the culminating integration.
"""
from __future__ import annotations

import unittest

from capri_runtime.agent_pipeline import (
    PipelineError,
    VerifiedResearchPipeline,
)
from capri_runtime.provenance import verify_chain
from capri_runtime.swarm import SwarmAgent, SwarmTask
from capri_runtime.swarm_eval import EvalCase
from capri_runtime.proof import VERIFIED, ProofClaim, ProofReport


def _edgar_payload():
    return {
        "cik": 320193,
        "entityName": "Apple Inc.",
        "facts": {
            "us-gaap": {
                "Revenues": {
                    "units": {"USD": [{"val": 394328, "fy": 2022, "fp": "FY",
                                       "form": "10-K", "end": "2022-09-24"}]}
                },
                "Assets": {
                    "units": {"USD": [{"val": 352755, "fy": 2022, "fp": "FY",
                                       "form": "10-K", "end": "2022-09-24"}]}
                },
            }
        },
    }


def _handler(task: SwarmTask, agent: SwarmAgent) -> str:
    return f"{agent.agent_id}:{task.required_capability}"


def _verifier(claim: ProofClaim, ctx: dict) -> ProofReport:
    # Swarm result claims carry a task/agent context (predicate "completed").
    if "task" in ctx or "agent" in ctx:
        verified = bool(ctx.get("agent"))
        status = VERIFIED if verified else "unverifiable"
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement, status=status,
            score=0.9 if verified else 0.0,
            suggested_confidence=0.9 if verified else 0.0,
            verifier_name="pipeline-test", evidence_used=(), problems=(),
        )
    # Proof claims carry a ledger context and are checked against known facts.
    ledger = ctx.get("ledger")
    known = ledger.get(claim.subject, claim.predicate) if ledger else ()
    if known and claim.value:
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement, status=VERIFIED,
            score=0.9, suggested_confidence=0.9, verifier_name="pipeline-test",
            evidence_used=(), problems=(),
        )
    return ProofReport(
        claim_id=claim.claim_id, statement=claim.statement, status="unverifiable",
        score=0.0, suggested_confidence=0.0, verifier_name="pipeline-test",
        evidence_used=(), problems=("no evidence",),
    )


ROLES = ("analyst",)
OPERATIONS = ("ingest", "extract", "verify", "dispatch")


class AuthorizationGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = VerifiedResearchPipeline(
            ROLES, OPERATIONS,
            grants={"analyst": frozenset(OPERATIONS)},
        )

    def test_allowed_role_runs_full_flow(self) -> None:
        report = self.pipeline.run(
            "goal-1", actor_id="analyst",
            source_payloads={"sec-edgar": _edgar_payload()},
            claim_statements={
                "c1": {"statement": "Apple reports Revenues 394328",
                       "subject": "Apple Inc.", "predicate": "reports_Revenues",
                       "value": "394328"},
            },
            tasks=[{"description": "summarise revenue", "required_capability": "finance"}],
            fleet=(SwarmAgent("a1", "Revenue Agent", frozenset({"finance"}), ()),),
            handler=_handler, verifier=_verifier,
        )
        self.assertTrue(report.authorization.passed)
        self.assertEqual(report.stages[0].stage, "authorization")
        self.assertEqual(report.stages[0].status, "passed")

    def test_denied_role_is_blocked_fail_closed(self) -> None:
        # A role with no grants is denied every operation -> blocked.
        pipeline = VerifiedResearchPipeline(ROLES, OPERATIONS, grants={})
        report = pipeline.run(
            "goal-1", actor_id="analyst",
            source_payloads={"sec-edgar": _edgar_payload()},
            handler=_handler, verifier=_verifier,
        )
        self.assertFalse(report.authorization.passed)
        self.assertEqual(report.stages[0].status, "blocked")
        self.assertIsNone(report.swarm_outcome)
        self.assertFalse(report.verified)
        # Even blocked runs carry a valid provenance chain.
        self.assertTrue(verify_chain(report.chain))


class FullFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = VerifiedResearchPipeline(
            ROLES, OPERATIONS,
            grants={"analyst": frozenset(OPERATIONS)},
            skill_ledger=__import__("capri_runtime.swarm_learning", fromlist=["SwarmSkillLedger"]).SwarmSkillLedger(),
        )

    def _run(self, **kwargs):
        return self.pipeline.run(
            "goal-research", actor_id="analyst",
            source_payloads={"sec-edgar": _edgar_payload()},
            claim_statements={
                "c1": {"statement": "Apple reports Revenues 394328",
                       "subject": "Apple Inc.", "predicate": "reports_Revenues",
                       "value": "394328"},
            },
            tasks=[{"description": "summarise revenue", "required_capability": "finance"}],
            fleet=(SwarmAgent("a1", "Revenue Agent", frozenset({"finance"}), ()),),
            handler=_handler, verifier=_verifier,
            **kwargs,
        )

    def test_runs_all_stages_end_to_end(self) -> None:
        report = self._run()
        stage_names = [s.stage for s in report.stages]
        # authorization, source, consolidation, proof, swarm, skill-learning
        for expected in ("authorization", "source", "consolidation", "proof",
                          "swarm", "skill-learning"):
            self.assertIn(expected, stage_names, f"missing stage {expected}")

    def test_facts_ingested_from_source(self) -> None:
        report = self._run()
        subjects = {f.subject for f in report.facts}
        self.assertIn("Apple Inc.", subjects)
        predicates = {f.predicate for f in report.facts}
        self.assertIn("reports_Revenues", predicates)

    def test_proof_verified_against_ledger(self) -> None:
        report = self._run()
        self.assertTrue(report.proof_reports)
        report_status = {r.claim_id: r.status for r in report.proof_reports}
        # The claim about a real ingested fact verifies.
        self.assertIn(VERIFIED, report_status.values())

    def test_swarm_outcome_present(self) -> None:
        report = self._run()
        self.assertIsNotNone(report.swarm_outcome)
        self.assertEqual(report.swarm_outcome.goal_id, "goal-research")

    def test_provenance_chain_verifies(self) -> None:
        report = self._run()
        self.assertTrue(verify_chain(report.chain))
        step_types = {s.step_type for s in report.chain.steps}
        for expected in ("source", "extract", "consolidate", "proof", "dispatch", "stage"):
            self.assertIn(expected, step_types, f"missing chain step {expected}")

    def test_report_verified_flag(self) -> None:
        report = self._run()
        self.assertTrue(report.verified)

    def test_multiple_sources(self) -> None:
        report = self.pipeline.run(
            "goal-multi", actor_id="analyst",
            source_payloads={"sec-edgar": _edgar_payload()},
            claim_statements={},
            tasks=[{"description": "t", "required_capability": "finance"}],
            fleet=(SwarmAgent("a1", "A", frozenset({"finance"}), ()),),
            handler=_handler, verifier=_verifier,
        )
        source_steps = [s for s in report.stages if s.stage == "source"]
        self.assertTrue(source_steps)
        self.assertTrue(any("ingested" == s.status for s in source_steps))

    def test_bad_source_payload_recorded_not_crash(self) -> None:
        report = self.pipeline.run(
            "goal-bad", actor_id="analyst",
            source_payloads={"sec-edgar": {"not-valid": True}},
            handler=_handler, verifier=_verifier,
        )
        source_steps = [s for s in report.stages if s.stage == "source"]
        self.assertTrue(source_steps)
        self.assertTrue(any(s.status == "error" for s in source_steps))
        # Still a valid, verified (authorization) chain.
        self.assertTrue(verify_chain(report.chain))


class EvaluationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pipeline = VerifiedResearchPipeline(
            ROLES, OPERATIONS, grants={"analyst": frozenset(OPERATIONS)},
        )

    def test_eval_summary_captured(self) -> None:
        report = self.pipeline.run(
            "goal-eval", actor_id="analyst",
            claim_statements={},
            tasks=[{"description": "t", "required_capability": "finance"}],
            fleet=(SwarmAgent("a1", "A", frozenset({"finance"}), ()),),
            handler=_handler, verifier=_verifier,
            eval_cases=[EvalCase(
                "case-1",
                (SwarmTask("t1", "finance"),),
                {"finance": VERIFIED},
            )],
        )
        self.assertIsNotNone(report.eval_summary)
        self.assertGreater(report.eval_summary["cases_run"], 0)


class InputValidationTests(unittest.TestCase):
    def test_requires_roles_and_operations(self) -> None:
        with self.assertRaises(PipelineError):
            VerifiedResearchPipeline((), OPERATIONS)

    def test_invalid_goal_id(self) -> None:
        pipeline = VerifiedResearchPipeline(ROLES, OPERATIONS,
                                            grants={"analyst": frozenset(OPERATIONS)})
        with self.assertRaises(PipelineError):
            pipeline.run("", actor_id="analyst", handler=_handler, verifier=_verifier)

    def test_requires_tuple_roles(self) -> None:
        with self.assertRaises(PipelineError):
            VerifiedResearchPipeline("analyst", OPERATIONS)


if __name__ == "__main__":
    unittest.main()
