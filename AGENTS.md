# Capri — agent start (fast fetch)
WARM, current. Read this, then only the routed slice. Detail lives in skills/ and docs/principles/; chronology is cold evidence in git history.

## What this repo is
Provider-neutral Python runtime for reliable, evidence-driven AI workflows. An agent's work should be provable, not just plausible.
- capri_core/ — CLI (`capri`, doctor, skills validate).
- capri_runtime/ — enforcement library: host gate, trust boundary, checkpoint/restore, sync, eval recording, run contract, quantum routing, atlas.
- skills/ — general knowledge, plain Markdown, one SKILL.md per skill.
- docs/principles/ — compiled general principles. docs/REVAMP_MANIFEST.md — repo shape decisions.
- tests/ — proof for kept code only.

## Rules
- Knowledge in plain .md; code only where it runs, enforces, or proves. No code/YAML/JSON as guidance.
- Generalize experience into transferable principles; replace old rules in place; specifics stay cold.
- Trust pyramid: structure/defaults > deterministic checks > run/render evidence > prose for judgment > human review on artifacts.
- Accuracy over speed; label verified/reported/inferred/waived/failed; no fake closure.
- Copy only license-clean material with attribution, own words, improved with proof.
- Projects are separate repos; Capri main = sections/groups; branches = short-lived PR only, deleted after merge; no long-lived project branches; keep main + open-PR heads only.
- Skills fetch: skills/CATALOG.md -> one SKILL.md -> stop; standard skills/SPEC.md (WARM tier pointer).
- Holds: supabase/docs-db live, discord_relay, CI benchmarks memory_retrieval+knowledge_graph, notion/openai adapters, bootstrap_toolchain — delete only when dependents migrate / live verified.
- One sequential GitHub executor; exact-head CI green before merge; branch names type/short-kebab-topic.
- Workflow files: do not edit without workflows permission; record the exact fix instead.
- Supabase keep-alive is live; do not delete supabase/, docs/db/, or scripts/check_probe.py without verifying the live project first.

## Verify
python -m unittest discover -s tests · python -m capri_core doctor · python -m capri_core skills validate --root .
