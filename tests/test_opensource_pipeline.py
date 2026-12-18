"""Tests for capri_runtime.opensource_pipeline (S350)."""
from capri_runtime.opensource_pipeline import (
    scan_secrets,
    scan_pii,
    scan_internal_refs,
    check_dangerous_files,
    check_config,
    sanitize_scan,
    sanitize_verdict,
    redact_secret,
)


# --- secrets -------------------------------------------------------

def test_scan_secrets_aws_and_github():
    text = "aws=AKIAIOSFODNN7EXAMPLE\nt=ghp_abcdefghijklmnopqrstuvwxyz0123456789AB\n"
    labels = {h["label"] for h in scan_secrets(text)}
    assert "AWS access key" in labels
    assert "GitHub token" in labels


def test_scan_secrets_inline_assignment():
    hits = scan_secrets("api_key = supersecretvalue123\n")
    assert any("inline secret assignment" in h["label"] for h in hits)
    assert hits[0]["line"] == 1


def test_scan_secrets_private_key():
    hits = scan_secrets("-----BEGIN RSA PRIVATE KEY-----\nMIIB\n")
    assert any("private key block" in h["label"] for h in hits)


def test_scan_secrets_clean():
    assert scan_secrets("print('hello world')\n") == []


# --- PII ----------------------------------------------------------

def test_scan_pii():
    p = scan_pii("email admin@example.com phone 555-123-4567\n")
    labels = {h["label"] for h in p}
    assert "email address" in labels
    assert "phone number" in labels


def test_scan_pii_clean():
    assert scan_pii("a plain sentence with no data\n") == []


# --- internal references -------------------------------------------

def test_scan_internal_refs():
    i = scan_internal_refs("path /home/alice/x host db.internal\n")
    labels = {h["label"] for h in i}
    assert "local home path" in labels
    assert "internal domain" in labels


def test_scan_internal_refs_clean():
    assert scan_internal_refs("no internal refs here\n") == []


# --- dangerous files ------------------------------------------------

def test_check_dangerous_files():
    flagged = check_dangerous_files([".env", "id_rsa", "certs/key.pem", "src/main.py"])
    assert flagged == [".env", "id_rsa", "certs/key.pem"]


def test_check_dangerous_files_env_example_allowed():
    assert check_dangerous_files([".env.example", "README.md"]) == []


def test_check_dangerous_files_credentials():
    flagged = check_dangerous_files(["config/credentials.json", "secrets.json"])
    assert flagged == ["config/credentials.json", "secrets.json"]


# --- config --------------------------------------------------------

def test_check_config_missing_env_example():
    assert check_config({"src/main.py": "x"}) == ["Missing .env.example to parameterize secrets"]


def test_check_config_present():
    assert check_config({".env.example": "K=v", "src/main.py": "x"}) == []


# --- scan / verdict ------------------------------------------------

CLEAN = {"src/main.py": "print('hello')\n", ".env.example": "K=v\n"}


def test_sanitize_scan_clean_pass():
    findings = sanitize_scan(CLEAN)
    assert findings == []
    assert sanitize_verdict(findings) == "PASS"


def test_sanitize_scan_critical_fail():
    bad = {".env": "TOKEN=abcdef123456\n", "src/main.py": "print(1)\n"}
    findings = sanitize_scan(bad)
    assert sanitize_verdict(findings) == "FAIL"
    assert any(f.severity == "CRITICAL" for f in findings)


def test_sanitize_scan_warning_only():
    findings = sanitize_scan({"src/main.py": "print('ok')\n"})
    assert findings
    assert all(f.severity == "WARNING" for f in findings)
    assert sanitize_verdict(findings) == "PASS WITH WARNINGS"


def test_sanitize_scan_findings_have_fields():
    bad = {".env": "TOKEN=abcdef123456\n"}
    findings = sanitize_scan(bad)
    as_dicts = [f.as_dict() for f in findings]
    assert all({"category", "severity", "file", "line", "detail"} <= set(d) for d in as_dicts)


def test_sanitize_scan_records_line_numbers():
    bad = {"config.txt": "line one\npassword = averylongsecretvalue\n"}
    findings = sanitize_scan(bad)
    text_findings = [f for f in findings if f.category == "text"]
    assert any(f.line == 2 for f in text_findings)


def test_redact_secret():
    assert redact_secret("AKIAIOSFODNN7EXAMPLE") == "<REDACTED>"
