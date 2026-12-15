"""Tests for the matplotlib patterns core (S820)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.matplotlib_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.matplotlib_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.matplotlib_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.matplotlib_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.matplotlib_patterns import detect_anti_pattern
    cases = {
        "figure_not_closed": ("the script leaves a figure left open after rendering to disk", "the script keeps the figure closed after render for each plot"),
        "pyplot_state_leak": ("the notebook lets a pyplot state leak across unrelated plots", "the notebook keeps pyplot state isolated per plot"),
        "unclosed_figure": ("the script creates figures not closed after each render", "the script closes figures closed after creation for each plot"),
        "wrong_backend": ("the script selects a rendering backend mismatched to the environment for the run", "the script selects a backend matched to the environment for the run"),
        "nan_plotting": ("the chart leaves nans plotted without handling on the axis", "the chart cleans nans handled before plotting on the axis"),
        "unnormalized_data": ("the chart draws unnormalized data plotted on the axis", "the chart draws data normalized before plotting on the axis"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_matplotlib_figures_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_figures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_figures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_axes_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_axes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_axes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_pyplot_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_pyplot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_pyplot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_artists_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_artists_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_artists_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_backends_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_backends_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_backends_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_styling_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_styling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_styling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_data_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_data_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_data_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_anti_figure_not_closed_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_anti_figure_not_closed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_anti_figure_not_closed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_anti_pyplot_state_leak_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_anti_pyplot_state_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_anti_pyplot_state_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_anti_unclosed_figure_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_anti_unclosed_figure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_anti_unclosed_figure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_anti_wrong_backend_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_anti_wrong_backend_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_anti_wrong_backend_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_anti_nan_plotting_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_anti_nan_plotting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_anti_nan_plotting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_matplotlib_anti_unnormalized_data_decision():
    import capri_runtime.matplotlib_patterns as m
    r1 = m.matplotlib_anti_unnormalized_data_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.matplotlib_anti_unnormalized_data_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.matplotlib_patterns import plan_plotting, format_plan, PATTERN_AREAS
    plan = plan_plotting("a plotting concern", figure="explicit", axes="subplots", pyplot="stateful", artist="line", backend="agg", style="rcparams", data="normalized")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "matplotlib Plotting Plan" in format_plan(plan)
