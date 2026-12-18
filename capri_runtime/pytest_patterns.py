"""pytest testing patterns core (S818).

Deterministic, stdlib-only model of the pytest testing framework. Pytest
organizes tests around **fixtures** that inject dependencies, **parametrize**
to run one test across many inputs, **markers** to tag/skip/xfail tests,
**configuration** from ini and command-line options, **plugin hooks** for
extensibility, **assertion rewriting** for readable failures, and
**reporting** of outcomes and junit output.

The adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pytest area a
  concern or component belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an area;
* ``ANTI_PATTERNS`` / ``_ANTI_DEFS`` / ``detect_anti_pattern(text)`` ->
  detect documented pytest anti-patterns;
* ``PytestReview`` / ``format_review(review)`` -> render a deterministic review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

__all__ = [
    "AREA_FIXTURES",
    "AREA_PARAMETRIZATION",
    "AREA_MARKERS",
    "AREA_CONFIGURATION",
    "AREA_PLUGINS",
    "AREA_ASSERTIONS",
    "AREA_REPORTING",
    "PATTERN_AREAS",
    "IDIOMS",
    "ANTI_PATTERNS",
    "classify_pattern_area",
    "select_idiom",
    "select_fixture_scope",
    "select_param_strategy",
    "select_marker_kind",
    "select_config_kind",
    "select_plugin_kind",
    "select_assert_kind",
    "select_report_kind",
    "detect_anti_pattern",
    "pytest_fixtures_decision",
    "pytest_parametrization_decision",
    "pytest_markers_decision",
    "pytest_configuration_decision",
    "pytest_plugins_decision",
    "pytest_assertions_decision",
    "pytest_reporting_decision",
    "pytest_anti_fixture_scope_decision",
    "pytest_anti_fixture_side_effects_decision",
    "pytest_anti_module_level_state_decision",
    "pytest_anti_broad_except_decision",
    "pytest_anti_missing_assertion_decision",
    "pytest_anti_unused_fixture_decision",
    "PytestReview",
    "format_review",
    "PytestPlan",
    "plan_testing",
    "format_plan",
]

AREA_FIXTURES = "fixtures"
AREA_PARAMETRIZATION = "parametrization"
AREA_MARKERS = "markers"
AREA_CONFIGURATION = "configuration"
AREA_PLUGINS = "plugins_hooks"
AREA_ASSERTIONS = "assertion_inspection"
AREA_REPORTING = "test_reporting"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FIXTURES: "Define scoped fixtures that inject dependencies",
    AREA_PARAMETRIZATION: "Run one test across many inputs with parametrize",
    AREA_MARKERS: "Tag, skip, and xfail tests with markers",
    AREA_CONFIGURATION: "Configure pytest via ini files and options",
    AREA_PLUGINS: "Extend pytest through the plugin hook system",
    AREA_ASSERTIONS: "Use assertions and assertion rewriting",
    AREA_REPORTING: "Report outcomes and produce junit/report output",
}

IDIOMS: Dict[str, str] = {
    AREA_FIXTURES: "Scope fixtures to the smallest lifetime that satisfies them",
    AREA_PARAMETRIZATION: "Parametrize rather than duplicate near-identical tests",
    AREA_MARKERS: "Use markers to tag intent and control skip/xfail",
    AREA_CONFIGURATION: "Keep configuration in ini files and options",
    AREA_PLUGINS: "Extend through hooks and registered plugins",
    AREA_ASSERTIONS: "Assert with plain asserts and rich comparisons",
    AREA_REPORTING: "Report outcomes and emit machine-readable output",
}

_CLASSIFY_SIGNALS = {
    AREA_FIXTURES: ("fixture", "fixtures", "fixture scope", "fixture dependency", "autouse"),
    AREA_PARAMETRIZATION: ("parametrize", "parametrization", "parameterize", "many inputs", "parameter"),
    AREA_MARKERS: ("marker", "markers", "skip", "xfail", "test tag"),
    AREA_CONFIGURATION: ("config", "ini", "configuration", "pytest config", "command-line option"),
    AREA_PLUGINS: ("plugin", "plugins", "hook", "hookspec", "plugin hook", "conftest"),
    AREA_ASSERTIONS: ("assert", "assertion", "assertion rewriting", "assertion inspection"),
    AREA_REPORTING: ("report", "reporting", "junit", "junitxml", "test report", "output report"),
}

# Anti-pattern -> problem.
ANTI_PATTERNS: Dict[str, str] = {
    "fixture_scope_misuse": "a fixture uses a scope wider than it needs",
    "fixture_with_side_effects": "a fixture has side effects beyond setup",
    "module_level_state": "test state is stored at module level",
    "broad_except_in_test": "a test swallows exceptions with a broad except",
    "missing_assertion": "a test performs actions but asserts nothing",
    "unused_fixture": "a fixture is defined but never requested",
}


def classify_pattern_area(concern: str) -> str:
    """Classify a pytest concern into a pytest pattern area."""
    c = concern.strip().lower()
    for area in (AREA_FIXTURES, AREA_PARAMETRIZATION, AREA_MARKERS, AREA_CONFIGURATION,
                 AREA_PLUGINS, AREA_ASSERTIONS, AREA_REPORTING):
        if any(sig in c for sig in _CLASSIFY_SIGNALS[area]):
            return area
    return AREA_FIXTURES


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pytest area."""
    return IDIOMS.get(area, IDIOMS[AREA_FIXTURES])


