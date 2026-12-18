---
name: skill-persona-modeling-reusable-profile
description: Use when modeling a person or persona as a reusable, routable profile skill — capture once, route by context, preserve boundaries, evolve from use.
---

# Persona & Person Modeling

Model a person (or persona) as a reusable, routable profile skill so that
person-specific behavior, voice, and preferences apply consistently.

## Workflow

1. **Identify the person**: name, role, and the contexts the persona should
   govern.
2. **Capture as a skill**: write the persona as a SKILL.md whose description
   triggers it in the relevant context, and whose body defines the behavior,
   voice, preferences, and boundaries.
3. **Route by context**: the persona routes when the task falls in its domain,
   alongside other relevant skills — never as a sole mode.
4. **Preserve boundaries**: a persona skill must not override safety, the
   user's explicit instructions, or correctness.
5. **Evolve from use**: record how the persona was applied and refine its body
   when evidence shows it over- or under-applies.

## Principles

- A persona is a profile, not a full replacement for judgment.
- Reuse: capture once, route everywhere the context matches.
- Boundaries: persona behavior yields to user intent and safety.
- Evidence: refine the profile from real outcomes, not from assumption.
