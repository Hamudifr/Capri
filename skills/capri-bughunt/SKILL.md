---
name: capri-bughunt
description: Hunt for real bugs in Capri's own code and contracts — static checks, engine contracts, memory-file integrity and skill validity — with every finding bound to a receipt (file, line, evidence). Use for self-verification before shipping or after any change.
license: MIT
---

# Capri BugHunt

Self-verification over Capri's own codebase, adapted from
Claude-BugHunter and the superpowers verification discipline. Every
finding keeps its receipt.

## When to use
- Before committing a change.
- After any layer lands: verify the contracts still hold.
- When something behaves wrongly and you need evidence, not guesses.

## How
1. Run the hunt:
   `python3 bughunt.py --results bughunt_results.jsonl`
2. Checks run for real:
   - engine contracts: host-injected engine_map entries import and
     solvers expose the expected call signature (empty by default)
   - memory integrity: host-opted-in memory files parse and carry
     required keys
   - skill validity: every skills/*/SKILL.md has valid frontmatter
   - code hygiene: silent exception swallowing, mutable default args
3. Each finding is a receipt: file, line, evidence, severity,
   suggested fix.

## Honesty rules
- Only report what the checks actually find; no invented findings.
- A clean hunt is evidence about this run, not proof of perfection.
