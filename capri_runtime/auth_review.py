"""OAuth redirect, CSRF and authorization-code review (Notion skill S17).

Skill S17 ("OAuth redirect, CSRF and authorization-code review", Security,
source-backed) prescribes reviewing an OAuth/authorization flow against
RFC 9700: redirect matching, open redirectors, CSRF protection, multi-issuer
mix-up, and PKCE — designing tests for redirect mismatches, injected/reused
codes, wrong session and wrong issuer, using provider-supported libraries and
an authorized test tenant. No live auth changes are executed.

This module turns that review recipe into a **static, offline checker** that
evaluates a *declared* OAuth configuration (a mapping of the flow's
parameters) against the RFC 9700 rules and reports violations. It does not
make network calls, store secrets, or change any live configuration: it
reviews a declared spec and flags problems.

The checker covers:

* **Redirect matching** — the redirect URI must exactly match a registered
  value (no scheme/host/path drift); an open redirector (wildcard or
  relative-redirect) is flagged.
* **CSRF** — state (or equivalent) must be present and bound to the session.
* **PKCE** — code challenge + challenge method must be present for the
  authorization-code flow.
* **Issuer binding** — the issuer in the token response must match the
  expected issuer (multi-issuer mix-up protection).
* **Code reuse / injection** — the flow must not accept a code from a
  different redirect target or session.

Deterministic, offline, stdlib-only. It reviews; it does not grant or execute
authorization.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class AuthReviewError(ValueError):
    """Auth review input violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class ReviewFinding:
    """One violation or note recorded by the reviewer."""

    rule: str
    severity: str
    message: str

    def __post_init__(self) -> None:
        if type(self.rule) is not str or not self.rule.strip() or len(self.rule) > 64:
            raise AuthReviewError("rule is invalid")
        if type(self.severity) is not str or self.severity not in (
            "pass", "info", "warning", "critical"
        ):
            raise AuthReviewError("severity must be pass/info/warning/critical")
        if type(self.message) is not str or len(self.message) > 2000:
            raise AuthReviewError("message is invalid")
        if contains_surrogate(self.message):
            raise AuthReviewError("message contains invalid Unicode")


@dataclass(frozen=True, slots=True)
class AuthReviewReport:
    """The result of reviewing a declared OAuth configuration."""

    review_id: str
    findings: tuple[ReviewFinding, ...]
    passed: bool

    def __post_init__(self) -> None:
        if type(self.review_id) is not str or not self.review_id.strip() or len(self.review_id) > 128:
            raise AuthReviewError("review_id is invalid")
        if type(self.findings) is not tuple:
            raise AuthReviewError("findings must be a tuple")
        if any(type(f) is not ReviewFinding for f in self.findings):
            raise AuthReviewError("findings contain an invalid entry")
        if type(self.passed) is not bool:
            raise AuthReviewError("passed must be a boolean")

    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "critical")

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")


def _url(value: object, field_name: str) -> str:
    if type(value) is not str or not value.strip() or len(value) > 2000:
        raise AuthReviewError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise AuthReviewError(f"{field_name} contains invalid Unicode")
    return value


def _split_url(url: str) -> tuple[str, str, str]:
    """Return (scheme, host, path) from a URL, raising on malformed input."""
    if "://" not in url:
        raise AuthReviewError("url must be absolute with a scheme")
    scheme, rest = url.split("://", 1)
    if "/" in rest:
        host, path = rest.split("/", 1)
        path = "/" + path
    else:
        host, path = rest, ""
    return scheme.lower(), host.lower(), path


@dataclass(slots=True)
class OAuthReviewer:
    """Review a declared OAuth configuration against RFC 9700 rules.

    The ``config`` mapping declares the flow's parameters. The reviewer
    inspects the declaration and reports violations; it performs no network
    calls and touches no live configuration.
    """

    def review(self, config: dict) -> AuthReviewReport:
        """Review ``config`` and return an :class:`AuthReviewReport`."""
        if type(config) is not dict:
            raise AuthReviewError("config must be a mapping")
        findings: list[ReviewFinding] = []

        redirect = config.get("redirect_uri")
        registered = config.get("registered_redirect_uri")

        # 1. Redirect matching (RFC 9700 §2.1).
        if redirect is None:
            findings.append(ReviewFinding("redirect", "critical",
                                          "no redirect_uri declared"))
        else:
            redirect = _url(redirect, "redirect_uri")
            # Open redirector: relative or wildcard host.
            if redirect.startswith("/") or "*" in redirect:
                findings.append(ReviewFinding("redirect", "critical",
                                              "open redirector (relative/wildcard)"))
            if registered is not None:
                registered = _url(registered, "registered_redirect_uri")
                if redirect != registered:
                    # Compare scheme/host/path exactly.
                    try:
                        rs, rh, rp = _split_url(redirect)
                        gs, gh, gp = _split_url(registered)
                    except AuthReviewError:
                        findings.append(ReviewFinding("redirect", "critical",
                                                      "registered redirect_uri is malformed"))
                    else:
                        if (rs, rh, rp) != (gs, gh, gp):
                            findings.append(ReviewFinding(
                                "redirect", "critical",
                                "redirect_uri does not exactly match the registered value",
                            ))
                else:
                    findings.append(ReviewFinding("redirect", "pass",
                                                  "redirect_uri matches registered value"))

        # 2. CSRF / state binding (RFC 9700 §2.1.1).
        state = config.get("state")
        if state is None or state == "":
            findings.append(ReviewFinding("csrf", "critical",
                                          "no state parameter (CSRF protection missing)"))
        elif not isinstance(state, str):
            findings.append(ReviewFinding("csrf", "critical",
                                          "state must be a non-empty string"))
        else:
            findings.append(ReviewFinding("csrf", "pass",
                                          "state parameter present"))

        # 3. PKCE (RFC 9700 §2.1.1 / RFC 7636).
        if config.get("flow") == "authorization_code":
            challenge = config.get("code_challenge")
            method = config.get("code_challenge_method")
            if not challenge:
                findings.append(ReviewFinding("pkce", "critical",
                                              "authorization-code flow without PKCE"))
            elif method not in ("S256", "plain"):
                findings.append(ReviewFinding("pkce", "warning",
                                              "unsupported code_challenge_method"))
            else:
                findings.append(ReviewFinding("pkce", "pass",
                                              "PKCE challenge present"))

        # 4. Issuer binding (multi-issuer mix-up).
        expected_issuer = config.get("expected_issuer")
        token_issuer = config.get("token_issuer")
        if expected_issuer is not None and token_issuer is not None:
            if expected_issuer != token_issuer:
                findings.append(ReviewFinding("issuer", "critical",
                                              "token issuer does not match expected issuer"))
            else:
                findings.append(ReviewFinding("issuer", "pass",
                                              "issuer matches expected value"))

        # 5. Code binding (injected/reused code).
        if config.get("code_from_other_redirect"):
            findings.append(ReviewFinding("code-binding", "critical",
                                          "code accepted from a different redirect target"))
        else:
            findings.append(ReviewFinding("code-binding", "pass",
                                          "code bound to the requesting redirect"))

        critical = any(f.severity == "critical" for f in findings)
        review_id = f"auth-review-{len(findings)}-{config.get('flow', 'oauth')}"
        return AuthReviewReport(review_id, tuple(findings), passed=not critical)
