"""Windows desktop E2E testing core (S367).

Deterministic, stdlib-only model of ECC's windows-desktop-e2e skill: end-to-end
testing for Windows native desktop apps (WPF, WinForms, Win32/MFC, Qt) using
pywinauto and Windows UI Automation. The skill ships code examples and guidance;
the adoptable deterministic core is the **modeling and decision machinery**:

* ``UIA_QUALITY`` / ``classify_framework`` - the per-framework UIA quality table
  (AutomationId support, reliability rating, notes);
* ``LOCATOR_PRIORITY`` / ``recommend_locator`` - the locator strategy
  (AutomationId > Name > ClassName+index > XPath);
* ``evaluate_testability`` - check that interactive controls carry a stable
  AutomationId before writing tests;
* ``FLAKY_CAUSES`` - the common flakiness cause -> fix table;
* ``ISOLATION_TIERS`` / ``select_isolation_tier`` - the three isolation tiers;
* ``TestCase`` / ``TestStep`` / ``plan_test_case`` - deterministic test-case
  planning with smoke/flaky markers;
* ``TraceRecord`` / ``make_trace_record`` - per-step trace with PII redaction;
* ``format_plan`` - render the test plan.

The pywinauto/UIA execution is external; the modeling and decisions are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

__all__ = [
    "UIA_QUALITY",
    "LOCATOR_PRIORITY",
    "FLAKY_CAUSES",
    "ISOLATION_TIERS",
    "FrameworkQuality",
    "classify_framework",
    "recommend_locator",
    "evaluate_testability",
    "TestabilityReport",
    "TestCase",
    "TestStep",
    "plan_test_case",
    "TraceRecord",
    "make_trace_record",
    "format_plan",
]


@dataclass(frozen=True)
class FrameworkQuality:
    """One framework's UI Automation quality profile."""

    framework: str
    automation_id_support: int  # 0-5
    reliability: str  # Excellent / Good / Fair
    notes: str


# Per-framework UIA quality table (from the skill's Core Concepts).
UIA_QUALITY: Dict[str, FrameworkQuality] = {
    "wpf": FrameworkQuality("WPF", 5, "Excellent", "x:Name maps directly to AutomationId"),
    "winforms": FrameworkQuality("WinForms", 4, "Good", "AccessibleName = AutomationId"),
    "uwp": FrameworkQuality("UWP / WinUI 3", 5, "Excellent", "Full Microsoft support"),
    "winui3": FrameworkQuality("UWP / WinUI 3", 5, "Excellent", "Full Microsoft support"),
    "qt6": FrameworkQuality("Qt 6.x", 5, "Excellent", "Accessibility enabled by default; class names Qt6*"),
    "qt5.15": FrameworkQuality("Qt 5.15+", 4, "Good", "Improved Accessibility module"),
    "qt5": FrameworkQuality("Qt 5.7-5.14", 3, "Fair", "Needs QT_ACCESSIBILITY=1; objectName manual"),
    "win32": FrameworkQuality("Win32 / MFC", 3, "Fair", "Control IDs accessible; text matching common"),
    "mfc": FrameworkQuality("Win32 / MFC", 3, "Fair", "Control IDs accessible; text matching common"),
}

# Locator strategy priority (most stable first).
LOCATOR_PRIORITY: Tuple[str, ...] = ("AutomationId", "Name", "ClassName+index", "XPath")

# Common flakiness cause -> fix table.
FLAKY_CAUSES: Dict[str, str] = {
    "control_not_ready": "Replace time.sleep with wait_visible",
    "window_not_focused": "Add win.set_focus() before interactions",
    "animation_in_progress": "wait_until(lambda: not loading_indicator.exists())",
    "dialog_timing": "wait_window(title, timeout=15)",
    "ci_display_not_ready": "Set DISPLAY or use virtual desktop in CI",
    "set_edit_text_notimplemented": "UIA ValuePattern missing - type_text falls back to keyboard.send_keys",
    "wait_visible_timeout": "Window minimised/off-screen - call win.restore() + win.set_focus() before waiting",
}

# Three isolation tiers (lightest that satisfies the need).
ISOLATION_TIERS: Dict[str, str] = {
    "tier1": "Filesystem isolation (default, always use) - per-test APPDATA/LOCALAPPDATA/TEMP",
    "tier2": "Process isolation - fresh process per test",
    "tier3": "Full sandbox - dedicated VM/container",
}


