"""Tests for tinystruct_patterns_patterns."""

import pytest

from capri_runtime import tinystruct_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DISPATCHER, m.AREA_ACTION, m.AREA_JSON,
        m.AREA_CONFIG, m.AREA_STATIC, m.AREA_LOGGING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DISPATCHER", "AREA_ACTION", "AREA_JSON",
        "AREA_CONFIG", "AREA_STATIC", "AREA_LOGGING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Dispatcher entry uses bin/dispatcher as the CLI and HTTP dual-mode entry point.') == m.AREA_DISPATCHER
    assert m.classify_pattern_area('Action registration registers actions with the @Action annotation on public methods.') == m.AREA_ACTION
    assert m.classify_pattern_area('JSON handling uses Builder and Builders for native JSON without external libraries.') == m.AREA_JSON
    assert m.classify_pattern_area('Configuration sets the database, server, session, and locale in application.properties.') == m.AREA_CONFIG
    assert m.classify_pattern_area('Static files serve only from configured public directories with containment.') == m.AREA_STATIC
    assert m.classify_pattern_area('Logging setup configures FileHandler and levels for log files and debug output.') == m.AREA_LOGGING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DISPATCHER) == m.IDIOMS[m.AREA_DISPATCHER]
    assert m.select_idiom(m.AREA_ACTION) == m.IDIOMS[m.AREA_ACTION]
    assert m.select_idiom(m.AREA_JSON) == m.IDIOMS[m.AREA_JSON]
    assert m.select_idiom(m.AREA_CONFIG) == m.IDIOMS[m.AREA_CONFIG]
    assert m.select_idiom(m.AREA_STATIC) == m.IDIOMS[m.AREA_STATIC]
    assert m.select_idiom(m.AREA_LOGGING) == m.IDIOMS[m.AREA_LOGGING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('hand-written launcher script instead of the generated bin/dispatcher', ['hand_launcher'])),
        (('action annotated on a private method that cannot be registered', ['private_action'])),
        (('com.google.gson or jackson used for JSON handling', ['external_json'])),
        (('working directory or ancestors exposed as a static directory root', ['cwd_exposed'])),
        (('no log file written because FileHandler is not configured', ['no_log_file'])),
        (('two methods on the same path with no explicit mode disambiguation', ['mode_ambiguous'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Use bin/dispatcher as the entry point for transport-neutral and CLI actions; Register actions with the @Action annotation on public methods; Use Builder and Builders for JSON instead of external gson or jackson; Configure the database, server, session, and locale in application.properties; Serve static files only from configured public directories with containment; Configure FileHandler explicitly for log files and set the level for debug output') == []


def test_review_is_frozen_dataclass():
    review = m.review_tinystruct_patterns_code('Use bin/dispatcher as the entry point for transport-neutral and CLI actions; Register actions with the @Action annotation on public methods; Use Builder and Builders for JSON instead of external gson or jackson; Configure the database, server, session, and locale in application.properties; Serve static files only from configured public directories with containment; Configure FileHandler explicitly for log files and set the level for debug output')
    assert review.area == m.classify_pattern_area('Use bin/dispatcher as the entry point for transport-neutral and CLI actions; Register actions with the @Action annotation on public methods; Use Builder and Builders for JSON instead of external gson or jackson; Configure the database, server, session, and locale in application.properties; Serve static files only from configured public directories with containment; Configure FileHandler explicitly for log files and set the level for debug output')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_tinystruct_patterns_code('Use bin/dispatcher as the entry point for transport-neutral and CLI actions; Register actions with the @Action annotation on public methods; Use Builder and Builders for JSON instead of external gson or jackson; Configure the database, server, session, and locale in application.properties; Serve static files only from configured public directories with containment; Configure FileHandler explicitly for log files and set the level for debug output')
    out = m.format_review(review)
    assert "# Tinystruct Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['hand-written launcher script instead of the generated bin/dispatcher', 'action annotated on a private method that cannot be registered', 'com.google.gson or jackson used for JSON handling', 'working directory or ancestors exposed as a static directory root', 'no log file written because FileHandler is not configured', 'two methods on the same path with no explicit mode disambiguation'])
    review = m.review_tinystruct_patterns_code(code)
    assert set(review.anti_patterns) == {'no_log_file', 'cwd_exposed', 'hand_launcher', 'private_action', 'mode_ambiguous', 'external_json'}


def test_tinystruct_patterns_patterns_dispatcher_entry_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_dispatcher_entry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_dispatcher_entry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_action_registration_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_action_registration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_action_registration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_json_handling_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_json_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_json_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_configuration_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_configuration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_configuration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_static_files_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_static_files_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_static_files_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_logging_setup_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_logging_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_logging_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_anti_hand_launcher_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_anti_hand_launcher_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_anti_hand_launcher_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_anti_private_action_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_anti_private_action_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_anti_private_action_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_anti_external_json_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_anti_external_json_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_anti_external_json_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_anti_cwd_exposed_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_anti_cwd_exposed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_anti_cwd_exposed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_anti_no_log_file_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_anti_no_log_file_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_anti_no_log_file_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tinystruct_patterns_patterns_anti_mode_ambiguous_decision():
    import capri_runtime.tinystruct_patterns_patterns as m
    r1 = m.tinystruct_patterns_patterns_anti_mode_ambiguous_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tinystruct_patterns_patterns_anti_mode_ambiguous_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
