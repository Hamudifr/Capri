# Capri Intelligence

Status: **an invented, self-improving set of Capri intelligence layers** — skills, a skill forge (something better than skills), a knowledge refinery (improves knowledge), and a memory system (improves memory) — all composing into one loop. Stdlib-only, isolated under `research/`, no execution path, not advice.

This package builds on the `market_intelligence` knowledge base. It invents four things and unifies them into a single self-improving loop:

```
knowledge  ──forge──▶  skills  ──predict──▶  memory (episodes)
  ▲                       ▲                      │
  │                       │                      │ feedback
  └──── refinery ◀── consolidate ◀──────────────┘
```

## What is here

**Skills (`skills.py`)**
- `Skill` — a self-describing, reusable procedure: what it does, when to use it, inputs/outputs, guardrails, and acceptance criteria, each traceable to the knowledge that justifies it.
- `SkillRegistry` — stores, retrieves, and composes skills.

**Something better than skills — the Skill Forge**
- `SkillForge.forge(goal)` — *synthesizes* a skill from the Capri knowledge base. Given a goal, it retrieves the relevant knowledge and assembles a skill whose steps follow the prediction pipeline, whose guardrails are the honesty caveats, and whose acceptance criteria are the validation rules. Every step and rule cites the knowledge that justifies it.
- This is better than hand-written skills because skills are **derived from and traceable to** structured knowledge, not authored by fiat — and they can be re-forged as knowledge grows.
- `SkillEvaluator` makes them **living**: it scores a skill against outcome episodes and revises its confidence and revision history from feedback, so a forged skill improves rather than ossifying.

**Something to improve knowledge — the Knowledge Refinery (`knowledge_refinery.py`)**
- `EvidenceRecord` — a raw piece of evidence (source, timestamp, content, trust tier).
- `KnowledgeRefinery` — ingests evidence, **detects contradictions**, **distills** evidence into knowledge entries, **versions** every change with a rationale, and **compacts** near-duplicates. Knowledge is no longer a hand-frozen document; it is evidence-driven, versioned, and self-improving.
- `to_knowledge_base()` exports refined entries back into the standard `KnowledgeBase`.

**Something to improve memory — the Memory System (`memory.py`)**
- `Episode` — an episodic memory: a context, the prediction made, the outcome, a lesson, and feedback-driven reinforcement.
- `MemoryStore` — stores episodes, records outcomes as **feedback** (correct predictions reinforce, wrong ones decay), **retrieves** by relevance + recency + importance, and **consolidates** episodes into semantic lessons.
- `consolidate()` can feed distilled lessons back into a knowledge refinery, closing the memory → knowledge loop.

**The unified core (`core.py`)**
- `CapriIntelligenceCore` composes all four into one loop: forge skills from knowledge, predict (store episodes), record feedback, consolidate memory into knowledge, and evaluate/revise skills. All three layers improve over time.

## Running it

```bash
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.core
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.skills
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.knowledge_refinery
PYTHONPATH=/home/user/Capri/research python3 -m capri_intelligence.memory
```

## Verification

The repository supports Python 3.15.x. The whole package uses only the standard library. Contract tests cover every layer (`tests/test_capri_intelligence.py`) and run offline via `python -m unittest discover -s tests`. The repository's full quality workflow is the authoritative verification gate.

## Honesty

These are transparent, knowledge-grounded reasoning layers over structured research knowledge. They are not trained models, not a reliable forecast engine, and not financial advice. Nobody reliably predicts stocks.