def classify_framework(name: str) -> Optional[FrameworkQuality]:
    """Normalize a framework name to its UIA quality record.

    Matches case-insensitively and tolerates common aliases (e.g. "WPF",
    "winui", "qt6", "qt 6"). Returns None for unrecognized frameworks.
    """
    key = name.strip().lower().replace(" ", "").replace("-", "").replace("_", "")
    # Direct lookup.
    for k, q in UIA_QUALITY.items():
        if key == k.lower().replace(" ", "").replace("-", "").replace("_", ""):
            return q
    # Alias handling.
    if key in ("winui", "winui3", "uwp"):
        return UIA_QUALITY["uwp"]
    if key in ("qt6", "qt6.x", "qt60"):
        return UIA_QUALITY["qt6"]
    if key in ("qt", "qt5", "qt5.7", "qt57"):
        return UIA_QUALITY["qt5"]
    if key in ("qt5.15", "qt515", "qt5.15+"):
        return UIA_QUALITY["qt5.15"]
    if key in ("win32", "mfc", "win32mfc"):
        return UIA_QUALITY["win32"]
    if key in ("winforms", "winform"):
        return UIA_QUALITY["winforms"]
    if key == "wpf":
        return UIA_QUALITY["wpf"]
    return None


def recommend_locator(
    has_automation_id: bool,
    has_name: bool,
    has_class: bool,
) -> str:
    """Recommend the highest-priority usable locator strategy."""
    if has_automation_id:
        return "AutomationId"
    if has_name:
        return "Name"
    if has_class:
        return "ClassName+index"
    return "XPath"


@dataclass(frozen=True)
class TestabilityReport:
    """Result of evaluating control testability."""

    controls: Tuple[str, ...]
    stable: Tuple[str, ...]
    unstable: Tuple[str, ...]

    @property
    def is_testable(self) -> bool:
        return not self.unstable


def evaluate_testability(controls: Sequence[str]) -> TestabilityReport:
    """Evaluate whether controls carry a stable AutomationId.

    A control is *stable* when its name is a non-empty identifier-like string
    (the skill's "give every interactive control a stable AutomationId" rule).
    Returns a ``TestabilityReport`` splitting stable vs unstable controls.
    """
    stable: List[str] = []
    unstable: List[str] = []
    for c in controls:
        name = c.strip()
        if name and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
            stable.append(name)
        else:
            unstable.append(name)
    return TestabilityReport(tuple(controls), tuple(stable), tuple(unstable))


@dataclass(frozen=True)
class TestStep:
    """One step in a desktop E2E test case."""

    action: str
    target: str = ""
    note: str = ""


@dataclass(frozen=True)
class TestCase:
    """A planned desktop E2E test case."""

    name: str
    steps: Tuple[TestStep, ...]
    markers: Tuple[str, ...] = ()
    isolation: str = "tier1"


def plan_test_case(
    name: str,
    steps: Sequence[TestStep],
    markers: Sequence[str] = (),
    isolation: str = "tier1",
) -> TestCase:
    """Compose a deterministic test case plan."""
    valid_markers = tuple(m for m in markers if m in ("smoke", "flaky"))
    valid_isolation = isolation if isolation in ISOLATION_TIERS else "tier1"
    return TestCase(
        name=name,
        steps=tuple(steps),
        markers=valid_markers,
        isolation=valid_isolation,
    )


@dataclass(frozen=True)
class TraceRecord:
    """One per-step trace entry, with PII redaction applied."""

    step: int
    action: str
    locator: str
    text: Optional[str]


def make_trace_record(
    step: int,
    action: str,
    locator: str = "",
    text: Optional[str] = None,
    include_text: bool = False,
) -> TraceRecord:
    """Build a trace record, redacting text unless explicitly included.

    The skill's default is to redact typed text (`<redacted>`) to protect PII;
    set ``include_text=True`` only for non-sensitive flows.
    """
    if text is None:
        shown = None
    elif include_text:
        shown = text
    else:
        shown = "<redacted>"
    return TraceRecord(step=step, action=action, locator=locator, text=shown)


def format_plan(test_cases: Sequence[TestCase]) -> str:
    """Render the test plan."""
    lines = ["# Windows Desktop E2E Test Plan", ""]
    for tc in test_cases:
        marker_str = ", ".join(tc.markers) if tc.markers else "-"
        lines.append(f"## {tc.name}")
        lines.append(f"- markers: {marker_str}")
        lines.append(f"- isolation: {tc.isolation}")
        lines.append("- steps:")
        if tc.steps:
            for i, s in enumerate(tc.steps, 1):
                target = f" -> {s.target}" if s.target else ""
                note = f" ({s.note})" if s.note else ""
                lines.append(f"  {i}. {s.action}{target}{note}")
        else:
            lines.append("  (none)")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
