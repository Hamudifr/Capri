"""Tests for capri_runtime.web_perimeter_audit (S365: web-perimeter-owasp-2025-audit)."""

import pytest

from capri_runtime.web_perimeter_audit import (
    PERIMETER_LEAD_MAP,
    SEVERITY_CRITICAL,
    SEVERITY_HIGH,
    SEVERITY_LOW,
    SEVERITY_MEDIUM,
    UNVERIFIED_AREAS,
    Finding,
    audit_perimeter,
    cache_isolation_proven,
    check_cache_poisoning,
    check_cors_reflection,
    check_csp,
    check_docker_compose,
    check_env_artifact,
    check_error_surface,
    check_git_config,
    check_git_head,
    check_hsts,
    check_lockfile,
    check_npmrc,
    check_session_cookie,
    format_audit,
    validate_cache_buster,
)


class TestCacheBuster:
    def test_valid(self):
        assert validate_cache_buster("deadbeef01234567") is True

    def test_uppercase_invalid(self):
        assert validate_cache_buster("DEADBEEF01234567") is False

    def test_short_invalid(self):
        assert validate_cache_buster("short") is False

    def test_empty_invalid(self):
        assert validate_cache_buster("") is False


class TestCacheIsolation:
    def test_hit_then_miss(self):
        hit = ["cf-cache-status: HIT", "age: 12"]
        miss = ["cf-cache-status: MISS"]
        assert cache_isolation_proven(hit, miss) is True

    def test_no_hit_on_a(self):
        miss = ["cf-cache-status: MISS"]
        assert cache_isolation_proven(miss, miss) is False

    def test_b_is_hit(self):
        hit = ["cf-cache-status: HIT"]
        assert cache_isolation_proven(hit, hit) is False

    def test_cloudfront_hit(self):
        assert cache_isolation_proven(
            ["x-cache: Hit from cloudfront"], ["cf-cache-status: MISS"]
        ) is True


class TestArtifactSignatures:
    def test_git_head_ref(self):
        assert check_git_head(200, "ref: refs/heads/main\n") is True

    def test_git_head_sha(self):
        assert check_git_head(200, "0123456789abcdef0123456789abcdef01234567\n") is True

    def test_git_head_garbage(self):
        assert check_git_head(200, "not a git head\n") is False

    def test_git_head_forbidden(self):
        assert check_git_head(403, "ref: refs/heads/main\n") is False

    def test_git_config(self):
        assert check_git_config(200, "[core]\n[remote \"origin\"]\n") is True

    def test_git_config_no_section(self):
        assert check_git_config(200, "hello") is False

    def test_docker_compose(self):
        assert check_docker_compose(200, "services:\n  web:\n") is True

    def test_docker_compose_missing(self):
        assert check_docker_compose(200, "no services here") is False

    def test_env_artifact(self):
        assert check_env_artifact(200, "DATABASE_URL=x\nSECRET=y\n") is True

    def test_env_artifact_html(self):
        assert check_env_artifact(200, "<!DOCTYPE html><html>") is False

    def test_env_artifact_plain(self):
        assert check_env_artifact(200, "plain text no env") is False


class TestCors:
    def test_reflection_with_credentials_critical(self):
        assert check_cors_reflection(
            "https://evil-probe.invalid", True, "https://evil-probe.invalid"
        ) == SEVERITY_CRITICAL

    def test_reflection_without_credentials_high(self):
        assert check_cors_reflection(
            "https://evil-probe.invalid", False, "https://evil-probe.invalid"
        ) == SEVERITY_HIGH

    def test_no_reflection(self):
        assert check_cors_reflection(
            "https://good.example", True, "https://evil-probe.invalid"
        ) == "OK"


class TestCachePoisoning:
    def test_high_replay(self):
        probe_h = ["Location: https://cache-probe.invalid/app.js"]
        probe_b = "<link href='https://cache-probe.invalid/app.js'>"
        clean_h = ["cf-cache-status: HIT"]
        clean_b = "<link href='https://cache-probe.invalid/app.js'>"
        assert check_cache_poisoning(
            probe_h, probe_b, clean_h, clean_b, "cache-probe.invalid"
        ) == SEVERITY_HIGH

    def test_medium_reflection_only(self):
        probe_h = ["Location: https://cache-probe.invalid/app.js"]
        probe_b = "<link href='https://cache-probe.invalid/app.js'>"
        assert check_cache_poisoning(
            probe_h, probe_b, ["cf-cache-status: MISS"], probe_b,
            "cache-probe.invalid",
        ) == SEVERITY_MEDIUM

    def test_no_reflection(self):
        assert check_cache_poisoning(
            ["Location: clean"], "clean body", ["cf-cache-status: HIT"], "clean",
            "cache-probe.invalid",
        ) == "OK"


class TestSupplyChain:
    def test_lockfile_exposed(self):
        assert check_lockfile(200) is True

    def test_lockfile_404(self):
        assert check_lockfile(404) is False

    def test_lockfile_403(self):
        assert check_lockfile(403) is False

    def test_npmrc_registry(self):
        assert check_npmrc(200, "registry=https://registry.npmjs.org\n") is True

    def test_npmrc_token(self):
        assert check_npmrc(200, "//user:_authToken=abc\n") is True

    def test_npmrc_html(self):
        assert check_npmrc(200, "<html>not config</html>") is False


