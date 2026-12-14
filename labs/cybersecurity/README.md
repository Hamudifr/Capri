# Capri Cybersecurity Playground: local HTTP header audit

This module is a read-only configuration inspector for a web application running on the same machine.

## Safety contract

- Accepts only `localhost`, `127.0.0.1`, and `[::1]` targets.
- Resolves hostnames before connecting, rejects any non-loopback address, connects to the validated numeric address, and checks the connected peer.
- Revalidates every redirect and blocks any redirect outside loopback.
- Disables environment-configured proxies.
- Uses HTTPS with the standard certificate-verifying SSL context.
- Sends `HEAD`, not `GET`, and does not download the response body.
- Uses a bounded timeout and a maximum of three redirects.
- Redacts URL user information, query values, and fragments from report URLs and URL-bearing `Location`, `Content-Location`, `Refresh`, and `Link` response headers.
- Does not accept credentials in URLs or send authentication headers.

## Run

From the repository root:

```bash
python labs/cybersecurity/http_header_audit.py http://127.0.0.1:8000/
python labs/cybersecurity/http_header_audit.py http://localhost:8000/ --json
```

The target must be a local service you own or are explicitly authorized to assess. An observed missing header is a configuration finding, not proof of an exploitable vulnerability. Header suitability depends on application behavior, and the tool does not inspect TLS configuration, HTML, JavaScript, routing, authentication, or application logic.

## Test

```bash
python -m unittest tests.test_cybersecurity_http_audit -v
```

The tests start a temporary HTTP server bound to `127.0.0.1` and never contact external hosts. They cover bounded redirect chains/loops and URL-secret redaction in supported URL-bearing headers.

## References

- Python `urllib.request`: https://docs.python.org/3/library/urllib.request.html
- OWASP HTTP Headers Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html
- OWASP Secure Headers Project: https://secure-headers-project.owasp.org/best-practices/
