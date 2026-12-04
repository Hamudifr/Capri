"""Tests for connections_optimizer_patterns."""

import pytest

from capri_runtime import connections_optimizer_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INPUT, m.AREA_INVENTORY, m.AREA_PRUNE,
        m.AREA_KEEP, m.AREA_EXPAND, m.AREA_CHANNEL,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INPUT", "AREA_INVENTORY", "AREA_PRUNE",
        "AREA_KEEP", "AREA_EXPAND", "AREA_CHANNEL",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('capture priorities and do-not-touch constraints') == m.AREA_INPUT
    assert m.classify_pattern_area('pull the full following and connection inventory') == m.AREA_INVENTORY
    assert m.classify_pattern_area('score prune candidates with explicit reasons') == m.AREA_PRUNE
    assert m.classify_pattern_area('score keep candidates with explicit reasons') == m.AREA_KEEP
    assert m.classify_pattern_area('rank expansion candidates by warm paths') == m.AREA_EXPAND
    assert m.classify_pattern_area('match the channel to the warmth and context') == m.AREA_CHANNEL


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INPUT) == m.IDIOMS[m.AREA_INPUT]
    assert m.select_idiom(m.AREA_INVENTORY) == m.IDIOMS[m.AREA_INVENTORY]
    assert m.select_idiom(m.AREA_PRUNE) == m.IDIOMS[m.AREA_PRUNE]
    assert m.select_idiom(m.AREA_KEEP) == m.IDIOMS[m.AREA_KEEP]
    assert m.select_idiom(m.AREA_EXPAND) == m.IDIOMS[m.AREA_EXPAND]
    assert m.select_idiom(m.AREA_CHANNEL) == m.IDIOMS[m.AREA_CHANNEL]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('connections pruned automatically without review', ['blind_auto_prune'])),
        (('followers pruned instead of only accounts the user follows', ['followers_pruned'])),
        (('drafts auto-sent without explicit user action', ['auto_send_outreach'])),
        (('decisions driven by raw follower count over signal quality', ['follower_count_over_signal'])),
        (('one-way follows penalized equally with mutuals', ['one_way_penalty_ignored'])),
        (('a dm forced when email or no outreach is the right move', ['channel_forced'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The optimizer pulls the inventory, scores prune and keep candidates with reasons, and drafts outreach in the user voice.') == []


def test_review_is_frozen_dataclass():
    review = m.review_connections_optimizer_code('The optimizer pulls the inventory, scores prune and keep candidates with reasons, and drafts outreach in the user voice.')
    assert review.area == m.classify_pattern_area('The optimizer pulls the inventory, scores prune and keep candidates with reasons, and drafts outreach in the user voice.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_connections_optimizer_code('The optimizer pulls the inventory, scores prune and keep candidates with reasons, and drafts outreach in the user voice.')
    out = m.format_review(review)
    assert "# Connections Optimizer Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['connections pruned automatically without review', 'followers pruned instead of only accounts the user follows', 'drafts auto-sent without explicit user action', 'decisions driven by raw follower count over signal quality', 'one-way follows penalized equally with mutuals', 'a dm forced when email or no outreach is the right move'])
    review = m.review_connections_optimizer_code(code)
    assert set(review.anti_patterns) == {'channel_forced', 'one_way_penalty_ignored', 'followers_pruned', 'auto_send_outreach', 'follower_count_over_signal', 'blind_auto_prune'}


def test_connections_optimizer_patterns_capture_constraints_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_capture_constraints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_capture_constraints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_pull_inventory_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_pull_inventory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_pull_inventory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_score_prune_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_score_prune_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_score_prune_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_score_keep_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_score_keep_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_score_keep_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_rank_expand_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_rank_expand_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_rank_expand_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_match_channel_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_match_channel_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_match_channel_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_anti_blind_auto_prune_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_anti_blind_auto_prune_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_anti_blind_auto_prune_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_anti_followers_pruned_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_anti_followers_pruned_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_anti_followers_pruned_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_anti_auto_send_outreach_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_anti_auto_send_outreach_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_anti_auto_send_outreach_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_anti_follower_count_over_signal_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_anti_follower_count_over_signal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_anti_follower_count_over_signal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_anti_one_way_penalty_ignored_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_anti_one_way_penalty_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_anti_one_way_penalty_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_connections_optimizer_patterns_anti_channel_forced_decision():
    import capri_runtime.connections_optimizer_patterns as m
    r1 = m.connections_optimizer_patterns_anti_channel_forced_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.connections_optimizer_patterns_anti_channel_forced_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
