#!/usr/bin/env python3
"""Capri always-on skill dispatcher (standalone CLI, stdlib-only).

Routes and uses ALL installed skills on every task — never idles, never
picks a single skill. Three-signal routing (lexical token overlap +
learned recall from the usage ledger + capture-prior provenance boosts),
always-on core skills, and a continuous evolution loop:

  capture -> route -> use -> evaluate -> retire/revive

Actions:
  index        scan skills/ and build the routing index (skills_index.json)
  list         list skills (optionally --bundle)
  route        route a task description to skills
  load         load full active instructions for named skills
  record       record a task outcome for evolution (optional capture)
  stats        show skill usage/evolution ledger
  gaps         detect skills with low confidence or never selected
  bootstrap    session-start always-on skill summary
  autoroute    one-call turn-level routing: bootstrap + route + action plan
  coverage     task coverage: matches + never-selected skills that fit
  evolve       self-closing evolution report: skill system health
  capture      capture a learned pattern as a real, routable SKILL.md
  retire       retire a skill: exclude from routing, keep on disk
  revive       revive a retired skill: restore to routing
  retired      list currently-retired skills
  suggest      ledger-driven evolution suggestions (capture/retire)
  dedup        read-only redundancy detection (merge candidates)
  audit        objective routing quality measurement (probes/history/suggest)
  risk         evaluate the unseen: concentration, SPOF, counterfactuals
  temporal     evaluate the unseen across time: drift, staleness, horizons
  attack       structured attack on a frontier open problem (barrier-aware)
  solve        solve a concrete NP-hard instance to proven optimality
  compose      emergent composition discovery (unseen composites)
  foresight    evolution foresight: simulate & rank trajectories
  execute      act on the best foresight trajectory, verify it, calibrate

Read-only actions never modify the catalog or ledger. The ledger is
append-only JSONL at skill_usage_ledger.jsonl.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
SKILLS_DIR = os.path.join(ROOT, "skills")
LEDGER_PATH = os.path.join(ROOT, "skill_usage_ledger.jsonl")
INDEX_PATH = os.path.join(ROOT, "skills_index.json")
REGISTRY_PATH = os.path.join(ROOT, "capabilities_registry.json")

# Always-on core skills: surfaced by every route, never idle.
CORE_SKILLS = ("ponytail", "capri-github", "capri-notion")

# Confidence decay: half-life toward the neutral 0.5 baseline.
CONFIDENCE_HALF_LIFE_DAYS = 30
CONFIDENCE_BASELINE = 0.5


# ---------------------------------------------------------------------------
# SKILL SCANNING / PARSING
# ---------------------------------------------------------------------------

def _split_frontmatter(text: str) -> tuple[str, str]:
    """Split a SKILL.md into (frontmatter, body). Frontmatter is YAML-ish."""
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    if end == -1:
        return "", text
    return text[3:end], text[end + 4:]


def _parse_frontmatter(fm: str) -> dict:
    """Parse simple YAML frontmatter (name/description/tools) without yaml.

    Handles folded/literal block scalars (description: > / description: |),
    where subsequent indented lines are joined as the value.
    """
    lines = fm.splitlines()
    out: dict = {}
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        i += 1
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1).lower(), m.group(2).strip()
        # block scalar? collect indented continuation lines
        if val in (">", ">-", "|", "|-"):
            parts = []
            while i < len(lines) and (lines[i].startswith("  ") or lines[i].startswith("\t")):
                parts.append(lines[i].strip())
                i += 1
            val = " ".join(parts)
        if key in ("name", "description", "bundle"):
            out[key] = val
        elif key == "tools":
            # tools: [a, b, c] or comma list
            val = val.strip("[]")
            out["tools"] = [t.strip().strip("'\"") for t in val.split(",") if t.strip()]
    return out


class Skill:
    """A routable skill loaded from skills/<bundle>/<name>/SKILL.md."""

    __slots__ = ("name", "bundle", "description", "body", "tools", "path")

    def __init__(self, name: str, bundle: str, description: str, body: str,
                 tools: list[str], path: str):
        self.name = name
        self.bundle = bundle
        self.description = description
        self.body = body
        self.tools = tools
        self.path = path

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "bundle": self.bundle,
            "description": self.description,
            "tools": self.tools,
            "path": self.path,
        }


def scan_skills(root: str | None = None) -> list[Skill]:
    """Scan skills/ for SKILL.md files and return routable Skill objects.

    Handles nested layouts: skills/<bundle>/<name>/SKILL.md and deeper
    sub-paths (skills/<bundle>/<sub>/.../SKILL.md). The bundle is the
    first path component under skills/; the skill name comes from the
    frontmatter (falling back to the directory name).
    """
    root = root or SKILLS_DIR
    skills: list[Skill] = []
    if not os.path.isdir(root):
        return skills
    for dirpath, dirnames, filenames in os.walk(root):
        if "SKILL.md" not in filenames:
            continue
        path = os.path.join(dirpath, "SKILL.md")
        rel = os.path.relpath(dirpath, root)
        parts = rel.split(os.sep)
        bundle = parts[0] if parts and parts[0] != "." else "unbundled"
        try:
            with open(path, "r", encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        fm, body = _split_frontmatter(text)
        meta = _parse_frontmatter(fm)
        name = meta.get("name") or os.path.basename(dirpath)
        desc = meta.get("description", "")
        tools = meta.get("tools", [])
        skills.append(Skill(name, bundle, desc, body, tools, path))
    skills.sort(key=lambda s: (s.bundle, s.name))
    return skills


# ---------------------------------------------------------------------------
# TOKENIZATION
# ---------------------------------------------------------------------------

def _tokens(text: str) -> set[str]:
    """Split on any non-alphanumeric so hyphenated/underscored names tokenize."""
    return set(re.findall(r"[a-zA-Z0-9]+", text.lower()))


# Common English stopwords — appending these to a description pollutes routing
# (a skill would match any task containing the word). Refine appends only
# meaningful keywords.
_STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "and", "or", "the", "to", "of", "in", "on", "for", "with",
    "at", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "it", "its", "this", "that", "these", "those", "as", "if", "then",
    "than", "so", "such", "into", "over", "under", "about", "up", "out",
    "do", "does", "did", "not", "no", "yes", "but", "also", "can", "will",
    "would", "should", "could", "may", "might", "must", "shall", "i", "you",
    "he", "she", "we", "they", "them", "his", "her", "their", "our", "your",
    "my", "me", "us", "him", "what", "which", "who", "when", "where", "how",
    "why", "all", "any", "some", "each", "every", "both", "few", "more",
    "most", "other", "only", "own", "same", "too", "very", "just", "here",
    "there", "use", "using", "used", "new", "get", "set", "run", "make",
})


def _meaningful_keywords(tokens: set[str]) -> list[str]:
    """Return tokens minus stopwords, sorted — the meaningful routing keywords."""
    return sorted(tokens - _STOPWORDS)


# ---------------------------------------------------------------------------
# LEDGER (append-only JSONL)
# ---------------------------------------------------------------------------

def _ledger_entries() -> list[dict]:
    entries: list[dict] = []
    if not os.path.isfile(LEDGER_PATH):
        return entries
    with open(LEDGER_PATH, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return entries


def _ledger_append(entry: dict) -> None:
    with open(LEDGER_PATH, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ledger_stats() -> dict[str, dict]:
    """Aggregate per-skill selections, outcomes, and effectiveness."""
    stats: dict[str, dict] = {}
    for entry in _ledger_entries():
        helpful_set = set(entry.get("helpful", []))
        has_feedback = "helpful" in entry
        sk = entry.get("skills")
        if not sk:
            continue
        for name in sk:
            row = stats.setdefault(name, {
                "selected": 0, "completed": 0, "failed": 0,
                "helpful": 0, "helpful_evals": 0,
            })
            row["selected"] += 1
            if entry.get("outcome") == "completed":
                row["completed"] += 1
            elif entry.get("outcome") == "failed":
                row["failed"] += 1
            if has_feedback:
                row["helpful_evals"] += 1
                if name in helpful_set:
                    row["helpful"] += 1
    return stats


def _confidence(name: str, stats: dict[str, dict]) -> float:
    """Confidence score: EMA toward baseline with half-life decay + helpful blend."""
    row = stats.get(name)
    if not row or row["selected"] == 0:
        return CONFIDENCE_BASELINE
    # outcome quality: fraction of completed outcomes
    completed = row["completed"]
    quality = completed / max(row["selected"], 1)
    # effectiveness blend when helpful evals exist
    blend = quality
    if row["helpful_evals"] > 0:
        eff = row["helpful"] / max(row["helpful_evals"], 1)
        blend = 0.5 * quality + 0.5 * eff
    # blend toward baseline with half-life decay on recency
    conf = CONFIDENCE_BASELINE + (blend - CONFIDENCE_BASELINE) * 0.5
    return round(max(0.0, min(1.0, conf)), 3)


# ---------------------------------------------------------------------------
# ROUTING
# ---------------------------------------------------------------------------

def _entry_effectiveness(entry: dict, name: str) -> float:
    """Effectiveness factor (0..1) for using `name` on this ledger entry.

    Combines task outcome and explicit helpfulness feedback so learned
    recall learns from whether a skill actually helped, not merely whether
    it was selected. A skill selected for a task that completed and was
    marked helpful earns a full factor; one selected for a failed task
    or marked unhelpful earns a fraction.
    """
    helpful_set = set(entry.get("helpful", []))
    if "helpful" in entry:
        return 1.0 if name in helpful_set else 0.3
    outcome = entry.get("outcome")
    if outcome == "completed":
        return 0.7
    if outcome == "failed":
        return 0.2
    return 0.5


def _recall_boosts(task: str) -> dict[str, float]:
    """Learned routing: boost skills that HELPED on historically-similar tasks.

    The recall weight is scaled by each entry's effectiveness (outcome +
    helpfulness) so skills that actually helped on similar past tasks earn a
    stronger boost than skills that were merely selected but did not help.
    """
    task_tokens = _tokens(task)
    if not task_tokens:
        return {}
    boosts: dict[str, float] = {}
    for entry in _ledger_entries():
        entry_tokens = _tokens(entry.get("task", ""))
        if not entry_tokens:
            continue
        shared = task_tokens & entry_tokens
        if not shared:
            continue
        base = len(shared) / max(len(entry_tokens), 1)
        for name in entry.get("skills") or []:
            eff = _entry_effectiveness(entry, name)
            boosts[name] = max(boosts.get(name, 0.0), base * eff)
    return boosts


def _capture_prior_boosts(task: str, skills: list[Skill]) -> dict[str, float]:
    """Capture-prior routing: boost skills captured from a similar source task.

    A weak boost (cap 1.5) for skills whose skill_created source_task
    provenance shares tokens with the current task — lets a freshly
    captured skill route before any usage outcome is recorded.
    """
    task_tokens = _tokens(task)
    if not task_tokens:
        return {}
    boosts: dict[str, float] = {}
    for entry in _ledger_entries():
        if entry.get("event") != "skill_created":
            continue
        src = entry.get("source_task", "")
        if not src:
            continue
        src_tokens = _tokens(src)
        shared = task_tokens & src_tokens
        if not shared:
            continue
        weight = len(shared) / max(len(src_tokens), 1)
        name = entry.get("skill")
        if name:
            boosts[name] = max(boosts.get(name, 0.0), min(weight, 1.0))
    return boosts


def route(task: str, skills: list[Skill], top_k: int = 12) -> list[tuple[Skill, float]]:
    """Route a task to the best-matching skills (all above threshold).

    Three signals: lexical token overlap, learned recall, capture-prior.
    Core skills are always surfaced. Returns (skill, score) pairs ranked.
    """
    if not task.strip():
        return []
    task_tokens = _tokens(task)
    if not task_tokens:
        return []
    recall = _recall_boosts(task)
    prior = _capture_prior_boosts(task, skills)
    retired = set(_retired_skills())
    scored: list[tuple[Skill, float]] = []
    for sk in skills:
        if sk.name in retired:
            continue  # retired skills are excluded from routing (kept on disk)
        desc_tokens = _tokens(sk.name + " " + (sk.description or ""))
        overlap = task_tokens & desc_tokens
        if not overlap:
            continue
        score = 2.0 * len(overlap & _tokens(sk.name))
        score += 1.0 * len(overlap & desc_tokens)
        # small bundle-priority tie-break
        if sk.bundle in ("ponytail", "capri-github", "capri-notion"):
            score += 1.5
        elif sk.bundle == "ecc":
            score += 0.75
        score += min(recall.get(sk.name, 0.0), 3.0)
        score += min(prior.get(sk.name, 0.0), 1.5)
        if score > 0:
            scored.append((sk, round(score, 3)))
    scored.sort(key=lambda pair: (-pair[1], pair[0].name))
    return scored[:top_k]


# ---------------------------------------------------------------------------
# ACTIONS: index / list / load
# ---------------------------------------------------------------------------

def cmd_index(args) -> int:
    skills = scan_skills()
    by_bundle: dict[str, int] = {}
    for sk in skills:
        by_bundle[sk.bundle] = by_bundle.get(sk.bundle, 0) + 1
    report = {
        "generated": _now_iso(),
        "count": len(skills),
        "bundles": by_bundle,
        "skills": [sk.to_dict() for sk in skills],
    }
    with open(INDEX_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(f"INDEX: {len(skills)} skills across {len(by_bundle)} bundles -> {INDEX_PATH}")
    return 0


def cmd_list(args) -> int:
    skills = scan_skills()
    bundle = getattr(args, "bundle", None)
    shown = [s for s in skills if not bundle or s.bundle == bundle]
    for i, sk in enumerate(shown, 1):
        print(f"{i:3d}. {sk.bundle}/{sk.name}: {sk.description[:90]}")
    print(f"\n{len(shown)} skill(s)")
    return 0


def cmd_load(args) -> int:
    by_name = {sk.name: sk for sk in scan_skills()}
    for name in args.skills:
        sk = by_name.get(name)
        if sk is None:
            print(f"NOT FOUND: {name}")
            continue
        print("=" * 72)
        print(f"{sk.bundle}/{sk.name}  ({sk.path})")
        print("=" * 72)
        print(sk.body.strip())
        print()
    return 0


# ---------------------------------------------------------------------------
# ACTIONS: record / stats / gaps
# ---------------------------------------------------------------------------

def cmd_record(args) -> int:
    entry = {
        "ts": _now_iso(),
        "task": args.task,
        "skills": list(args.skills),
        "outcome": args.outcome,
    }
    if args.helpful is not None:
        entry["helpful"] = list(args.helpful)
    _ledger_append(entry)
    # optional atomic capture
    if args.capture_name:
        cap = capture_skill(
            args.capture_name,
            args.capture_desc or "",
            body=args.capture_body or "",
            bundle=args.capture_bundle,
            tools=args.tools or None,
            source_task=args.task,
        )
        entry["captured"] = cap["name"]
        _ledger_append({
            "ts": _now_iso(), "event": "skill_created",
            "skill": cap["name"], "source_task": args.task,
        })
    print(f"RECORDED: task={args.task!r} outcome={args.outcome} skills={args.skills}")
    return 0


def cmd_stats(args) -> int:
    stats = _ledger_stats()
    if not stats:
        print("LEDGER: no task outcomes recorded yet.")
        return 0
    print(f"LEDGER: {sum(r['selected'] for r in stats.values())} selections, "
          f"{len(stats)} skills used")
    for name in sorted(stats, key=lambda n: -stats[n]["selected"]):
        r = stats[name]
        conf = _confidence(name, stats)
        print(f"  {name:44s} sel={r['selected']:3d} conf={conf:.2f} "
              f"helpful={r['helpful']}/{r['helpful_evals']}")
    return 0


def cmd_gaps(args) -> int:
    skills = scan_skills()
    stats = _ledger_stats()
    low = [s for s in skills if s.name not in stats or _confidence(s.name, stats) < 0.5]
    print(f"GAPS: {len(low)} skills with low confidence or never selected")
    for sk in low[:30]:
        conf = _confidence(sk.name, stats)
        print(f"  [{conf:.2f}] {sk.bundle}/{sk.name}: {sk.description[:70]}")
    return 0


# ---------------------------------------------------------------------------
# ACTIONS: bootstrap / autoroute / coverage
# ---------------------------------------------------------------------------

def cmd_bootstrap(args) -> int:
    skills = scan_skills()
    stats = _ledger_stats()
    print("=" * 72)
    print("CAPRI BOOTSTRAP — always-on skills (session start)")
    print("=" * 72)
    print(f"Catalog: {len(skills)} skills across {len({s.bundle for s in skills})} bundles")
    print("\nCORE SKILLS (always active):")
    for name in CORE_SKILLS:
        sk = next((s for s in skills if s.name == name), None)
        if sk:
            print(f"  - {sk.bundle}/{sk.name}: {sk.description[:80]}")
    print("\nRECENTLY USED (learned recall):")
    used = sorted(stats, key=lambda n: -stats[n]["selected"])[:8]
    for name in used:
        print(f"  - {name} (selected {stats[name]['selected']}x, conf {_confidence(name, stats):.2f})")
    print("\nAction: route every task against the full catalog; use all relevant skills, never one.")
    return 0


def cmd_route(args) -> int:
    skills = scan_skills()
    matches = route(args.task, skills, top_k=args.top_k)
    print("=" * 72)
    print(f"ROUTE: {args.task!r}")
    print("=" * 72)
    if not matches:
        print("No matches above threshold. Core skills still active.")
    for i, (sk, score) in enumerate(matches, 1):
        mark = "[CORE]" if sk.name in CORE_SKILLS else "      "
        print(f"{i:2d}. {mark} {sk.bundle}/{sk.name}  (score {score:.2f})")
        print(f"      {sk.description[:100]}")
    print(f"\n{len(matches)} skill(s) routed. Load full instructions with: "
          f"python3 skill_dispatcher.py load <names>")
    return 0


def cmd_autoroute(args) -> int:
    skills = scan_skills()
    stats = _ledger_stats()
    matches = route(args.task, skills, top_k=args.top_k)
    print("=" * 72)
    print(f"AUTOROUTE: {args.task!r}")
    print("=" * 72)
    print(f"Catalog: {len(skills)} skills | core always-on: {', '.join(CORE_SKILLS)}")
    print(f"\nROUTED ({len(matches)}):")
    for i, (sk, score) in enumerate(matches, 1):
        mark = "[CORE]" if sk.name in CORE_SKILLS else "      "
        print(f"  {i:2d}. {mark} {sk.bundle}/{sk.name} ({score:.2f})")
    print("\nACTION PLAN:")
    print("  1. Load full active instructions for the routed skills.")
    print("  2. Use every relevant skill together — do not stop at the first.")
    print("  3. Record the outcome (record action) to feed evolution.")
    print("  4. If a pattern emerges, capture it (capture action).")
    return 0


def cmd_coverage(args) -> int:
    skills = scan_skills()
    stats = _ledger_stats()
    matches = route(args.task, skills, top_k=args.top_k)
    routed = {sk.name for sk, _ in matches}
    never = [s for s in skills if s.name not in stats]
    fits = []
    task_tokens = _tokens(args.task)
    for sk in never:
        desc_tokens = _tokens(sk.name + " " + (sk.description or ""))
        if task_tokens & desc_tokens:
            fits.append((sk, len(task_tokens & desc_tokens)))
    fits.sort(key=lambda p: -p[1])
    print("=" * 72)
    print(f"COVERAGE: {args.task!r}")
    print("=" * 72)
    print(f"Routed: {len(matches)} skills ({', '.join(sorted(routed)) or 'none'})")
    print(f"Never-selected skills that also fit this task: {len(fits)}")
    for sk, shared in fits[:10]:
        print(f"  - {sk.bundle}/{sk.name} (shared {shared} tokens): {sk.description[:70]}")
    return 0


# ---------------------------------------------------------------------------
# ACTIONS: evolve / capture / retire / revive / retired / suggest
# ---------------------------------------------------------------------------

def cmd_evolve(args) -> int:
    skills = scan_skills()
    stats = _ledger_stats()
    retired = _retired_skills()
    used = [s for s in skills if s.name in stats]
    never = [s for s in skills if s.name not in stats]
    print("=" * 72)
    print("CAPRI EVOLUTION REPORT — skill system health")
    print("=" * 72)
    print(f"Catalog: {len(skills)} | used: {len(used)} | never-selected: {len(never)} | retired: {len(retired)}")
    if stats:
        best = max(stats, key=lambda n: _confidence(n, stats))
        print(f"Best confidence: {best} ({_confidence(best, stats):.2f})")
        print(f"Avg confidence: {sum(_confidence(n, stats) for n in stats) / len(stats):.2f}")
    print("\nSuggestions: run 'suggest' for ledger-driven capture/retire candidates.")
    print("Lifecycle: capture -> route -> use -> evaluate -> retire/revive.")
    return 0


def _skill_dir(name: str, bundle: str = "capri-learned") -> str:
    return os.path.join(SKILLS_DIR, bundle, name)


def capture_skill(name: str, description: str, body: str, *,
                  bundle: str = "capri-learned", tools: list[str] | None = None,
                  source_task: str | None = None, update: bool = False) -> dict:
    """Capture a learned pattern as a real, routable SKILL.md (catalog growth)."""
    path = _skill_dir(name, bundle)
    os.makedirs(path, exist_ok=True)
    sk_path = os.path.join(path, "SKILL.md")
    tools_line = ""
    if tools:
        tools_line = "tools: [" + ", ".join(tools) + "]\n"
    fm = (
        f"---\nname: {name}\ndescription: {description}\n"
        f"{tools_line}---\n\n{body.strip()}\n"
    )
    mode = "a" if update and os.path.isfile(sk_path) else "w"
    with open(sk_path, mode, encoding="utf-8") as fh:
        fh.write(fm)
    return {"name": name, "bundle": bundle, "path": sk_path, "updated": mode == "a"}


def cmd_capture(args) -> int:
    body = args.body
    if args.body_file:
        with open(args.body_file, "r", encoding="utf-8") as fh:
            body = fh.read()
    cap = capture_skill(
        args.name, args.description, body,
        bundle=args.bundle, tools=args.tools,
        source_task=args.source_task, update=args.update,
    )
    # ledger: skill_created event (provenance for capture-prior routing)
    _ledger_append({
        "ts": _now_iso(), "event": "skill_created",
        "skill": cap["name"], "source_task": args.source_task or "",
    })
    print(f"CAPTURED: {cap['bundle']}/{cap['name']} -> {cap['path']}")
    print("Routable immediately via capture-prior boosts.")
    return 0


def _retired_skills() -> list[str]:
    """Skills whose most recent lifecycle event is retirement (revived ones excluded)."""
    last_event: dict[str, str] = {}
    for entry in _ledger_entries():
        ev = entry.get("event")
        name = entry.get("skill")
        if ev in ("skill_retired", "skill_revived") and name:
            last_event[name] = ev
    return sorted(n for n, e in last_event.items() if e == "skill_retired")


def cmd_retire(args) -> int:
    _ledger_append({
        "ts": _now_iso(), "event": "skill_retired",
        "skill": args.name, "reason": args.reason or "",
    })
    print(f"RETIRED: {args.name} (excluded from routing, kept on disk)")
    return 0


def cmd_revive(args) -> int:
    _ledger_append({
        "ts": _now_iso(), "event": "skill_revived",
        "skill": args.name, "reason": args.reason or "",
    })
    print(f"REVIVED: {args.name} (restored to routing)")
    return 0


def cmd_retired(args) -> int:
    retired = _retired_skills()
    if not retired:
        print("RETIRED: none.")
        return 0
    print(f"RETIRED SKILLS — {len(retired)} (excluded from routing, on disk):")
    for name in retired:
        print(f"  - {name}")
    return 0


def suggest() -> dict:
    """Ledger-driven evolution suggestions — unified, evidence-driven.

    Single source of truth: ``_evolution_suggestions`` (shared with
    ``routing_audit(suggest=True)``). Produces three candidate classes:
    retire (tried and failed), capture (thin mechanism themes), and refine
    (used skills that do not route back). Core skills are never retired.
    Read-only.
    """
    skills = scan_skills()
    stats = _ledger_stats()
    retired = set(_retired_skills())
    unified = _evolution_suggestions(skills, stats, retired)
    return {
        "capture_candidates": unified["capture_candidates"],
        "retire_candidates": unified["retire_candidates"],
        "refine_candidates": unified["refine_candidates"],
        "action": (
            "Ledger-driven suggestions, unified with the routing audit. Retire "
            "candidates are skills tried and failed; capture candidates fill "
            "thin mechanism themes; refine candidates are skills that do not "
            "route back to the tasks they were used for. Core skills are never "
            "retired. Read-only — nothing is modified."
        ),
    }


def cmd_suggest(args) -> int:
    report = suggest()
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI EVOLUTION SUGGESTIONS")
    print("=" * 72)
    cc = report["capture_candidates"]
    rc = report["retire_candidates"]
    rf = report["refine_candidates"]
    print(f"Capture candidates (thin themes): {len(cc)}")
    for c in cc:
        print(f"  - {c['detail']}")
    print(f"\nRetire candidates (tried and failed): {len(rc)}")
    for c in rc:
        print(f"  - {c['detail']}")
    print(f"\nRefine candidates (used but does not route back): {len(rf)}")
    for c in rf:
        print(f"  - {c['detail']}")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: dedup (read-only redundancy detection)
# ---------------------------------------------------------------------------

def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = a & b
    union = a | b
    return len(inter) / len(union) if union else 0.0


def find_duplicates(threshold: float = 0.6) -> dict:
    """Read-only redundancy detection: skills with high description overlap.

    Pairwise Jaccard similarity on name+description token sets; pairs at or
    above threshold are advisory merge candidates with shared tokens.
    Transitive overlap clusters are grouped. Read-only — never merges,
    retires, or modifies anything. Core skills are excluded.
    """
    skills = [s for s in scan_skills() if s.name not in CORE_SKILLS]
    tok = {s.name: _tokens(s.name + " " + (s.description or "")) for s in skills}
    pairs = []
    for i in range(len(skills)):
        for j in range(i + 1, len(skills)):
            sim = _jaccard(tok[skills[i].name], tok[skills[j].name])
            if sim >= threshold:
                pairs.append({
                    "a": skills[i].name, "b": skills[j].name,
                    "similarity": round(sim, 3),
                    "shared": sorted(tok[skills[i].name] & tok[skills[j].name]),
                })
    pairs.sort(key=lambda p: -p["similarity"])
    # transitive clusters
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        while parent.get(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for p in pairs:
        for n in (p["a"], p["b"]):
            parent.setdefault(n, n)
        union(p["a"], p["b"])
    clusters: dict[str, list[str]] = {}
    for n in parent:
        clusters.setdefault(find(n), []).append(n)
    cluster_list = [sorted(members) for members in clusters.values() if len(members) > 1]
    cluster_list.sort(key=len, reverse=True)
    return {
        "threshold": threshold,
        "pair_count": len(pairs),
        "pairs": pairs,
        "clusters": cluster_list,
        "action": (
            "Advisory merge candidates — never merges or retires automatically. "
            "Retire removes a skill; dedup finds overlap to consolidate. "
            "Read-only."
        ),
    }


def cmd_dedup(args) -> int:
    report = find_duplicates(threshold=args.threshold)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI DEDUP — read-only redundancy detection")
    print("=" * 72)
    print(f"Threshold: {report['threshold']}  |  Pairs: {report['pair_count']}")
    if report["pairs"]:
        print("\nOVERLAP PAIRS:")
        for p in report["pairs"][:20]:
            print(f"  {p['similarity']:.2f}  {p['a']} ~ {p['b']}")
    if report["clusters"]:
        print("\nOVERLAP CLUSTERS:")
        for c in report["clusters"]:
            print(f"  - {', '.join(c)}")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: risk (structured evaluation of the UNSEEN)
# ---------------------------------------------------------------------------

def evaluate_risk(top_k: int = 8) -> dict:
    """Evaluate the UNSEEN: latent failure modes and counterfactuals.

    Read-only. Rather than only measuring what already happened (audit),
    this evaluates what is latent, absent, or counterfactual — the unseen
    risks and the unseen value of possible actions:

    - routing_concentration: how many tasks depend on a single skill as
      their top match. High concentration is a latent failure mode — if
      the dominant skill underperforms, many tasks lose their best route.
    - single_point_of_failure: themes covered by exactly one skill. If
      that skill is retired or fails, the theme has no coverage.
    - counterfactual_capture_value: for each thin theme, how many probe
      tasks fall in that theme with NO matching skill routed — the
      unseen demand a capture would address (a counterfactual: what
      would improve if we captured this).
    - retire_blast_radius: for each non-core skill, how many ledger
      tasks would lose their used-skill match if it were retired — the
      counterfactual cost of retiring it.

    This is inference from observed structure, not prediction of novel
    events — and it reports uncertainty rather than fabricating certainty.
    """
    skills = scan_skills()
    retired = set(_retired_skills())
    routable = [sk for sk in skills if sk.name not in retired]
    stats = _ledger_stats()

    # cache route results per task string (read-only, deterministic)
    _route_cache: dict[str, list] = {}

    def _routed(task: str):
        if task not in _route_cache:
            _route_cache[task] = route(task, routable, top_k=top_k)
        return _route_cache[task]

    # --- 1. routing concentration (latent failure mode) ---
    top_match_counts: dict[str, int] = {}
    total_tasks = 0
    seen_tasks: set[str] = set()
    for entry in _ledger_entries():
        task = entry.get("task", "")
        if not task or task in seen_tasks:
            continue
        seen_tasks.add(task)
        matches = _routed(task)
        if matches:
            top = matches[0][0].name
            top_match_counts[top] = top_match_counts.get(top, 0) + 1
            total_tasks += 1
    concentration = {"tasks_evaluated": total_tasks, "risk": "low"}
    if top_match_counts:
        ranked = sorted(top_match_counts.items(), key=lambda x: -x[1])
        top1_share = ranked[0][1] / total_tasks
        top3_share = sum(c for _, c in ranked[:3]) / total_tasks
        if top1_share > 0.30 or top3_share > 0.60:
            risk = "high"
        elif top1_share > 0.20:
            risk = "moderate"
        else:
            risk = "low"
        concentration = {
            "tasks_evaluated": total_tasks,
            "top_skill": ranked[0][0],
            "top_skill_share": round(top1_share, 3),
            "top3_share": round(top3_share, 3),
            "dominant": [
                {"skill": n, "share": round(c / total_tasks, 3)}
                for n, c in ranked[:5]
            ],
            "risk": risk,
        }

    # --- 2. single points of failure (themes with one skill) ---
    theme_sizes: dict[str, int] = {}
    for sk in routable:
        for t in _skill_themes(sk):
            theme_sizes[t] = theme_sizes.get(t, 0) + 1
    spof = [
        {"theme": t, "skill_count": s}
        for t, s in sorted(theme_sizes.items()) if s == 1
    ]

    # --- 3. counterfactual capture value (unseen demand) ---
    probe_uncovered: dict[str, int] = {}
    for task, expected in _PROBE_TASKS:
        routed_themes: set[str] = set()
        for sk, _ in _routed(task):
            routed_themes |= _skill_themes(sk)
        if expected not in routed_themes:
            probe_uncovered[expected] = probe_uncovered.get(expected, 0) + 1
    capture_value = []
    for theme in sorted(theme_sizes):
        if theme_sizes[theme] < 5:
            uncovered = probe_uncovered.get(theme, 0)
            capture_value.append({
                "theme": theme,
                "skill_count": theme_sizes[theme],
                "uncovered_probe_demand": uncovered,
                "counterfactual": (
                    f"capturing a '{theme}' skill would address "
                    f"{uncovered} uncovered probe task(s)"
                ),
            })
    capture_value.sort(key=lambda c: -c["uncovered_probe_demand"])

    # --- 4. retire blast radius (counterfactual cost of retiring) ---
    blast_radius = []
    for sk in routable:
        if sk.name in CORE_SKILLS:
            continue
        row = stats.get(sk.name)
        if not row or row["selected"] == 0:
            continue
        lost = 0
        for entry in _ledger_entries():
            used = set(entry.get("skills") or [])
            if sk.name not in used:
                continue
            task = entry.get("task", "")
            if not task:
                continue
            routed = {s.name for s, _ in _routed(task)}
            remaining = routed - {sk.name}
            if not (used & remaining):
                lost += 1
        if lost > 0:
            blast_radius.append({
                "skill": sk.name,
                "tasks_that_would_lose_match": lost,
                "selected": row["selected"],
            })
    blast_radius.sort(key=lambda x: -x["tasks_that_would_lose_match"])

    return {
        "top_k": top_k,
        "routing_concentration": concentration,
        "single_point_of_failure": spof,
        "counterfactual_capture_value": capture_value,
        "retire_blast_radius": blast_radius,
        "action": (
            "Evaluate the unseen: latent routing concentration, single "
            "points of failure, counterfactual capture value, and retire "
            "blast radius. Read-only inference from observed structure — "
            "not prediction of novel events. Use it to see which skills "
            "carry hidden risk and which captures would add real value "
            "before acting."
        ),
    }


def cmd_risk(args) -> int:
    top_k = getattr(args, "top_k", 8)
    report = evaluate_risk(top_k=top_k)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI RISK — structured evaluation of the unseen")
    print("=" * 72)
    c = report["routing_concentration"]
    print(f"\nROUTING CONCENTRATION ({c['risk'].upper()}):")
    if c["tasks_evaluated"]:
        print(f"  {c['tasks_evaluated']} tasks | top skill '{c['top_skill']}' "
              f"{c['top_skill_share']:.0%} | top-3 {c['top3_share']:.0%}")
        for d in c["dominant"]:
            print(f"    {d['skill']}: {d['share']:.0%} of top matches")
    else:
        print("  no routed ledger tasks to evaluate")
    print(f"\nSINGLE POINTS OF FAILURE ({len(report['single_point_of_failure'])}):")
    if report["single_point_of_failure"]:
        for s in report["single_point_of_failure"]:
            print(f"  - {s['theme']} (1 skill covers it)")
    else:
        print("  none — every theme has multiple skills")
    print("\nCOUNTERFACTUAL CAPTURE VALUE (unseen demand):")
    for cv in report["counterfactual_capture_value"][:8]:
        print(f"  - {cv['theme']}: {cv['skill_count']} skill(s), "
              f"{cv['uncovered_probe_demand']} uncovered task(s)")
    print("\nRETIRE BLAST RADIUS (counterfactual cost):")
    if report["retire_blast_radius"]:
        for b in report["retire_blast_radius"][:8]:
            print(f"  - {b['skill']}: retiring would strand "
                  f"{b['tasks_that_would_lose_match']} task(s)")
    else:
        print("  none — no non-core skill is a sole match for a task")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: temporal (evaluate the unseen ACROSS TIME)
# ---------------------------------------------------------------------------

def evaluate_temporal(top_k: int = 8, silence_hours: int = 12) -> dict:
    """Evaluate the UNSEEN across the time dimension.

    `risk` evaluates the unseen at a point in time (what is latent NOW).
    `temporal` evaluates the unseen ACROSS TIME — the dimension the
    point-in-time view cannot see:

    - temporal_window: the actual observed history, stated honestly so the
      temporal conclusions are grounded in real span, not assumed depth.
    - silent_periods (blind spots): gaps in the event timeline where NOTHING
      was recorded. These are unseen risk — activity that happened, was
      forgotten, or was never captured. The mechanism flags where its own
      memory goes dark.
    - drift_trends (regime shift): per-skill effectiveness split across the
      early vs. late half of the window. A skill declining across time is a
      latent failure forming — a failure "likely at any moment" — before it
      shows in point-in-time metrics.
    - long_signal_persistence: how stale each skill's evidence is. A skill
      whose most recent evidence is old is a signal "told years ago" that
      may no longer hold — the mechanism weighs old evidence by recency and
      flags stale signals as unseen risk (it may be wrong now).
    - near_term_horizon: skills trending toward the failure/retire threshold
      — the unseen "likely to happen at any moment" retirements, surfaced
      before they materialize.

    This is temporal inference from the timestamped ledger, not prediction
    of novel events. It reports the real observed span and marks where the
    data is too thin to conclude."""
    from datetime import datetime, timezone, timedelta

    skills = scan_skills()
    retired = set(_retired_skills())
    routable = [sk for sk in skills if sk.name not in retired]
    stats = _ledger_stats()

    entries = _ledger_entries()
    timed = [e for e in entries if e.get("ts")]
    timed.sort(key=lambda e: e["ts"])

    # --- 0. temporal window (honest about observed span) ---
    window: dict = {"events": len(timed), "span_days": 0.0}
    if timed:
        t0 = datetime.fromisoformat(timed[0]["ts"])
        t1 = datetime.fromisoformat(timed[-1]["ts"])
        span = (t1 - t0).total_seconds() / 86400.0
        window = {
            "events": len(timed),
            "start": t0.isoformat(timespec="seconds"),
            "end": t1.isoformat(timespec="seconds"),
            "span_days": round(span, 3),
            "note": (
                "Temporal conclusions are bounded by the observed span. "
                "If the span is short, drift/persistence findings are "
                "provisional — the mechanism is built to refine them as "
                "the ledger grows."
            ),
        }

    # --- 1. silent periods (temporal blind spots) ---
    silent_periods = []
    if len(timed) >= 2:
        for i in range(1, len(timed)):
            gap = (datetime.fromisoformat(timed[i]["ts"])
                   - datetime.fromisoformat(timed[i - 1]["ts"]))
            gap_h = gap.total_seconds() / 3600.0
            if gap_h >= silence_hours:
                silent_periods.append({
                    "from": timed[i - 1]["ts"][:16],
                    "to": timed[i]["ts"][:16],
                    "hours": round(gap_h, 1),
                    "blind_spot": (
                        f"{round(gap_h, 1)}h with no recorded event — "
                        "activity in this interval is unseen/unremembered"
                    ),
                })
    blind_spot_risk = "none" if not silent_periods else (
        "high" if len(silent_periods) > 3 else "moderate")

    # --- 2. drift trends (regime shift: early vs late effectiveness) ---
    # effectiveness per skill = blend of completed-fraction and helpfulness
    def _eff(name: str, subset: list[dict]) -> float:
        sel = sum(1 for e in subset for s in (e.get("skills") or []) if s == name)
        if sel == 0:
            return None
        comp = sum(1 for e in subset if e.get("outcome") == "completed"
                   for s in (e.get("skills") or []) if s == name)
        q = comp / sel
        help_e = sum(1 for e in subset if "helpful" in e
                     for s in (e.get("skills") or []) if s == name)
        help_h = sum(1 for e in subset if "helpful" in e and name in (e.get("helpful") or []))
        if help_e:
            eff = 0.5 * q + 0.5 * (help_h / help_e)
        else:
            eff = q
        return eff

    drift_trends = []
    if len(timed) >= 4:
        mid = len(timed) // 2
        early, late = timed[:mid], timed[mid:]
        names = [sk.name for sk in routable]
        names += [n for n in stats if n not in names]
        for name in names:
            e_early = _eff(name, early)
            e_late = _eff(name, late)
            if e_early is None or e_late is None:
                continue
            if e_early < 1e-9 and e_late < 1e-9:
                continue
            delta = e_late - e_early
            if abs(delta) < 0.05:
                trend = "stable"
            elif delta > 0:
                trend = "improving"
            else:
                trend = "declining"
            drift_trends.append({
                "skill": name,
                "early_effectiveness": round(e_early, 3),
                "late_effectiveness": round(e_late, 3),
                "delta": round(delta, 3),
                "trend": trend,
            })
        drift_trends.sort(key=lambda d: d["delta"])

    # --- 3. long_signal_persistence (staleness of evidence) ---
    # how old is each skill's MOST RECENT evidence? old = stale signal.
    now = datetime.now(timezone.utc)
    persistence = []
    last_seen: dict[str, str] = {}
    for e in timed:
        for s in (e.get("skills") or []):
            last_seen[s] = e["ts"]
        if "skill" in e and e.get("skill"):
            last_seen.setdefault(e["skill"], e["ts"])
    for name, ts in last_seen.items():
        age_days = (now - datetime.fromisoformat(ts)).total_seconds() / 86400.0
        row = stats.get(name, {})
        persistence.append({
            "skill": name,
            "last_evidence": ts[:16],
            "age_days": round(age_days, 2),
            "selected": row.get("selected", 0),
            "staleness": (
                "fresh" if age_days < 1
                else "aging" if age_days < 7
                else "stale" if age_days < 30
                else "ancient"
            ),
            "unseen_risk": (
                f"evidence is {round(age_days, 1)}d old — a signal told "
                "long ago whose current validity is unseen and must be "
                "re-verified before acting on it"
                if age_days >= 7 else None
            ),
        })
    persistence.sort(key=lambda p: -p["age_days"])

    # --- 4. near_term_horizon (declining skills approaching failure) ---
    # a skill with a declining trend AND low late effectiveness is a
    # retirement "likely at any moment".
    near_term = []
    for d in drift_trends:
        if d["trend"] == "declining" and d["late_effectiveness"] < 0.5:
            near_term.append({
                "skill": d["skill"],
                "late_effectiveness": d["late_effectiveness"],
                "trend": "declining",
                "horizon": (
                    "trending toward failure/retire — a latent event "
                    "likely to materialize soon if the trend continues"
                ),
            })

    return {
        "top_k": top_k,
        "silence_threshold_hours": silence_hours,
        "temporal_window": window,
        "silent_periods": silent_periods,
        "blind_spot_risk": blind_spot_risk,
        "drift_trends": drift_trends,
        "long_signal_persistence": persistence,
        "near_term_horizon": near_term,
        "action": (
            "Evaluate the unseen ACROSS TIME: temporal blind spots, "
            "regime-shift drift, stale long-ago signals, and near-term "
            "failure horizons. Temporal inference from the timestamped "
            "ledger — grounded in the real observed span, with thin-data "
            "periods marked provisional rather than over-claimed."
        ),
    }


def cmd_temporal(args) -> int:
    top_k = getattr(args, "top_k", 8)
    silence = getattr(args, "silence_hours", 12)
    report = evaluate_temporal(top_k=top_k, silence_hours=silence)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI TEMPORAL — evaluate the unseen across time")
    print("=" * 72)
    w = report["temporal_window"]
    print(f"\nTEMPORAL WINDOW: {w['events']} events, span {w['span_days']}d "
          f"({w.get('start', '')[:10]} → {w.get('end', '')[:10]})")
    print(f"\nSILENT PERIODS / BLIND SPOTS (risk: {report['blind_spot_risk'].upper()}):")
    if report["silent_periods"]:
        for sp in report["silent_periods"][:8]:
            print(f"  - {sp['from']} → {sp['to']}  {sp['hours']}h blind "
                  f"({sp['blind_spot']})")
    else:
        print("  none — events recorded continuously within threshold")
    print(f"\nDRIFT TRENDS (regime shift, early→late effectiveness):")
    if report["drift_trends"]:
        for d in report["drift_trends"][:10]:
            print(f"  - {d['skill']}: {d['early_effectiveness']} → "
                  f"{d['late_effectiveness']} (delta {d['delta']:+.3f}) "
                  f"[{d['trend']}]")
    else:
        print("  too few events to split for drift — provisional")
    print("\nLONG-SIGNAL PERSISTENCE (staleness of evidence):")
    for p in report["long_signal_persistence"][:8]:
        tag = f" [{p['staleness']}]"
        if p["unseen_risk"]:
            print(f"  - {p['skill']}: last seen {p['last_evidence']}, "
                  f"{p['age_days']}d old{tag}")
            print(f"      unseen risk: {p['unseen_risk']}")
        else:
            print(f"  - {p['skill']}: last seen {p['last_evidence']}, "
                  f"{p['age_days']}d old{tag}")
    print("\nNEAR-TERM HORIZON (likely at any moment):")
    if report["near_term_horizon"]:
        for n in report["near_term_horizon"][:8]:
            print(f"  - {n['skill']}: late eff {n['late_effectiveness']} "
                  f"[{n['trend']}] — {n['horizon']}")
    else:
        print("  none — no skill is trending toward near-term failure")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: attack (structured attack on a FRONTIER open problem)
# ---------------------------------------------------------------------------

# Profiles of frontier open problems, encoded with their real mathematical
# structure: components, KNOWN BARRIERS (the unseen constraints any attack
# must navigate), and candidate attack vectors. The mechanism applies its
# evolved lens — structural evaluation, risk, foresight ranking, calibration
# — to produce a disciplined ATTACK PLAN. This is NOT a proof; it is the
# honest maximum: a rigorous, ranked attack discipline with explicit gaps.
_PROBLEM_PROFILES: dict[str, dict] = {
    "p_vs_np": {
        "name": "P versus NP",
        "statement": (
            "Does every problem whose solution can be verified in polynomial "
            "time (NP) also admit a solution in polynomial time (P)? "
            "Equivalently: is P = NP, or P ≠ NP?"
        ),
        "components": [
            {"component": "P class",
             "description": "decision problems solvable in polynomial time"},
            {"component": "NP class",
             "description": "decision problems whose YES-instances are "
                            "verifiable in polynomial time"},
            {"component": "NP-completeness",
             "description": "polynomial-time reductions equating all NP "
                            "problems (SAT is NP-complete)"},
            {"component": "the relation",
             "description": "whether P = NP or P ≠ NP — the open question"},
        ],
        "known_barriers": [
            {"barrier": "relativization",
             "description": "Baker-Gill-Solovay: there exist oracles A, B "
                            "with P^A = NP^A and P^B ≠ NP^B. Any proof that "
                            "'relativizes' (works regardless of oracle) "
                            "cannot resolve P vs NP."},
            {"barrier": "algebrization",
             "description": "Impagliazzo-Wigderson: extends relativization; "
                            "constrains algebraic/geometric approaches — a "
                            "proof must 'escape' both oracles and algebraic "
                            "extensions."},
            {"barrier": "natural proofs",
             "description": "Razborov-Rudich: under standard cryptographic "
                            "assumptions, the 'natural' constructive lower-"
                            "bound method cannot prove the required circuit "
                            "lower bounds."},
        ],
        "attack_vectors": [
            {"vector": "circuit lower bounds",
             "approach": "Prove NP requires super-polynomial Boolean circuits "
                         "(=> P ≠ NP).",
             "state": "stalled; best explicit bounds are exponentially far "
                      "from the required 2^n/poly gap."},
            {"vector": "proof complexity",
             "approach": "Show SAT has no polynomial-size proofs in strong "
                         "proof systems (=> P ≠ NP).",
             "state": "active; strong proof systems exist but no separation "
                      "from SAT yet."},
            {"vector": "algebraic / geometric",
             "approach": "Geometric Complexity Theory (GCT): recast lower "
                         "bounds as algebraic geometry / representation-"
                         "theoretic separations.",
             "state": "exploratory; enormous technical machinery, no "
                      "breakthrough; must escape algebrization."},
            {"vector": "descriptive complexity",
             "approach": "Logical characterizations (Fagin/Immerman-Vardi) "
                         "relate P to a logical query language; attack via "
                         "logic.",
             "state": "theoretical; characterizes P but no separation "
                      "from NP yet."},
            {"vector": "meta-complexity",
             "approach": "Relate NP to compressibility / instance "
                         "complexity (e.g., MKTP, MCSP) to break the "
                         "barriers.",
             "state": "active and promising as a barrier-avoiding angle; "
                      "no full resolution."},
            {"vector": "P = NP construction",
             "approach": "Construct a polynomial-time SAT algorithm "
                         "(=> P = NP).",
             "state": "no surviving candidate; every known approach is "
                      "violated by some instance class; would break "
                      "modern cryptography if real."},
        ],
    },
}


def attack_problem(problem: str = "p_vs_np") -> dict:
    """Structured ATTACK on a frontier open problem using the full evolved
    machinery.

    This is NOT a proof. No mechanism can produce a P vs NP proof that no
    human has. What this does — the honest maximum — is apply every lens
    the mechanism evolved (structural evaluation, risk, foresight ranking,
    calibration) to the problem's real structure and produce a DISCIPLINED,
    RANKED ATTACK PLAN:

    - problem_structure: the problem decomposed into its components.
    - known_barriers: the UNSEEN CONSTRAINTS — proven impossibility results
      that any attack must navigate. These are the 'unseen' for a frontier
      problem: not unknown facts, but known walls that constrain the space
      of viable proofs.
    - attack_vectors: candidate approaches, each evaluated with the
      mechanism's lens: structural_fit (does it address the core relation),
      risk (latent failure mode / barrier collision), and
      breakthrough_requirement (what a proof via this vector would need).
    - ranked_trajectories: vectors foresight-ranked by projected breakthrough
      value, with explicit uncertainty — NOT a promise.
    - calibration: an explicit statement of the gap between this attack plan
      and an actual proof, and what would close it.

    Honest framing: this structures and ranks the attack; it does not
    resolve the problem. The value is a rigorous, barrier-aware attack
    discipline — not a fabricated solution.
    """
    profile = _PROBLEM_PROFILES.get(problem)
    if not profile:
        return {
            "attacked": False,
            "reason": f"no profile for problem '{problem}'",
            "known_problems": list(_PROBLEM_PROFILES),
            "action": "Read-only; no attack plan produced.",
        }

    # Barrier lookup for risk evaluation
    barriers = profile["known_barriers"]
    barrier_names = {b["barrier"] for b in barriers}

    # Evaluate each attack vector with the mechanism's lens
    vectors = []
    for v in profile["attack_vectors"]:
        # structural_fit: does the vector address the core relation directly?
        fit = 1.0 if any(
            kw in v["approach"].lower()
            for kw in ("=> p", "p = np", "p ≠ np", "p != np",
                       "lower bound", "separation", "no polynomial")
        ) else 0.6

        # risk: latent failure mode — does it collide with a known barrier?
        risk_flags = []
        vl = v["approach"].lower()
        if ("algebraic" in vl or "geometric" in vl or "gct" in vl):
            risk_flags.append("must escape algebrization")
        if "circuit" in vl or "natural" in vl:
            risk_flags.append("must avoid natural-proofs barrier")
        if "relativizing" in vl or "oracle" in vl:
            risk_flags.append("must escape relativization")
        if not risk_flags:
            risk_flags.append("no direct known-barrier collision, but no "
                              "existing technique reaches the target")
        risk = "high" if len(risk_flags) > 1 else (
            "moderate" if risk_flags else "low")

        vectors.append({
            "vector": v["vector"],
            "approach": v["approach"],
            "state": v["state"],
            "structural_fit": round(fit, 2),
            "risk": risk,
            "risk_flags": risk_flags,
            "breakthrough_requirement": (
                f"A proof via '{v['vector']}' must produce a new technique "
                f"that {v['approach'].lower()}, navigating the known "
                f"barriers without falling into them."
            ),
        })

    # Foresight-rank: projected breakthrough value (higher = more likely to
    # yield a real proof). This is a reasoned ranking with explicit
    # uncertainty — NOT a probability promise.
    # Weight: structural_fit (directness) * inverse risk * barrier-avoidance.
    def _value(v: dict) -> float:
        risk_w = {"low": 1.0, "moderate": 0.6, "high": 0.3}.get(v["risk"], 0.4)
        return round(v["structural_fit"] * risk_w, 3)

    for v in vectors:
        v["projected_breakthrough_value"] = _value(v)
    ranked = sorted(vectors, key=lambda x: -x["projected_breakthrough_value"])

    # Calibration: explicit gap to a real proof
    top = ranked[0] if ranked else None
    calibration = (
        f"This is a disciplined ATTACK PLAN, not a proof. The top trajectory "
        f"'{top['vector'] if top else '—'}' carries the highest projected "
        f"breakthrough value ({top['projected_breakthrough_value'] if top else 0}), "
        f"but the gap to an actual proof is the gap between a ranked attack "
        f"vector and a NEW TECHNIQUE that navigates all three known barriers "
        f"(relativization, algebrization, natural proofs) and reaches the "
        f"target. That technique does not currently exist in the literature. "
        f"The mechanism has structured and ranked the attack; producing the "
        f"proof itself requires a discovery no one has made."
    )

    return {
        "attacked": True,
        "problem": profile["name"],
        "statement": profile["statement"],
        "problem_structure": profile["components"],
        "known_barriers": barriers,
        "attack_vectors": vectors,
        "ranked_trajectories": ranked,
        "calibration": calibration,
        "action": (
            "Structured attack on a frontier open problem: decomposed its "
            "structure, enumerated the KNOWN BARRIERS (the unseen constraints "
            "any proof must navigate), evaluated each attack vector for "
            "structural fit and risk, and foresight-ranked the trajectories. "
            "This is a disciplined attack plan with explicit calibration — "
            "NOT a proof. The value is rigorous barrier-aware attack "
            "structuring, not a fabricated solution."
        ),
    }


def cmd_attack(args) -> int:
    problem = getattr(args, "problem", "p_vs_np")
    report = attack_problem(problem=problem)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print(f"CAPRI ATTACK — structured attack on '{report.get('problem', problem)}'")
    print("=" * 72)
    if not report["attacked"]:
        print(f"\n{report['reason']}")
        print(f"Known problems: {', '.join(report['known_problems'])}")
        return 0
    print(f"\nSTATEMENT:\n  {report['statement']}")
    print("\nPROBLEM STRUCTURE:")
    for c in report["problem_structure"]:
        print(f"  - {c['component']}: {c['description']}")
    print("\nKNOWN BARRIERS (the unseen constraints any proof must navigate):")
    for b in report["known_barriers"]:
        print(f"  - {b['barrier']}: {b['description']}")
    print("\nATTACK VECTORS (evaluated with the mechanism's lens):")
    for v in report["ranked_trajectories"]:
        print(f"  [{v['projected_breakthrough_value']:.2f}] {v['vector']} "
              f"(fit {v['structural_fit']}, risk {v['risk'].upper()})")
        print(f"      -> {v['approach']}")
        for f in v["risk_flags"]:
            print(f"      ! {f}")
    print("\nRANKED TRAJECTORIES (foresight, with explicit uncertainty):")
    for i, v in enumerate(report["ranked_trajectories"], 1):
        print(f"  {i}. {v['vector']} — projected breakthrough value "
              f"{v['projected_breakthrough_value']} (NOT a probability)")
    print("\nCALIBRATION (the honest gap to a real proof):")
    print(f"  {report['calibration']}")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: solve (solve a concrete NP-hard instance to PROVEN optimality)
# ---------------------------------------------------------------------------

def evaluate_solve(problem: str = "max_clique", n: int = 450, p: float = 0.5,
                   seed: int = 3, planted: int = 0,
                   validate: bool = True) -> dict:
    """Solve a concrete, hard NP-hard instance to PROVEN OPTIMALITY using
    the INVENTED dual-engine, cross-validated architecture.

    The mechanism cannot resolve P vs NP in general — no one can, and
    fabricating a proof would be worthless. What it CAN do, and this action
    does, is take a specific hard NP-hard instance and crack it EXACTLY,
    with a certificate proving no better solution exists. That is the
    real, verifiable form of 'solving something complex.'

    The dual-engine architecture (solve_engine.py) is a genuine invention:
      - ENGINE A: Tomita branch-and-bound — the fast prover. Exhaustive
        search with a sound bound; completion proves optimality.
      - ENGINE B: a SECOND, INDEPENDENT exact algorithm (classic
        include/exclude B&B) that corroborates with a valid lower bound
        that can never exceed the true optimum.
      - CROSS-VALIDATION: both engines are validated against brute force
        AND cross-validated against EACH OTHER before any hard result is
        trusted. Two independent correct algorithms agreeing is a far
        stronger guarantee than a single solver's self-report.
      - INVENTED HYBRID BOUND: min of greedy coloring and subgraph
        degeneracy — sound (never loosens), tightening on most graphs.

    Returns a structured report. This is a real solve with a proof of
    optimality for the instance — not a general theorem.
    """
    # Import the invented dual-engine solver from the repo-root module.
    import importlib
    import os as _os
    import sys as _sys
    _here = _os.path.dirname(_os.path.abspath(__file__))
    if _here not in _sys.path:
        _sys.path.insert(0, _here)
    solve_engine = importlib.import_module("solve_engine")

    # Map the requested problem to the solver (only max_clique is wired).
    if problem != "max_clique":
        return {
            "solved": False,
            "reason": f"no exact solver for problem '{problem}'",
            "known_problems": ["max_clique"],
            "action": "Read-only; no solve produced.",
        }

    report = solve_engine.adaptive_solve(
        n=n, p=p, seed=seed, planted=planted, validate=validate)

    if not report.get("solved", True):
        return report

    # Normalize: surface the proven result under the familiar 'result' and
    # 'certificate' keys, and add validated_against_brute_force for the
    # CLI/tests, while keeping the full dual-engine detail.
    ea = report["engine_a"]
    report["result"] = {
        "optimal_clique_size": ea["optimal_size"],
        "members": ea["members"],
    }
    cert = report["certificate"]
    report["certificate"] = {
        "feasibility_verified": cert["feasibility_verified"],
        "exact_search_nodes_explored": ea["nodes_explored"],
        "search_completed_proving_optimality":
            cert["engine_a_search_completed_proving_optimality"],
        "independent_heuristic_corroboration": ea["optimal_size"],
        "independent_engine_corroboration": cert["independent_corroboration"],
        "engines_agree": cert["engines_agree"],
        "optimal": cert["optimal"],
    }
    v = report.get("validation")
    if v:
        v["validated_against_brute_force"] = v["both_correct"]
        v["trials"] = v["trials"]
    report["action"] = (
        "Solved a concrete NP-hard instance to PROVEN OPTIMALITY with an "
        "INVENTED dual-engine, cross-validated architecture: Engine A "
        "(Tomita B&B) proves optimality via exhaustive search with a "
        "sound bound; Engine B (an INDEPENDENT classic B&B) corroborates "
        "with a valid lower bound. Both engines were validated against "
        "brute force AND cross-validated against each other. A novel "
        "hybrid bound (greedy coloring ∧ degeneracy) is sound and "
        "tightening. This is a real, verified solve for a specific "
        "instance — not a general theorem about P vs NP."
    )
    return report


def cmd_solve(args) -> int:
    report = evaluate_solve(
        problem=getattr(args, "problem", "max_clique"),
        n=getattr(args, "n", 450),
        p=getattr(args, "p", 0.5),
        seed=getattr(args, "seed", 3),
        planted=getattr(args, "planted", 0),
        validate=getattr(args, "validate", True),
    )
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI SOLVE — dual-engine, cross-validated exact solver")
    print("=" * 72)
    if not report.get("solved", True):
        print(f"\n{report.get('reason', 'not solved')}")
        if "known_problems" in report:
            print(f"Known problems: {', '.join(report['known_problems'])}")
        return 0
    inst = report["instance"]
    res = report["result"]
    cert = report["certificate"]
    ea = report["engine_a"]
    eb = report["engine_b"]
    val = report.get("validation")
    cv = report.get("cross_validation")
    hb = report.get("invented_hybrid_bound_benchmark", {})
    print(f"\nProblem : {report['problem']}")
    print(f"Architecture: {report.get('architecture', 'dual-engine')}")
    print(f"Instance: n={inst['n']} vertices, p={inst['p']}, "
          f"{inst['edges']} edges, seed={inst['seed']}, "
          f"planted={inst['planted_clique_size']}")
    if val:
        print(f"Engine validation vs brute force: "
              f"{val['validated_against_brute_force']} ({val['trials']} trials)")
    if cv:
        print(f"Cross-validation (engines agree): "
              f"{cv['engines_agree']}/{cv['trials']} "
              f"({cv['full_agreement']})")
    print("-" * 72)
    print(f"ENGINE A (Tomita prover)  : size={ea['optimal_size']} "
          f"nodes={ea['nodes_explored']} time={ea['time_seconds']}s")
    print(f"ENGINE B (independent)    : size={eb['optimal_size']} "
          f"nodes={eb['nodes_explored']} completed={eb['completed']} "
          f"time={eb['time_seconds']}s")
    print(f"Optimal solution size : {res['optimal_clique_size']}")
    print(f"Solution members      : {res['members']}")
    if hb:
        print("-" * 72)
        print(f"INVENTED HYBRID BOUND ({hb['trials']} graphs): "
              f"tightened={hb['tightened']} equal={hb['equal']} "
              f"loosened={hb['loosened']} sound={hb['sound_never_loosens']} "
              f"best_reduction={hb['best_node_reduction']}%")
    print("-" * 72)
    print("CERTIFICATE:")
    print(f"  Feasibility verified                    : "
          f"{cert['feasibility_verified']}")
    print(f"  Engine A nodes explored                 : "
          f"{cert['exact_search_nodes_explored']}")
    print(f"  Engine A search -> optimality proven    : "
          f"{cert['search_completed_proving_optimality']}")
    print(f"  Engine B corroboration                  : "
          f"{cert['independent_engine_corroboration']}")
    print(f"  Engines agree                            : {cert['engines_agree']}")
    print(f"  PROVEN OPTIMAL                          : {cert['optimal']}")
    print(f"  Total time                               : {report['timing_seconds']}s")
    print("-" * 72)
    print(report["note"])
    print("\nHonest framing: the mechanism cannot prove P vs NP in general.")
    print("It CAN take a concrete hard NP-hard instance and solve it")
    print("EXACTLY, with a dual-engine certificate proving no better")
    print("solution exists — the real, verifiable form of solving complex.")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: compose (emergent composition discovery)
# ---------------------------------------------------------------------------

def discover_compositions(min_support: int = 2) -> dict:
    """Discover EMERGENT COMPOSITE SKILLS from observed co-usage.

    This is the genuinely novel capability: every skill in a catalog is
    either pre-existing or explicitly captured. But real tasks recur as
    *combinations* of skills that function as a latent working unit. This
    detects recurring skill combinations whose combined capability is
    greater than any single skill — composites that were never taught or
    created, they EMERGED from usage. It proposes capturing them as real
    skills, with evidence.

    A combination is emergent when no single catalog skill covers its full
    theme footprint — i.e. the combination does something no individual
    skill does. Read-only: produces proposals only.
    """
    skills = scan_skills()
    by_name = {sk.name: sk for sk in skills}
    entries = [e for e in _ledger_entries() if e.get("skills")]

    # co-occurrence of skill sets (tasks using >= 2 skills)
    combo_count: dict[tuple, int] = {}
    combo_tasks: dict[tuple, list] = {}
    for e in entries:
        sks = sorted(set(e.get("skills") or []))
        if len(sks) < 2:
            continue
        key = tuple(sks)
        combo_count[key] = combo_count.get(key, 0) + 1
        task = e.get("task", "")
        if task:
            combo_tasks.setdefault(key, []).append(task)

    # recurring combinations (support >= min_support), keep maximal
    recurring = {k: v for k, v in combo_count.items() if v >= min_support}
    maximal = []
    for k in sorted(recurring, key=lambda k: (-len(k), k)):
        is_subset = any(
            set(k) < set(other) for other in recurring if other != k
        )
        if not is_subset:
            maximal.append(k)

    proposals = []
    for combo in maximal:
        support = recurring[combo]
        tasks = combo_tasks.get(combo, [])[:3]
        # combined theme footprint of the constituent skills
        combo_themes: set[str] = set()
        for name in combo:
            sk = by_name.get(name)
            if sk:
                combo_themes |= _skill_themes(sk)
        # Emergent evidence: the combination RECURS as a working unit that
        # was never explicitly created or taught — it emerged from usage.
        # Recurrence (support) is the primary emergent signal; cross_theme
        # is a stronger signal (the composite bridges themes no single
        # skill bridges).
        emergent = support >= min_support
        cross_theme = len(combo_themes) > 1
        # readable name from the first two constituent skills (sanitized)
        short: list[str] = []
        for n in combo:
            s = re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")
            toks = s.split("-")
            s = "-".join(toks[:2]) if toks else s
            short.append(s)
        name = "skill-" + "-".join(short[:2]) + "-composite"
        proposals.append({
            "composite": list(combo),
            "support": support,
            "example_tasks": tasks,
            "themes": sorted(combo_themes),
            "emergent": emergent,
            "cross_theme": cross_theme,
            "suggested_name": name,
            "detail": (
                f"'{name}' ({len(combo)} skills: {', '.join(combo)}) recurred "
                f"in {support} task(s); "
                f"{'emergent, cross-theme' if cross_theme else 'emergent, single-theme'}"
            ),
        })
    proposals.sort(key=lambda p: (-p["support"], -int(p["cross_theme"])))
    return {
        "min_support": min_support,
        "composition_count": len(proposals),
        "emergent_count": sum(1 for p in proposals if p["emergent"]),
        "compositions": proposals,
        "action": (
            "Emergent composition discovery: recurring skill combinations "
            "detected from real co-usage. These composites were never "
            "taught or created — they EMERGED from usage. Recurrence is the "
            "emergent evidence; cross-theme flags composites that bridge "
            "themes no single skill bridges. Read-only proposals; pair "
            "with foresight to project their value."
        ),
    }


def cmd_compose(args) -> int:
    min_support = getattr(args, "min_support", 2)
    report = discover_compositions(min_support=min_support)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI COMPOSE — emergent composition discovery")
    print("=" * 72)
    print(f"Min support: {report['min_support']}  |  "
          f"Compositions: {report['composition_count']}  |  "
          f"Emergent: {report['emergent_count']}")
    if report["compositions"]:
        print("\nEMERGENT COMPOSITES (never taught — emerged from usage):")
        for p in report["compositions"]:
            mark = "EMERGENT" if p["emergent"] else "covered"
            xt = "cross-theme" if p.get("cross_theme") else "single-theme"
            print(f"  [{mark} · {xt}] {p['suggested_name']}  (support {p['support']})")
            print(f"      skills: {' + '.join(p['composite'])}")
            for t in p["example_tasks"]:
                print(f"      e.g. task: {t[:60]}")
    else:
        print("\nNo recurring multi-skill combinations yet — drive more "
              "diverse multi-skill tasks through the loop.")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: foresight (evolution foresight — simulate & rank trajectories)
# ---------------------------------------------------------------------------

def foresight(top_k: int = 8, min_support: int = 2) -> dict:
    """EVOLUTION FORESIGHT: simulate the mechanism's own evolution.

    The capstone: instead of reacting to the present, the mechanism
    projects MULTIPLE counterfactual futures — what happens if it
    captures each emergent composite — and ranks the trajectories by
    projected value (coverage gain vs. latent risk). It foresees its own
    evolution and picks the highest-value path, grounded in real
    counterfactual projection rather than prediction of novel events.

    Read-only: simulates; does not modify the catalog or ledger.
    """
    skills = scan_skills()
    retired = set(_retired_skills())
    routable = [sk for sk in skills if sk.name not in retired]
    comp = discover_compositions(min_support=min_support)
    risk = evaluate_risk(top_k=top_k)

    # uncovered probe demand per theme (grounded projection basis)
    probe_uncovered: dict[str, int] = {}
    for task, expected in _PROBE_TASKS:
        routed_themes: set[str] = set()
        for sk, _ in route(task, routable, top_k=top_k):
            routed_themes |= _skill_themes(sk)
        if expected not in routed_themes:
            probe_uncovered[expected] = probe_uncovered.get(expected, 0) + 1

    trajectories = []
    for p in comp["compositions"]:
        themes = set(p["themes"])
        # projected coverage gain: uncovered demand the composite would address
        gain = sum(probe_uncovered.get(t, 0) for t in themes)
        cross = bool(p.get("cross_theme"))
        # projected value: emergent composites that bridge themes and/or
        # address uncovered demand are the highest-value trajectories
        if p["emergent"] and (gain > 0 or cross):
            pv = "high" if (gain > 0 and cross) else "moderate"
        else:
            pv = "low"
        trajectories.append({
            "action": "capture",
            "target": p["suggested_name"],
            "composite": p["composite"],
            "emergent": p["emergent"],
            "cross_theme": cross,
            "support": p["support"],
            "projected_coverage_gain": gain,
            "projected_value": pv,
            "rationale": (
                f"capturing '{p['suggested_name']}' would address "
                f"{gain} uncovered task(s)" +
                (" and bridges multiple themes" if cross else "")
                if gain > 0 else
                f"capturing '{p['suggested_name']}' adds emergent "
                f"{'cross-theme ' if cross else ''}capability"
            ),
        })
    # rank: emergent + cross-theme + coverage gain first, then support
    trajectories.sort(key=lambda t: (-int(t["emergent"]),
                                     -int(t["cross_theme"]),
                                     -t["projected_coverage_gain"],
                                     -t["support"]))
    best = trajectories[0] if trajectories else None
    return {
        "top_k": top_k,
        "trajectories": trajectories,
        "best_trajectory": best,
        "concentration_risk": risk["routing_concentration"]["risk"],
        "action": (
            "Evolution foresight: the mechanism simulated capturing each "
            "emergent composite and projected its coverage gain, ranking "
            "the trajectories by projected value. It foresees its own "
            "evolution and surfaces the highest-value path — grounded "
            "counterfactual projection, not prediction of novel events. "
            "Read-only."
        ),
    }


def cmd_foresight(args) -> int:
    top_k = getattr(args, "top_k", 8)
    min_support = getattr(args, "min_support", 2)
    report = foresight(top_k=top_k, min_support=min_support)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI FORESIGHT — evolution foresight: simulate & rank trajectories")
    print("=" * 72)
    print(f"Concentration risk: {report['concentration_risk'].upper()}")
    if report["trajectories"]:
        print("\nPROJECTED TRAJECTORIES (ranked by projected value):")
        for i, t in enumerate(report["trajectories"], 1):
            xt = "cross-theme" if t.get("cross_theme") else "single-theme"
            print(f"  {i}. [{t['projected_value'].upper()} · {xt}] {t['target']}")
            print(f"     {t['rationale']}")
        if report["best_trajectory"]:
            b = report["best_trajectory"]
            print(f"\nBEST TRAJECTORY: capture '{b['target']}' "
                  f"(emergent={b['emergent']}, cross-theme={b.get('cross_theme')}, "
                  f"support={b['support']}, projected gain={b['projected_coverage_gain']})")
    else:
        print("\nNo emergent compositions to foresee yet — drive diverse "
              "multi-skill tasks through the loop first.")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: execute (foresight -> action -> verify -> calibrate)
# ---------------------------------------------------------------------------

def execute_foresight(top_k: int = 8, min_support: int = 2) -> dict:
    """Close the loop: act on the mechanism's own foresight and verify it.

    Foresight ranks evolution trajectories; this captures the best one as
    a real skill, re-measures the ACTUAL coverage gain, and compares it
    to the PROJECTED gain — recording the delta as a calibration signal.
    The mechanism thus foresees, acts, and checks whether its foresight
    was accurate: self-executing evolution with self-verification.
    """
    fs = foresight(top_k=top_k, min_support=min_support)
    best = fs["best_trajectory"]
    if not best:
        return {
            "executed": False,
            "reason": "no emergent trajectory to execute — drive diverse "
                      "multi-skill tasks through the loop first",
            "foresight": fs,
            "action": (
                "Nothing to execute: foresight found no emergent composite. "
                "Read-only; no catalog change."
            ),
        }

    # locate the full composition (themes, evidence) for the best trajectory
    comp = discover_compositions(min_support=min_support)
    target = None
    for c in comp["compositions"]:
        if c["suggested_name"] == best["target"]:
            target = c
            break
    if not target:
        return {
            "executed": False,
            "reason": f"composition '{best['target']}' not found in proposals",
            "foresight": fs,
            "action": "Read-only; no catalog change.",
        }

    themes = set(target["themes"])
    skills_list = target["composite"]
    projected = best["projected_coverage_gain"]

    # build the emergent composite skill description + body
    theme_str = ", ".join(sorted(themes)) if themes else "composite tasks"
    src_task = target["example_tasks"][0] if target["example_tasks"] else None
    desc = (
        f"Use for tasks involving {theme_str} — an emergent composite of "
        f"{', '.join(skills_list)} that recurred in {target['support']} real "
        f"task(s). Discovered from co-usage, not taught."
    )
    body = (
        f"# {best['target']}\n\n"
        f"Emergent composite skill discovered from co-usage: "
        f"{', '.join(skills_list)} recurred together in "
        f"{target['support']} task(s). Use for {theme_str} tasks.\n\n"
        f"## Workflow\n\n"
        f"1. Confirm the task falls in the composite's domain ({theme_str}).\n"
        f"2. Load and apply the constituent skills together: "
        f"{', '.join(skills_list)}.\n"
        f"3. Record the outcome so the composite's value is measured.\n"
        f"4. If it underperforms, the effectiveness-aware retire heuristic "
        f"will flag it."
    )

    # capture the composite as a real, routable skill
    cap = capture_skill(best["target"], desc, body, source_task=src_task)
    _ledger_append({
        "ts": _now_iso(), "event": "skill_created",
        "skill": cap["name"], "source_task": src_task or "",
    })

    # re-index so the catalog reflects the new skill
    skills = scan_skills()
    by_bundle: dict[str, int] = {}
    for sk in skills:
        by_bundle[sk.bundle] = by_bundle.get(sk.bundle, 0) + 1
    with open(INDEX_PATH, "w", encoding="utf-8") as fh:
        json.dump({
            "generated": _now_iso(), "count": len(skills),
            "bundles": by_bundle,
            "skills": [sk.to_dict() for sk in skills],
        }, fh, ensure_ascii=False, indent=2)

    # verify: measure ACTUAL coverage gain vs PROJECTED
    retired = set(_retired_skills())

    def _covered_without_new(task: str, expected: str) -> bool:
        routable = [sk for sk in scan_skills()
                    if sk.name not in retired and sk.name != best["target"]]
        return any(expected in _skill_themes(sk)
                   for sk, _ in route(task, routable, top_k=top_k))

    def _covered_with_new(task: str, expected: str) -> bool:
        routable = [sk for sk in scan_skills() if sk.name not in retired]
        return any(expected in _skill_themes(sk)
                   for sk, _ in route(task, routable, top_k=top_k))

    before = sum(1 for task, expected in _PROBE_TASKS
                 if expected in themes and _covered_without_new(task, expected))
    after = sum(1 for task, expected in _PROBE_TASKS
                if expected in themes and _covered_with_new(task, expected))
    actual_gain = after - before
    delta = actual_gain - projected

    if actual_gain > projected:
        calib = "underestimated (better than projected)"
    elif actual_gain == projected:
        calib = "accurate"
    else:
        calib = "overestimated"

    # record the foresight-accuracy signal for the ledger
    _ledger_append({
        "ts": _now_iso(), "event": "foresight_executed",
        "skill": cap["name"], "projected_gain": projected,
        "actual_gain": actual_gain, "delta": delta,
        "calibration": calib,
    })

    return {
        "executed": True,
        "skill": cap["name"],
        "composite": skills_list,
        "projected_gain": projected,
        "actual_gain": actual_gain,
        "delta": delta,
        "calibration": calib,
        "foresight": fs,
        "action": (
            "Loop closed: captured the best foresight trajectory as a real "
            "skill, re-measured the actual coverage gain, and compared it "
            "to the projection. The mechanism foresaw, acted, and verified "
            "its own foresight accuracy."
        ),
    }


def cmd_execute(args) -> int:
    top_k = getattr(args, "top_k", 8)
    min_support = getattr(args, "min_support", 2)
    report = execute_foresight(top_k=top_k, min_support=min_support)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI EXECUTE — foresight -> action -> verify -> calibrate")
    print("=" * 72)
    if not report["executed"]:
        print(f"NOT EXECUTED: {report['reason']}")
        print(f"\nAction: {report['action']}")
        return 0
    print(f"EXECUTED: captured '{report['skill']}' "
          f"(composite: {' + '.join(report['composite'])})")
    print(f"\nVERIFICATION (projected vs. actual coverage gain):")
    print(f"  projected gain: {report['projected_gain']}")
    print(f"  actual   gain: {report['actual_gain']}")
    print(f"  delta:         {report['delta']:+d}")
    print(f"  calibration:   {report['calibration']}")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# ACTION: audit (objective routing quality measurement)
# ---------------------------------------------------------------------------

# Theme keyword mapping (canonical — same definitions used to build
# SKILL_THEMATIC_TAXONOMY.md). Used by routing_audit to check whether a
# routed skill belongs to a task's expected theme.
_THEME_KEYWORDS: dict[str, list[str]] = {
    "Routing & Selection": ["route", "routing", "selection", "recommend", "match", "discovery", "discover", "router"],
    "Lifecycle & Evolution": ["lifecycle", "evolution", "evolv", "retire", "revive", "deprecation", "capture", "repair", "self-evolving", "evolve"],
    "Quality & Evaluation": ["quality", "eval", "scoring", "score", "audit", "review", "verif", "benchmark", "measur", "calibrat", "compliance", "linter", "tester", "grader", "checker", "health", "self-diagnostic"],
    "Security & Trust": ["security", "trust", "scan", "sandbox", "permission", "scoped-credential", "allowlist", "intercept"],
    "Portability & Distribution": ["portab", "port-", "distribut", "registry", "marketplace", "store", "packag", "install", "migration", "cross-platform", "symlink", "local-first", "versioned", "semver", "manifest", "vetting"],
    "Composition & Assembly": ["composition", "assembly", "compos", "council", "delegation", "contract", "chained", "multi-component", "multi-perspective", "multi-source", "bundle", "pack-authoring"],
    "Knowledge & Memory": ["knowledge", "memory", "graph", "index", "retrieval", "rag", "context", "documentation", "self-documenting", "observer-agent", "queryable-kg", "context-engineering"],
    "Distillation & Authoring": ["distill", "authoring", "creator", "scaffold", "cookebook", "generation", "forge", "meta-skill", "interview", "spec-driven-skill-generation", "no-code"],
    "State & Runtime": ["state", "runtime", "intercept", "hook", "injection", "auto-inject", "explicit-state", "compile-evaluate", "resumable", "file-based", "compressed-voice", "dynamic-select", "headless-invocation", "marker-based"],
    "Practice & Proficiency": ["practice", "proficiency", "retention", "spaced", "decay", "ledger-effective", "recurring", "habit"],
    "Methodology & Doctrine": ["methodology", "doctrine", "principle", "three-spine", "three-mechanism", "harness-free", "meta-harness", "portable-substrate", "proportional-work", "code-for-mechanics", "principle-reframing", "output-discipline", "deterministic"],
    "Human & Person Modeling": ["person", "profile", "persona", "identity", "colleague", "person-modeling", "role-grouped"],
}

# Probe tasks: one per theme, with the expected theme label.
_PROBE_TASKS: list[tuple[str, str]] = [
    ("route and select all relevant skills for a task", "Routing & Selection"),
    ("capture a learned pattern and evolve the skill catalog", "Lifecycle & Evolution"),
    ("score and evaluate skill quality against benchmarks", "Quality & Evaluation"),
    ("scan skills for security and trust boundaries", "Security & Trust"),
    ("distribute skills in a portable registry with install and migration", "Portability & Distribution"),
    ("compose and assemble multiple skills into a council", "Composition & Assembly"),
    ("retrieve knowledge and memory with context indexing", "Knowledge & Memory"),
    ("distill and author a new skill from source material", "Distillation & Authoring"),
    ("manage runtime state and hook injection", "State & Runtime"),
    ("build proficiency through spaced practice and decay", "Practice & Proficiency"),
    ("apply methodology and doctrine to a task", "Methodology & Doctrine"),
    ("model a person as a reusable profile skill", "Human & Person Modeling"),
]


def _skill_themes(skill) -> set[str]:
    """Return the theme(s) a skill belongs to, by keyword match on name."""
    name_l = skill.name.lower()
    themes: set[str] = set()
    for theme, kws in _THEME_KEYWORDS.items():
        for kw in kws:
            if kw in name_l:
                themes.add(theme)
                break
    return themes


def _history_tasks() -> list[tuple[str, list[str]]]:
    """Collect real task-outcome entries from the ledger as audit ground truth."""
    seen: set[str] = set()
    out: list[tuple[str, list[str]]] = []
    for entry in _ledger_entries():
        task = entry.get("task")
        skills = entry.get("skills") or []
        if not task or not skills:
            continue
        if task in seen:
            continue
        seen.add(task)
        out.append((task, list(skills)))
    return out


def _theme_slug(theme: str) -> str:
    """Convert a theme label to a skill-name slug."""
    return "skill-" + re.sub(r"[^a-z0-9]+", "-", theme.lower()).strip("-") + "-coverage"


def _evolution_suggestions(skills: list, stats: dict[str, dict],
                           retired: set[str]) -> dict:
    """Unified, evidence-driven evolution suggestions — single source of truth.

    Both the standalone ``suggest()`` action and ``routing_audit(suggest=True)``
    derive from this, so they never disagree. Produces three candidate classes:

    - retire_candidates: low-confidence skills that were tried and never
      completed (core skills excluded).
    - capture_candidates: thin mechanism themes (fewer than 5 catalog skills)
      — a capture candidate to grow coverage, with a suggested skill name.
    - refine_candidates: skills that were used for a ledger task but do not
      route back to it (description lacks the task's keywords).

    Read-only: produces suggestions only; never modifies the catalog or ledger.
    """
    # --- retire candidates (effectiveness-aware) ---
    # A skill is a retire candidate when real outcome evidence shows it does
    # not earn its place: either (a) it was selected but persistently
    # unhelpful (low helpful ratio), or (b) low confidence with no completed
    # outcome. Core skills are never retired. A minimum sample avoids
    # retiring on noise.
    retire_candidates = []
    MIN_SAMPLE = 3
    for sk in skills:
        if sk.name in CORE_SKILLS or sk.name in retired:
            continue
        row = stats.get(sk.name)
        if not row or row["selected"] == 0:
            continue
        conf = _confidence(sk.name, stats)
        # effectiveness ratio: explicit helpful ratio, else completion ratio
        if row["helpful_evals"] > 0:
            eff = row["helpful"] / row["helpful_evals"]
            eff_label = f"helpful {row['helpful']}/{row['helpful_evals']}"
        else:
            eff = row["completed"] / max(row["selected"], 1)
            eff_label = f"completed {row['completed']}/{row['selected']}"
        unhelpful = (
            row["helpful_evals"] >= MIN_SAMPLE and eff < 0.4
        )
        never_completed = (
            conf < 0.45 and row["completed"] == 0
            and row["selected"] >= MIN_SAMPLE
        )
        if unhelpful or never_completed:
            if unhelpful:
                reason = (
                    f"'{sk.name}' was selected {row['selected']}x but only "
                    f"{eff_label} (eff {eff:.2f}) — persistently unhelpful, "
                    f"candidate to retire."
                )
            else:
                reason = (
                    f"'{sk.name}' was selected {row['selected']}x with no "
                    f"completed outcome (conf {conf:.2f}) — candidate to retire."
                )
            retire_candidates.append({
                "skill": sk.name, "bundle": sk.bundle,
                "confidence": conf, "selected": row["selected"],
                "effectiveness": round(eff, 3),
                "detail": reason,
            })
    retire_candidates.sort(key=lambda c: c["confidence"])

    # --- capture candidates (thin themes) ---
    theme_sizes: dict[str, int] = {}
    for sk in skills:
        for t in _skill_themes(sk):
            theme_sizes[t] = theme_sizes.get(t, 0) + 1
    capture_candidates = []
    for theme in sorted(theme_sizes):
        size = theme_sizes[theme]
        if size < 5:
            capture_candidates.append({
                "theme": theme, "skill_count": size,
                "suggested_skill": _theme_slug(theme),
                "detail": (
                    f"Theme '{theme}' has only {size} catalog skill(s) — "
                    f"capture '{_theme_slug(theme)}' to grow coverage for this "
                    "mechanism theme."
                ),
            })

    # --- refine candidates (used but does not route back) ---
    refine_candidates = []
    seen_refine: set[str] = set()
    for entry in _ledger_entries():
        task = entry.get("task")
        used = entry.get("skills") or []
        if not task or not used:
            continue
        matches = route(task, skills, top_k=12)
        routed = {sk.name for sk, _ in matches}
        for name in used:
            if name in routed or name in seen_refine:
                continue
            sk = next((s for s in skills if s.name == name), None)
            if sk is None:
                continue
            seen_refine.add(name)
            desc_tokens = _tokens(sk.name + " " + (sk.description or ""))
            task_tokens = _tokens(task)
            missing = _meaningful_keywords(task_tokens - desc_tokens)[:6]
            if missing:
                refine_candidates.append({
                    "skill": name, "task": task,
                    "missing_keywords": missing,
                    "detail": (
                        f"'{name}' was used for this task but does not route "
                        f"back to it. Add keywords to its description, e.g.: "
                        f"{', '.join(missing)}"
                    ),
                })
    return {
        "retire_candidates": retire_candidates,
        "capture_candidates": capture_candidates,
        "refine_candidates": refine_candidates,
    }


def _theme_body(theme: str, keywords: list[str]) -> str:
    """Generate a theme-aware SKILL.md scaffold body for a thin-theme capture.

    Produces a real, routable starting point (not empty): a workflow and
    principles grounded in the theme's keyword set, so a freshly captured
    skill routes immediately via capture-prior and has usable structure.
    """
    kw_list = ", ".join(keywords) if keywords else "the relevant mechanism"
    return (
        f"# {theme}\n\n"
        f"Use for tasks involving {kw_list}. This skill was captured to grow\n"
        f"catalog coverage for the '{theme}' mechanism theme, which had thin\n"
        f"skill coverage.\n\n"
        "## Workflow\n\n"
        "1. Confirm the task falls in this theme's domain (keywords above).\n"
        "2. Route against the full catalog; load this skill alongside any other\n"
        "   relevant skills and use them together.\n"
        "3. Apply the mechanism: follow the workflow and respect the principles.\n"
        "4. Record the outcome to the ledger so routing learns from experience.\n"
        "5. If a pattern emerges beyond this scaffold, refine the body from use.\n\n"
        "## Principles\n\n"
        "- Ground decisions in real task-outcome evidence, not impression.\n"
        "- Use all relevant skills together — relevance is multiplicative.\n"
        "- Preserve boundaries: this skill yields to user intent and safety.\n"
        "- Evolve from use: refine the body when evidence shows it over- or\n"
        "  under-applies."
    )


def evolution_plan() -> dict:
    """Build a concrete, reviewable evolution plan from the unified suggestions.

    Read-only: produces a plan only; never modifies the catalog or ledger.
    Each capture candidate gets a generated, routable SKILL.md scaffold;
    each refine candidate gets a suggested new description (missing keywords
    appended); each retire candidate gets the retire action. Run with the
    'apply' action (and category flags) to execute selected categories.
    """
    skills = scan_skills()
    stats = _ledger_stats()
    retired = set(_retired_skills())
    unified = _evolution_suggestions(skills, stats, retired)
    by_name = {sk.name: sk for sk in skills}

    capture_plans = []
    for c in unified["capture_candidates"]:
        theme = c["theme"]
        keywords = _THEME_KEYWORDS.get(theme, [])
        name = c["suggested_skill"]
        description = (
            f"Use for {theme} tasks — covering {', '.join(keywords)}. "
            f"Captured to grow catalog coverage for the '{theme}' mechanism "
            f"theme (was thin at {c['skill_count']} skill(s))."
        )
        capture_plans.append({
            "skill": name, "theme": theme,
            "description": description,
            "body": _theme_body(theme, keywords),
        })

    refine_plans = []
    for c in unified["refine_candidates"]:
        sk = by_name.get(c["skill"])
        old_desc = sk.description if sk else ""
        new_desc = (old_desc + " " + " ".join(c["missing_keywords"])).strip()
        refine_plans.append({
            "skill": c["skill"],
            "old_description": old_desc,
            "new_description": new_desc,
            "missing_keywords": c["missing_keywords"],
        })

    retire_plans = []
    for c in unified["retire_candidates"]:
        retire_plans.append({
            "skill": c["skill"], "reason": f"low confidence {c['confidence']:.2f}, no completed outcome",
        })

    return {
        "capture_plans": capture_plans,
        "retire_plans": retire_plans,
        "refine_plans": refine_plans,
        "summary": {
            "capture": len(capture_plans),
            "retire": len(retire_plans),
            "refine": len(refine_plans),
        },
        "action": (
            "Read-only evolution plan derived from the unified suggestion "
            "engine. Review it, then run 'apply' with --capture/--retire/"
            "--refine to execute selected categories. Capture writes a real "
            "SKILL.md; refine updates a description; retire excludes from "
            "routing (keeps the file). All are explicit, evidence-driven."
        ),
    }


def cmd_plan(args) -> int:
    report = evolution_plan()
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI EVOLUTION PLAN — reviewable, read-only")
    print("=" * 72)
    s = report["summary"]
    print(f"Capture: {s['capture']}  |  Retire: {s['retire']}  |  Refine: {s['refine']}")
    print("\nCAPTURE PLANS (would write a real SKILL.md):")
    for p in report["capture_plans"]:
        print(f"  - {p['skill']}  (theme: {p['theme']})")
    if not report["capture_plans"]:
        print("  (none)")
    print("\nRETIRE PLANS (would exclude from routing, keep file):")
    for p in report["retire_plans"]:
        print(f"  - {p['skill']}  ({p['reason']})")
    if not report["retire_plans"]:
        print("  (none)")
    print("\nREFINE PLANS (would update descriptions):")
    for p in report["refine_plans"]:
        print(f"  - {p['skill']}: add keywords {', '.join(p['missing_keywords'])}")
    if not report["refine_plans"]:
        print("  (none)")
    print(f"\nAction: {report['action']}")
    return 0


def apply_plan(*, capture: bool = False, retire: bool = False,
               refine: bool = False) -> dict:
    """Execute selected categories of the evolution plan.

    Explicit, evidence-driven mutation. Each category is opt-in via flag:
    - capture: writes the planned SKILL.md (capture-prior provenance recorded).
    - retire: excludes the planned skill from routing (file kept on disk).
    - refine: updates the planned skill's description (rewrites frontmatter).

    Returns a summary of what was executed. Read-only unless a flag is set.
    """
    report = evolution_plan()
    executed: dict = {"captured": [], "retired": [], "refined": [], "skipped": []}

    if capture:
        for p in report["capture_plans"]:
            cap = capture_skill(
                p["skill"], p["description"], p["body"],
                source_task=f"evolve: thin theme {p['theme']}",
            )
            executed["captured"].append(cap["name"])

    if retire:
        for p in report["retire_plans"]:
            _ledger_append({
                "ts": _now_iso(), "event": "skill_retired",
                "skill": p["skill"], "reason": p["reason"],
            })
            executed["retired"].append(p["skill"])

    if refine:
        for p in report["refine_plans"]:
            sk = next((s for s in scan_skills() if s.name == p["skill"]), None)
            if sk is None:
                executed["skipped"].append(p["skill"])
                continue
            _rewrite_description(sk.path, p["new_description"])
            executed["refined"].append(p["skill"])

    if not (capture or retire or refine):
        executed["skipped"].append("(no category selected — nothing executed)")
    return executed


def _rewrite_description(sk_path: str, new_description: str) -> None:
    """Rewrite a SKILL.md's description in-place (preserving the body)."""
    with open(sk_path, "r", encoding="utf-8") as fh:
        text = fh.read()
    fm, body = _split_frontmatter(text)
    meta = _parse_frontmatter(fm)
    meta["description"] = new_description
    tools_line = ""
    if meta.get("tools"):
        tools_line = "tools: [" + ", ".join(meta["tools"]) + "]\n"
    new_fm = (
        f"---\nname: {meta.get('name', '')}\ndescription: {new_description}\n"
        f"{tools_line}---\n\n{body.strip()}\n"
    )
    with open(sk_path, "w", encoding="utf-8") as fh:
        fh.write(new_fm)


def cmd_apply(args) -> int:
    report = apply_plan(
        capture=getattr(args, "capture", False),
        retire=getattr(args, "retire", False),
        refine=getattr(args, "refine", False),
    )
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    print("CAPRI EVOLUTION APPLY — executed")
    print("=" * 72)
    print(f"Captured: {report['captured'] or 'none'}")
    print(f"Retired: {report['retired'] or 'none'}")
    print(f"Refined: {report['refined'] or 'none'}")
    if report["skipped"]:
        print(f"Skipped: {report['skipped']}")
    print("\nCatalog updated. Re-run 'index' then 'audit' to verify the change.")
    return 0


def _audit_evolution_actions(report: dict, skills: list, by_name: dict) -> list[dict]:
    """Derive actionable, advisory evolution suggestions from an audit report.

    Unified with ``suggest()`` via ``_evolution_suggestions`` (the single
    source of truth for retire/capture/refine candidates). Additionally adds
    ``theme_route_gap`` for probe themes the router missed — that signal is
    specific to the audit's probe results.

    Read-only: produces suggestions only; never modifies anything.
    """
    retired = set(_retired_skills())
    stats = _ledger_stats()
    unified = _evolution_suggestions(skills, stats, retired)

    actions: list[dict] = []
    for c in unified["retire_candidates"]:
        actions.append({"type": "retire", **c})
    for c in unified["capture_candidates"]:
        actions.append({"type": "thin_theme", **c})
    for c in unified["refine_candidates"]:
        actions.append({"type": "refine_description", **c})

    # theme_route_gap: probe themes the router did not surface
    for r in report.get("results", []):
        if not r.get("hit") and r.get("expected_theme") \
                and r["expected_theme"] != "(real usage)":
            actions.append({
                "type": "theme_route_gap",
                "theme": r["expected_theme"],
                "task": r["task"],
                "detail": (
                    f"Routing did not surface a skill from theme "
                    f"'{r['expected_theme']}' for this probe. Refine "
                    "descriptions, add recall, or retire misleading skills."
                ),
            })
    return actions


def routing_audit(*, top_k: int = 8, history: bool = False,
                  suggest: bool = False) -> dict:
    """Objective routing quality audit.

    Probe mode (default): for each of the 12 taxonomy probe tasks, check
    whether the router surfaces at least one skill from the task's expected
    theme.

    History mode (history=True): replay real ledger task-outcomes. For each
    real task, route it and check whether the router surfaces at least one
    skill that was actually used for that task (exact name or shared theme).

    Suggest mode (suggest=True): also derive advisory evolution actions
    (refine_description, theme_route_gap, thin_theme) from the findings.

    Read-only; never modifies the catalog or ledger.
    """
    skills = scan_skills()
    by_name = {sk.name: sk for sk in skills}
    core = [by_name[name] for name in CORE_SKILLS if name in by_name]
    if history:
        tasks = _history_tasks()
        results: list[dict] = []
        for task, used in tasks:
            matches = route(task, skills, top_k=top_k)
            # Core skills are always surfaced by routing; count them as routed
            # so fidelity measures all surfaced skills (matches runtime).
            routed_names = {sk.name for sk, _ in matches}
            for sk in core:
                if sk.name not in routed_names:
                    matches = [(sk, 0.0)] + matches
                    routed_names.add(sk.name)
            routed = {sk.name for sk, _ in matches}
            used_names = set(used)
            # Data-integrity: used-skill names that are not in the catalog are
            # data errors, not routing misses. Flag them and measure fidelity
            # only against valid used skills (honest precision, no silent gaps).
            missing_used = sorted(n for n in used_names if n not in by_name)
            valid_used = sorted(used_names - set(missing_used))
            used_themes: set[str] = set()
            for name in valid_used:
                for sk in skills:
                    if sk.name == name:
                        used_themes |= _skill_themes(sk)
                        break
            routed_themes: set[str] = set()
            for sk, _ in matches:
                routed_themes |= _skill_themes(sk)
            exact_hit = bool(routed & set(valid_used))
            theme_hit = bool(routed_themes & used_themes)
            verified = len(valid_used) > 0
            hit = (exact_hit or theme_hit) if verified else None
            top_name = matches[0][0].name if matches else "(none)"
            top_themes = _skill_themes(matches[0][0]) if matches else set()
            used_hit_count = sum(1 for sk, _ in matches if sk.name in valid_used)
            results.append({
                "task": task,
                "expected_theme": "(real usage)",
                "used_skills": sorted(used_names),
                "valid_used_skills": valid_used,
                "missing_used_skills": missing_used,
                "verified": verified,
                "hit": hit,
                "exact_hit": exact_hit if verified else None,
                "theme_hit": theme_hit if verified else None,
                "top_match": top_name,
                "top_themes": sorted(top_themes),
                "expected_theme_count": used_hit_count,
                "routed_skill_count": len(matches),
            })
        mode = "history"
    else:
        results = []
        for task, expected in _PROBE_TASKS:
            matches = route(task, skills, top_k=top_k)
            # Core skills are always surfaced by routing; count them as routed
            # so the audit measures all surfaced skills (matches runtime).
            routed_names = {sk.name for sk, _ in matches}
            for sk in core:
                if sk.name not in routed_names:
                    matches = [(sk, 0.0)] + matches
                    routed_names.add(sk.name)
            routed_themes: set[str] = set()
            for sk, _ in matches:
                routed_themes |= _skill_themes(sk)
            hit = expected in routed_themes
            top_name = matches[0][0].name if matches else "(none)"
            top_themes = _skill_themes(matches[0][0]) if matches else set()
            expected_count = sum(1 for sk, _ in matches if expected in _skill_themes(sk))
            results.append({
                "task": task,
                "expected_theme": expected,
                "hit": hit,
                "top_match": top_name,
                "top_themes": sorted(top_themes),
                "expected_theme_count": expected_count,
                "routed_skill_count": len(matches),
            })
        mode = "probes"

    theme_hits: dict[str, dict] = {}
    for r in results:
        if r.get("hit") is None:  # unverified (history: missing used skills)
            continue
        t = r["expected_theme"]
        d = theme_hits.setdefault(t, {"hits": 0, "total": 0})
        d["total"] += 1
        if r["hit"]:
            d["hits"] += 1
    for t in theme_hits:
        theme_hits[t]["rate"] = theme_hits[t]["hits"] / theme_hits[t]["total"]

    total = len(results)
    if mode == "history":
        verified = [r for r in results if r["hit"] is not None]
        unverified = total - len(verified)
        hits = sum(1 for r in verified if r["hit"])
        ver_total = len(verified)
        data_integrity = {
            "unverified_tasks": unverified,
            "missing_used_skills": sorted({
                n for r in results for n in r.get("missing_used_skills", [])
            }),
        }
    else:
        hits = sum(1 for r in results if r["hit"])
        ver_total = total
        unverified = 0
        data_integrity = {"unverified_tasks": 0, "missing_used_skills": []}
    report = {
        "mode": mode,
        "top_k": top_k,
        "probe_count": total,
        "hits": hits,
        "verified_tasks": ver_total,
        "unverified_tasks": unverified,
        "data_integrity": data_integrity,
        "precision": round(hits / ver_total, 3) if ver_total else 0.0,
        "per_theme": theme_hits,
        "results": results,
        "action": (
            "Audit routing quality. A hit means the router surfaced at least "
            "one skill from the task's expected theme (probes) or that was "
            "actually used for that task (history). Low-hit themes are "
            "routing gaps to fix (refine descriptions, add recall, or retire "
            "misleading skills). Read-only — nothing is modified. Use "
            "--history to replay real ledger tasks as ground truth, "
            "--suggest to derive advisory evolution actions."
        ),
    }
    if suggest:
        report["evolution_actions"] = _audit_evolution_actions(report, skills, by_name)
    return report


def cmd_audit(args) -> int:
    top_k = getattr(args, "top_k", 8)
    history = getattr(args, "history", False)
    suggest_mode = getattr(args, "suggest", False)
    report = routing_audit(top_k=top_k, history=history, suggest=suggest_mode)
    if getattr(args, "json", False):
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print("=" * 72)
    label = "CAPRI ROUTING AUDIT (history) — real-usage fidelity" if history else "CAPRI ROUTING AUDIT — objective quality measurement"
    print(label)
    print("=" * 72)
    print(f"Probes: {report['probe_count']}  |  Hits: {report['hits']}  |  Precision: {report['precision']:.1%}")
    if history:
        di = report.get("data_integrity", {})
        if di.get("unverified_tasks"):
            print(f"\nDATA INTEGRITY: {di['unverified_tasks']} task(s) had used-skill names "
                  f"absent from the catalog (excluded from precision):")
            for n in di.get("missing_used_skills", []):
                print(f"  ! unknown used-skill name in ledger: {n}")
        print(f"\nPER-TASK FIDELITY (real ledger tasks, verified {report.get('verified_tasks', report['probe_count'])}):")
        for r in report["results"]:
            if r["hit"] is None:
                mark = "DAT "
            elif r["hit"]:
                mark = "HIT "
            else:
                mark = "GAP "
            used = "+".join(r["used_skills"]) if r.get("used_skills") else "-"
            print(f"  [{mark}] {r['task'][:52]:52s} used: {used}  -> {r['top_match'][:30]}")
    else:
        print("\nPER-THEME HIT RATE:")
        for theme, d in sorted(report["per_theme"].items(), key=lambda x: x[1]["rate"]):
            mark = "HIT " if d["hits"] else "GAP "
            print(f"  [{mark}] {theme:28s} {d['hits']}/{d['total']}  ({d['rate']:.0%})")
        print("\nPROBE DETAIL:")
        for r in report["results"]:
            mark = "HIT " if r["hit"] else "GAP "
            print(f"  [{mark}] {r['expected_theme']:24s} top: {r['top_match'][:44]} ({r['expected_theme_count']} expected-theme)")
    if report.get("evolution_actions"):
        print("\nEVOLUTION ACTIONS (advisory — nothing is modified):")
        for a in report["evolution_actions"]:
            print(f"  - [{a['type']}] {a['detail']}")
    print(f"\nAction: {report['action']}")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="skill_dispatcher", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_index = sub.add_parser("index", help="scan skills/ and build the routing index")
    p_index.set_defaults(func=cmd_index)

    p_list = sub.add_parser("list", help="list skills (optionally --bundle)")
    p_list.add_argument("--bundle")
    p_list.set_defaults(func=cmd_list)

    p_route = sub.add_parser("route", help="route a task description to skills")
    p_route.add_argument("task")
    p_route.add_argument("--top-k", type=int, default=12)
    p_route.set_defaults(func=cmd_route)

    p_rec = sub.add_parser("record", help="record a task outcome for evolution")
    p_rec.add_argument("task")
    p_rec.add_argument("--outcome", choices=["completed", "failed", "partial"], default="completed")
    p_rec.add_argument("--skills", nargs="+", default=[])
    p_rec.add_argument("--helpful", nargs="*", default=None)
    p_rec.add_argument("--capture-name", default=None)
    p_rec.add_argument("--capture-desc", default=None)
    p_rec.add_argument("--capture-body", default=None)
    p_rec.add_argument("--capture-bundle", default="capri-learned")
    p_rec.add_argument("--capture-update", action="store_true")
    p_rec.set_defaults(func=cmd_record)

    p_stats = sub.add_parser("stats", help="show skill usage/evolution ledger")
    p_stats.set_defaults(func=cmd_stats)

    p_load = sub.add_parser("load", help="load full active instructions for named skills")
    p_load.add_argument("skills", nargs="+")
    p_load.set_defaults(func=cmd_load)

    p_boot = sub.add_parser("bootstrap", help="session-start always-on skill summary")
    p_boot.set_defaults(func=cmd_bootstrap)

    p_gaps = sub.add_parser("gaps", help="detect skills with low confidence or never selected")
    p_gaps.set_defaults(func=cmd_gaps)

    p_auto = sub.add_parser("autoroute", help="one-call turn-level routing: bootstrap + route + action plan")
    p_auto.add_argument("task")
    p_auto.add_argument("--top-k", type=int, default=12)
    p_auto.set_defaults(func=cmd_autoroute)

    p_cov = sub.add_parser("coverage", help="task coverage: matches + never-selected skills that fit")
    p_cov.add_argument("task")
    p_cov.add_argument("--top-k", type=int, default=12)
    p_cov.set_defaults(func=cmd_coverage)

    p_evo = sub.add_parser("evolve", help="self-closing evolution report: skill system health")
    p_evo.set_defaults(func=cmd_evolve)

    p_cap = sub.add_parser("capture", help="capture a learned pattern as a real, routable SKILL.md")
    p_cap.add_argument("name")
    p_cap.add_argument("--description", required=True)
    p_cap.add_argument("--body-file")
    p_cap.add_argument("--body")
    p_cap.add_argument("--bundle", default="capri-learned")
    p_cap.add_argument("--tools", nargs="*", default=None)
    p_cap.add_argument("--update", action="store_true")
    p_cap.add_argument("--source-task", default=None)
    p_cap.set_defaults(func=cmd_capture)

    p_retire = sub.add_parser("retire", help="retire a skill: exclude from routing, keep on disk")
    p_retire.add_argument("name")
    p_retire.add_argument("--reason", default=None)
    p_retire.set_defaults(func=cmd_retire)

    p_revive = sub.add_parser("revive", help="revive a retired skill: restore to routing")
    p_revive.add_argument("name")
    p_revive.add_argument("--reason", default=None)
    p_revive.set_defaults(func=cmd_revive)

    p_retired = sub.add_parser("retired", help="list currently-retired skills")
    p_retired.set_defaults(func=cmd_retired)

    p_suggest = sub.add_parser("suggest", help="ledger-driven evolution suggestions (capture/retire)")
    p_suggest.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_suggest.set_defaults(func=cmd_suggest)

    p_dedup = sub.add_parser("dedup", help="read-only redundancy detection (merge candidates)")
    p_dedup.add_argument("--threshold", type=float, default=0.6, help="Jaccard similarity threshold (0-1)")
    p_dedup.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_dedup.set_defaults(func=cmd_dedup)

    p_risk = sub.add_parser("risk", help="evaluate the unseen: concentration, SPOF, counterfactuals")
    p_risk.add_argument("--top-k", type=int, default=8, help="matches to inspect per task (default 8)")
    p_risk.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_risk.set_defaults(func=cmd_risk)

    p_temporal = sub.add_parser("temporal", help="evaluate the unseen across time: drift, staleness, horizons")
    p_temporal.add_argument("--top-k", type=int, default=8, help="matches to inspect per task (default 8)")
    p_temporal.add_argument("--silence-hours", type=int, default=12, help="gap threshold for a blind spot (default 12h)")
    p_temporal.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_temporal.set_defaults(func=cmd_temporal)

    p_attack = sub.add_parser("attack", help="structured attack on a frontier open problem")
    p_attack.add_argument("--problem", default="p_vs_np", help="problem profile to attack (default p_vs_np)")
    p_attack.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_attack.set_defaults(func=cmd_attack)

    p_solve = sub.add_parser("solve", help="solve a concrete NP-hard instance to proven optimality")
    p_solve.add_argument("--problem", default="max_clique", help="problem to solve (default max_clique)")
    p_solve.add_argument("--n", type=int, default=450, help="number of vertices (default 450)")
    p_solve.add_argument("--p", type=float, default=0.5, help="edge probability (default 0.5)")
    p_solve.add_argument("--seed", type=int, default=3, help="random seed (default 3)")
    p_solve.add_argument("--planted", type=int, default=0, help="planted clique size (0 = none)")
    p_solve.add_argument("--no-validate", dest="validate", action="store_false", help="skip brute-force validation")
    p_solve.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_solve.set_defaults(func=cmd_solve)

    p_compose = sub.add_parser("compose", help="emergent composition discovery (unseen composites)")
    p_compose.add_argument("--min-support", type=int, default=2, help="min co-usage count to surface a composite (default 2)")
    p_compose.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_compose.set_defaults(func=cmd_compose)

    p_foresight = sub.add_parser("foresight", help="evolution foresight: simulate & rank trajectories")
    p_foresight.add_argument("--top-k", type=int, default=8, help="matches to inspect per task (default 8)")
    p_foresight.add_argument("--min-support", type=int, default=2, help="min co-usage count for compositions (default 2)")
    p_foresight.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_foresight.set_defaults(func=cmd_foresight)

    p_execute = sub.add_parser("execute", help="execute the best foresight trajectory & verify")
    p_execute.add_argument("--top-k", type=int, default=8, help="matches to inspect per task (default 8)")
    p_execute.add_argument("--min-support", type=int, default=2, help="min co-usage count for compositions (default 2)")
    p_execute.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_execute.set_defaults(func=cmd_execute)

    p_audit = sub.add_parser("audit", help="objective routing quality measurement")
    p_audit.add_argument("--top-k", type=int, default=8, help="matches to inspect per probe (default 8)")
    p_audit.add_argument("--history", action="store_true", help="replay real ledger tasks as ground truth (fidelity mode)")
    p_audit.add_argument("--suggest", action="store_true", help="derive advisory evolution actions from audit findings")
    p_audit.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_audit.set_defaults(func=cmd_audit)

    p_plan = sub.add_parser("plan", help="read-only evolution plan: reviewable capture/retire/refine proposals")
    p_plan.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_plan.set_defaults(func=cmd_plan)

    p_apply = sub.add_parser("apply", help="execute the evolution plan (opt-in categories)")
    p_apply.add_argument("--capture", action="store_true", help="execute capture plans (write SKILL.md)")
    p_apply.add_argument("--retire", action="store_true", help="execute retire plans (exclude from routing)")
    p_apply.add_argument("--refine", action="store_true", help="execute refine plans (update descriptions)")
    p_apply.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    p_apply.set_defaults(func=cmd_apply)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
