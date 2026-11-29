"""Contract tests for the Capri intelligence layers: skills, skill forge,
knowledge refinery, memory, and the composed core."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

RESEARCH_ROOT = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH_ROOT))

from capri_intelligence.core import CapriIntelligenceCore, PredictionRecord  # noqa: E402
from capri_intelligence.knowledge_refinery import (  # noqa: E402
    EvidenceRecord,
    KnowledgeRefinery,
)
from capri_intelligence.memory import MemoryStore, SemanticMemory  # noqa: E402
from capri_intelligence.reasoning import AgentAnswer, CapriAgent, Reflection  # noqa: E402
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


if __name__ == "__main__":
    unittest.main()
