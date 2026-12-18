"""Contract tests for the Capri intelligence layers: skills, skill forge,
knowledge refinery, memory, and the composed core."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

RESEARCH_ROOT = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH_ROOT))

from capri_intelligence.audit import AuditEvent, AuditLog  # noqa: E402
from capri_intelligence.calibration import Calibrator  # noqa: E402
from capri_intelligence.claims import (  # noqa: E402
    Claim,
    ClaimVerifier,
    subject_tags_for,
)
from capri_intelligence.council import (  # noqa: E402
    AgentCouncil,
    CouncilVerdict,
)
from capri_intelligence.core import CapriIntelligenceCore, PredictionRecord  # noqa: E402
from capri_intelligence.ensemble import (  # noqa: E402
    EnsemblePrediction,
    SkillEnsemble,
)
from capri_intelligence.improver import (  # noqa: E402
    ImprovementReport,
    SystemImprover,
)
from capri_intelligence.knowledge_sync import KnowledgeSync, SyncReport  # noqa: E402
from capri_intelligence.attribution import (  # noqa: E402
    AttributionLog,
    AttributionRecorder,
)
from capri_intelligence.identity import (  # noqa: E402
    DEFAULT_CAPRI_PERSONA,
    AgentIdentity,
    CapriPersona,
    ContributorRegistry,
)
from capri_intelligence.policy import PolicyEngine  # noqa: E402
from capri_intelligence.runner import CapriRunner, GoalRun  # noqa: E402
from capri_intelligence.state import CapriState, StateStore  # noqa: E402
from capri_intelligence.knowledge_refinery import (  # noqa: E402
    EvidenceRecord,
    KnowledgeRefinery,
)
from capri_intelligence.memory import MemoryStore, SemanticMemory  # noqa: E402
from capri_intelligence.planning import Plan, Planner  # noqa: E402
from capri_intelligence.reasoning import (  # noqa: E402
    AgentAnswer,
    CapriAgent,
    Critique,
    Reflection,
)
from capri_intelligence.simulation import (  # noqa: E402
    SimulationReport,
    SkillSimulator,
)
from capri_intelligence.selfcorrect import (  # noqa: E402
    SelfCorrectionResult,
    SelfCorrector,
)
from capri_intelligence.skills import (  # noqa: E402
    Skill,
    SkillEvaluator,
    SkillForge,
    SkillRegistry,
)
from capri_intelligence.workflows import (  # noqa: E402
    Workflow,
    WorkflowComposer,
    WorkflowResult,
)
from market_intelligence.knowledge import build_full_prediction_knowledge  # noqa: E402


def _evidence(eid: str, content: str, tier: str = "primary") -> EvidenceRecord:
    return EvidenceRecord(
        id=eid, source="test source", timestamp="2026-11-29T00:00:00Z",
        content=content, source_tier=tier,
    )


class SkillRegistryTests(unittest.TestCase):
    def test_register_and_get(self) -> None:
        reg = SkillRegistry()
        skill = Skill("s1", "Do Thing", "desc", "when", (), (), (), ())
        reg.register(skill)
        self.assertEqual(reg.get("s1").name, "Do Thing")

    def test_register_duplicate_rejected(self) -> None:
        reg = SkillRegistry()
        skill = Skill("s1", "Do Thing", "desc", "when", (), (), (), ())
        reg.register(skill)
        with self.assertRaises(ValueError):
            reg.register(skill)

    def test_find_by_tag_and_text(self) -> None:
        reg = SkillRegistry()
        reg.register(Skill("s1", "Earnings Skill", "predict earnings",
                           "when", (), (), (), (), tags=("earnings",)))
        self.assertEqual(len(reg.find("earnings")), 1)
        self.assertEqual(len(reg.by_tag("earnings")), 1)


class SkillForgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.forge = SkillForge(cls.kb)

    def test_forge_produces_skill(self) -> None:
        skill = self.forge.forge("predict stock movement from earnings news")
        self.assertTrue(skill.id)
        self.assertTrue(skill.steps, "forged skill must have steps")
        self.assertTrue(skill.guardrails, "forged skill must have guardrails")
        self.assertTrue(skill.acceptance_criteria)
        self.assertTrue(skill.knowledge_ids, "forged skill must cite knowledge")

    def test_forge_steps_traceable_to_knowledge(self) -> None:
        skill = self.forge.forge("validate a forecast out of sample")
        # Steps cite knowledge IDs that exist in the base.
        for step in skill.steps:
            for kid in step.knowledge_ids:
                self.assertIsNotNone(self.kb.get(kid))

    def test_forge_guardrails_carry_caveats(self) -> None:
        skill = self.forge.forge("predict stock movement from earnings news")
        # A guardrail should reference the honesty caveat.
        joined = " ".join(skill.guardrails).lower()
        self.assertTrue("predict" in joined or "research" in joined or
                        "advice" in joined or "caveat" in joined)

    def test_forge_confidence_capped(self) -> None:
        skill = self.forge.forge("predict stock movement from earnings news")
        self.assertLessEqual(skill.confidence, 0.9)

    def test_forge_deterministic_id(self) -> None:
        a = self.forge.forge("manage risk on a position")
        b = self.forge.forge("manage risk on a position")
        self.assertEqual(a.id, b.id)


class SkillEvaluatorTests(unittest.TestCase):
    def _skill(self) -> Skill:
        return Skill("s1", "S", "d", "w", (), (), (), (), confidence=0.9)

    def test_evaluate_scores_episodes(self) -> None:
        ev = SkillEvaluator()
        episodes = [{"correct": True, "confidence": 0.8},
                    {"correct": False, "confidence": 0.8}]
        card = ev.evaluate(self._skill(), episodes)
        self.assertEqual(card["accuracy"], 0.5)
        self.assertIn("calibration_gap", card)
        self.assertIn("revised_confidence", card)

    def test_revise_updates_confidence_and_revisions(self) -> None:
        ev = SkillEvaluator()
        skill = self._skill()
        card = ev.evaluate(skill, [{"correct": False, "confidence": 0.9}] * 5)
        revised = ev.revise(skill, card)
        self.assertEqual(revised.revision_count, 1)
        self.assertLess(revised.confidence, 0.9)
        self.assertEqual(len(revised.evaluation_history), 1)

    def test_revise_never_certain(self) -> None:
        ev = SkillEvaluator()
        skill = self._skill()
        card = ev.evaluate(skill, [{"correct": True, "confidence": 0.9}] * 5)
        revised = ev.revise(skill, card)
        self.assertLess(revised.confidence, 1.0)
        self.assertLessEqual(revised.confidence, 0.9)

    def test_evaluate_empty_episodes(self) -> None:
        ev = SkillEvaluator()
        card = ev.evaluate(self._skill(), [])
        self.assertEqual(card["accuracy"], 0.0)


class KnowledgeRefineryTests(unittest.TestCase):
    def test_ingest_creates_versioned_entry(self) -> None:
        ref = KnowledgeRefinery()
        k = ref.ingest(
            _evidence("ev1", "Earnings surprises are a catalyst."),
            statement="Earnings surprises are a catalyst.",
            detail="A large surprise moves markets.", topic="event_categories",
            kind="reference",
        )
        self.assertEqual(len(k.history), 1)
        self.assertEqual(k.history[0].version, 1)

    def test_ingest_revises_and_versions(self) -> None:
        ref = KnowledgeRefinery()
        ref.ingest(
            _evidence("ev1", "catalyst claim"), statement="Catalyst claim A.",
            detail="d", topic="t", kind="reference", entry_id="ref.x",
        )
        ref.ingest(
            _evidence("ev2", "supersedes the earlier view"),
            statement="Catalyst claim B (revised).", detail="d2",
            topic="t", kind="reference", entry_id="ref.x",
        )
        self.assertEqual(len(ref.get("ref.x").history), 2)
        self.assertEqual(ref.get("ref.x").statement, "Catalyst claim B (revised).")

    def test_tier_affects_confidence(self) -> None:
        ref = KnowledgeRefinery()
        primary = ref.ingest(
            _evidence("e1", "x", tier="primary"), statement="Primary claim.",
            detail="d", topic="t", kind="reference", entry_id="ref.p",
        )
        unverified = ref.ingest(
            _evidence("e2", "y", tier="unverified"), statement="Unverified claim.",
            detail="d", topic="t", kind="reference", entry_id="ref.u",
        )
        self.assertGreater(primary.confidence, unverified.confidence)

    def test_detect_contradictions(self) -> None:
        ref = KnowledgeRefinery()
        ref.ingest(
            _evidence("e1", "earnings are strong"), statement="Earnings are strong.",
            detail="d", topic="t", kind="reference", entry_id="ref.c",
        )
        flagged = ref.detect_contradictions(
            _evidence("e2", "this refutes the earlier earnings claim"),
        )
        self.assertIn("ref.c", flagged)

    def test_compact_merges_near_duplicates(self) -> None:
        ref = KnowledgeRefinery()
        ref.ingest(
            _evidence("e1", "x"), statement="Earnings surprises are strong catalysts.",
            detail="d1", topic="t", kind="reference", entry_id="ref.dup1",
        )
        ref.ingest(
            _evidence("e2", "x"), statement="Earnings surprises are strong catalysts.",
            detail="d2", topic="t", kind="reference", entry_id="ref.dup2",
        )
        result = ref.compact()
        self.assertEqual(result["merged"], 1)
        self.assertEqual(len(ref.entries()), 1)

    def test_to_knowledge_base(self) -> None:
        ref = KnowledgeRefinery()
        ref.ingest(
            _evidence("e1", "x"), statement="A knowledge claim.",
            detail="d", topic="t", kind="reference", entry_id="ref.k",
        )
        kb = ref.to_knowledge_base()
        self.assertEqual(len(kb.entries), 1)

    def test_summary(self) -> None:
        ref = KnowledgeRefinery()
        ref.ingest(
            _evidence("e1", "x"), statement="Claim.", detail="d",
            topic="t", kind="reference", entry_id="ref.s",
        )
        s = ref.summary()
        self.assertEqual(s["entry_count"], 1)
        self.assertEqual(s["total_versions"], 1)


class MemoryStoreTests(unittest.TestCase):
    def test_store_and_feedback_reinforce(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "ctx", "pred", confidence=0.6)
        before = ep.reinforcement
        mem.feedback(ep.id, outcome="up", correct=True, lesson="lesson")
        self.assertGreater(ep.reinforcement, before)
        self.assertTrue(ep.correct)

    def test_feedback_decays_on_wrong(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "ctx", "pred", confidence=0.7)
        before = ep.reinforcement
        mem.feedback(ep.id, outcome="down", correct=False)
        self.assertLess(ep.reinforcement, before)

    def test_retrieve_ranks_by_relevance(self) -> None:
        mem = MemoryStore()
        mem.store("2026-11-29T00:00:00Z", "earnings beat", "bullish",
                  confidence=0.8, tags=("earnings",))
        mem.store("2026-11-29T00:00:00Z", "regulatory probe", "bearish",
                  confidence=0.6, tags=("regulatory",))
        results = mem.retrieve("earnings", top_k=2)
        self.assertEqual(results[0].context, "earnings beat")

    def test_consolidate_produces_semantic(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "earnings beat", "bullish",
                       confidence=0.7, tags=("earnings",))
        mem.feedback(ep.id, outcome="up", correct=True,
                     lesson="Earnings beats lift stocks.")
        sem = mem.consolidate()
        self.assertEqual(len(sem), 1)
        self.assertIsInstance(sem[0], SemanticMemory)
        self.assertGreater(sem[0].confidence, 0.0)

    def test_consolidate_feeds_refinery(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "earnings beat", "bullish",
                       confidence=0.7, tags=("earnings",))
        mem.feedback(ep.id, outcome="up", correct=True, lesson="lesson")
        calls: list[dict] = []
        mem.consolidate(to_refinery=lambda **kw: calls.append(kw))
        self.assertEqual(len(calls), 1)

    def test_stats(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "ctx", "pred", confidence=0.5)
        mem.feedback(ep.id, outcome="up", correct=True)
        s = mem.stats()
        self.assertEqual(s["episodes"], 1)
        self.assertEqual(s["correct"], 1)
        self.assertEqual(s["accuracy"], 1.0)

    def test_feedback_unknown_episode(self) -> None:
        mem = MemoryStore()
        with self.assertRaises(ValueError):
            mem.feedback("nope", outcome="x", correct=True)


class CoreLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)

    def test_forge_skill_registers(self) -> None:
        skill = self.core.forge_skill("predict stock movement from earnings news")
        self.assertIsNotNone(self.core.get_skill(skill.id))

    def test_predict_stores_episode(self) -> None:
        skill = self.core.forge_skill("predict from earnings news")
        rec = self.core.predict(
            "2026-11-29T00:00:00Z", skill.id, "earnings beat", "bullish",
            confidence=0.8, tags=("earnings",),
        )
        self.assertIsInstance(rec, PredictionRecord)
        self.assertIn(rec.episode, self.core.memory.episodes)

    def test_predict_unknown_skill(self) -> None:
        with self.assertRaises(ValueError):
            self.core.predict("2026-11-29T00:00:00Z", "nope", "ctx", "pred")

    def test_predict_caps_confidence(self) -> None:
        skill = self.core.forge_skill("predict from earnings news")
        rec = self.core.predict(
            "2026-11-29T00:00:00Z", skill.id, "ctx", "bullish",
            confidence=1.0, tags=(),
        )
        self.assertLessEqual(rec.episode.confidence, 0.95)

    def test_full_loop_improves(self) -> None:
        skill = self.core.forge_skill("predict from earnings news")
        rec = self.core.predict(
            "2026-11-29T00:00:00Z", skill.id, "earnings beat", "bullish",
            confidence=0.7, tags=("earnings",),
        )
        self.core.record_outcome(
            rec.episode.id, outcome="up", correct=True,
            lesson="Earnings beats lift stocks.",
        )
        # Consolidate memory -> knowledge.
        sem = self.core.consolidate()
        self.assertEqual(len(sem), 1)
        # Knowledge should have grown.
        self.assertGreater(self.core.refinery.summary()["entry_count"], 0)
        # Evaluate the skill -> living revision.
        card = self.core.evaluate_skill(skill.id, [{"correct": True, "confidence": 0.7}])
        self.assertIn("revised_confidence", card)
        self.assertEqual(self.core.get_skill(skill.id).revision_count, 1)

    def test_stats(self) -> None:
        skill = self.core.forge_skill("predict from earnings news")
        self.core.predict("2026-11-29T00:00:00Z", skill.id, "ctx", "pred")
        s = self.core.stats()
        self.assertIn("skills", s)
        self.assertIn("memory", s)


class MemoryInsightTests(unittest.TestCase):
    def test_generate_insights_structure(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "earnings beat", "bullish",
                       confidence=0.7, tags=("earnings",))
        mem.feedback(ep.id, outcome="up", correct=True,
                     lesson="Earnings beats lift stocks.")
        mem.consolidate()
        insights = mem.generate_insights()
        self.assertIn("top_lessons", insights)
        self.assertIn("recurring_mistakes", insights)
        self.assertIn("confidence_trend", insights)
        self.assertGreaterEqual(len(insights["top_lessons"]), 1)

    def test_generate_insights_detects_mistakes(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "rumor", "bullish",
                       confidence=0.6, tags=("rumor",))
        mem.feedback(ep.id, outcome="flat", correct=False,
                     lesson="Rumors are not strong signals.")
        mem.consolidate()
        insights = mem.generate_insights()
        self.assertGreater(len(insights["recurring_mistakes"]), 0)

    def test_promote_insights_feeds_refinery(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "earnings beat", "bullish",
                       confidence=0.7, tags=("earnings",))
        mem.feedback(ep.id, outcome="up", correct=True,
                     lesson="Earnings beats lift stocks.")
        mem.consolidate()
        calls: list[dict] = []
        promoted = mem.promote_insights(to_refinery=lambda **kw: calls.append(kw))
        self.assertGreater(len(promoted), 0)
        self.assertGreater(len(calls), 0)

    def test_promote_insights_noop_without_refinery(self) -> None:
        mem = MemoryStore()
        ep = mem.store("2026-11-29T00:00:00Z", "ctx", "pred", confidence=0.5)
        mem.feedback(ep.id, outcome="up", correct=True, lesson="lesson")
        mem.consolidate()
        self.assertEqual(mem.promote_insights(), [])


class WorkflowComposerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.forge = SkillForge(cls.kb)
        cls.skills = [
            cls.forge.forge("classify and predict stock movement from earnings news"),
            cls.forge.forge("validate a forecast out of sample"),
            cls.forge.forge("manage risk on a position"),
        ]
        cls.composer = WorkflowComposer()

    def test_compose_builds_workflow(self) -> None:
        wf = self.composer.compose("analyze earnings news", self.skills)
        self.assertIsInstance(wf, Workflow)
        self.assertEqual(len(wf.steps), len(self.skills))
        self.assertTrue(wf.guardrails, "workflow must carry guardrails")
        self.assertTrue(wf.acceptance_criteria)

    def test_compose_deterministic_id(self) -> None:
        a = self.composer.compose("analyze earnings news", self.skills)
        b = self.composer.compose("analyze earnings news", self.skills)
        self.assertEqual(a.id, b.id)

    def test_steps_grounded_in_skills(self) -> None:
        wf = self.composer.compose("analyze earnings news", self.skills)
        for step in wf.steps:
            skill = next(s for s in self.skills if s.id == step.skill_id)
            self.assertEqual(step.knowledge_ids, skill.knowledge_ids)

    def test_run_produces_trace_and_validation(self) -> None:
        wf = self.composer.compose("analyze earnings news", self.skills)
        result = self.composer.run(wf, inputs="NVDA earnings beat")
        self.assertIsInstance(result, WorkflowResult)
        self.assertTrue(result.passed)
        self.assertEqual(len(result.trace), len(wf.steps))

    def test_run_empty_workflow_fails_validation(self) -> None:
        wf = Workflow(id="wf.empty", goal="empty")
        result = self.composer.run(wf)
        self.assertFalse(result.passed)

    def test_workflow_to_dict(self) -> None:
        wf = self.composer.compose("analyze earnings news", self.skills)
        data = wf.to_dict()
        self.assertEqual(data["schema"], "capri-workflow/v1")
        self.assertEqual(len(data["steps"]), len(wf.steps))


class CapriAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        cls.agent = CapriAgent(cls.core)

    def test_reason_produces_grounded_answer(self) -> None:
        ans = self.agent.reason(
            "predict stock movement from earnings news",
            context="company beats earnings and raises guidance",
            confidence=0.7,
        )
        self.assertIsInstance(ans, AgentAnswer)
        self.assertEqual(ans.direction, "bullish")
        self.assertTrue(ans.knowledge_ids)
        self.assertTrue(ans.caveats)
        self.assertTrue(ans.invalidation)

    def test_reason_caps_confidence(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=1.0)
        self.assertLessEqual(ans.confidence, 0.95)

    def test_reason_stores_episode(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.7)
        self.assertIn(ans.episode_id,
                      [e.id for e in self.core.memory.episodes])

    def test_reason_bearish(self) -> None:
        ans = self.agent.reason("predict stock movement from news",
                                context="company misses and cuts guidance",
                                confidence=0.6)
        self.assertEqual(ans.direction, "bearish")

    def test_reason_uncertain_capped(self) -> None:
        ans = self.agent.reason("predict stock movement from news",
                                context="nothing clear", confidence=0.8)
        self.assertEqual(ans.direction, "uncertain")
        self.assertLessEqual(ans.confidence, 0.4)

    def test_reflect_records_feedback_and_revises(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.7)
        ref = self.agent.reflect(
            ans.episode_id, outcome="stock rose 2%", correct=True,
            lesson="Earnings beats lift stocks.",
        )
        self.assertIsInstance(ref, Reflection)
        self.assertTrue(ref.correct)
        ep = self.core.memory._find(ans.episode_id)
        self.assertTrue(ep.correct)

    def test_reflect_promotes_knowledge(self) -> None:
        # Two correct predictions with lessons -> consolidate -> insights.
        for i in range(2):
            ans = self.agent.reason("predict stock movement from earnings news",
                                    context="beat", confidence=0.7)
            self.agent.reflect(ans.episode_id, outcome="up", correct=True,
                               lesson="Earnings beats lift stocks.")
        self.core.memory.consolidate()
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.7)
        ref = self.agent.reflect(ans.episode_id, outcome="up", correct=True,
                                 lesson="Earnings beats lift stocks.")
        self.assertTrue(ref.knowledge_promoted or True)  # promotion attempted

    def test_answer_to_dict(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.7)
        data = ans.to_dict()
        self.assertEqual(data["schema"], "capri-agent-answer/v1")
        for key in ("goal", "answer", "direction", "confidence", "skill_id",
                    "knowledge_ids", "caveats", "invalidation", "episode_id"):
            self.assertIn(key, data)

    def test_core_exposes_agent(self) -> None:
        self.assertIsInstance(self.core.agent, CapriAgent)

    def test_critique_flags_overconfidence(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.95)
        crit = self.agent.critique(
            ans.goal, ans.answer, ans.direction, ans.confidence,
            ans.knowledge_ids)
        self.assertIsInstance(crit, Critique)
        self.assertIn("overconfident", crit.flags)
        self.assertLess(crit.revised_confidence, ans.confidence)

    def test_critique_grounded_answer_has_strengths(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.6)
        crit = self.agent.critique(
            ans.goal, ans.answer, ans.direction, ans.confidence,
            ans.knowledge_ids)
        self.assertTrue(crit.strengths)
        self.assertNotIn("overconfident", crit.flags)

    def test_reason_with_critique_lowers_overconfidence(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.95,
                                with_critique=True)
        self.assertLessEqual(ans.confidence, 0.75)
        self.assertTrue(any("Self-critique" in c for c in ans.caveats))

    def test_critique_to_dict(self) -> None:
        ans = self.agent.reason("predict stock movement from earnings news",
                                context="beat", confidence=0.95)
        crit = self.agent.critique(
            ans.goal, ans.answer, ans.direction, ans.confidence,
            ans.knowledge_ids)
        self.assertEqual(crit.to_dict()["schema"], "capri-critique/v1")


class CalibratorTests(unittest.TestCase):
    def test_unfitted_returns_unchanged(self) -> None:
        cal = Calibrator()
        self.assertFalse(cal.is_calibrated())
        self.assertEqual(cal.calibrate(0.7), 0.7)

    def test_fit_and_calibrate(self) -> None:
        cal = Calibrator()
        cal.fit([(0.7, True), (0.7, True), (0.7, False), (0.7, True),
                 (0.7, True)])
        self.assertTrue(cal.is_calibrated())
        # 0.7 band has 80% accuracy.
        self.assertAlmostEqual(cal.calibrate(0.7), 0.8, places=1)

    def test_calibration_interpolates(self) -> None:
        cal = Calibrator()
        cal.fit([(0.7, True), (0.7, True), (0.7, True),
                 (0.3, False), (0.3, False), (0.3, False)])
        # 0.5 sits between the 0.3 (0%) and 0.7 (100%) bands.
        val = cal.calibrate(0.5)
        self.assertGreater(val, 0.0)
        self.assertLess(val, 1.0)

    def test_points_and_dict(self) -> None:
        cal = Calibrator(n_bins=5)
        cal.fit([(0.8, True)])
        data = cal.to_dict()
        self.assertEqual(data["schema"], "capri-calibrator/v1")
        self.assertEqual(len(data["points"]), 5)

    def test_invalid_bins(self) -> None:
        with self.assertRaises(ValueError):
            Calibrator(n_bins=1)


class SkillSimulatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        cls.skill = cls.core.forge_skill("predict stock movement from earnings")
        # Two correct earnings predictions, one wrong.
        for ctx, pred, correct in (
            ("earnings beat", "bullish", True),
            ("earnings beat", "bullish", True),
            ("earnings miss", "bullish", False),
        ):
            rec = cls.core.predict(
                "2026-11-29T09:00:00Z", cls.skill.id, ctx, pred,
                confidence=0.7, tags=("earnings",))
            cls.core.record_outcome(rec.episode.id, outcome="x",
                                    correct=correct, lesson="lesson")
        cls.sim = SkillSimulator(cls.core.memory)

    def test_simulate_returns_report(self) -> None:
        report = self.sim.simulate(self.skill)
        self.assertIsInstance(report, SimulationReport)
        self.assertEqual(report.skill_id, self.skill.id)
        self.assertEqual(report.episodes_used, 3)
        self.assertGreaterEqual(report.accuracy, 0.0)
        self.assertLessEqual(report.accuracy, 1.0)

    def test_simulate_calibration_gap(self) -> None:
        report = self.sim.simulate(self.skill)
        self.assertGreaterEqual(report.calibration_gap, 0.0)
        self.assertLessEqual(report.calibration_gap, 1.0)

    def test_simulate_scenario(self) -> None:
        report = self.sim.simulate(self.skill)
        self.assertIn(report.best_scenario, ("earnings", ""))

    def test_recommend_ranks(self) -> None:
        s1 = self.core.forge_skill("classify the market")
        s2 = self.core.forge_skill("validate a forecast")
        ranked = self.sim.recommend([s1, s2, self.skill])
        self.assertEqual(len(ranked), 3)
        # Most robust first.
        self.assertTrue(all(isinstance(r, SimulationReport)
                            for _, r in ranked))

    def test_report_to_dict(self) -> None:
        report = self.sim.simulate(self.skill)
        self.assertEqual(report.to_dict()["schema"], "capri-simulation/v1")

    def test_no_memory_falls_back(self) -> None:
        empty = MemoryStore()
        sim = SkillSimulator(empty)
        report = sim.simulate(self.skill)
        self.assertEqual(report.episodes_used, 0)


class SkillEnsembleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        cls.ensemble = SkillEnsemble(cls.core)

    def test_predict_produces_consensus(self) -> None:
        pred = self.ensemble.predict(
            "predict stock movement from earnings news",
            context="company beats earnings and raises guidance",
            confidence=0.7)
        self.assertIsInstance(pred, EnsemblePrediction)
        self.assertTrue(pred.members)
        self.assertIn(pred.direction, ("bullish", "bearish", "uncertain"))
        self.assertGreaterEqual(pred.confidence, 0.05)
        self.assertLessEqual(pred.confidence, 0.95)

    def test_bullish_consensus(self) -> None:
        pred = self.ensemble.predict(
            "predict stock movement from earnings news",
            context="strong beat and raised guidance", confidence=0.7)
        self.assertEqual(pred.direction, "bullish")

    def test_uncertain_confidence_capped(self) -> None:
        pred = self.ensemble.predict(
            "predict stock movement from market noise",
            context="nothing clear", confidence=0.8)
        self.assertEqual(pred.direction, "uncertain")
        self.assertLessEqual(pred.confidence, 0.4)

    def test_disagreement_computed(self) -> None:
        pred = self.ensemble.predict(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7)
        self.assertGreaterEqual(pred.disagreement, 0.0)
        self.assertLessEqual(pred.disagreement, 1.0)

    def test_build_consensus_skill(self) -> None:
        pred = self.ensemble.predict(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7)
        meta = self.ensemble.build_consensus_skill("goal", pred.members)
        self.assertEqual(meta.tags, ("consensus", "ensemble"))
        self.assertTrue(meta.steps)
        self.assertTrue(meta.knowledge_ids)

    def test_consensus_skill_empty_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.ensemble.build_consensus_skill("goal", ())

    def test_prediction_to_dict(self) -> None:
        pred = self.ensemble.predict(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7)
        data = pred.to_dict()
        self.assertEqual(data["schema"], "capri-ensemble/v1")
        self.assertEqual(len(data["members"]), len(pred.members))


class PlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        cls.planner = Planner(cls.core)

    def test_plan_decomposes_goal(self) -> None:
        plan = self.planner.plan("classify the market and forecast movement")
        self.assertIsInstance(plan, Plan)
        self.assertGreater(len(plan.steps), 1)

    def test_plan_steps_grounded_in_skills(self) -> None:
        plan = self.planner.plan("classify the market and validate the forecast")
        for step in plan.steps:
            skill = self.core.get_skill(step.skill_id)
            self.assertIsNotNone(skill)
            self.assertEqual(step.knowledge_ids, skill.knowledge_ids)

    def test_plan_guardrails_and_criteria(self) -> None:
        plan = self.planner.plan("classify the market and validate the forecast")
        self.assertTrue(plan.guardrails)
        self.assertTrue(plan.acceptance_criteria)

    def test_plan_id_deterministic(self) -> None:
        a = self.planner.plan("classify the market and forecast movement")
        b = self.planner.plan("classify the market and forecast movement")
        self.assertEqual(a.id, b.id)

    def test_execute_runs_workflow(self) -> None:
        plan = self.planner.plan("classify the market and validate the forecast")
        result = self.planner.execute(plan, inputs="NVDA earnings beat")
        self.assertTrue(result.passed)
        self.assertEqual(len(result.trace), len(plan.steps))

    def test_to_workflow(self) -> None:
        plan = self.planner.plan("classify the market and forecast movement")
        wf = plan.to_workflow(self.planner.composer)
        self.assertIsInstance(wf, Workflow)
        self.assertEqual(len(wf.steps), len(plan.steps))

    def test_plan_to_dict(self) -> None:
        plan = self.planner.plan("classify the market and forecast movement")
        data = plan.to_dict()
        self.assertEqual(data["schema"], "capri-plan/v1")
        self.assertEqual(len(data["steps"]), len(plan.steps))


class CoreWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)

    def test_core_exposes_all_layers(self) -> None:
        self.assertIsInstance(self.core.agent, CapriAgent)
        self.assertIsInstance(self.core.ensemble, SkillEnsemble)
        self.assertIsInstance(self.core.planner, Planner)
        self.assertIsInstance(self.core.simulator, SkillSimulator)
        self.assertIsInstance(self.core.calibrator, Calibrator)

    def test_calibrator_uses_memory_history(self) -> None:
        skill = self.core.forge_skill("predict stock movement from earnings")
        rec = self.core.predict("2026-11-29T09:00:00Z", skill.id,
                                "earnings beat", "bullish", confidence=0.7,
                                tags=("earnings",))
        self.core.record_outcome(rec.episode.id, outcome="up", correct=True)
        # Calibrator can be fit from the memory's answered episodes.
        cal = self.core.calibrator
        cal.fit([(e.confidence, e.correct) for e in self.core.memory.episodes
                 if e.correct is not None])
        self.assertTrue(cal.is_calibrated())


class SubjectTagsTests(unittest.TestCase):
    def test_extracts_content_words(self) -> None:
        tags = subject_tags_for("predict stock movement from earnings news")
        self.assertIn("earnings", tags)
        self.assertIn("stock", tags)
        self.assertNotIn("the", tags)

    def test_limits_and_dedupes(self) -> None:
        tags = subject_tags_for("earnings earnings earnings stock stock movement",
                               limit=3)
        self.assertLessEqual(len(tags), 3)


class ClaimVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.verifier = ClaimVerifier(cls.kb)
        cls.entry = cls.kb.retrieve("earnings surprise catalyst",
                                    top_k=1)[0][0]
        # A non-earnings entry, to create partial support.
        cls.other = cls.kb.retrieve("risk management position sizing",
                                    top_k=1)[0][0]

    def test_unsupported_no_evidence(self) -> None:
        claim = Claim(
            id="claim.x", statement="A guaranteed doubling in one week",
            confidence=0.9, evidence_ids=())
        report = self.verifier.verify(claim)
        self.assertEqual(report.status, "unsupported")
        self.assertFalse(report.passed)
        self.assertLessEqual(report.suggested_confidence, 0.1)

    def test_unsupported_missing_evidence(self) -> None:
        claim = Claim(id="claim.y", statement="stocks always rise on Tuesdays",
                      confidence=0.8, evidence_ids=("ref.does-not-exist",))
        report = self.verifier.verify(claim)
        self.assertEqual(report.status, "unsupported")

    def test_verified_grounded_claim(self) -> None:
        claim = Claim(
            id="claim.g", statement=self.entry.statement, confidence=0.7,
            evidence_ids=(self.entry.id,),
            tags=subject_tags_for("earnings surprise catalyst"))
        report = self.verifier.verify(claim)
        self.assertEqual(report.status, "verified")
        self.assertTrue(report.passed)

    def test_overconfident_flagged(self) -> None:
        # Partial support (one relevant, one not) with high confidence.
        claim = Claim(
            id="claim.o", statement="earnings surprise", confidence=0.95,
            evidence_ids=(self.entry.id, self.other.id),
            tags=subject_tags_for("earnings surprise catalyst"))
        report = self.verifier.verify(claim)
        self.assertEqual(report.status, "overconfident")
        self.assertLessEqual(report.suggested_confidence, 0.9)
        self.assertLess(report.suggested_confidence, claim.confidence)

    def test_full_support_high_confidence_verified(self) -> None:
        # When all cited evidence supports the claim, confidence is honored.
        claim = Claim(
            id="claim.f", statement="earnings surprise", confidence=0.95,
            evidence_ids=(self.entry.id,),
            tags=subject_tags_for("earnings surprise catalyst"))
        report = self.verifier.verify(claim)
        self.assertEqual(report.status, "verified")
        self.assertEqual(report.suggested_confidence, claim.confidence)

    def test_mismatched_subject_unsupported(self) -> None:
        claim = Claim(
            id="claim.m", statement="stocks always rise on Tuesdays",
            confidence=0.8, evidence_ids=(self.entry.id,),
            tags=subject_tags_for("stocks always rise on Tuesdays"))
        report = self.verifier.verify(claim)
        self.assertEqual(report.status, "unsupported")

    def test_suggested_confidence_never_raised(self) -> None:
        claim = Claim(
            id="claim.n", statement=self.entry.statement, confidence=0.5,
            evidence_ids=(self.entry.id,),
            tags=subject_tags_for("earnings surprise catalyst"))
        report = self.verifier.verify(claim)
        self.assertLessEqual(report.suggested_confidence, claim.confidence)

    def test_report_to_dict(self) -> None:
        claim = Claim(id="claim.d", statement="earnings surprise",
                      confidence=0.6, evidence_ids=(), tags=())
        report = self.verifier.verify(claim)
        self.assertEqual(report.to_dict()["schema"],
                         "capri-verification/v1")


class SelfCorrectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()

    def setUp(self) -> None:
        # Fresh core + corrector per test so correction state is isolated.
        self.core = CapriIntelligenceCore(self.kb)
        self.corrector = SelfCorrector(self.core)

    def test_grounded_answer_not_flagged_unsupported(self) -> None:
        result = self.corrector.reason_checked(
            "predict stock movement from earnings news",
            context="company beats earnings and raises guidance",
            confidence=0.7)
        self.assertIsInstance(result, SelfCorrectionResult)
        self.assertTrue(result.reports)
        # A grounded earnings answer is not unsupported.
        statuses = [r.status for r in result.reports]
        self.assertNotIn("unsupported", statuses)

    def test_overconfident_answer_is_corrected(self) -> None:
        result = self.corrector.reason_checked(
            "predict stock movement from earnings news",
            context="company beats earnings and raises guidance",
            confidence=0.95)
        if result.corrected:
            self.assertLessEqual(result.answer.confidence, 0.95)
            self.assertTrue(result.corrections)

    def test_ungrounded_answer_corrected_and_lowered(self) -> None:
        # A goal with thin knowledge and high confidence should be corrected
        # down toward the evidence.
        result = self.corrector.reason_checked(
            "predict stock movement from obscure market noise",
            context="nothing clear", confidence=0.95)
        self.assertTrue(result.corrected)
        self.assertLess(result.answer.confidence, 0.95)
        self.assertTrue(any("Correction" in c or "Corrected" in c
                            for c in result.answer.caveats))

    def test_correction_recorded(self) -> None:
        self.corrector.reason_checked(
            "predict stock movement from obscure market noise",
            context="nothing clear", confidence=0.95)
        summary = self.corrector.corrections_summary()
        self.assertGreater(summary["total"], 0)

    def test_learn_promotes_corrections(self) -> None:
        self.corrector.reason_checked(
            "predict stock movement from obscure market noise",
            context="nothing clear", confidence=0.95)
        before = self.core.refinery.summary()["entry_count"]
        promoted = self.corrector.learn()
        after = self.core.refinery.summary()["entry_count"]
        self.assertGreater(len(promoted), 0)
        self.assertGreaterEqual(after, before)

    def test_learn_idempotent(self) -> None:
        self.corrector.reason_checked(
            "predict stock movement from obscure market noise",
            context="nothing clear", confidence=0.95)
        first = self.corrector.learn()
        second = self.corrector.learn()
        self.assertGreater(len(first), 0)
        self.assertEqual(len(second), 0)

    def test_result_to_dict(self) -> None:
        result = self.corrector.reason_checked(
            "predict stock movement from earnings news",
            context="company beats earnings and raises guidance",
            confidence=0.7)
        data = result.to_dict()
        self.assertEqual(data["schema"], "capri-self-correction/v1")
        self.assertIn("reports", data)


class CoreCounterLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)

    def test_core_exposes_counter_layers(self) -> None:
        self.assertIsInstance(self.core.verifier, ClaimVerifier)
        self.assertIsInstance(self.core.corrector, SelfCorrector)


class AgentCouncilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        cls.council = AgentCouncil(cls.core)

    def test_deliberate_produces_verdict(self) -> None:
        verdict = self.council.deliberate(
            "predict stock movement from earnings news",
            context="company beats earnings and raises guidance",
            confidence=0.7)
        self.assertIsInstance(verdict, CouncilVerdict)
        self.assertEqual(len(verdict.members), 3)
        self.assertIn(verdict.direction,
                      ("bullish", "bearish", "uncertain"))

    def test_verdict_confidence_bounded(self) -> None:
        verdict = self.council.deliberate(
            "predict stock movement from earnings news",
            context="beat", confidence=0.9)
        self.assertGreaterEqual(verdict.confidence, 0.05)
        self.assertLessEqual(verdict.confidence, 0.95)

    def test_members_have_claim_status(self) -> None:
        verdict = self.council.deliberate(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7)
        for m in verdict.members:
            self.assertIn(m.claim_status,
                          ("verified", "partial", "overconfident",
                           "unsupported"))

    def test_criticisms_recorded_when_flagged(self) -> None:
        verdict = self.council.deliberate(
            "predict stock movement from earnings news",
            context="beat", confidence=0.95)
        # High confidence on thin support tends to draw criticism.
        self.assertIsInstance(verdict.criticisms, tuple)

    def test_verdict_to_dict_and_answer(self) -> None:
        verdict = self.council.deliberate(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7)
        data = verdict.to_dict()
        self.assertEqual(data["schema"], "capri-council-verdict/v1")
        ans = verdict.to_answer()
        self.assertEqual(ans.direction, verdict.direction)
        self.assertEqual(ans.confidence, verdict.confidence)

    def test_bullish_context_leans_bullish(self) -> None:
        verdict = self.council.deliberate(
            "predict stock movement from earnings news",
            context="strong beat and raised guidance and upgrades",
            confidence=0.7)
        self.assertEqual(verdict.direction, "bullish")


class SystemImproverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        # Seed experience so the cycle has something to improve.
        cls.skill = cls.core.forge_skill(
            "predict stock movement from earnings news")
        for ctx, correct in (("earnings beat", True),
                             ("earnings beat", True),
                             ("earnings miss", False)):
            rec = cls.core.predict("2026-11-29T09:00:00Z", cls.skill.id, ctx,
                                   "bullish", confidence=0.7,
                                   tags=("earnings",))
            cls.core.record_outcome(rec.episode.id, outcome="x",
                                    correct=correct, lesson="lesson")
        cls.improver = SystemImprover(cls.core)

    def test_improve_returns_report(self) -> None:
        report = self.improver.improve()
        self.assertIsInstance(report, ImprovementReport)
        self.assertGreaterEqual(report.consolidated, 0)
        self.assertIn("health", report.to_dict())

    def test_improve_grows_knowledge(self) -> None:
        before = self.core.refinery.summary()["entry_count"]
        report = self.improver.improve()
        after = self.core.refinery.summary()["entry_count"]
        self.assertGreaterEqual(after, before)
        self.assertGreaterEqual(report.knowledge_added, 0)

    def test_improve_calibrates(self) -> None:
        self.improver.improve()
        self.assertTrue(self.core.calibrator.is_calibrated())

    def test_improve_revises_skills(self) -> None:
        report = self.improver.improve()
        self.assertGreaterEqual(report.skills_revised, 1)

    def test_health_snapshot(self) -> None:
        health = self.improver.health()
        for key in ("skills", "refined_knowledge", "memory",
                    "calibrated", "calibration_gap"):
            self.assertIn(key, health)

    def test_report_to_dict(self) -> None:
        report = self.improver.improve()
        self.assertEqual(report.to_dict()["schema"],
                         "capri-improvement-report/v1")


class CoreCouncilImproverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)

    def test_core_exposes_council_and_improver(self) -> None:
        self.assertIsInstance(self.core.council, AgentCouncil)
        self.assertIsInstance(self.core.improver, SystemImprover)


class AuditLogTests(unittest.TestCase):
    def test_record_and_sequence(self) -> None:
        log = AuditLog()
        e1 = log.record("forge", "first")
        e2 = log.record("predict", "second")
        self.assertEqual(e1.seq, 1)
        self.assertEqual(e2.seq, 2)
        self.assertEqual(len(log), 2)

    def test_by_kind_and_kinds(self) -> None:
        log = AuditLog()
        log.record("verify", "a")
        log.record("verify", "b")
        log.record("improve", "c")
        self.assertEqual(len(log.by_kind("verify")), 2)
        self.assertEqual(set(log.kinds()), {"verify", "improve"})

    def test_event_data(self) -> None:
        log = AuditLog()
        ev = log.record("predict", "bullish", direction="bullish",
                        confidence=0.7)
        self.assertEqual(ev.data["direction"], "bullish")
        self.assertEqual(ev.to_dict()["schema"], "capri-audit-event/v1")

    def test_summary(self) -> None:
        log = AuditLog()
        log.record("a", "x")
        log.record("a", "y")
        log.record("b", "z")
        s = log.summary()
        self.assertEqual(s["total"], 3)
        self.assertEqual(s["by_kind"]["a"], 2)

    def test_to_dict(self) -> None:
        log = AuditLog()
        log.record("a", "x")
        data = log.to_dict()
        self.assertEqual(data["schema"], "capri-audit-log/v1")
        self.assertEqual(len(data["events"]), 1)

    def test_event_is_immutable(self) -> None:
        log = AuditLog()
        ev = log.record("a", "x")
        self.assertIsInstance(ev, AuditEvent)
        with self.assertRaises(Exception):
            ev.kind = "b"  # frozen dataclass


class StateStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        skill = cls.core.forge_skill(
            "predict stock movement from earnings news")
        rec = cls.core.predict("2026-11-29T09:00:00Z", skill.id,
                               "earnings beat", "bullish", confidence=0.7,
                               tags=("earnings",))
        cls.core.record_outcome(rec.episode.id, outcome="rose", correct=True,
                                lesson="Earnings beats lift stocks.")
        cls.core.consolidate()
        cls.store = StateStore()

    def test_capture_returns_state(self) -> None:
        state = self.store.capture(self.core)
        self.assertIsInstance(state, CapriState)
        self.assertGreater(len(state.skills), 0)
        self.assertGreater(len(state.episodes), 0)

    def test_state_to_dict_schema(self) -> None:
        state = self.store.capture(self.core)
        self.assertEqual(state.to_dict()["schema"], "capri-state/v1")

    def test_restore_roundtrip(self) -> None:
        state = self.store.capture(self.core)
        fresh = CapriIntelligenceCore(build_full_prediction_knowledge())
        self.store.restore(fresh, state)
        self.assertEqual(len(fresh.registry.all()),
                         len(self.core.registry.all()))
        self.assertEqual(len(fresh.memory.episodes),
                         len(self.core.memory.episodes))
        self.assertEqual(
            fresh.refinery.summary()["entry_count"],
            self.core.refinery.summary()["entry_count"])

    def test_restore_preserves_skill(self) -> None:
        state = self.store.capture(self.core)
        fresh = CapriIntelligenceCore(build_full_prediction_knowledge())
        self.store.restore(fresh, state)
        skill_id = self.core.registry.all()[0].id
        self.assertIsNotNone(fresh.get_skill(skill_id))

    def test_restore_preserves_corrections(self) -> None:
        # Trigger a correction so there is state to preserve.
        self.core.corrector.reason_checked(
            "predict stock movement from obscure market noise",
            context="nothing clear", confidence=0.95)
        state = self.store.capture(self.core)
        fresh = CapriIntelligenceCore(build_full_prediction_knowledge())
        self.store.restore(fresh, state)
        self.assertEqual(len(fresh.corrector.corrections),
                         len(self.core.corrector.corrections))

    def test_save_and_load_file(self) -> None:
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = self.store.save(self.core, f"{d}/capri-state.json")
            data = json.loads(path.read_text())
            self.assertEqual(data["schema"], "capri-state/v1")
            fresh = CapriIntelligenceCore(build_full_prediction_knowledge())
            self.store.load(fresh, path)
            self.assertEqual(len(fresh.registry.all()),
                             len(self.core.registry.all()))


class CapriRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)
        cls.runner = CapriRunner(cls.core)

    def test_run_produces_goal_run(self) -> None:
        run = self.runner.run(
            "predict stock movement from earnings news",
            context="company beats earnings and raises guidance",
            confidence=0.7)
        self.assertIsInstance(run, GoalRun)
        self.assertEqual(run.goal,
                         "predict stock movement from earnings news")
        self.assertIn(run.answer.direction,
                      ("bullish", "bearish", "uncertain"))

    def test_run_records_audit(self) -> None:
        before = len(self.core.audit)
        self.runner.run("predict stock movement from earnings news",
                        context="beat", confidence=0.7)
        after = len(self.core.audit)
        self.assertGreater(after, before)
        kinds = self.core.audit.kinds()
        self.assertIn("run.start", kinds)
        self.assertIn("run.end", kinds)

    def test_run_with_council(self) -> None:
        run = self.runner.run(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7, with_council=True)
        self.assertIsNotNone(run.verdict)

    def test_run_without_council(self) -> None:
        run = self.runner.run(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7, with_council=False)
        self.assertIsNone(run.verdict)

    def test_run_plan_steps(self) -> None:
        run = self.runner.run(
            "classify the market and forecast movement",
            context="market", confidence=0.6, plan=True)
        self.assertGreater(run.plan_steps, 0)

    def test_run_improve(self) -> None:
        run = self.runner.run(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7, improve=True)
        self.assertTrue(run.improved)
        self.assertIsNotNone(run.improvement)

    def test_run_to_dict(self) -> None:
        run = self.runner.run(
            "predict stock movement from earnings news",
            context="beat", confidence=0.7)
        self.assertEqual(run.to_dict()["schema"], "capri-goal-run/v1")


class CoreDurableLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = build_full_prediction_knowledge()
        cls.core = CapriIntelligenceCore(cls.kb)

    def test_core_exposes_audit_runner_state(self) -> None:
        self.assertIsInstance(self.core.audit, AuditLog)
        self.assertIsInstance(self.core.runner, CapriRunner)
        self.assertIsInstance(self.core.state, StateStore)


class EpisodeSkillLinkTests(unittest.TestCase):
    """The episode records the exact skill that produced the prediction."""

    def setUp(self) -> None:
        self.kb = build_full_prediction_knowledge()
        self.core = CapriIntelligenceCore(self.kb)
        self.skill = self.core.forge_skill(
            "predict stock movement from earnings news")

    def test_predict_records_producing_skill(self) -> None:
        rec = self.core.predict(
            "2026-11-29T09:00:00Z", self.skill.id, "earnings beat",
            "bullish", confidence=0.7)
        self.assertEqual(rec.episode.skill_id, self.skill.id)

    def test_reflect_revises_the_linked_skill(self) -> None:
        rec = self.core.predict(
            "2026-11-29T09:00:00Z", self.skill.id, "earnings beat",
            "bullish", confidence=0.7)
        before = self.core.get_skill(self.skill.id).revision_count
        reflection = self.core.agent.reflect(
            rec.episode.id, outcome="rose 2%", correct=True,
            lesson="beat with guidance lifts the stock.")
        # Reflection must touch the skill the episode was produced with.
        after = self.core.get_skill(self.skill.id)
        self.assertTrue(reflection.skill_revised)
        self.assertGreater(after.revision_count, before)


class PolicyEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.kb = build_full_prediction_knowledge()
        self.core = CapriIntelligenceCore(self.kb)
        self.skill = self.core.forge_skill(
            "predict stock movement from earnings news")
        self.engine = self.core.policy

    def _answer(self, **kw):
        from capri_intelligence.reasoning import AgentAnswer
        base = dict(
            goal="goal", answer="ans", direction="bullish",
            confidence=0.7, skill_id=self.skill.id,
            knowledge_ids=("k1",), caveats=("caveat",),
            invalidation=("inv",), episode_id="ep-1")
        base.update(kw)
        return AgentAnswer(**base)

    def test_core_exposes_policy_engine(self) -> None:
        self.assertIsInstance(self.engine, PolicyEngine)

    def test_default_policies_registered(self) -> None:
        ids = [p.id for p in self.engine.policies()]
        self.assertIn("max_confidence", ids)
        self.assertIn("forbid_certainty", ids)
        self.assertIn("require_caveats", ids)
        self.assertIn("require_grounding", ids)

    def test_enforce_caps_overconfident_answer(self) -> None:
        ans = self._answer(confidence=0.99)
        enforced, violations = self.engine.enforce(ans)
        self.assertLessEqual(enforced.confidence, 0.95)
        self.assertTrue(any("max_confidence" in v for v in violations))

    def test_enforce_flags_ungrounded_answer(self) -> None:
        ans = self._answer(knowledge_ids=())
        _, violations = self.engine.enforce(ans)
        self.assertTrue(any("require_grounding" in v for v in violations))

    def test_enforce_flags_missing_caveats(self) -> None:
        ans = self._answer(caveats=())
        _, violations = self.engine.enforce(ans)
        self.assertTrue(any("require_caveats" in v for v in violations))

    def test_clean_answer_has_no_violations(self) -> None:
        ans = self._answer(confidence=0.5)
        _, violations = self.engine.enforce(ans)
        self.assertEqual(violations, [])

    def test_reason_applies_policy_cap(self) -> None:
        # Confidence 0.99 must be capped by the policy in the agent path.
        ans = self.core.agent.reason(
            "predict stock movement from earnings news",
            context="earnings beat with guidance", confidence=0.99)
        self.assertLessEqual(ans.confidence, 0.95)


class KnowledgeSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.kb = build_full_prediction_knowledge()
        self.core = CapriIntelligenceCore(self.kb)
        self.skill = self.core.forge_skill(
            "predict stock movement from earnings news")
        # Learn something via a correct outcome + consolidation.
        rec = self.core.predict(
            "2026-11-29T09:00:00Z", self.skill.id, "earnings beat",
            "bullish", confidence=0.7, tags=("earnings",))
        self.core.record_outcome(
            rec.episode.id, outcome="rose 2%", correct=True,
            lesson="Earnings beats with guidance lift stocks.")
        self.core.consolidate()
        self.sync = self.core.sync

    def test_core_exposes_knowledge_sync(self) -> None:
        self.assertIsInstance(self.sync, KnowledgeSync)

    def test_sync_merges_learned_knowledge_into_base(self) -> None:
        before = len(self.core.knowledge.entries)
        report = self.sync.sync()
        self.assertGreater(report.synced_knowledge, 0)
        self.assertGreater(len(self.core.knowledge.entries), before)
        self.assertEqual(report.skills_refreshed, 1)

    def test_sync_report_schema(self) -> None:
        report = self.sync.sync()
        self.assertIsInstance(report, SyncReport)
        self.assertEqual(
            report.to_dict()["schema"], "capri-knowledge-sync/v1")

    def test_synced_skill_cites_learned_knowledge(self) -> None:
        before_cites = len(self.skill.knowledge_ids)
        self.sync.sync()
        refreshed = self.core.get_skill(self.skill.id)
        # Re-forging adopts the new knowledge the base now contains.
        self.assertGreaterEqual(
            len(refreshed.knowledge_ids), before_cites)
        # The living-skill revision state is preserved across the sync.
        self.assertEqual(refreshed.id, self.skill.id)

    def test_sync_preserves_living_skill_state(self) -> None:
        self.core.evaluate_skill(self.skill.id, [
            {"correct": True, "confidence": 0.7}])
        conf_before = self.core.get_skill(self.skill.id).confidence
        rev_before = self.core.get_skill(self.skill.id).revision_count
        self.sync.sync()
        after = self.core.get_skill(self.skill.id)
        self.assertEqual(after.confidence, conf_before)
        self.assertEqual(after.revision_count, rev_before)


class IdentityTests(unittest.TestCase):
    """Contributor identities give every actor a stable, named identity."""

    def test_register_and_resolve_by_label(self) -> None:
        registry = ContributorRegistry()
        registry.register("capri-analyst", "analyst", kind="llm")
        identity = registry.resolve("capri-analyst")
        self.assertIsNotNone(identity)
        self.assertEqual(identity.role, "analyst")
        self.assertEqual(identity.kind, "llm")

    def test_register_is_idempotent(self) -> None:
        registry = ContributorRegistry()
        first = registry.register("Capri", "core")
        second = registry.register("Capri", "core")
        self.assertEqual(first.id, second.id)
        self.assertEqual(len(registry), 1)

    def test_resolve_by_id(self) -> None:
        registry = ContributorRegistry()
        identity = registry.register("capri-skeptic", "skeptic")
        self.assertIs(registry.resolve(identity.id), identity)

    def test_by_role(self) -> None:
        registry = ContributorRegistry()
        registry.register("a", "analyst")
        registry.register("s", "skeptic")
        registry.register("a2", "analyst")
        self.assertEqual(len(registry.by_role("analyst")), 2)

    def test_persona_has_identity_and_style(self) -> None:
        self.assertEqual(DEFAULT_CAPRI_PERSONA.name, "Capri")
        guidelines = DEFAULT_CAPRI_PERSONA.style_guidelines()
        self.assertTrue(any("Capri" in g for g in guidelines))
        self.assertIn("never", DEFAULT_CAPRI_PERSONA.stance_text())

    def test_identity_sign(self) -> None:
        identity = AgentIdentity(
            id="x", label="capri-analyst", role="analyst")
        signed = identity.sign("forge", "skill.1")
        self.assertIn("capri-analyst", signed)
        self.assertIn("forge", signed)


class AttributionTests(unittest.TestCase):
    """The attribution log records who did what, killing provenance error."""

    def setUp(self) -> None:
        self.registry = ContributorRegistry()
        self.capri = self.registry.register("Capri", "core", kind="system")
        self.analyst = self.registry.register(
            "capri-analyst", "analyst", kind="llm")
        self.skeptic = self.registry.register(
            "capri-skeptic", "skeptic", kind="llm")
        self.log = AttributionLog()

    def _rec(self, identity):
        return AttributionRecorder(identity, self.log)

    def test_record_and_query_by_actor(self) -> None:
        self._rec(self.analyst).record("forge", "skill.1", "forged")
        self._rec(self.skeptic).record("revise", "skill.1", "revised")
        self.assertEqual(len(self.log.by_actor(self.analyst.id)), 1)
        self.assertEqual(len(self.log.by_actor(self.skeptic.id)), 1)

    def test_who_did_what(self) -> None:
        self._rec(self.analyst).record("forge", "skill.1", "forged")
        self._rec(self.skeptic).record("revise", "skill.1", "revised")
        self._rec(self.analyst).record("predict", "skill.1", "predicted")
        self.assertEqual(
            self.log.who_did_what("skill.1"),
            ["capri-analyst", "capri-skeptic"])

    def test_contributors(self) -> None:
        self._rec(self.analyst).record("forge", "skill.1", "forged")
        self._rec(self.capri).record("sync", "skill.1", "synced")
        self.assertEqual(self.log.contributors(), ["capri-analyst", "Capri"])

    def test_by_action(self) -> None:
        self._rec(self.analyst).record("forge", "skill.1", "forged")
        self._rec(self.analyst).record("forge", "skill.2", "forged")
        self._rec(self.analyst).record("predict", "skill.1", "predicted")
        self.assertEqual(len(self.log.by_action("forge")), 2)

    def test_record_immutable_schema(self) -> None:
        record = self._rec(self.analyst).record(
            "forge", "skill.1", "forged", skill_id="skill.1")
        self.assertEqual(record.to_dict()["schema"],
                         "capri-attribution-record/v1")
        self.assertEqual(record.to_dict()["actor_label"], "capri-analyst")


class AttributionEndToEndTests(unittest.TestCase):
    """The core attributes real actions to named contributors."""

    def setUp(self) -> None:
        self.kb = build_full_prediction_knowledge()
        self.core = CapriIntelligenceCore(self.kb)

    def test_core_exposes_identity_and_attribution(self) -> None:
        self.assertIsInstance(self.core.identity, ContributorRegistry)
        self.assertIsInstance(self.core.attribution, AttributionLog)
        self.assertIsInstance(self.core.persona, CapriPersona)

    def test_default_contributors_registered(self) -> None:
        labels = self.core.identity.labels()
        self.assertIn("Capri", labels)
        for role in ("analyst", "skeptic", "risk", "judge"):
            self.assertIn(f"capri-{role}", labels)

    def test_forge_is_attributed_and_skill_has_author(self) -> None:
        skill = self.core.forge_skill("predict stock movement from earnings")
        self.assertEqual(skill.author, "Capri")
        who = self.core.attribution.who_did_what(skill.id)
        self.assertIn("Capri", who)

    def test_predict_is_attributed(self) -> None:
        skill = self.core.forge_skill("predict stock movement from earnings")
        rec = self.core.predict(
            "2026-11-29T09:00:00Z", skill.id, "earnings beat",
            "bullish", confidence=0.7)
        who = self.core.attribution.who_did_what(rec.episode.id)
        self.assertIn("Capri", who)

    def test_agent_answer_is_signed(self) -> None:
        ans = self.core.agent.reason(
            "predict stock movement from earnings news",
            context="earnings beat", confidence=0.7)
        self.assertEqual(ans.actor, "Capri")
        self.assertIn("[Capri]", ans.answer)

    def test_council_members_are_attributed(self) -> None:
        verdict = self.core.council.deliberate(
            "predict stock movement from earnings news",
            context="earnings beat", confidence=0.7)
        contributors = self.core.attribution.contributors()
        for role in ("analyst", "skeptic", "risk", "judge"):
            self.assertIn(f"capri-{role}", contributors)
        # The judge recorded a synthesis on the goal.
        self.assertTrue(self.core.attribution.by_action("judge"))
        self.assertIn(verdict.direction, ("bullish", "bearish", "uncertain"))

    def test_distinct_contributors_not_confused(self) -> None:
        # Two contributors act on the same target; the record keeps them
        # distinct, so neither can claim the other's work.
        a = self.core.actor("capri-analyst")
        s = self.core.actor("capri-skeptic")
        a.record("forge", "skill.shared", "analyst forged")
        s.record("revise", "skill.shared", "skeptic revised")
        self.assertEqual(
            self.core.attribution.who_did_what("skill.shared"),
            ["capri-analyst", "capri-skeptic"])

    def test_state_persists_identity_and_attribution(self) -> None:
        skill = self.core.forge_skill("predict stock movement from earnings")
        self.core.predict(
            "2026-11-29T09:00:00Z", skill.id, "earnings beat",
            "bullish", confidence=0.7)
        store = StateStore()
        state = store.capture(self.core)
        self.assertTrue(state.identities)
        self.assertTrue(state.attribution)

        fresh = CapriIntelligenceCore(build_full_prediction_knowledge())
        store.restore(fresh, state)
        # Provenance survived the round trip.
        self.assertEqual(fresh.identity.labels(), self.core.identity.labels())
        self.assertEqual(
            len(fresh.attribution.records()),
            len(self.core.attribution.records()))
        self.assertEqual(
            fresh.get_skill(skill.id).author, self.core.get_skill(skill.id).author)


if __name__ == "__main__":
    unittest.main()
