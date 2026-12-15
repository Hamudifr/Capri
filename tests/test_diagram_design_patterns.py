"""Tests for the diagram_design patterns core (S808)."""
import capri_runtime.diagram_design_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_SELECTION, m.AREA_TAXONOMY, m.AREA_LAYOUT, m.AREA_CONNECTORS,
        m.AREA_TYPOGRAPHY, m.AREA_VERIFICATION, m.AREA_IMPORT, m.AREA_MOTION,
    }


def test_classify_pattern_area_selection():
    assert m.classify_pattern_area("selection semantic pattern visual type focal") == m.AREA_SELECTION


def test_classify_pattern_area_taxonomy():
    assert m.classify_pattern_area("taxonomy new layout grammar type count") == m.AREA_TAXONOMY


def test_classify_pattern_area_layout():
    assert m.classify_pattern_area("layout complexity budget grid nodes spacing") == m.AREA_LAYOUT


def test_classify_pattern_area_connectors():
    assert m.classify_pattern_area("connector arrow label mask orthogonal elbow") == m.AREA_CONNECTORS


def test_classify_pattern_area_typography():
    assert m.classify_pattern_area("typography font mono sans serif jetbrains") == m.AREA_TYPOGRAPHY


def test_classify_pattern_area_verification():
    assert m.classify_pattern_area("self_check verify_geometry verifier machine-verified") == m.AREA_VERIFICATION


def test_classify_pattern_area_import():
    assert m.classify_pattern_area("import drawio mermaid excalidraw extract fidelity ledger") == m.AREA_IMPORT


def test_classify_pattern_area_motion():
    assert m.classify_pattern_area("motion animation autoplay reveal controller") == m.AREA_MOTION


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated concern") == m.AREA_SELECTION


def test_select_idiom():
    assert "pattern" in m.select_idiom(m.AREA_SELECTION).lower()
    assert m.select_idiom("unknown-area") == m.IDIOMS[m.AREA_SELECTION]


def test_detect_anti_pattern_connector():
    assert "connector_breach" in m.detect_anti_pattern(
        "a diagonal connector with overlapping paths and shared attach points")


def test_detect_anti_pattern_suppressed_by_guard():
    assert "connector_breach" not in m.detect_anti_pattern(
        "connectors are orthogonal, on distinct attach points, no transit")


def test_detect_anti_pattern_coral():
    assert "coral_overused" in m.detect_anti_pattern(
        "coral on every important node, coral used as a signaling system")


def test_detect_anti_pattern_hidden():
    assert "hidden_disclosure" in m.detect_anti_pattern(
        "content concealed until hover behind a hidden-by-default panel")


def test_detect_anti_pattern_none():
    assert m.detect_anti_pattern("a focused diagram within budget with masked labels") == []


# --- executable distillations ----------------------------------------

def test_semantic_pattern_route_decision():
    assert m.semantic_pattern_route_decision(True)["routed"] is True
    assert "semantic pattern" in m.semantic_pattern_route_decision(True)["reason"]
    assert m.semantic_pattern_route_decision(False)["routed"] is False


def test_visual_type_select_decision():
    assert m.visual_type_select_decision("flowchart")["type"] == "flowchart"
    assert "visual-type guide" in m.visual_type_select_decision("flowchart")["reason"]
    assert "not a catalogued type" in m.visual_type_select_decision("zebra-plot")["reason"]


def test_type_fit_decision():
    assert m.type_fit_decision(True)["draw"] is True
    assert "learns more" in m.type_fit_decision(True)["reason"]
    assert m.type_fit_decision(False)["draw"] is False
    assert "table" in m.type_fit_decision(False)["reason"]


def test_focal_accent_decision():
    assert m.focal_accent_decision(1)["focal"] is True
    assert m.focal_accent_decision(2)["focal"] is True
    assert m.focal_accent_decision(5)["focal"] is False
    assert "2-element" in m.focal_accent_decision(5)["reason"]


def test_complexity_budget_decision():
    assert m.complexity_budget_decision(5, 6)["within_budget"] is True
    assert m.complexity_budget_decision(10, 6)["within_budget"] is False
    assert "split" in m.complexity_budget_decision(10, 6)["reason"]
    assert m.complexity_budget_decision(5, 13)["within_budget"] is False


def test_connector_orthogonal_decision():
    assert m.connector_orthogonal_decision(True)["orthogonal"] is True
    assert "orthogonal" in m.connector_orthogonal_decision(True)["reason"]
    assert m.connector_orthogonal_decision(False)["orthogonal"] is False
    assert "diagonal" in m.connector_orthogonal_decision(False)["reason"]


def test_label_mask_decision():
    assert m.label_mask_decision(True)["masked"] is True
    assert "opaque mask" in m.label_mask_decision(True)["reason"]
    assert m.label_mask_decision(False)["masked"] is False


def test_typography_role_decision():
    assert m.typography_role_decision("name")["face"] == "Geist sans"
    assert m.typography_role_decision("technical")["face"] == "Geist Mono"
    assert m.typography_role_decision("title")["face"] == "Instrument Serif"
    assert m.typography_role_decision("callout")["face"] == "Instrument Serif italic"