class TestTransport:
    def test_hsts_ok(self):
        assert check_hsts({"Strict-Transport-Security": "max-age=31536000"}) == (
            True,
            "HSTS present with max-age",
        )

    def test_hsts_no_max_age(self):
        assert check_hsts({"Strict-Transport-Security": "includeSubDomains"})[0] is False

    def test_hsts_missing(self):
        assert check_hsts({"X-Other": "x"})[0] is False

    def test_csp_complete(self):
        ok, issues = check_csp(
            "default-src 'self'; script-src 'nonce-x'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'self'"
        )
        assert ok is True and issues == []

    def test_csp_unsafe_eval(self):
        ok, issues = check_csp("default-src 'self'; script-src 'unsafe-eval' 'unsafe-inline'")
        assert ok is False and any("unsafe-eval" in i for i in issues)

    def test_csp_strict_dynamic_ok(self):
        ok, issues = check_csp(
            "default-src 'self'; script-src 'unsafe-inline' 'strict-dynamic'; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
        )
        assert ok is True


class TestSessionCookie:
    def test_hardened(self):
        assert check_session_cookie("session=abc; HttpOnly; Secure; SameSite=Lax") == (
            True,
            [],
        )

    def test_missing_flags(self):
        ok, issues = check_session_cookie("session=abc")
        assert ok is False
        assert any("HttpOnly" in i for i in issues)
        assert any("Secure" in i for i in issues)


class TestErrorSurface:
    def test_traceback(self):
        assert check_error_surface(500, "Traceback (most recent call last):") is True

    def test_node_modules(self):
        assert check_error_surface(500, "node_modules/foo") is True

    def test_clean_error(self):
        assert check_error_surface(500, "clean error page") is False

    def test_200_not_leak(self):
        assert check_error_surface(200, "Traceback") is False


class TestAuditPerimeter:
    def test_multiple_findings(self):
        findings = audit_perimeter({
            "git_head": {"status": 200, "body": "ref: refs/heads/main\n"},
            "cors": {
                "allow_origin": "https://evil-probe.invalid",
                "allow_credentials": True,
                "probe_origin": "https://evil-probe.invalid",
            },
            "hsts": {"headers": {"X-Other": "x"}},
            "lockfile": {"status": 200},
        })
        assert len(findings) >= 4

    def test_clean_perimeter_no_findings(self):
        findings = audit_perimeter({
            "git_head": {"status": 404, "body": ""},
            "lockfile": {"status": 404},
            "cors": {
                "allow_origin": "https://good.example",
                "allow_credentials": False,
                "probe_origin": "https://evil-probe.invalid",
            },
        })
        assert findings == []

    def test_finding_owasp_mapping(self):
        findings = audit_perimeter({
            "cors": {
                "allow_origin": "https://evil-probe.invalid",
                "allow_credentials": True,
                "probe_origin": "https://evil-probe.invalid",
            },
        })
        assert findings[0].owasp == "A01 / A02:2025"


class TestFormatAudit:
    def test_report_structure(self):
        findings = audit_perimeter({
            "git_head": {"status": 200, "body": "ref: refs/heads/main\n"},
        })
        text = format_audit(findings)
        assert "Web Perimeter Security Audit" in text
        assert "Findings" in text
        assert "Unverified by Perimeter Probing" in text

    def test_summary_counts(self):
        findings = audit_perimeter({
            "cors": {
                "allow_origin": "https://evil-probe.invalid",
                "allow_credentials": True,
                "probe_origin": "https://evil-probe.invalid",
            },
        })
        text = format_audit(findings)
        assert "CRITICAL: 1" in text

    def test_empty_findings(self):
        text = format_audit([])
        assert "No perimeter findings." in text
        assert "Unverified by Perimeter Probing" in text

    def test_severity_ordering(self):
        findings = audit_perimeter({
            "cors": {
                "allow_origin": "https://evil-probe.invalid",
                "allow_credentials": True,
                "probe_origin": "https://evil-probe.invalid",
            },
            "lockfile": {"status": 200},
        })
        text = format_audit(findings)
        assert text.index("CORS arbitrary-origin reflection") < text.index(
            "lockfile exposure"
        )

    def test_unverified_areas_listed(self):
        text = format_audit([])
        for area, _ in UNVERIFIED_AREAS:
            assert area in text


class TestConstants:
    def test_lead_map_covers_leads(self):
        for lead in ("exposed_artifacts", "cors", "web_cache_poisoning",
                     "supply_chain", "transport", "crawler_boundary",
                     "session_cookie", "error_surface"):
            assert lead in PERIMETER_LEAD_MAP

    def test_unverified_areas(self):
        assert len(UNVERIFIED_AREAS) == 4


class TestFrozen:
    def test_finding_frozen(self):
        f = Finding("c", SEVERITY_LOW, "cors", "d")
        with pytest.raises(Exception):
            f.severity = SEVERITY_HIGH
