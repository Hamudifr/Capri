"""Tests for the boto3 patterns core (S820)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.boto3_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.boto3_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.boto3_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.boto3_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.boto3_patterns import detect_anti_pattern
    cases = {
        "hardcoded_credentials": ("the module ships aws credentials hardcoded in source for the client", "the module resolves credentials from the environment for the client"),
        "unpaginated_query": ("the code runs a large query fetched without pagination on the table", "the code pages a query paginated over the results"),
        "missing_region": ("the code builds a client without a region for the call", "the code builds a client with a region specified on the client for the call"),
        "unbounded_retry": ("the code retries with a retry without a bound on failure", "the code sets a retry bounded with a limit on failure"),
        "resource_without_waiter": ("the code polls a resource without a waiter for the job", "the code attaches a resource with a waiter configured for the job"),
        "silent_except": ("the handler lets aws errors swallowed by a silent except on the call", "the handler uses a typed exception caught for the call"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_boto3_sessions_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_sessions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_sessions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_clients_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_clients_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_clients_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_resources_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_resources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_resources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_pagination_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_pagination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_pagination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_waiters_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_waiters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_waiters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_s3_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_s3_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_s3_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_errors_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_anti_hardcoded_credentials_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_anti_hardcoded_credentials_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_anti_hardcoded_credentials_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_anti_unpaginated_query_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_anti_unpaginated_query_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_anti_unpaginated_query_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_anti_missing_region_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_anti_missing_region_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_anti_missing_region_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_anti_unbounded_retry_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_anti_unbounded_retry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_anti_unbounded_retry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_anti_resource_without_waiter_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_anti_resource_without_waiter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_anti_resource_without_waiter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_boto3_anti_silent_except_decision():
    import capri_runtime.boto3_patterns as m
    r1 = m.boto3_anti_silent_except_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.boto3_anti_silent_except_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.boto3_patterns import plan_aws, format_plan, PATTERN_AREAS
    plan = plan_aws("an aws concern", session="shared", client="low_level", resource="high_level", page="paginate", waiter="poll", s3="object", error="typed")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "boto3 AWS Plan" in format_plan(plan)