def test_style_gate_decision():
    assert m.style_gate_decision(True)["gate"] == "open"
    assert m.style_gate_decision(False)["gate"] == "pause"
    assert "customize" in m.style_gate_decision(False)["reason"]


def test_accessible_svg_decision():
    assert m.accessible_svg_decision(True)["accessible"] is True
    assert "role=img" in m.accessible_svg_decision(True)["reason"]
    assert m.accessible_svg_decision(False)["accessible"] is False


def test_import_extract_decision():
    assert m.import_extract_decision(True)["redraw"] is True
    assert "fidelity ledger" in m.import_extract_decision(True)["reason"]
    assert m.import_extract_decision(False)["redraw"] is False


def test_motion_static_decision():
    assert m.motion_static_decision(True)["static"] is True
    assert m.motion_static_decision(False)["static"] is False
    assert "byte-matches" in m.motion_static_decision(False)["reason"]


def test_autoplay_reveal_decision():
    assert m.autoplay_reveal_decision("reveal")["autoplay"] is True
    assert m.autoplay_reveal_decision("none")["autoplay"] is False
    assert m.autoplay_reveal_decision("step")["autoplay"] is False
    assert m.autoplay_reveal_decision("loop")["autoplay"] is False


def test_preoutput_gate_decision():
    assert m.preoutput_gate_decision(True)["verified"] is True
    assert "self_check" in m.preoutput_gate_decision(True)["reason"]
    assert m.preoutput_gate_decision(False)["verified"] is False


def test_taxonomy_admission_decision():
    assert m.taxonomy_admission_decision(True)["admission"] == "new_type"
    assert m.taxonomy_admission_decision(False)["admission"] == "pattern"
    assert "routing-table row" in m.taxonomy_admission_decision(False)["reason"]


# --- review ------------------------------------------------------------

def test_review_structure():
    review = m.review_diagram_design_code("run verify_geometry on the connectors")
    assert review.area == m.AREA_VERIFICATION
    assert isinstance(review.anti_patterns, tuple)
    assert review.idiom == m.IDIOMS[m.AREA_VERIFICATION]


def test_format_review():
    review = m.review_diagram_design_code("the complexity budget and connector rules")
    text = m.format_review(review)
    assert "pattern area" in text
    assert "recommended idiom" in text


def test_summary_card_decision():
    assert m.summary_card_decision(True)["varied"] is True
    assert "generic cards" in m.summary_card_decision(False)["reason"]
    assert m.summary_card_decision(False)["varied"] is False


def test_layout_grid_decision():
    assert m.layout_grid_decision(True)["on_grid"] is True
    assert "4px grid" in m.layout_grid_decision(True)["reason"]
    assert m.layout_grid_decision(False)["on_grid"] is False


def test_export_gate_decision():
    assert m.export_gate_decision(True)["export"] is True
    assert "manual only" in m.export_gate_decision(False)["reason"]
    assert m.export_gate_decision(False)["export"] is False


def test_import_dials_decision():
    assert m.import_dials_decision(True)["dials"] is True
    assert "dials" in m.import_dials_decision(True)["reason"]
    assert m.import_dials_decision(False)["dials"] is False


def test_template_variant_decision():
    assert m.template_variant_decision("dark")["variant"] == "dark"
    assert m.template_variant_decision("minimal")["variant"] == "minimal"
    assert "default" in m.template_variant_decision("minimal")["reason"]
    assert "unrecognised" in m.template_variant_decision("zebra")["reason"]


def test_report_issue_decision():
    assert m.report_issue_decision(True)["report"] is True
    assert "scrub" in m.report_issue_decision(True)["reason"]
    assert m.report_issue_decision(False)["report"] is False
    assert "taste" in m.report_issue_decision(False)["reason"]


def test_semantic_primitive_decision():
    assert m.semantic_primitive_decision(True)["semantic"] is True
    assert "color" in m.semantic_primitive_decision(True)["reason"]
    assert m.semantic_primitive_decision(False)["semantic"] is False
    assert "color alone" in m.semantic_primitive_decision(False)["reason"]


def test_profile_resolution_decision():
    assert m.profile_resolution_decision(True)["profile"] is True
    assert "style guide" in m.profile_resolution_decision(True)["reason"]
    assert m.profile_resolution_decision(False)["profile"] is False
    assert "default" in m.profile_resolution_decision(False)["reason"]


def test_doctor_check_decision():
    assert m.doctor_check_decision("installed")["mode"] == "installed"
    assert m.doctor_check_decision("maintainer")["mode"] == "maintainer"
    assert "integrity checks" in m.doctor_check_decision("maintainer")["reason"]
    assert "unrecognised" in m.doctor_check_decision("bogus")["reason"]


def test_style_guide_token_decision():
    assert m.style_guide_token_decision(True)["tokens"] is True
    assert "style-guide.md" in m.style_guide_token_decision(True)["reason"]
    assert m.style_guide_token_decision(False)["tokens"] is False
    assert "never inline hex" in m.style_guide_token_decision(False)["reason"]