def select_fixture_scope(kind: str) -> str:
    """Select a fixture scope (function/module/class/session)."""
    k = kind.strip().lower()
    if "session" in k:
        return "session"
    if "class" in k:
        return "class"
    if "module" in k:
        return "module"
    return "function"


def select_param_strategy(kind: str) -> str:
    """Select a parametrize strategy (list/dict/id/ids)."""
    k = kind.strip().lower()
    if "dict" in k:
        return "dict"
    if "id" in k or "ids" in k:
        return "ids"
    if "matrix" in k:
        return "matrix"
    return "list"


def select_marker_kind(kind: str) -> str:
    """Select a marker kind (skip/xfail/custom/filter)."""
    k = kind.strip().lower()
    if "xfail" in k:
        return "xfail"
    if "skip" in k:
        return "skip"
    if "filter" in k or "mark" in k:
        return "filter"
    return "custom"


def select_config_kind(kind: str) -> str:
    """Select a config kind (ini/option/toml/env)."""
    k = kind.strip().lower()
    if "toml" in k or "pyproject" in k:
        return "toml"
    if "env" in k:
        return "env"
    if "option" in k:
        return "option"
    return "ini"


def select_plugin_kind(kind: str) -> str:
    """Select a plugin kind (hook/conftest/external/builtin)."""
    k = kind.strip().lower()
    if "conftest" in k:
        return "conftest"
    if "external" in k:
        return "external"
    if "builtin" in k or "core" in k:
        return "builtin"
    return "hook"


def select_assert_kind(kind: str) -> str:
    """Select an assertion kind (plain/approx/raises/warns)."""
    k = kind.strip().lower()
    if "approx" in k:
        return "approx"
    if "raises" in k:
        return "raises"
    if "warns" in k:
        return "warns"
    return "plain"


def select_report_kind(kind: str) -> str:
    """Select a report kind (junit/junitxml/terminal/json)."""
    k = kind.strip().lower()
    if "json" in k:
        return "json"
    if "junitxml" in k or "junit" in k:
        return "junit"
    if "terminal" in k:
        return "terminal"
    return "summary"


