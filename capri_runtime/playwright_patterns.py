"""Playwright patterns core (S781).

Deterministic, stdlib-only model of Microsoft's Playwright browser
automation tooling — both the **MCP server** and the **CLI + SKILLS**
interface. Playwright drives the browser through **structured
accessibility snapshots** (not pixel-based screenshots), giving
**deterministic tool application**. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, review,
and executable distillation** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(text)`` -> documented
  anti-patterns (snapshot_bypassed, screenshot_driven, interface_mismatch,
  host_unrestricted, origin_as_boundary, skill_uninstalled);
* ``interface_decision(agent_kind)`` -> MCP vs CLI interface;
* ``action_decision(action)`` -> the Playwright browser action;
* ``snapshot_decision(use_snapshot)`` -> the accessibility-snapshot
  decision;
* ``host_allow_decision(host, allowed_hosts)`` -> the host allowlist
  decision;
* ``origin_boundary_decision(origin, allowed, blocked)`` -> the origin
  decision;
* ``skill_decision(agent, install)`` -> the skill-install decision;
* ``PlaywrightReview`` / ``review_playwright_code(text)`` -> a
  deterministic review; ``format_review(review)`` renders it.

Grounded in the preserved source (``skills/playwright/``): README-MCP,
README-CLI, cli.js. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_INTERFACE", "AREA_ACTIONS", "AREA_SNAPSHOTS", "AREA_HOSTS",
    "AREA_ORIGINS", "AREA_SKILLS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "ACTIONS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "interface_decision", "action_decision", "snapshot_decision",
    "host_allow_decision", "origin_boundary_decision", "skill_decision",
    "headless_decision", "isolation_decision", "permission_decision",
    "file_access_decision", "timeout_decision", "storage_decision",
    "cli_output_decision", "skill_check_decision", "update_check_decision",
    "interface_mode_decision", "skill_install_decision", "install_target_decision",
    "PlaywrightReview", "review_playwright_code", "format_review",
    "update_gate_decision",
    "json_output_decision",
    "parse_failure_decision",
    "mcp_vs_cli_decision",
    "browser_install_decision",
    "mcp_config_decision",
]

AREA_INTERFACE = "interface"
AREA_ACTIONS = "actions"
AREA_SNAPSHOTS = "snapshots"
AREA_HOSTS = "hosts"
AREA_ORIGINS = "origins"
AREA_SKILLS = "skills"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INTERFACE: "Interface: choosing MCP (persistent, rich introspection) vs CLI+SKILLS (token-efficient) for the agent",
    AREA_ACTIONS: "Actions: the browser actions (navigate, click, fill, evaluate, snapshot) Playwright drives",
    AREA_SNAPSHOTS: "Snapshots: the accessibility-tree snapshots that make tool application deterministic",
    AREA_HOSTS: "Hosts: the host allowlist that restricts which hosts the browser may serve",
    AREA_ORIGINS: "Origins: the origin allow/block lists and their non-security-boundary caveat",
    AREA_SKILLS: "Skills: the SKILLs that expose the CLI to coding agents",
}

IDIOMS: Dict[str, str] = {
    AREA_INTERFACE: "Pick MCP for persistent-state, rich-introspection loops and CLI+SKILLS for token-efficient coding agents.",
    AREA_ACTIONS: "Drive the browser with deterministic actions — navigate, click, fill, evaluate — rather than freeform input.",
    AREA_SNAPSHOTS: "Read the page through accessibility snapshots, not screenshots, for deterministic tool application.",
    AREA_HOSTS: "Restrict the browser to an explicit host allowlist so it only serves permitted hosts.",
    AREA_ORIGINS: "Use origin allow/block lists, but do not treat them as a security boundary.",
    AREA_SKILLS: "Install the CLI as SKILLs so a coding agent can invoke concise, purpose-built commands.",
}

_ANTI_DEFS: Dict[str, Dict[str, str]] = {
    "snapshot_bypassed": {
        "description": "Driving the browser from pixels/screenshots instead of accessibility snapshots, losing determinism",
        "affirm": r"driving the browser from screenshots|screenshot-based input|pixel-based input instead of snapshots",
        "guard": r"accessibility snapshot|snapshot-based|structured snapshot",
    },
    "screenshot_driven": {
        "description": "A screenshot-driven workflow that relies on visually-tuned models instead of the accessibility tree",
        "affirm": r"screenshot-driven workflow|relies on screenshots|visually-tuned models instead of the tree",
        "guard": r"accessibility tree|structured snapshot|deterministic tool application",
    },
    "interface_mismatch": {
        "description": "Using MCP for a token-bound coding agent, or CLI for a rich-introspection loop, so the interface mismatches the need",
        "affirm": r"mcp for a token-bound coding agent|cli for a rich-introspection loop|interface mismatched to the need",
        "guard": r"cli for token-efficient coding agent|mcp for persistent introspection|interface matched to the need",
    },
    "host_unrestricted": {
        "description": "A browser with no host allowlist, serving any host",
        "affirm": r"browser with no host allowlist|no host restriction|browser serving any host",
        "guard": r"host allowlist configured|hosts restricted with an allowlist|allowed hosts configured",
    },
    "origin_as_boundary": {
        "description": "Treating the origin allow/block lists as a security boundary, which they are not",
        "affirm": r"treating origins as a security boundary|origins as a security boundary|origin list as a security boundary",
        "guard": r"origins not a security boundary|origins do not serve as a boundary|origin caveat",
    },
    "skill_uninstalled": {
        "description": "A coding agent pointed at the CLI with no SKILLs installed, so it cannot invoke the commands",
        "affirm": r"agent pointed at the cli with no skills|skills not installed|cli without installed skills",
        "guard": r"skills installed|skills installed for the agent|skill install",
    },
}

ANTI_PATTERNS: Dict[str, str] = {k: v["description"] for k, v in _ANTI_DEFS.items()}

ACTIONS = ("navigate", "click", "fill", "evaluate", "snapshot")

_AREA_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    (AREA_SKILLS, ("skill", "skills", "install skills", "skill install", "purpose-built commands")),
    (AREA_ORIGINS, ("origin", "origins", "allowed-origins", "blocked-origins", "origin allow")),
    (AREA_HOSTS, ("host", "hosts", "allowed-hosts", "host allowlist", "host restriction")),
    (AREA_SNAPSHOTS, ("snapshot", "snapshots", "accessibility tree", "accessibility snapshot", "deterministic")),
    (AREA_INTERFACE, ("mcp", " cli ", "cli ", "interface", "token-efficient", "persistent state", "rich introspection")),
    (AREA_ACTIONS, ("navigate", "click", "fill", "evaluate", "action", "browser action")),
]


def _check_anti(defs: Dict[str, str], text: str) -> bool:
    if not re.search(defs["affirm"], text, re.IGNORECASE):
        return False
    return not re.search(defs["guard"], text, re.IGNORECASE)


def classify_pattern_area(concern: str) -> str:
    """Classify a concern into a Playwright pattern area, most-specific first.

    Defaults to ``actions`` — the central browser activity — when no
    keyword matches.
    """
    s = concern.strip().lower()
    for area, keywords in _AREA_KEYWORDS:
        if any(kw in s for kw in keywords):
            return area
    return AREA_ACTIONS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_ACTIONS])


def detect_anti_pattern(text: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, defs in _ANTI_DEFS.items():
        if _check_anti(defs, text):
            hits.append(name)
    return sorted(hits)


# --- executable distillations --------------------------------------------

def interface_decision(agent_kind: str) -> str:
    """Decide the Playwright interface (MCP vs CLI) for an agent kind.

    Mirrors Playwright's MCP vs CLI trade-off: CLI+SKILLS is
    token-efficient and suits coding agents; MCP suits persistent-state,
    rich-introspection loops.

    Args:
        agent_kind: the kind of agent.

    Returns:
        ``"cli"`` or ``"mcp"``.
    """
    k = str(agent_kind or "").strip().lower()
    if "coding" in k or "code" in k or "token" in k or "throughput" in k:
        return {"interface": "cli", "reason": "Decide the Playwright interface (MCP vs CLI) for an agent kind."}
    if "explor" in k or "introspection" in k or "persistent" in k or "autonomous" in k:
        return {"interface": "mcp", "reason": "Decide the Playwright interface (MCP vs CLI) for an agent kind."}
    return {"interface": "cli", "reason": "Decide the Playwright interface (MCP vs CLI) for an agent kind."}


def action_decision(action: str) -> Dict[str, object]:
    """Decide the Playwright browser action.

    Mirrors Playwright's browser actions: navigate, click, fill,
    evaluate, snapshot.

    Args:
        action: the action name.

    Returns:
        A dict: ``{"action", "valid", "reason"}``.
    """
    a = str(action or "").strip().lower()
    if a in ACTIONS:
        return {"action": a, "valid": True,
                "reason": f"deterministic {a} action"}
    return {"action": a, "valid": False,
            "reason": f"unrecognized action {action!r}; use one of {', '.join(ACTIONS)}"}


def snapshot_decision(use_snapshot: bool) -> Dict[str, object]:
    """Decide the accessibility-snapshot decision.

    Mirrors Playwright's use of the accessibility tree over screenshots
    for deterministic tool application.

    Args:
        use_snapshot: whether to use the accessibility snapshot.

    Returns:
        A dict: ``{"deterministic", "reason"}``.
    """
    if use_snapshot:
        return {"deterministic": True,
                "reason": "using the accessibility snapshot for deterministic tool application"}
    return {"deterministic": False,
            "reason": "not using a snapshot; tool application loses determinism"}


def host_allow_decision(host: str, allowed_hosts: List[str]) -> Dict[str, object]:
    """Decide the Playwright host-allow decision.

    Mirrors Playwright MCP's ``--allowed-hosts``: the browser only serves
    hosts in the allowlist.

    Args:
        host: the host to check.
        allowed_hosts: the allowlist (``["*"]`` disables the check).

    Returns:
        A dict: ``{"allowed", "reason"}``.
    """
    if not host:
        return {"allowed": False, "reason": "no host specified; nothing to allow"}
    if "*" in allowed_hosts:
        return {"allowed": True, "reason": "host allowlist disabled (*); any host is allowed"}
    h = host.lower()
    if any(h == a.lower() or h.endswith("." + a.lower()) for a in allowed_hosts):
        return {"allowed": True, "reason": f"host {host!r} is in the allowlist"}
    return {"allowed": False, "reason": f"host {host!r} is not in the allowlist; restrict it"}


def origin_boundary_decision(origin: str, allowed: bool, blocked: bool) -> Dict[str, object]:
    """Decide the Playwright origin decision.

    Mirrors Playwright MCP's origin allow/block lists, which **do not**
    serve as a security boundary and do not affect redirects.

    Args:
        origin: the origin to check.
        allowed: whether the origin is in the allowlist.
        blocked: whether the origin is in the blocklist.

    Returns:
        A dict: ``{"decision", "boundary", "reason"}``.
    """
    if blocked:
        return {"decision": "blocked", "boundary": False,
                "reason": f"origin {origin!r} is blocked (blocklist wins; not a security boundary)"}
    if allowed:
        return {"decision": "allowed", "boundary": False,
                "reason": f"origin {origin!r} is allowed (allowlist; not a security boundary)"}
    return {"decision": "default", "boundary": False,
            "reason": f"origin {origin!r} not listed; allow/block lists do not serve as a security boundary"}


def skill_decision(agent: str, install: bool) -> Dict[str, object]:
    """Decide the Playwright skill-install decision.

    Mirrors Playwright CLI's SKILLs: a coding agent needs the CLI
    exposed as SKILLs to invoke concise, purpose-built commands.

    Args:
        agent: the agent name.
        install: whether the skills are installed.

    Returns:
        A dict: ``{"ready", "reason"}``.
    """
    if not install:
        return {"ready": False,
                "reason": f"no skills installed for {agent!r}; the agent cannot invoke the CLI"}
    return {"ready": True,
            "reason": f"skills installed for {agent!r}; the agent can invoke purpose-built commands"}


def headless_decision(headless: bool) -> Dict[str, object]:
    """Decide the Playwright headless-mode decision.

    Mirrors Playwright MCP's ``--headless``: the browser runs headless
    by default, headed when a visible browser is needed.

    Args:
        headless: whether the browser runs headless.

    Returns:
        A dict: ``{"headless", "reason"}``.
    """
    if headless:
        return {"headless": True,
                "reason": "browser runs headless; no visible window, suited to automation"}
    return {"headless": False,
            "reason": "browser runs headed; a visible window, suited to interactive debugging"}


def isolation_decision(isolated: bool) -> Dict[str, object]:
    """Decide the Playwright browser-isolation decision.

    Mirrors Playwright MCP's ``--isolated``: the browser profile is kept
    in memory and not saved to disk, isolating the session.

    Args:
        isolated: whether the browser profile is isolated.

    Returns:
        A dict: ``{"isolated", "reason"}``.
    """
    if isolated:
        return {"isolated": True,
                "reason": "profile kept in memory; the session is isolated and not persisted"}
    return {"isolated": False,
            "reason": "profile persisted to disk; the session state is reused across runs"}


def permission_decision(granted: bool) -> Dict[str, object]:
    """Decide the Playwright browser-permission decision.

    Mirrors Playwright MCP's ``--grant-permissions``: only explicitly
    granted browser permissions (geolocation, clipboard, etc.) are
    available to the context.

    Args:
        granted: whether permissions are explicitly granted.

    Returns:
        A dict: ``{"granted", "reason"}``.
    """
    if granted:
        return {"granted": True,
                "reason": "permissions explicitly granted; the context can use them"}
    return {"granted": False,
            "reason": "no permissions granted; the context runs with the default denied set"}


def file_access_decision(restricted: bool) -> Dict[str, object]:
    """Decide the Playwright file-access decision.

    Mirrors Playwright MCP's ``--allow-unrestricted-file-access``: by
    default file access is restricted to workspace roots and navigation
    to file:// URLs is blocked.

    Args:
        restricted: whether file access is restricted.

    Returns:
        A dict: ``{"restricted", "reason"}``.
    """
    if restricted:
        return {"restricted": True,
                "reason": "file access restricted to workspace roots; file:// navigation blocked"}
    return {"restricted": False,
            "reason": "file access unrestricted; the context can reach files outside the workspace"}


def timeout_decision(timeout: int, default: int = 30000) -> Dict[str, object]:
    """Decide the Playwright timeout decision.

    Mirrors Playwright MCP's ``--cdp-timeout`` / navigation timeout:
    the timeout bounds how long the browser waits before failing.

    Args:
        timeout: the configured timeout in milliseconds.
        default: the default timeout.

    Returns:
        A dict: ``{"bounded", "timeout", "reason"}``.
    """
    t = timeout if timeout and timeout > 0 else default
    if t <= 0:
        return {"bounded": False, "timeout": t,
                "reason": "no timeout; the browser waits indefinitely"}
    return {"bounded": True, "timeout": t,
            "reason": f"browser waits up to {t}ms before failing; the wait is bounded"}


def storage_decision(storage_state: bool) -> Dict[str, object]:
    """Decide the Playwright storage-state decision.

    Mirrors Playwright MCP's ``--storage-state``: a storage-state file
    is used to seed the session with persisted state for isolated runs.

    Args:
        storage_state: whether a storage-state file is used.

    Returns:
        A dict: ``{"seeded", "reason"}``.
    """
    if storage_state:
        return {"seeded": True,
                "reason": "storage-state file used; the session is seeded with persisted state"}
    return {"seeded": False,
            "reason": "no storage-state file; the session starts with no persisted state"}


def cli_output_decision(json_output: bool) -> Dict[str, object]:
    """Decide the Playwright CLI output decision.

    Mirrors Playwright CLI's ``--json`` flag: the CLI can emit machine-
    readable JSON output instead of human-readable text.

    Args:
        json_output: whether JSON output is enabled.

    Returns:
        A dict: ``{"json", "reason"}``.
    """
    if json_output:
        return {"json": True,
                "reason": "JSON output enabled; the CLI emits machine-readable results"}
    return {"json": False,
            "reason": "JSON output disabled; the CLI emits human-readable text"}


def skill_check_decision(checked: bool) -> Dict[str, object]:
    """Decide the Playwright skill-check decision.

    Mirrors Playwright CLI's checkInstalledSkills: the CLI checks that
    the required skills are installed before running.

    Args:
        checked: whether installed skills are checked.

    Returns:
        A dict: ``{"checked", "reason"}``.
    """
    if checked:
        return {"checked": True,
                "reason": "installed skills checked; the CLI verifies them before running"}
    return {"checked": False,
            "reason": "installed skills not checked; the CLI runs without verifying them"}


def update_check_decision(checked: bool) -> Dict[str, object]:
    """Decide the Playwright update-check decision.

    Mirrors Playwright CLI's checkForUpdates: the CLI checks for
    updates before running the update-related commands.

    Args:
        checked: whether updates are checked.

    Returns:
        A dict: ``{"checked", "reason"}``.
    """
    if checked:
        return {"checked": True,
                "reason": "updates checked; the CLI verifies for a newer version"}
    return {"checked": False,
            "reason": "updates not checked; the CLI runs without checking for updates"}


def interface_mode_decision(mode: str) -> str:
    """Decide the Playwright interface mode.

    Mirrors Playwright's two interfaces: the CLI (token-efficient,
    SKILL-driven) or MCP (persistent state, rich introspection).

    Args:
        mode: the interface mode description.

    Returns:
        ``"cli"`` or ``"mcp"``.
    """
    m = str(mode or "").strip().lower()
    if "mcp" in m:
        return {"interface_mode": "mcp", "reason": "Decide the Playwright interface mode."}
    return {"interface_mode": "cli", "reason": "Decide the Playwright interface mode."}


def skill_install_decision(installed: bool) -> Dict[str, object]:
    """Decide the Playwright skill-install decision.

    Mirrors Playwright CLI's ``install --skills``: the CLI installs the
    locally usable skills for agents such as Claude Code or Copilot.

    Args:
        installed: whether skills are installed.

    Returns:
        A dict: ``{"installed", "reason"}``.
    """
    if installed:
        return {"installed": True,
                "reason": "skills installed; agents can use the locally installed skills"}
    return {"installed": False,
            "reason": "skills not installed; agents have no local skills"}


def install_target_decision(target: str) -> str:
    """Decide the Playwright install-target decision.

    Mirrors Playwright CLI's ``--skills=agents``: skills can be installed
    into the default location or a specific target like ``.agents/skills``.

    Args:
        target: the install target description.

    Returns:
        The lowercased target, or ``default`` if unspecified.
    """
    t = str(target or "").strip().lower()
    return {"install_target": t if t else "default", "reason": "Decide the Playwright install-target decision."}


def update_gate_decision(gated: bool) -> Dict[str, object]:
    """Decide the update_gate_decision decision.

