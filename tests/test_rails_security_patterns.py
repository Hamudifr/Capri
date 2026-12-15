"""Tests for the Rails security patterns runtime module (S443)."""

from capri_runtime.rails_security_patterns import (
    AREA_AUTHZ, AREA_AUTH, AREA_CONFIG, AREA_SECRETS_UPLOADS, AREA_SQL,
    AREA_XSS_CSRF, ANTI_PATTERNS, PATTERN_AREAS, classify_pattern_area,
    detect_anti_pattern, format_review, review_rails_security_code,
    select_idiom,
)

AREAS = {AREA_CONFIG, AREA_AUTH, AREA_AUTHZ, AREA_SQL, AREA_XSS_CSRF, AREA_SECRETS_UPLOADS}


class TestClassification:
    def test_every_area_registered(self):
        assert set(PATTERN_AREAS) == AREAS

    def test_classify_config(self):
        assert classify_pattern_area("production config force_ssl host header") == AREA_CONFIG

    def test_classify_auth(self):
        assert classify_pattern_area("authentication has_secure_password session") == AREA_AUTH

    def test_classify_authz(self):
        assert classify_pattern_area("authorization policy ownership") == AREA_AUTHZ

    def test_classify_sql(self):
        assert classify_pattern_area("sql injection active record") == AREA_SQL

    def test_classify_xss_csrf(self):
        assert classify_pattern_area("xss csrf html_safe csp") == AREA_XSS_CSRF

    def test_classify_secrets_uploads(self):
        assert classify_pattern_area("credentials upload file parameter filter") == AREA_SECRETS_UPLOADS

    def test_classify_unknown_falls_back(self):
        assert classify_pattern_area("unrelated") == AREA_CONFIG


class TestIdioms:
    def test_idiom_non_empty(self):
        for area in AREAS:
            assert select_idiom(area)

    def test_unknown_area_falls_back(self):
        assert select_idiom("nope") == select_idiom(AREA_CONFIG)


class TestAntiPatterns:
    def test_every_anti_pattern_documented(self):
        for name in ANTI_PATTERNS:
            assert ANTI_PATTERNS[name]

    def test_raw_params_mass_assignment(self):
        assert "raw_params_mass_assignment" in detect_anti_pattern("User.new(params[:user])\n")

    def test_string_interpolated_sql(self):
        assert "string_interpolated_sql" in detect_anti_pattern("User.where(\"email = '#{params[:email]}'\")\n")

    def test_html_safe_raw(self):
        assert "html_safe_raw" in detect_anti_pattern("<%= raw @comment.body %>\n")

    def test_disabled_csrf(self):
        assert "disabled_csrf" in detect_anti_pattern("skip_before_action :verify_authenticity_token\n")

    def test_unfiltered_logs(self):
        assert "unfiltered_logs" in detect_anti_pattern("config.filter_parameters += []\n")

    def test_filtered_logs_clean(self):
        code = "config.filter_parameters += %i[passw secret token]\n"
        assert "unfiltered_logs" not in detect_anti_pattern(code)

    def test_insecure_host_header(self):
        assert "insecure_host_header" in detect_anti_pattern("config.hosts << '*'\n")

    def test_unvalidated_uploads(self):
        assert "unvalidated_uploads" in detect_anti_pattern("file.send(upload)\n")

    def test_debug_in_production(self):
        assert "debug_in_production" in detect_anti_pattern("config.consider_all_requests_local = true\n")

    def test_clean_code_no_anti(self):
        assert detect_anti_pattern("config.force_ssl = true\n") == []


class TestReview:
    def test_review_returns_dataclass(self):
        rv = review_rails_security_code("config.force_ssl = true\n")
        assert rv.area in AREAS
        assert isinstance(rv.anti_patterns, tuple)
        assert rv.idiom

    def test_review_frozen(self):
        rv = review_rails_security_code("config.force_ssl = true\n")
        try:
            rv.area = AREA_CONFIG
            raised = False
        except Exception:
            raised = True
        assert raised

    def test_review_records_anti_patterns(self):
        rv = review_rails_security_code("User.new(params[:user])\n")
        assert "raw_params_mass_assignment" in rv.anti_patterns

    def test_format_review(self):
        rv = review_rails_security_code("config.force_ssl = true\n")
        text = format_review(rv)
        assert "Rails Security Review" in text
        assert rv.area in text


def test_rails_security_patterns_production_config_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_production_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_production_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_authentication_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_authorization_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_authorization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_authorization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_sql_injection_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_sql_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_sql_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_xss_csrf_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_xss_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_xss_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_secrets_uploads_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_secrets_uploads_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_secrets_uploads_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_raw_params_mass_assignment_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_raw_params_mass_assignment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_raw_params_mass_assignment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_string_interpolated_sql_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_string_interpolated_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_string_interpolated_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_html_safe_raw_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_html_safe_raw_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_html_safe_raw_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_disabled_csrf_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_disabled_csrf_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_disabled_csrf_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_unfiltered_logs_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_unfiltered_logs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_unfiltered_logs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_insecure_host_header_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_insecure_host_header_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_insecure_host_header_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_unvalidated_uploads_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_unvalidated_uploads_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_unvalidated_uploads_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_security_patterns_anti_debug_in_production_decision():
    import capri_runtime.rails_security_patterns as m
    r1 = m.rails_security_patterns_anti_debug_in_production_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_security_patterns_anti_debug_in_production_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
