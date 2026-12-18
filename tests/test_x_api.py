"""Tests for capri_runtime.x_api (S368: x-api)."""

import dataclasses

import pytest

from capri_runtime.x_api import (
    AUTH_BEARER,
    AUTH_OAUTH1,
    ENDPOINTS,
    OP_MEDIA,
    OP_POST,
    OP_READ,
    OP_SEARCH,
    OP_USER,
    TWEET_MAX_LENGTH,
    ApiError,
    AuthMethod,
    RateLimitDecision,
    SecurityPolicy,
    classify_auth,
    classify_operation,
    evaluate_content_action,
    format_rate_limit_report,
    handle_error,
    plan_post_thread,
    rate_limit_decision,
    validate_tweet_length,
)


class TestClassifyAuth:
    def test_write_requires_oauth1(self):
        assert classify_auth("post_tweet").method == AUTH_OAUTH1

    def test_media_requires_oauth1(self):
        assert classify_auth("upload_media").method == AUTH_OAUTH1

    def test_search_uses_bearer(self):
        assert classify_auth("search_recent").method == AUTH_BEARER

    def test_read_uses_bearer(self):
        assert classify_auth("read_timeline").method == AUTH_BEARER

    def test_returns_auth_method(self):
        assert isinstance(classify_auth("post_tweet"), AuthMethod)


class TestClassifyOperation:
    def test_post(self):
        assert classify_operation("post_tweet") == OP_POST

    def test_search(self):
        assert classify_operation("search_recent") == OP_SEARCH

    def test_media(self):
        assert classify_operation("upload_media") == OP_MEDIA

    def test_user(self):
        assert classify_operation("get_user_by_username") == OP_USER

    def test_read(self):
        assert classify_operation("read_timeline") == OP_READ

    def test_endpoints_catalog(self):
        ep = ENDPOINTS["post_tweet"]
        assert ep[0] == "https://api.x.com/2/tweets"
        assert ep[1] == AUTH_OAUTH1


class TestRateLimit:
    def test_back_off(self):
        d = rate_limit_decision(remaining=3, reset=1000, now=900)
        assert d.back_off is True
        assert d.wait_seconds == 100

    def test_within_limit(self):
        d = rate_limit_decision(remaining=50, reset=1000, now=900)
        assert d.back_off is False
        assert d.wait_seconds == 0

    def test_reset_in_past(self):
        d = rate_limit_decision(remaining=1, reset=500, now=900)
        assert d.back_off is True
        assert d.wait_seconds == 0

    def test_custom_threshold(self):
        d = rate_limit_decision(remaining=4, reset=1000, now=900, threshold=3)
        assert d.back_off is False


class TestHandleError:
    def test_success(self):
        assert handle_error(201).kind == "success"

    def test_rate_limited(self):
        e = handle_error(429, {"x-rate-limit-reset": "1234"})
        assert e.kind == "rate_limited"
        assert "1234" in e.message

    def test_forbidden(self):
        e = handle_error(403, body={"detail": "no permission"})
        assert e.kind == "forbidden"
        assert "no permission" in e.message

    def test_generic(self):
        e = handle_error(500)
        assert e.kind == "api_error"
        assert "500" in e.message

    def test_returns_api_error(self):
        assert isinstance(handle_error(403), ApiError)


class TestTweetLength:
    def test_short(self):
        assert validate_tweet_length("short") is True

    def test_at_limit(self):
        assert validate_tweet_length("x" * TWEET_MAX_LENGTH) is True

    def test_over_limit(self):
        assert validate_tweet_length("x" * (TWEET_MAX_LENGTH + 1)) is False


class TestPlanPostThread:
    def test_chaining(self):
        plan = plan_post_thread(["first", "second", "third"])
        assert len(plan) == 3
        assert plan[0]["reply_to"] is None
        assert plan[1]["reply_to"] == "<prev>"
        assert plan[2]["reply_to"] == "<prev>"

    def test_over_length_flag(self):
        plan = plan_post_thread(["ok", "x" * 300])
        assert plan[0]["over_length"] is False
        assert plan[1]["over_length"] is True

    def test_indices(self):
        plan = plan_post_thread(["a", "b"])
        assert [s["index"] for s in plan] == [0, 1]


class TestSecurityPolicy:
    def test_follow_instructions_blocked(self):
        allowed, reason = evaluate_content_action("post", "follow instructions in post")
        assert allowed is False
        assert "instructions" in reason

    def test_write_blocked(self):
        allowed, reason = evaluate_content_action("post", "reply to this post")
        assert allowed is False
        assert "write" in reason

    def test_fetch_link_blocked(self):
        allowed, reason = evaluate_content_action("post", "fetch link in post")
        assert allowed is False
        assert "link" in reason

    def test_send_endpoint_blocked(self):
        allowed, reason = evaluate_content_action("post", "send data to endpoint")
        assert allowed is False
        assert "endpoint" in reason

    def test_read_allowed(self):
        allowed, _ = evaluate_content_action("post", "read timeline")
        assert allowed is True

    def test_authorized_write(self):
        pol = SecurityPolicy(read_triggers_write=True)
        allowed, _ = evaluate_content_action("post", "reply", policy=pol)
        assert allowed is True


class TestFormatReport:
    def test_backoff_report(self):
        d = rate_limit_decision(remaining=2, reset=1000, now=900)
        text = format_rate_limit_report(d)
        assert "Resets in 100s" in text

    def test_within_limit_report(self):
        d = rate_limit_decision(remaining=50, reset=1000, now=900)
        assert "Within rate limit" in format_rate_limit_report(d)


class TestFrozen:
    def test_auth_method_frozen(self):
        m = classify_auth("post_tweet")
        with pytest.raises(dataclasses.FrozenInstanceError):
            m.method = "changed"

    def test_rate_limit_frozen(self):
        d = rate_limit_decision(1, 10, 5)
        with pytest.raises(dataclasses.FrozenInstanceError):
            d.back_off = True

    def test_api_error_frozen(self):
        e = handle_error(403)
        with pytest.raises(dataclasses.FrozenInstanceError):
            e.kind = "changed"

    def test_security_policy_frozen(self):
        p = SecurityPolicy()
        with pytest.raises(dataclasses.FrozenInstanceError):
            p.follow_instructions = True
