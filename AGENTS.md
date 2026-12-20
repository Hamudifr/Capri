# Capri — agent start (fast fetch)
WARM, current. Read this, then only the routed slice. Detail lives in skills/ and docs/principles/; chronology is cold evidence in git history.

## What this repo is
Knowledge only: plain Markdown, 0 .py. Enforcement code lives in https://github.com/Hamudifr/capri-runtime (pinned 83bb8455).
- skills/ — general knowledge, one SKILL.md per skill; standard skills/SPEC.md, index skills/CATALOG.md.
- docs/principles/ — compiled general principles, one home per fact.
- docs/RUNTIME.md — runtime contracts + compiled code-group sections with runtime pointers.
- supabase/ + docs/db/ — live backend, held here (integration watches this repo).

## Rules
- Knowledge in plain .md; no code/YAML/JSON as guidance. Checkers/machine data live in capri-runtime tools/.
- Generalize experience into transferable principles; replace old rules in place; specifics stay cold.
- Trust pyramid: structure/defaults > deterministic checks > run/render evidence > prose for judgment > human review on artifacts.
- Accuracy over speed; label verified/reported/inferred/waived/failed; no fake closure.
- Copy only license-clean material with attribution, own words, improved with proof.
- Projects are separate repos; Capri main = sections/groups; branches = short-lived PR only, deleted after merge; keep main + open-PR heads only.
- Skills fetch: skills/CATALOG.md -> one SKILL.md -> stop.
- One sequential GitHub executor; exact-head CI green before merge; branch names type/short-kebab-topic.
- Supabase keep-alive is live; do not delete supabase/ or docs/db/ without verifying the live project first.
- Secret workflows stay here and fetch pinned runtime helpers; secrets never move by copy.

## Verify
knowledge.yml: 0 .py assertion + skills validate via pinned capri-runtime + skill-validation proof against this root.
