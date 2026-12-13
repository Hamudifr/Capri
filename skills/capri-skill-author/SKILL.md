---
name: capri-skill-author
description: Author a new Capri skill in the standard Agent Skills format — a SKILL.md with valid frontmatter and real operating instructions. Use when adding a capability, documenting a workflow, or extending the swarm's skill catalog.
version: "1.0.0"
allowed-tools: Bash, Read, Write
license: MIT
---

# Capri Skill Author

Write skills the way the whole ecosystem does: the Agent Skills
standard (agentskills.io), as implemented by anthropics/skills,
obsidian-skills, cursor/plugins, stitch-skills, blender-skills,
superpowers and last30days-skill.

## Structure
A skill is a DIRECTORY containing SKILL.md:
- YAML frontmatter: `name`, `description` (required), plus `version`,
  `allowed-tools`, `license`, `homepage`, `repository`, `author`.
- A markdown body: when to use, how to run, honesty rules.

## How
1. Create `skills/<skill-name>/SKILL.md`.
2. Fill frontmatter: `name` must match the directory name;
   `description` must say what the skill does AND when to use it
   (it is the discovery surface).
3. Body: concrete commands the skill runs, and the honesty rules it
   must follow.
4. Validate: `python3 skill_registry.py validate`

## Honesty rules
- A skill that wraps a capability must name the real command; never
  describe a capability that does not exist.
- Keep descriptions precise — vague descriptions break discovery.
