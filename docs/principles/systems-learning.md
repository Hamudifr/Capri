# Systems Learning — WARM, current principle
Compiled general rule; module specifics live with the code.

Principle: language follows the constraint — ownership and zero-cost abstraction where safety/performance bind, Python where iteration speed binds.
Parity contracts (exact stdout/exit behaviour) are how a rewrite proves itself.

## Toolchain, smoke, verify
Pin the toolchain and verify locally with the same checks CI runs; a smoke test that is waived is recorded waived, never verified.
Local verification mirrors CI gates (compile, lint, tests, doctor) so red is found before push.
C/Rust removal landed in the revamp c-rust stage (#498); separate-repo candidate if revived, never a long-lived branch.
