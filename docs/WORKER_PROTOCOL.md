# Nexus worker protocol v1

The worker protocol is a bounded JSON message contract. It is not a process launcher, sandbox, identity provider, authorization system, or task scheduler.

## Request envelope

A request contains:
- protocol version and message type;
- a bounded request identifier;
- a lowercase capability identifier;
- a JSON-object input payload;
- a relative deadline budget in milliseconds.

## Response envelope

A response contains:
- protocol version and message type;
- the correlated request identifier;
- the worker identifier;
- a succeeded/failed status;
- worker-reported duration telemetry;
- exactly one result payload or error.

Unknown fields, duplicate JSON keys, non-standard numeric constants, invalid UTF-8, non-object payloads, unsupported values, cycles in in-memory payloads, excessive nesting, and messages over 1 MiB are rejected.

## Deadline rule

The host owns the deadline. It must:
1. Record a monotonic start timestamp immediately before dispatch.
2. Enforce cancellation/termination at the deadline where the execution environment supports it.
3. Measure elapsed time using the host monotonic nanosecond clock when the response is received and again at the final acceptance boundary if verification can take time.
4. Pass host-measured elapsed nanoseconds to `WorkerResponse.validate_for(..., elapsed_ns=...)`.
5. Reject a response when host-measured elapsed time exceeds the request budget.

The worker-reported `duration_ms` is untrusted telemetry. A value above the budget is rejected as an inconsistency, but a value within the budget is never proof that the deadline was met. Only the host's monotonic measurement can establish that. A worker cannot grant itself more time by changing the reported duration.

## Identity and authority

The host must obtain the expected worker identity from its authenticated execution channel, not from the response body. The response identifier is checked against that trusted value.

A capability string is a routing label, not a permission grant. The host must independently resolve the capability against its own allow-list and enforce principal, resource, budget, and policy constraints before dispatch. Worker output is untrusted data and cannot authorize follow-up actions.

## Current scope and non-goals

This package currently validates and serializes messages only. It does not launch or supervise workers, create OS/container isolation, authenticate a process, enforce a wall-clock timeout, retry tasks, persist receipts, or reconcile ambiguous side effects. Those belong to a future host-owned execution adapter and must not be inferred from this protocol library.

## Example

```python
import time

started_ns = time.monotonic_ns()
# Dispatch request through a host-authenticated worker channel.
# Receive and decode response.
elapsed_ns = time.monotonic_ns() - started_ns
response.validate_for(
    request,
    expected_worker_id=authenticated_worker_id,
    elapsed_ns=elapsed_ns,
)
```

If response verification or persistence is a slow step, measure the monotonic deadline again immediately before accepting the result. Do not rely on a worker-provided duration.


## Host transport seam

`capri_runtime.worker_transport.WorkerTransport` defines the injected byte-exchange boundary used by a host-owned dispatcher. A concrete adapter exposes `authenticated_worker_id` from its authenticated peer/channel context and implements `exchange(request_bytes, timeout_ms=...)`. The identity must never be copied from an untrusted response field.

The transport adapter is responsible for bounded framing and enforcing its supplied timeout to the extent supported by its execution environment. The dispatcher must independently measure the complete operation with the host monotonic clock and validate the response against the selected worker identity and original request. A transport's reported identity is trusted only because the adapter itself is installed and controlled by the host; the protocol does not authenticate arbitrary adapter objects.

The deterministic in-process fake used by tests is only a protocol harness. It executes its handler synchronously and detects an overrun after the handler returns. It cannot interrupt work, prove hard cancellation, provide OS isolation, or establish safety for untrusted code. Production process adapters remain out of scope until the host supervisor can enforce process identity, filesystem/network/resource restrictions, cancellation and kill/reap behavior.

No dispatcher or production worker execution is implied by the interface alone.


## Host dispatcher core

The host-owned WorkerDispatcher coordinates one already-approved DispatchPlan over an injected WorkerTransport. It requires host callbacks for policy authorization, conservative budget reservation, committed-reservation verification, a final pre-dispatch recheck, reservation release, and receipt persistence. There are no permissive defaults.

The dispatcher records the planned and preflight lifecycle receipts before sending any bytes. If receipt persistence fails before dispatch, the request is not sent. Once dispatch may have started, a timeout, transport failure, late response, or receipt failure requires explicit reconciliation; the dispatcher never retries. Invalid or mismatched responses are quarantined. A valid response completes the transport exchange only: the host must still validate the worker output and decide what it means for the task.

The receipt callback must be backed by durable append-only storage in a real host. The unit-test list sink is only a deterministic harness. The coordinator does not launch processes, provide IPC, cancel a running process, sandbox workers, settle external side effects, or automatically complete a task. Worker execution remains opt-in and must stay disabled until durable receipts, host integration, process lifecycle, crash recovery and platform-specific controls are implemented and verified.

The coordinator re-checks the transport's authenticated peer after receipt callbacks and immediately before sending. It also measures the host deadline again after the response-validation receipt is persisted, so a slow audit sink cannot silently extend the response-acceptance window. The dispatch plan currently accepts only the protocol version implemented by the request/response codec; a descriptor advertising a future version is not sufficient to make that version usable.


## Durable dispatch receipt journal

SQLiteDispatchJournal provides an authenticated, append-only receipt sink for WorkerDispatcher. It stores only task/worker metadata, request and reservation digests, lifecycle state, timing, bounded error codes and signed event metadata; it never stores request bodies or raw reservation tokens. Events are HMAC-authenticated, hash-chained per dispatch plan, transactionally appended, owner-bound to the task store, and protected by SQLite immutability triggers. Exact receipt retries are idempotent; conflicting or out-of-order receipts fail closed.

The journal shares the private SQLiteTaskStore database so its tables are included in the existing online backup. Task-store backup validation checks the dispatch journal schema, owner bindings, event digest chain and lifecycle transitions. SQLiteDispatchJournal.integrity_check additionally verifies each event HMAC with the host-provided key provider. Its authenticate_dispatcher callback is a security boundary and must derive the principal from trusted host context, never echo a caller-supplied plan field.

This still does not wire dispatch into CapriHostRuntime, provide a production worker process adapter, or enable worker execution. The journal is a durable sink that a host may inject into WorkerDispatcher; real dispatch remains disabled until host policy/budget/reservation integration and crash reconciliation are complete.


## Trusted task execution context

Principal-owned host handlers may use the optional principal_context_handlers mapping. Such handlers receive a TaskExecutionContext containing an immutable TaskClaim snapshot, alongside the normal input dictionary. The context is a frozen wrapper around an isolated TaskClaim snapshot with a detached JSON input copy; the nested dictionary itself is mutable. It is not an authorization token. Before any nested dispatch or side effect, the host must revalidate the claim and lease through SQLiteTaskStore. Context-handler names are disjoint from principal_handlers; neither handler class falls back to legacy unowned handlers. This seam exists so host-owned operations such as worker dispatch can be bound to the exact active task claim without exposing lease internals to model-generated tool calls.
