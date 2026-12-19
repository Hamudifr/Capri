"""Tests for capri_runtime.workspace_surface_audit (S362)."""
import contextlib
import unittest


class _Mark:
    @staticmethod
    def parametrize(argnames, argvalues):
        def deco(fn):
            fn._params = (argnames, argvalues)
            return fn
        return deco


class _PytestShim:
    mark = _Mark()

    @staticmethod
    @contextlib.contextmanager
    def raises(exc):
        try:
            yield
        except exc:
            return
        raise AssertionError(f"expected {exc}")


pytest = _PytestShim()

from capri_runtime.workspace_surface_audit import (
    AVAILABLE, PRIMITIVE_ONLY, MISSING, Surface, SurfaceInventory,
    classify_availability, GAP_SHAPES, classify_gap, Recommendation,
    recommend, audit_report, env_key_names,
)


# --- classify_availability -------------------------------------------

def test_availability_available():
    assert classify_availability("mcp", present=True, wrapped=True) == AVAILABLE


def test_availability_primitive_only():
    assert classify_availability("mcp", present=True, wrapped=False,
                                 has_primitive=True) == PRIMITIVE_ONLY


def test_availability_missing():
    assert classify_availability("connector", present=False) == MISSING


# --- classify_gap ----------------------------------------------------

def test_classify_gap_skill():
    assert classify_gap("operator_workflow") == "skill"


def test_classify_gap_hook():
    assert classify_gap("enforcement") == "hook"


def test_classify_gap_agent():
    assert classify_gap("delegated_role") == "agent"


def test_classify_gap_mcp():
    assert classify_gap("external_bridge") == "mcp"


def test_classify_gap_setup():
    assert classify_gap("bootstrap") == "setup"


def test_classify_gap_default():
    assert classify_gap("unknown_type") == "skill"


def test_gap_shapes_size():
    assert len(GAP_SHAPES) == 5


# --- SurfaceInventory ------------------------------------------------

def _inventory():
    inv = SurfaceInventory()
    inv.add(Surface("mcp", "filesystem", AVAILABLE))
    inv.add(Surface("connector", "stripe", PRIMITIVE_ONLY, "connected, no billing skill"))
    inv.add(Surface("plugin", "design", MISSING))
    inv.add(Surface("env", "STRIPE_API_KEY", AVAILABLE))
    return inv


def test_inventory_by_kind():
    inv = _inventory()
    assert len(inv.by_kind("mcp")) == 1
    assert len(inv.by_kind("connector")) == 1


def test_inventory_by_availability():
    inv = _inventory()
    assert len(inv.by_availability(AVAILABLE)) == 2
    assert len(inv.by_availability(PRIMITIVE_ONLY)) == 1
    assert len(inv.by_availability(MISSING)) == 1


def test_surface_frozen():
    s = Surface("mcp", "x", AVAILABLE)
    with pytest.raises(Exception):
        s.name = "y"


# --- recommend ------------------------------------------------------

def test_recommend_sorted_by_impact():
    gaps = [
        ("operator_workflow", "low", 1),
        ("enforcement", "high", 5),
        ("operator_workflow", "mid", 3),
    ]
    recs = recommend(gaps)
    impacts = [r.impact for r in recs]
    assert impacts == sorted(impacts, reverse=True)


def test_recommend_per_category_cap():
    gaps = [
        ("operator_workflow", "idea a", 5),
        ("operator_workflow", "idea b", 4),
        ("operator_workflow", "idea c", 3),
    ]
    recs = recommend(gaps)
    op = [r for r in recs if r.category == "operator_workflow"]
    assert len(op) == 2  # default cap


def test_recommend_custom_cap():
    gaps = [
        ("operator_workflow", "a", 5),
        ("operator_workflow", "b", 4),
    ]
    recs = recommend(gaps, max_per_category=1)
    assert len([r for r in recs if r.category == "operator_workflow"]) == 1


def test_recommend_shape_assigned():
    recs = recommend([("enforcement", "hook idea", 5)])
    assert recs[0].shape == "hook"


def test_recommendation_frozen():
    r = Recommendation("operator_workflow", "idea", "skill", 5)
    with pytest.raises(Exception):
        r.impact = 1


# --- audit_report ---------------------------------------------------

def test_audit_report_format():
    inv = _inventory()
    gaps = [("operator_workflow", "billing ops skill", 5)]
    report = audit_report(inv, gaps)
    text = report.format()
    assert "WORKSPACE SURFACE AUDIT" in text
    for section in ["1. Current surface", "2. Parity", "3. Primitive-only gaps",
                    "4. Missing integrations", "5. Top next moves"]:
        assert section in text
    assert "billing ops skill" in text
    assert "design" in text


def test_audit_report_sections():
    inv = _inventory()
    report = audit_report(inv, [])
    assert len(report.current_surface) == 2
    assert len(report.primitive_gaps) == 1
    assert len(report.missing) == 1
    assert report.next_moves == ()


# --- env_key_names --------------------------------------------------

def test_env_key_names_extracts_names():
    env = ["STRIPE_API_KEY=sk_live_secret", "TWILIO_AUTH_TOKEN=abc"]
    assert env_key_names(env) == ["STRIPE_API_KEY", "TWILIO_AUTH_TOKEN"]


def test_env_key_names_no_values():
    env = ["STRIPE_API_KEY=sk_live_secret"]
    names = env_key_names(env)
    assert "sk_live_secret" not in names


def test_env_key_names_skips_comments_and_invalid():
    env = ["# comment", "", "not_a_key=1", "FAL_KEY=x", "lower=1"]
    assert env_key_names(env) == ["FAL_KEY"]


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            if hasattr(fn, "_params"):
                argnames, argvalues = fn._params
                names = [n.strip() for n in argnames.split(",")] if isinstance(argnames, str) else list(argnames)
                for i, values in enumerate(argvalues):
                    if not isinstance(values, tuple):
                        values = (values,)
                    kwargs = dict(zip(names, values))
                    suite.addTest(unittest.FunctionTestCase(
                        lambda fn=fn, kwargs=kwargs: fn(**kwargs),
                        description=f"{name}[{i}]"))
            else:
                suite.addTest(unittest.FunctionTestCase(fn))
    return suite
