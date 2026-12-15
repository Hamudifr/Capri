"""Tests for the Anvil conformance core (S812)."""
import importlib.util
from pathlib import Path

import capri_runtime.anvil_conformance as ac

ROOT = Path(__file__).resolve().parent.parent / "capri_runtime"


def _load(stem):
    return ac.load_module(ROOT / f"{stem}.py")


# --- discovery & counting --------------------------------------------

def test_discover_pattern_modules():
    stems = ac.discover_pattern_modules(ROOT)
    assert "artex_patterns" in stems
    assert "api_design_patterns" in stems
    assert all(s.endswith("_patterns") for s in stems)
    assert len(stems) > 100


def test_count_decisions_artex():
    module = _load("artex_patterns")
    assert ac.count_decisions(module) >= ac.ANVIL_MIN_DISTILLATIONS


def test_count_decisions_api_design():
    module = _load("api_design_patterns")
    assert ac.count_decisions(module) == 12


def test_min_distillation_bar():
    assert ac.ANVIL_MIN_DISTILLATIONS == 12


# --- shape checks ----------------------------------------------------

def test_check_distillation_shape_clean():
    module = _load("api_design_patterns")
    assert ac.check_distillation_shape(module) == []


def test_check_distillation_shape_flags_missing_reason():
    # a function ending in _decision that returns a non-dict is flagged
    import textwrap
    src = textwrap.dedent(
        '''
        def fake_decision(x):
            return "not a dict"
        '''
    )
    path = ROOT / "_conformance_probe_shape.py"
    path.write_text(src)
    try:
        module = ac.load_module(path)
        violations = ac.check_distillation_shape(module)
        assert any("fake_decision" in v for v in violations)
    finally:
        path.unlink(missing_ok=True)


def test_check_anti_shape_legacy_checks():
    module = _load("api_design_patterns")
    # legacy _ANTI_CHECKS form: callable predicates, no violations
    assert ac.check_anti_shape(module) == []


def test_check_anti_shape_anvil_defs():
    module = _load("artex_patterns")
    assert ac.check_anti_shape(module) == []


def test_check_surface_clean():
    module = _load("backend_patterns")
    assert ac.check_surface(module) == []


def test_check_surface_flags_missing():
    import textwrap
    src = textwrap.dedent(
        '''
        def classify_pattern_area(c):
            return "x"
        '''
    )
    path = ROOT / "_conformance_probe_surface.py"
    path.write_text(src)
    try:
        module = ac.load_module(path)
        violations = ac.check_surface(module)
        assert any("PATTERN_AREAS" in v for v in violations)
    finally:
        path.unlink(missing_ok=True)


# --- uniqueness & registry ------------------------------------------

def test_check_unique_names_no_collision_in_session_modules():
    modules = {
        "artex_patterns": _load("artex_patterns"),
        "last30days_patterns": _load("last30days_patterns"),
        "diagram_design_patterns": _load("diagram_design_patterns"),
    }
    assert ac.check_unique_names(modules) == []


def test_check_registry_descriptions_clean():
    violations = ac.check_registry_descriptions(ROOT / "capability_registry.py")
    assert violations == []


# --- end-to-end run --------------------------------------------------

def test_run_conformance_ported_modules_at_bar():
    report = ac.run_conformance(ROOT, ROOT / "capability_registry.py")
    by_name = {m.name: m for m in report.modules}
    for name in (
        "api_design_patterns", "backend_patterns",
        "architecture_decision_records_patterns", "accessibility_patterns",
    ):
        assert by_name[name].ok, by_name[name].violations
        assert by_name[name].distillation_count >= ac.ANVIL_MIN_DISTILLATIONS


def test_run_conformance_session_modules_at_bar():
    report = ac.run_conformance(ROOT, ROOT / "capability_registry.py")
    by_name = {m.name: m for m in report.modules}
    for name in (
        "artex_patterns", "claude_bughunter_patterns", "firecrawl_patterns",
        "plugins_patterns", "cli_anything_patterns", "superpowers_patterns",
        "last30days_patterns", "diagram_design_patterns",
    ):
        assert by_name[name].ok, by_name[name].violations


def test_run_conformance_reports_registry_clean():
    report = ac.run_conformance(ROOT, ROOT / "capability_registry.py")
    assert report.registry_violations == ()


def test_format_report_renders():
    report = ac.run_conformance(ROOT, ROOT / "capability_registry.py")
    text = ac.format_report(report)
    assert "Anvil conformance" in text
    assert "name collisions" in text
    assert "registry violations" in text