Mirrors Playwright's CLI: the update check is gated to the
workflow-starting commands.

    Args:
        gated: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if gated:
        return {"gated": True,
                "reason": "update check gated to workflow-starting commands"}
    return {"gated": False,
            "reason": "update check skipped for non-workflow commands"}



def json_output_decision(json_mode: bool) -> Dict[str, object]:
    """Decide the json_output_decision decision.

Mirrors Playwright's CLI: the ``--json`` flag emits machine-readable
output.

    Args:
        json_mode: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if json_mode:
        return {"json_mode": True,
                "reason": "--json emits machine-readable output"}
    return {"json_mode": False,
            "reason": "human-readable output emitted"}



def parse_failure_decision(failed: bool) -> Dict[str, object]:
    """Decide the parse_failure_decision decision.

Mirrors Playwright's CLI: a parse failure is reported as an
``isError`` object in json mode.

    Args:
        failed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if failed:
        return {"failed": True,
                "reason": "parse failure reported as isError in json mode"}
    return {"failed": False,
            "reason": "arguments parsed successfully"}


def mcp_vs_cli_decision(interface: str) -> Dict[str, object]:
    """Decide the mcp_vs_cli_decision decision.

Mirrors Playwright's tooling: the MCP server and the CLI are two
interfaces.

    Args:
        interface: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    choices = {
        "mcp": "Playwright MCP server interface",
        "cli": "Playwright CLI interface",
    }
    key = interface.strip().lower()
    return {"interface": key,
            "reason": choices.get(key, "unrecognised interface; CLI default")}



def browser_install_decision(installed: bool) -> Dict[str, object]:
    """Decide the browser_install_decision decision.

