# Host-Owned Worker Dispatch — Design and Validation Specification

**Status:** Design proposal; implementation not started  
**Date:** 2026-12-13  
**Base inspected:** `main` at `e174810f30059f40c933543e6fa496e2795c46f4`  
**Scope:** First executable vertical slice for the Nexus worker system

## 1. Executive decision

Capri has a bounded worker message protocol, in-memory and SQLite registries, host-authenticated identity/policy callbacks, capacity reservations, durable lifecycle audit, a supervisor lock, and an in-process task worker. These are control-plane foundations. They do not yet constitute a multi-process worker execution fabric.

The next milestone is a **host-owned, local-only dispatcher for explicitly trusted worker programs**, with a narrow transport adapter and an offline test harness. It must not be marketed as an untrusted-code sandbox. The initial design keeps worker execution disabled by default and introduces no remote network transport, arbitrary shell execution, ambient credentials, automatic task retries, or automatic promotion.

A later isolated-worker milestone may add OS-level sandboxing and untrusted plugin execution only after platform-specific controls are implemented and independently validated.

## 2. Current-state evidence

Inspected on current `main`:

- `capri_runtime/worker_protocol.py`: strict versioned JSON request/response contract; bounded message bytes, nesting, identifiers and deadlines. Its module contract explicitly says it validates messages only.
- `capri_runtime/worker_registry.py` and `capri_runtime/sqlite_worker_registry.py`: host-approved descriptors, health, capacity, reservation and durable registry state.
- `capri_runtime/host_runtime.py`: principal/task-bound candidate reservation and commit/release APIs; separate worker identity and supervisor observation resolvers; durable audit requirements.
- `capri_runtime/supervisor_lock.py`: secure single-host POSIX supervisor exclusion.
- `capri_runtime/service.py`: cooperative lifecycle for the existing in-process task worker.
- `docs/NEXUS_WORKER_REGISTRY.md` and `docs/WORKER_PROTOCOL.md`: explicitly state that dispatch, process launch, IPC, sandboxing, cancellation, retry and ambiguous side-effect reconciliation are not implemented.
- `tests/test_worker_protocol.py` and `tests/test_host_runtime.py`: existing protocol and host reservation/audit contract tests.

The key gap is therefore not worker discovery. It is the missing end-to-end execution path between an authorized committed reservation and an authenticated, correlated, bounded worker response.

## 3. Goals

1. Dispatch only a host-authorized task to a host-approved worker descriptor and capability.
2. Bind every dispatch to authenticated principal, task, capability, worker identity, protocol version, request ID, descriptor revision and a canonical request digest.
3. Re-check task ownership, policy, budget and worker identity immediately before execution and before accepting the response.
4. Enforce host-monotonic deadlines, bounded request/response sizes, bounded concurrency and bounded process output.
5. Keep worker output untrusted. It must never directly grant permissions, invoke tools, change identity, or bypass the host policy layer.
6. Persist append-only lifecycle evidence sufficient to diagnose crashes and recover without blindly repeating uncertain work.
7. Make cancellation, worker termination, shutdown and crash recovery explicit and testable.
8. Compare bounded parallel execution with a sequential baseline before claiming a performance improvement.
9. Keep the entire first slice local/offline, deterministic in tests, opt-in and disabled by default.

## 4. Non-goals

- Distributed scheduling, remote workers, internet-facing worker endpoints or service discovery.
- Executing arbitrary user-supplied code or untrusted third-party plugins.
- Claiming process separation is a security sandbox.
- Passing provider/API credentials, user secrets, host authority objects or open database handles to workers.
- Automatically retrying non-idempotent tasks after timeout, crash or uncertain completion.
- Letting a model-generated plan directly choose executables, filesystem paths, environment variables, credentials or operating-system privileges.
- Increasing the number of registered workers without a functioning dispatch contract.
- Merging or enabling dispatch in production before all acceptance gates pass.

## 5. Proposed component boundaries

### Host control plane

The host remains the only authority for:
- authenticated principal and task ownership;
- task state and allowed capability;
- resource scope, approvals and budget reservations;
- worker descriptor approval and identity;
- reservation selection, commit and release;
- dispatch deadline and cancellation policy;
- response validation, audit and evidence acceptance.

### Dispatcher

A new dispatcher coordinates a single request lifecycle. It accepts a typed host-created dispatch envelope, never a raw model-generated command. It must:
- validate exact types and schema;
- verify the reservation is committed and matches the envelope;
- re-check current host policy and budget;
- bind a unique request ID and canonical request digest;
- start the approved transport;
- measure elapsed time with a monotonic clock;
- reject stale, duplicate, malformed, oversized, late or mismatched responses;
- record every lifecycle transition;
- return an untrusted result object for host-side validation, not execute tool calls itself.

