# Retry Idempotency — WARM, current principle
Compiled from knowledge-code during the 2026-12-20 repo revamp; general rule canonical, module specifics in git history.

Retry only idempotent operations, with backoff and a cap.
Every retryable action carries an idempotency key.
Fail closed on ambiguity; a duplicate effect is worse than a delay.

## Exactly-once messaging
Judge each message once: deduplicate on stable identity before judging, replay safely after restart, and never double-count a redelivery.
