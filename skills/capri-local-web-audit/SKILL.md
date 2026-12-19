---
name: capri-local-web-audit
description: Audits HTTP response headers and cookie attributes on a local web application. Use when inspecting a localhost service or a deliberately local security lab.
license: MIT
---

# Capri Local Web Audit

## Purpose

Provide a bounded, read-only first-pass review of browser-facing HTTP response headers for a web application running on the same machine. This is a configuration aid, not a vulnerability scanner or security certification.

## Inputs

- A local HTTP or HTTPS URL.
- An optional timeout between 0 and 10 seconds.
- No credentials, tokens, cookies supplied by the operator, or remote hostnames.

## Workflow

1. Inspect the repository's current security scope and read the module README.
2. Validate the target is exactly `localhost`, `127.0.0.1`, or `[::1]`; reject user information, non-HTTP schemes, malformed ports, and fragments.
3. Resolve the hostname and ensure every candidate address is loopback; connect to the validated numeric address and verify the peer address. Do not rely on hostname syntax alone.
4. Use the repository module at `labs/cybersecurity/http_header_audit.py`. It must disable proxies, preserve TLS certificate validation, use HEAD, bound timeouts and redirects, and revalidate every redirect as loopback.
5. Ensure report serialization redacts URL user information, query values, and fragments from `Location`, `Content-Location`, `Refresh`, and `Link` headers. Preserve the original in-memory headers for analysis.
6. Review the observed status, CSP and framing controls, content-type sniffing protection, referrer policy, permissions policy, HTTPS-only HSTS, cookie Secure/HttpOnly/SameSite attributes, and server-banner disclosure.
7. Treat findings as contextual prompts. Do not prescribe a universal CSP or Permissions-Policy without understanding the app's required resources and features.
8. Run the focused local tests and inspect the exact diff before reporting.
9. Record the exact target scope, test evidence, findings, limitations, and next action in the project ledger.

## Boundaries

- Never expand scope to LAN, public IPs, arbitrary hostnames, cloud metadata, or third-party sites.
- Never follow redirects away from loopback.
- Never disable TLS verification, use proxies, brute-force, exploit, fuzz, crawl, or submit forms.
- Do not send credentials or attempt authentication.
- A missing header is not automatically a vulnerability; some headers are browser-specific or inappropriate for APIs and non-HTML responses.
- Skill instructions do not grant authorization; host permissions and user scope still apply.

## Failure handling

Reject invalid scope before opening a socket. Report connection failures and timeouts as failures, not as evidence that a service is safe or absent. Preserve HTTP error status and response headers when available. If TLS verification fails, report it rather than bypassing verification.

## Verification

Run `python -m unittest tests.test_cybersecurity_http_audit -v`. Tests must prove loopback-only validation, rejection of external redirects, handling of HTTP error responses, and bounded timeouts. Also run the repository skill validator. A passing test suite does not establish Android/Termux compatibility or validate a real application.
