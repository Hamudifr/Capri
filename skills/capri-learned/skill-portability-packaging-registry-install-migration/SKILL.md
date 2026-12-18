---
name: skill-portability-packaging-registry-install-migration
description: Use when making skills portable, versioned, installable, and migrating them across bundles or environments. Registry-driven install, provenance that travels, read-only tooling.
---

# Skill Portability & Distribution

Make skills portable, versioned, and installable across environments so they
can be distributed, registered, migrated, and verified without losing identity.

## Workflow

1. **Package**: each skill is a directory with a SKILL.md carrying name,
   description, optional tools, and the active body. Frontmatter is the
   contract; the body is the implementation.
2. **Register**: maintain a registry (capabilities_registry.json) listing every
   installed skill, its bundle, provenance, and install state. The registry and
   the on-disk catalog must agree.
3. **Install**: installing a skill means placing its directory in the catalog
   and updating the index so it is routable. A skill that is not indexed is not
   installed.
4. **Version**: bump versions on format changes to the frontmatter contract.
   Treat the frontmatter schema as a compatibility boundary.
5. **Migrate**: when moving a skill between bundles or environments, preserve
   name and provenance so routing and recall survive the move.

## Principles

- Portability first: a skill that only works in one harness is not portable.
- Provenance must travel with the skill (source task, origin).
- Read-only tooling (dedup, audit) must never mutate the catalog — only the
  explicit capture/retire/revive actions change state.
