"""Capri intelligence: skills, a skill forge, a knowledge refinery, and memory.

This package invents a set of cohesive Capri intelligence layers that build on
the market-intelligence knowledge base:

- ``skills`` — reusable, composable skills, plus the **Skill Forge** that
  synthesizes skills from knowledge (something better than hand-written skills)
  and the **Skill Evaluator** that makes them living.
- ``knowledge_refinery`` — the **Knowledge Refinery** that improves knowledge
  by ingesting evidence, detecting contradictions, distilling, versioning and
  compacting it.
- ``memory`` — the **Memory Store** that improves memory with episodic +
  semantic memory, consolidation, insight mining, and feedback-driven
  reinforcement/decay.
- ``workflows`` — the **Workflow Composer** that composes forged skills into
  ordered, validated workflows.
- ``planning`` — the **Planner** that decomposes a free-form goal into a
  validated plan of skills automatically.
- ``calibration`` — the **Calibrator** that turns raw confidence into honest,
  evidence-calibrated confidence.
- ``simulation`` — the **SkillSimulator** that backtests skills against the
  memory they created and ranks them by reliability.
- ``ensemble`` — the **SkillEnsemble** that combines forged skills into a
  consensus meta-skill better than any single skill.
- ``claims`` — the **ClaimVerifier** that counters overclaiming by requiring
  every claim to be backed by its cited evidence.
- ``selfcorrect`` — the **SelfCorrector** that verifies claims, corrects the
  answer when they fail, and learns from every correction.
- ``council`` — the **AgentCouncil** that deliberates across multiple agent
  roles and cross-criticizes to beat a single agent's blind spots.
- ``improver`` — the **SystemImprover** that runs the full self-improvement
  cycle (consolidate, promote, calibrate, revise, learn) autonomously and
  reports the delta.
- ``audit`` — the **AuditLog** that records every system action as an
  immutable, queryable event for provenance.
- ``state`` — the **StateStore** that captures and restores the whole system
  so improvement endures across runs.
- ``runner`` — the **CapriRunner** that drives the entire pipeline (deliberate,
  verify, correct, plan, improve) for a goal in a single audited call.
- ``policy`` — the **PolicyEngine** that governs every answer with explicit,
  enforceable rules (confidence caps, no certainty, caveats and grounding).
- ``knowledge_sync`` — the **KnowledgeSync** that merges refined, learned
  knowledge back into the base and re-forges skills so improvement reaches the
  skills that use it.
- ``identity`` — the **ContributorRegistry** and **CapriPersona**: named
  contributors so multiple agents/LLMs know who did what, plus the Capri
  personality that signs the system's output.
- ``attribution`` — the **AttributionLog** that records who did what, killing
  the provenance hallucination where one Capri mistakes another's work for
  its own.
- ``reasoning`` — the **CapriAgent** that drives the whole loop: reason to a
  grounded answer (with optional self-critique), then reflect on outcomes to
  improve the system.
- ``core`` — the **CapriIntelligenceCore** that composes all of the above into
  one self-improving loop.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from capri_intelligence.audit import AuditEvent, AuditLog
from capri_intelligence.attribution import (
    AttributionLog,
    AttributionRecord,
    AttributionRecorder,
)
from capri_intelligence.calibration import Calibrator, CalibrationPoint
from capri_intelligence.claims import (
    Claim,
    ClaimVerifier,
    VerificationReport,
)
from capri_intelligence.council import (
    AgentCouncil,
    CouncilMember,
    CouncilVerdict,
)
from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.ensemble import (
    EnsembleMember,
    EnsemblePrediction,
    SkillEnsemble,
)
from capri_intelligence.improver import (
    ImprovementReport,
    SystemImprover,
)
from capri_intelligence.identity import (
    AgentIdentity,
    CapriPersona,
    ContributorRegistry,
    DEFAULT_CAPRI_PERSONA,
)
from capri_intelligence.knowledge_refinery import (
    EvidenceRecord,
    KnowledgeRefinery,
    KnowledgeVersion,
    RefinedKnowledge,
)
from capri_intelligence.knowledge_sync import KnowledgeSync, SyncReport
from capri_intelligence.memory import Episode, MemoryStore, SemanticMemory
from capri_intelligence.planning import Plan, PlanStep, Planner
from capri_intelligence.policy import Policy, PolicyEngine
from capri_intelligence.reasoning import (
    AgentAnswer,
    CapriAgent,
    Critique,
    Reflection,
)
from capri_intelligence.runner import CapriRunner, GoalRun
from capri_intelligence.selfcorrect import (
    SelfCorrectionResult,
    SelfCorrector,
)
from capri_intelligence.simulation import (
    ScenarioScore,
    SkillSimulator,
    SimulationReport,
)
from capri_intelligence.skills import (
    Skill,
    SkillEvaluator,
    SkillForge,
    SkillRegistry,
    SkillStep,
)
from capri_intelligence.state import CapriState, StateStore
from capri_intelligence.workflows import (
    Workflow,
    WorkflowComposer,
    WorkflowResult,
    WorkflowStep,
)

__all__ = [
    "CapriIntelligenceCore",
    "AuditEvent",
    "AuditLog",
    "Calibrator",
    "CalibrationPoint",
    "Claim",
    "ClaimVerifier",
    "VerificationReport",
    "SelfCorrector",
    "SelfCorrectionResult",
    "AgentCouncil",
    "CouncilMember",
    "CouncilVerdict",
    "SystemImprover",
    "ImprovementReport",
    "EnsembleMember",
    "EnsemblePrediction",
    "SkillEnsemble",
    "Plan",
    "PlanStep",
    "Planner",
    "ScenarioScore",
    "SkillSimulator",
    "SimulationReport",
    "EvidenceRecord",
    "KnowledgeRefinery",
    "KnowledgeVersion",
    "RefinedKnowledge",
    "Episode",
    "MemoryStore",
    "SemanticMemory",
    "AgentAnswer",
    "CapriAgent",
    "Critique",
    "Reflection",
    "CapriRunner",
    "GoalRun",
    "Policy",
    "PolicyEngine",
    "KnowledgeSync",
    "SyncReport",
    "AgentIdentity",
    "CapriPersona",
    "ContributorRegistry",
    "DEFAULT_CAPRI_PERSONA",
    "AttributionLog",
    "AttributionRecord",
    "AttributionRecorder",
    "Skill",
    "SkillEvaluator",
    "SkillForge",
    "SkillRegistry",
    "SkillStep",
    "CapriState",
    "StateStore",
    "Workflow",
    "WorkflowComposer",
    "WorkflowResult",
    "WorkflowStep",
]
