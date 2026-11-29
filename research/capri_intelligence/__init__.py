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
  semantic memory, consolidation, and feedback-driven reinforcement/decay.
- ``core`` — the **CapriIntelligenceCore** that composes all of the above into
  one self-improving loop.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

from capri_intelligence.core import CapriIntelligenceCore
from capri_intelligence.knowledge_refinery import (
    EvidenceRecord,
    KnowledgeRefinery,
    KnowledgeVersion,
    RefinedKnowledge,
)
from capri_intelligence.memory import Episode, MemoryStore, SemanticMemory
from capri_intelligence.skills import (
    Skill,
    SkillEvaluator,
    SkillForge,
    SkillRegistry,
    SkillStep,
)

__all__ = [
    "CapriIntelligenceCore",
    "EvidenceRecord",
    "KnowledgeRefinery",
    "KnowledgeVersion",
    "RefinedKnowledge",
    "Episode",
    "MemoryStore",
    "SemanticMemory",
    "Skill",
    "SkillEvaluator",
    "SkillForge",
    "SkillRegistry",
    "SkillStep",
]
