"""Tests for ponytail_patterns."""

import pytest

from capri_runtime import ponytail_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 12
    for area in (
        m.AREA_SCOPE, m.AREA_LADDER, m.AREA_REUSE,
        m.AREA_MINIMALISM, m.AREA_CORRECTNESS, m.AREA_SAFEGUARDS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SCOPE", "AREA_LADDER", "AREA_REUSE",
        "AREA_MINIMALISM", "AREA_CORRECTNESS", "AREA_SAFEGUARDS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Scope reads the task and lists every place the change must reach before writing any code.') == m.AREA_SCOPE
    assert m.classify_pattern_area('Decision ladder walks the rungs and takes the first option that fully works.') == m.AREA_LADDER
    assert m.classify_pattern_area('Reuse first draws on the codebase, standard library, platform, and installed dependencies before adding new code.') == m.AREA_REUSE
    assert m.classify_pattern_area('Minimal diff strips unrequested abstraction and boilerplate so deletion beats addition.') == m.AREA_MINIMALISM
    assert m.classify_pattern_area('Correctness discipline finishes every needed part, fixes the root cause once, and leaves a small test.') == m.AREA_CORRECTNESS
    assert m.classify_pattern_area('Never cut keeps trust-boundary validation, error handling, security, and accessibility off the chopping block.') == m.AREA_SAFEGUARDS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SCOPE) == m.IDIOMS[m.AREA_SCOPE]
    assert m.select_idiom(m.AREA_LADDER) == m.IDIOMS[m.AREA_LADDER]
    assert m.select_idiom(m.AREA_REUSE) == m.IDIOMS[m.AREA_REUSE]
    assert m.select_idiom(m.AREA_MINIMALISM) == m.IDIOMS[m.AREA_MINIMALISM]
    assert m.select_idiom(m.AREA_CORRECTNESS) == m.IDIOMS[m.AREA_CORRECTNESS]
    assert m.select_idiom(m.AREA_SAFEGUARDS) == m.IDIOMS[m.AREA_SAFEGUARDS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('change written without listing every place it must reach', ['scope_skipped'])),
        (('new code written before checking the codebase or standard library', ['ladder_bypassed'])),
        (('new helper or component written when one already exists in the codebase', ['reuse_missed'])),
        (('unrequested abstraction wrapper or boilerplate added for later use', ['bloat_added'])),
        (('bug fixed at the call site instead of once in the shared code', ['root_cause_ignored'])),
        (('trust-boundary validation or security cut to keep the code small', ['safeguard_cut'])),
        (('dependency added for a few lines of code', ['dependency_for_few_lines'])),
        (('one-liner that needs decoding', ['one_liner_needs_decode'])),
        (('new non-trivial logic left without a check', ['check_omitted'])),
        (('comment explains what the code does instead of the why', ['comment_what_not_why'])),
        (('values kept in a different form than the platform provides', ['value_reformed'])),
        (('code structure diverged from the codebase existing layers', ['structure_diverged'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility') == []


def test_review_is_frozen_dataclass():
    review = m.review_ponytail_code('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility')
    assert review.area == m.classify_pattern_area('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility')
    assert review.anti_patterns == ()
    assert review.provenance == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_ponytail_code('Read the task and list every place the change must reach before writing code; Walk the decision ladder and take the first rung that fully works; Reuse the codebase, standard library, platform, or installed dependency before writing new; Strip unrequested abstraction and boilerplate so deletion beats addition; Fix the root cause once, handle edge cases, and leave a small test for non-trivial logic; Never cut trust-boundary validation, error handling, security, or accessibility')
    out = m.format_review(review)
    assert "# Ponytail Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['change written without listing every place it must reach', 'new code written before checking the codebase or standard library', 'new helper or component written when one already exists in the codebase', 'unrequested abstraction wrapper or boilerplate added for later use', 'bug fixed at the call site instead of once in the shared code', 'trust-boundary validation or security cut to keep the code small', 'dependency added for a few lines of code', 'one-liner that needs decoding', 'new non-trivial logic left without a check', 'comment explains what the code does instead of the why', 'values kept in a different form than the platform provides', 'code structure diverged from the codebase existing layers'])
    review = m.review_ponytail_code(code)
    assert set(review.anti_patterns) == {'scope_skipped', 'ladder_bypassed', 'root_cause_ignored', 'safeguard_cut', 'bloat_added', 'reuse_missed', 'dependency_for_few_lines', 'one_liner_needs_decode', 'check_omitted', 'comment_what_not_why', 'value_reformed', 'structure_diverged'}


def test_ladder_rungs_shape():
    assert len(m.LADDER_RUNGS) == 6
    keys = [r[0] for r in m.LADDER_RUNGS]
    assert keys == ['need_to_exist', 'already_in_codebase', 'stdlib_platform', 'installed_dep', 'one_line', 'minimum_code']
    for key, description in m.LADDER_RUNGS:
        assert isinstance(key, str) and isinstance(description, str) and description


def test_walk_ladder_skips_when_not_needed():
    assert m.walk_ladder(needed=False) == 'need_to_exist'
    # Even when every cheaper option is available, an unneeded feature skips.
    assert m.walk_ladder(needed=False, in_codebase=True, stdlib_platform=True) == 'need_to_exist'


def test_walk_ladder_takes_first_available_rung():
    assert m.walk_ladder(needed=True, in_codebase=True) == 'already_in_codebase'
    assert m.walk_ladder(needed=True, stdlib_platform=True) == 'stdlib_platform'
    assert m.walk_ladder(needed=True, installed_dep=True) == 'installed_dep'
    assert m.walk_ladder(needed=True, one_line=True) == 'one_line'
    assert m.walk_ladder(needed=True) == 'minimum_code'


def test_walk_ladder_respects_rung_priority():
    # in_codebase beats a later stdlib/one_line rung even when both are available.
    assert m.walk_ladder(needed=True, in_codebase=True, stdlib_platform=True, one_line=True) == 'already_in_codebase'


def test_levels_shape():
    assert set(m.LEVELS) == {'lite', 'full', 'ultra'}
    assert m.DEFAULT_LEVEL == 'full'
    for level, behavior in m.LEVELS.items():
        assert isinstance(level, str) and isinstance(behavior, str) and behavior


def test_level_behavior_by_level():
    assert m.level_behavior('lite') == m.LEVELS['lite']
    assert m.level_behavior('full') == m.LEVELS['full']
    assert m.level_behavior('ultra') == m.LEVELS['ultra']


def test_level_behavior_defaults_to_full():
    assert m.level_behavior('nonsense') == m.LEVELS['full']
    assert m.level_behavior('') == m.LEVELS['full']


def test_provenance_constants():
    assert m.EXTRACTED == "EXTRACTED"
    assert m.INFERRED == "INFERRED"
    assert m.AMBIGUOUS == "AMBIGUOUS"
    assert m.PROVENANCE_TIERS == (m.EXTRACTED, m.INFERRED, m.AMBIGUOUS)
    assert len(m.PROVENANCE_TIERS) == 3


def test_extracted_tagged_when_exact_affirmative_present():
    # The exact affirmative phrase is present -> EXTRACTED.
    hits = m.detect_anti_patterns_with_provenance('change written without listing every place it must reach')
    assert hits == [('scope_skipped', m.EXTRACTED)]


def test_inferred_tagged_when_only_paraphrase_present():
    # A looser paraphrase fires, but the exact affirmative is absent -> INFERRED.
    hits = m.detect_anti_patterns_with_provenance('the change proceeded without first mapping its full reach')
    assert hits == [('scope_skipped', m.INFERRED)]


def test_inferred_tagged_for_ladder_bypass_paraphrase():
    hits = m.detect_anti_patterns_with_provenance('wrote new code before checking what already exists')
    assert hits == [('ladder_bypassed', m.INFERRED)]


def test_inferred_tagged_for_safeguard_cut_paraphrase():
    hits = m.detect_anti_patterns_with_provenance('dropped validation or security to shrink the code')
    assert hits == [('safeguard_cut', m.INFERRED)]


def test_inferred_tagged_for_check_omitted_paraphrase():
    hits = m.detect_anti_patterns_with_provenance('new logic added with no test or self-check')
    assert hits == [('check_omitted', m.INFERRED)]


def test_ambiguous_tagged_when_only_uncertainty_marker_present():
    # Only the weak uncertainty marker fires; no exact affirmative, no
    # inferred paraphrase -> AMBIGUOUS (flag for review, never omit).
    hits = m.detect_anti_patterns_with_provenance('the change made without clear scope')
    assert hits == [('scope_skipped', m.AMBIGUOUS)]


def test_ambiguous_tagged_for_safeguard_cut_uncertainty():
    hits = m.detect_anti_patterns_with_provenance('validation possibly trimmed for brevity')
    assert hits == [('safeguard_cut', m.AMBIGUOUS)]


def test_ambiguous_tagged_for_check_omitted_uncertainty():
    hits = m.detect_anti_patterns_with_provenance('new logic possibly untested')
    assert hits == [('check_omitted', m.AMBIGUOUS)]


def test_extracted_and_inferred_outrank_ambiguous():
    # When the exact affirmative is present, EXTRACTED wins even if an
    # ambiguous marker is also present.
    code = 'change written without listing every place it must reach, change made without clear scope'
    hits = m.detect_anti_patterns_with_provenance(code)
    assert hits == [('scope_skipped', m.EXTRACTED)]


def test_guard_suppresses_ambiguous_hit():
    # The uncertainty marker is present, but the guard (positive restatement)
    # is also present -> suppressed, no hit at all.
    code = 'the change made without clear scope, change written after listing every place it must reach'
    assert m.detect_anti_patterns_with_provenance(code) == []


def test_guard_suppresses_inferred_hit():
    # The inferred paraphrase is present, but the guard (positive restatement)
    # is also present -> suppressed, no hit at all.
    code = 'the change proceeded without first mapping its full reach, change written after listing every place it must reach'
    assert m.detect_anti_patterns_with_provenance(code) == []


def test_extracted_takes_priority_over_inferred():
    # When both the exact affirmative and a paraphrase are present, the
    # EXTRACTED path wins (it is checked first).
    code = 'change written without listing every place it must reach and the change proceeded without first mapping its full reach'
    hits = m.detect_anti_patterns_with_provenance(code)
    assert hits == [('scope_skipped', m.EXTRACTED)]


def test_provenance_pairs_align_with_anti_pattern_keys():
    code = " ".join(['change written without listing every place it must reach', 'the change proceeded without first mapping its full reach'])
    hits = m.detect_anti_patterns_with_provenance(code)
    keys = [k for k, _ in hits]
    assert keys == m.detect_anti_pattern(code)
    for key, prov in hits:
        assert prov in (m.EXTRACTED, m.INFERRED)
        assert key in m.ANTI_PATTERNS


def test_format_review_renders_provenance_tags():
    code = 'change written without listing every place it must reach; the change proceeded without first mapping its full reach'
    review = m.review_ponytail_code(code)
    out = m.format_review(review)
    assert "scope_skipped [EXTRACTED]" in out


def test_format_review_renders_inferred_tag():
    code = 'the change proceeded without first mapping its full reach'
    review = m.review_ponytail_code(code)
    out = m.format_review(review)
    assert "scope_skipped [INFERRED]" in out


def test_ponytail_scope_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_scope_decision(True)["scoped"] is True
    assert m.ponytail_scope_decision(False)["scoped"] is False


def test_ponytail_decision_ladder_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_decision_ladder_decision(True)["rung_taken"] is True
    assert m.ponytail_decision_ladder_decision(False)["rung_taken"] is False


def test_ponytail_reuse_first_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_reuse_first_decision(True)["reuse_checked"] is True
    assert m.ponytail_reuse_first_decision(False)["reuse_checked"] is False


def test_ponytail_minimal_diff_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_minimal_diff_decision(True)["minimal"] is True
    assert m.ponytail_minimal_diff_decision(False)["minimal"] is False


def test_ponytail_correctness_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_correctness_decision(True)["root_caused"] is True
    assert m.ponytail_correctness_decision(False)["root_caused"] is False


def test_ponytail_never_cut_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_never_cut_decision(True)["kept"] is True
    assert m.ponytail_never_cut_decision(False)["kept"] is False


def test_ponytail_anti_scope_skipped_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_anti_scope_skipped_decision(True)["clean"] is True
    assert m.ponytail_anti_scope_skipped_decision(False)["clean"] is False


def test_ponytail_anti_ladder_bypassed_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_anti_ladder_bypassed_decision(True)["clean"] is True
    assert m.ponytail_anti_ladder_bypassed_decision(False)["clean"] is False


def test_ponytail_anti_bloat_added_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_anti_bloat_added_decision(True)["clean"] is True
    assert m.ponytail_anti_bloat_added_decision(False)["clean"] is False


def test_ponytail_anti_root_cause_ignored_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_anti_root_cause_ignored_decision(True)["clean"] is True
    assert m.ponytail_anti_root_cause_ignored_decision(False)["clean"] is False


def test_ponytail_anti_safeguard_cut_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_anti_safeguard_cut_decision(True)["clean"] is True
    assert m.ponytail_anti_safeguard_cut_decision(False)["clean"] is False


def test_ponytail_anti_check_omitted_decision():
    import capri_runtime.ponytail_patterns as m
    assert m.ponytail_anti_check_omitted_decision(True)["clean"] is True
    assert m.ponytail_anti_check_omitted_decision(False)["clean"] is False