### Transport adapter

The first adapter is local and offline. Its interface must be narrow enough to substitute a later platform-specific process transport without changing host policy. The adapter may execute only a pre-registered trusted worker entrypoint selected by host configuration.

The initial adapter is not a sandbox. If a worker has the same OS identity and filesystem/network privileges as the host, compromise of that worker can affect the host's accessible resources. This risk must be explicit, and the trusted-worker boundary must be enforced operationally.

No shell command strings. No `shell=True`. No `preexec_fn` in a threaded host. Executable path, arguments, working directory and environment must come from immutable host configuration, not task payloads. File descriptors must be closed by default; only explicitly designed IPC handles may be inherited. A process group/session must be used where supported so cancellation can terminate descendants, not just the immediate child.

### Worker identity

A worker ID in JSON is a claim, not proof. Identity must be bound to the host-owned transport/process instance and the approved descriptor revision. Response identity must match the transport instance that received the request. The worker must not be able to select another worker ID in its response.

## 6. Dispatch lifecycle and state machine

Required append-only lifecycle states/events:

1. `planned`
2. `policy_checked`
3. `budget_reserved`
4. `worker_reserved`
5. `reservation_committed`
6. `dispatch_started`
7. `response_received`
8. `response_validated`
9. terminal: `completed`, `failed`, `timed_out`, `cancelled`, `quarantined`, or `reconciliation_required`

Every event binds:
- event ID and monotonic sequence;
- task ID and principal ID;
- worker ID and descriptor revision;
- capability and protocol version;
- request ID and request digest;
- reservation ID digest (never raw reservation token in logs);
- host timestamp and monotonic elapsed measurement where applicable;
- state transition, bounded error code and outcome.

Do not store raw secrets, bearer credentials, complete user context or unrestricted worker output in audit metadata. Store a bounded digest and separately protected result artifact reference when appropriate.

State transitions must be compare-and-swap or transactionally serialized. Duplicate responses and out-of-order transitions are rejected. A terminal event is immutable.

## 7. Deadline, cancellation and uncertain side effects

- Use the host monotonic clock for deadlines; worker-reported duration is telemetry only.
- The transport must have bounded read/write behavior and bounded stdout/stderr capture. Never call an unbounded read on a worker-controlled pipe.
- On timeout: stop accepting the response, request cooperative cancellation, then terminate the worker process group after a bounded grace period. Record the observed exit/termination state.
- If the host cannot establish whether a side effect occurred, mark `reconciliation_required`. Do not automatically replay.
- Only a task explicitly declared idempotent by host-owned policy may be eligible for a separately approved retry policy.
- Cancellation acknowledgement is not proof that external side effects were rolled back.

## 8. Security invariants

1. Default deny. No configured worker, no dispatch.
2. The model cannot provide executable paths, shell commands, environment overrides, credential references, or transport endpoints.
3. Every operation is re-bound to the initiating authenticated principal and task.
4. Capability labels are routing metadata, never permissions.
5. Host policy and budget checks occur before reservation commit, immediately before dispatch, and before result acceptance.
6. Worker output is untrusted data and must pass strict schema, size, type and provenance validation.
7. No ambient host credentials or authority objects are inherited by the worker.
8. Audit failure blocks dispatch and result acceptance.
9. Worker process death, host restart or uncertain response cannot silently release a committed reservation or trigger a duplicate side effect.
10. A local subprocess is not a sandbox. Untrusted workers require OS isolation and egress controls before admission.

## 9. Test harness design

Create a deterministic offline harness with a fake monotonic clock, fake worker transport and temporary SQLite stores. Keep real process tests separately marked and bounded.

### Contract tests

- request/response round-trip and canonical digest;
- exact schema, duplicate keys, invalid UTF-8, non-finite numbers, excessive nesting and message size;
- mismatched request ID, worker ID, capability, protocol version and descriptor revision;
- response arriving after deadline;
- duplicate and out-of-order responses;
- bounded error text and output payload.

### Authorization tests

- unauthenticated or spoofed worker identity;
- principal/task mismatch;
- unauthorized capability or worker;
- stale descriptor revision;
- revoked/expired reservation;
- changed task state or policy after reservation;
- budget unavailable, exhausted or changed before dispatch;
- forged response identity;
- worker output attempting to request tools, alter authority or expand permissions.

