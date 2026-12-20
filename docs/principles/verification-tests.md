# Verification & Tests — WARM, current principle
Compiled 2026-12-20 when code moved to capri-runtime; principle here, proof there.

## Principle
Tests prove behavior at an exact head, never general intelligence; coverage is execution, not verification.
When: every code change, every claim of done. Gate: exact-head CI green + diff scan; red or stale head = not merged.
Evidence: failure-inclusive denominators, pass^k over pass@1, mutation survivors triaged, waivers labelled waived.
Pointer: tests + benchmarks live in https://github.com/Hamudifr/capri-runtime (pinned 83bb8455); knowledge proof runs in Capri knowledge.yml against that pin.
