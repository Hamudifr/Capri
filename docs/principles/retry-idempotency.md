# Retry Idempotency — WARM, current principle
Compiled from knowledge-code during the 2026-12-20 repo revamp; general rule canonical, module specifics in git history.

Retry only idempotent operations, with backoff and a cap.
Every retryable action carries an idempotency key.
Fail closed on ambiguity; a duplicate effect is worse than a delay.