### Failure/recovery tests

- worker exits before reading request;
- worker exits after request but before response;
- malformed or truncated response;
- oversized stdout/stderr;
- worker hangs past deadline;
- cancellation grace expires;
- host crashes between each durable lifecycle transition;
- duplicate completion after restart;
- audit write failure;
- database integrity failure;
- uncertain side effect requires explicit reconciliation;
- shutdown with active work and restart with stale reservations.

### Concurrency tests

- multiple dispatchers compete for one worker slot;
- two workers advertise the same capability;
- worker descriptor changes after reservation;
- duplicate dispatch attempt for one task;
- cancellation racing response completion;
- registry reservation release racing host restart;
- ensure no capacity oversubscription and no double-acceptance.

### Performance tests

Use deterministic synthetic tasks and compare sequential vs bounded parallel runs with the same task set, payload size and worker implementation. Record:
- throughput;
- p50/p95/p99 latency;
- task failure and timeout rates;
- peak resident memory;
- CPU utilization where available;
- cancellation latency;
- restart/recovery correctness;
- audit overhead;
- per-task resource and provider-call budgets.

No speedup claim without repeated runs, variance and an equivalent sequential baseline. Small workloads may be slower due to process startup and serialization overhead.

## 10. Acceptance gates

The first dispatcher slice is accepted only when:

- all authorization and schema tests pass;
- all lifecycle transitions are durable and integrity-checked;
- audit failure fails closed;
- worker identity is tied to the host transport/process, not JSON;
- deadline and cancellation tests prove bounded completion;
- output size is bounded under adversarial workers;
- no host secrets or file descriptors leak to workers;
- restart recovery never blindly repeats uncertain side effects;
- the sequential and parallel benchmark is reproducible;
- exact-head repository CI passes;
- the feature remains opt-in and disabled by default;
- documentation clearly states the trusted-worker and non-sandbox boundary.

A separate later gate is required for untrusted-worker sandboxing: platform-specific OS identity separation, filesystem restrictions, network egress controls, CPU/memory/process limits, syscall restrictions where supported, and adversarial escape tests. Do not mark the first dispatcher milestone as satisfying that gate.

## 11. Implementation sequence

1. **Contract freeze:** typed dispatch request/result and lifecycle enum; no process launch yet.
2. **Fake transport:** deterministic harness proves state machine, policy re-checks, deadline, idempotency and audit.
3. **Host integration:** route through existing reservation/commit/release APIs; add exact task/budget and response acceptance checks.
4. **Trusted local adapter:** opt-in local process execution from host configuration only, bounded stdio, explicit process-group termination; clearly documented as trusted code, not sandbox.
5. **Failure/restart recovery:** durable dispatch receipt and reconciliation state; crash injection tests.
6. **Benchmark:** sequential baseline, bounded parallel workload and resource accounting.
7. **Independent security review:** threat-model review and adversarial test review before any default enablement.
8. **Separate sandbox milestone:** only then consider untrusted workers or plugin execution.

Each stage is a separately reviewable commit. Stop if a prerequisite cannot be proven.

## 12. Primary references

- Python 3.15 subprocess API and security notes: https://docs.python.org/3.15/library/subprocess.html
- Python 3.15 multiprocessing start methods and process contexts: https://docs.python.org/3.15/library/multiprocessing.html
- OWASP Agent and MCP Security guidance: https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/
- OWASP AI Agent Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html

Relevant source conclusions:
- Python recommends avoiding `preexec_fn` in threaded applications; use explicit subprocess parameters for process sessions/groups and close inherited descriptors by default.
- Python's `spawn` starts a fresh interpreter and avoids inheriting unnecessary parent resources, whereas `fork` copies the parent process state and is problematic in multithreaded programs.
- OWASP recommends least agency, backend-enforced authorization, scoped credentials, sandboxing for untrusted execution, and explicit limits on tool chains and retries.

## 13. Open decisions before implementation

1. Supported first target: POSIX/Linux only, or a portable stdio adapter with reduced termination guarantees on Windows?
2. Trusted worker model: only Capri-owned, pinned entrypoints in the first slice, or a host-approved extension manifest?
3. Result persistence: bounded JSON in the dispatch receipt, or immutable external artifact with digest and reference?
4. Budget source: which existing host budget authority is authoritative for dispatch-time reservations and settlement?
5. Side-effect classification: which task families are read-only, idempotent, reversible or consequential, and who is allowed to classify them?

These are implementation decisions, not reasons to weaken the security invariants. Until resolved, keep dispatch disabled.