Mirrors Playwright's CLI: the install-browser command installs the
browser binaries.

    Args:
        installed: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if installed:
        return {"installed": True,
                "reason": "install-browser command installs the browser binaries"}
    return {"installed": False,
            "reason": "browser not installed; install-browser not run"}



def mcp_config_decision(configured: bool) -> Dict[str, object]:
    """Decide the mcp_config_decision decision.

Mirrors Playwright's MCP: it is configured for a target editor.

    Args:
        configured: the input value.

    Returns:
        A dict: ``{"key", "reason"}``.
    """
    if configured:
        return {"configured": True,
                "reason": "Playwright MCP configured for the target editor"}
    return {"configured": False,
            "reason": "Playwright MCP not configured; manual setup needed"}


# --- review -------------------------------------------------------------

@dataclass(frozen=True)
class PlaywrightReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_playwright_code(text: str) -> PlaywrightReview:
    """Review a Playwright concern or snippet deterministically."""
    area = classify_pattern_area(text)
    anti = tuple(detect_anti_pattern(text))
    return PlaywrightReview(area=area, anti_patterns=anti, idiom=select_idiom(area))


def format_review(review: PlaywrightReview) -> str:
    """Render a PlaywrightReview as a short deterministic report."""
    lines = [f"Playwright review — area: {review.area}"]
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