_ANTI_DEFS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "fixture_scope_misuse": {
        "affirm": ("fixture scope wider than needed", "fixture scope too wide", "fixture scoped wider than required", "fixture scope misused"),
        "guard": ("fixture scoped to function", "smallest fixture scope", "fixture scope minimal", "fixture scope narrow"),
    },
    "fixture_with_side_effects": {
        "affirm": ("fixture with side effects", "fixture has side effects", "fixture side effect on teardown", "fixture mutates global state"),
        "guard": ("fixture is pure setup", "fixture setup only", "fixture no side effects", "fixture isolated setup"),
    },
    "module_level_state": {
        "affirm": ("state stored at module level", "module-level state in tests", "module level state leak", "module level state used"),
        "guard": ("state kept in fixture", "state scoped to test", "fixture-scoped state", "test state isolated"),
    },
    "broad_except_in_test": {
        "affirm": ("broad except in test", "test swallows exceptions", "broad except swallows failures", "bare except in test"),
        "guard": ("specific exception caught", "exception asserted", "targeted exception handling", "test asserts the error"),
    },
    "missing_assertion": {
        "affirm": ("test asserts nothing", "test with no assertion", "test performs actions but asserts nothing", "test missing an assertion"),
        "guard": ("test asserts an outcome", "assertion present", "test asserts the result", "test checks a result"),
    },
    "unused_fixture": {
        "affirm": ("fixture defined but unused", "unused fixture defined", "fixture never requested", "fixture not requested by tests"),
        "guard": ("fixture is requested", "fixture used by tests", "fixture consumed by tests", "fixture referenced in tests"),
    },
}


def detect_anti_pattern(text: str) -> List[str]:
    """Return the anti-patterns affirmed by text (empty when none or guarded)."""
    t = text.lower()
    found: List[str] = []
    for name, defs in _ANTI_DEFS.items():
        fires = defs["affirm"]
        guards = defs["guard"]
        if any((f.lower() in t for f in fires)) and (not any((g.lower() in t for g in guards))):
            found.append(name)
    return found


def pytest_fixtures_decision(ok: bool) -> dict:
    """Decide the fixtures decision.

    Grounded in the pytest idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fixtures": bool, "reason": str}``.
    """
    if ok:
        return {"fixtures": True, "reason": "Scope fixtures to the smallest lifetime that satisfies them"}
    return {"fixtures": False, "reason": "the fixtures idiom is not satisfied"}


def pytest_parametrization_decision(ok: bool) -> dict:
    """Decide the parametrization decision.

    Grounded in the pytest idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"parametrization": bool, "reason": str}``.
    """
    if ok:
        return {"parametrization": True, "reason": "Parametrize rather than duplicate near-identical tests"}
    return {"parametrization": False, "reason": "the parametrization idiom is not satisfied"}


def pytest_markers_decision(ok: bool) -> dict:
    """Decide the markers decision.

    Grounded in the pytest idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"markers": bool, "reason": str}``.
    """
    if ok:
        return {"markers": True, "reason": "Use markers to tag intent and control skip/xfail"}
    return {"markers": False, "reason": "the markers idiom is not satisfied"}


def pytest_configuration_decision(ok: bool) -> dict:
    """Decide the configuration decision.

    Grounded in the pytest idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"configuration": bool, "reason": str}``.
    """
    if ok:
        return {"configuration": True, "reason": "Keep configuration in ini files and options"}
    return {"configuration": False, "reason": "the configuration idiom is not satisfied"}


def pytest_plugins_decision(ok: bool) -> dict:
    """Decide the plugins decision.

    Grounded in the pytest idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"plugins": bool, "reason": str}``.
    """
    if ok:
        return {"plugins": True, "reason": "Extend through hooks and registered plugins"}
    return {"plugins": False, "reason": "the plugins idiom is not satisfied"}


def pytest_assertions_decision(ok: bool) -> dict:
    """Decide the assertions decision.

    Grounded in the pytest idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"assertions": bool, "reason": str}``.
    """
    if ok:
        return {"assertions": True, "reason": "Assert with plain asserts and rich comparisons"}
    return {"assertions": False, "reason": "the assertions idiom is not satisfied"}


def pytest_reporting_decision(ok: bool) -> dict:
    """Decide the reporting decision.

    Grounded in the pytest idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reporting": bool, "reason": str}``.
    """
    if ok:
        return {"reporting": True, "reason": "Report outcomes and emit machine-readable output"}
    return {"reporting": False, "reason": "the reporting idiom is not satisfied"}


def pytest_anti_fixture_scope_decision(clean: bool) -> dict:
    """Decide the pytest anti-fixture_scope_misuse decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a fixture uses a scope wider than it needs"}
    return {"clean": False, "reason": "anti-pattern present: a fixture uses a scope wider than it needs"}


def pytest_anti_fixture_with_side_effects_decision(clean: bool) -> dict:
    """Decide the pytest anti-fixture_with_side_effects decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a fixture has side effects beyond setup"}
    return {"clean": False, "reason": "anti-pattern present: a fixture has side effects beyond setup"}


def pytest_anti_module_level_state_decision(clean: bool) -> dict:
    """Decide the pytest anti-module_level_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: test state is stored at module level"}
    return {"clean": False, "reason": "anti-pattern present: test state is stored at module level"}


def pytest_anti_broad_except_decision(clean: bool) -> dict:
    """Decide the pytest anti-broad_except_in_test decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a test swallows exceptions with a broad except"}
    return {"clean": False, "reason": "anti-pattern present: a test swallows exceptions with a broad except"}


def pytest_anti_missing_assertion_decision(clean: bool) -> dict:
    """Decide the pytest anti-missing_assertion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a test performs actions but asserts nothing"}
    return {"clean": False, "reason": "anti-pattern present: a test performs actions but asserts nothing"}


def pytest_anti_unused_fixture_decision(clean: bool) -> dict:
    """Decide the pytest anti-unused_fixture decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a fixture is defined but never requested"}
    return {"clean": False, "reason": "anti-pattern present: a fixture is defined but never requested"}


@dataclass(frozen=True)
class PytestReview:
    """A deterministic pytest review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def format_review(review: PytestReview) -> str:
    """Render the pytest review report."""
    lines = ["# pytest Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class PytestPlan:
    """A deterministic pytest plan."""

    concern: str
    area: str
    scope: str
    param_strategy: str
    marker_kind: str
    config_kind: str
    plugin_kind: str
    assert_kind: str
    report_kind: str
    idiom: str
    anti_pattern: Optional[str]


def plan_testing(
    concern: str,
    scope: str = "",
    param: str = "",
    marker: str = "",
    config: str = "",
    plugin: str = "",
    assert_kind: str = "",
    report: str = "",
) -> PytestPlan:
    """Compose a deterministic pytest plan from the inputs."""
    area = classify_pattern_area(concern)
    scope_text = scope or concern
    param_text = param or concern
    marker_text = marker or concern
    config_text = config or concern
    plugin_text = plugin or concern
    assert_text = assert_kind or concern
    report_text = report or concern
    hits = detect_anti_pattern(concern + " " + scope + " " + config)
    return PytestPlan(
        concern=concern,
        area=area,
        scope=select_fixture_scope(scope_text),
        param_strategy=select_param_strategy(param_text),
        marker_kind=select_marker_kind(marker_text),
        config_kind=select_config_kind(config_text),
        plugin_kind=select_plugin_kind(plugin_text),
        assert_kind=select_assert_kind(assert_text),
        report_kind=select_report_kind(report_text),
        idiom=select_idiom(area),
        anti_pattern=hits[0] if hits else None,
    )


def format_plan(plan: PytestPlan) -> str:
    """Render the pytest plan."""
    lines = ["# pytest Testing Plan", ""]
    lines.append(f"- concern: {plan.concern}")
    lines.append(f"- area: {plan.area}")
    lines.append(f"- scope: {plan.scope}")
    lines.append(f"- param strategy: {plan.param_strategy}")
    lines.append(f"- marker: {plan.marker_kind}")
    lines.append(f"- config: {plan.config_kind}")
    lines.append(f"- plugin: {plan.plugin_kind}")
    lines.append(f"- assert: {plan.assert_kind}")
    lines.append(f"- report: {plan.report_kind}")
    lines.append(f"- idiom: {plan.idiom}")
    if plan.anti_pattern:
        lines.append(f"- WARNING anti-pattern: {plan.anti_pattern}")
    return "\n".join(lines) + "\n"
