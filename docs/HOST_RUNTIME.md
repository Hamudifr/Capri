# Host runtime and principal-owned sessions

## Scope

`CapriHostRuntime` is a request-scoped composition layer. It wires trusted authentication, durable principal-owned sessions and tasks, the existing `ToolOrchestrator`, optional memory retrieval, and an explicitly injected task worker.

It is not an HTTP server, daemon, deployment package, authentication provider, or production multi-tenant service. Construction starts no thread and makes no model-provider request.

## Session ownership

`SQLiteSessionStore` now supports atomic `create_for_principal()` and owner-scoped read, close, commit, and lease operations.

- A session is created together with its immutable owner row in one SQLite transaction.
- Owner-scoped operations use the authenticated principal returned by `HostAuthorityResolver`, never a client-supplied principal ID.
- A session owned by another principal and a legacy unowned session both appear as `SessionNotFoundError`; the host does not disclose whether a foreign session ID exists.
- The host runtime wraps the SQLite store in a `PrincipalBoundSessionStore` for the entire coordinated turn, including durable lease claims, heartbeat renewals, reads, and commits.
- Existing sessions created through the legacy unscoped `create()` API remain unowned. They are not automatically assigned to any principal and cannot be accessed through `CapriHostRuntime`.

Owner rows have no public reassignment or deletion API; SQLite triggers reject direct updates, deletes, and `INSERT OR REPLACE` attempts, including from raw connections. A privileged host with direct database access can still bypass application boundaries; protect the SQLite file and its directory. SQLite transcripts are plaintext, not encrypted at rest.

## Task ownership

When a `SQLiteTaskStore` is configured, `create_task()`, `get_task()`, and `cancel_task()` authenticate the credential through `HostAuthorityResolver` and use the resulting principal ID for owner-scoped task operations. Creation additionally requires a configured `TaskWorker` and rejects any plan step whose tool name is absent from that worker's `principal_handlers` allowlist; a task store alone is sufficient for reading/cancelling existing owned tasks, but not for enqueueing new work. A foreign task and a legacy unowned task both appear as `TaskNotFoundError`. Task ownership is inserted atomically with the task and cannot be reassigned or deleted through normal SQLite operations.

The task worker may share the same task database. Principal-owned claims carry the owner ID and are dispatched only through `TaskEngine(principal_handlers=...)`; the generic legacy handler map is never used for an owned task. Principal-aware handlers must independently enforce resource ACLs. Task ownership is not a substitute for an identity provider, resource authorization, or complete tenant isolation.

`SQLiteSessionStore.backup_to()` creates a consistent private snapshot that includes ownership records, immutable-owner triggers, and semantically validated durable turn leases. The backup is also plaintext; see [SQLITE_SESSION_BACKUP.md](SQLITE_SESSION_BACKUP.md). Task, memory, security, and session stores now expose private consistent backup methods; the backups remain plaintext and no scheduler, retention policy, or automated restore workflow is provided. See [SQLITE_STORE_BACKUP.md](SQLITE_STORE_BACKUP.md).

## Trusted execution evidence and strategy authorities

The optional execution-evidence path is an explicit host composition. The embedding host constructs one `SQLiteExecutionEvidenceJournal` over the exact `SQLiteTaskStore` used by `TaskEngine`, injects it into `TaskEngine(execution_evidence_journal=..., execution_evidence_credential=...)`, wraps that engine in `TaskWorker`, and passes the same journal to `CapriHostRuntime`.

At construction, CapriHostRuntime rejects a journal that differs from the engine's journal, a worker using a different task-store object, or an engine without a callable host-only evidence-credential resolver. If the engine is evidence-enabled, the exact journal must also be supplied to the runtime. This prevents a host from recording evidence in one store while retrieving or health-checking another.

- `get_execution_evidence_ref(credential, task_id, step_index, attempt)` authenticates the user, verifies task ownership, and returns only a completed, cryptographically verified opaque event reference. It never returns raw results, prompts, tool payloads, or credentials.
- `storage_health()` includes the execution-evidence journal's integrity status when configured.
- The host-only execution-evidence credential resolver is separate from the user's session credential. It must not be exposed as a model tool or copied into task inputs.
- A task result and its execution event are committed atomically. A pending standalone event is not eligible for a strategy evidence cohort until the task, exact attempt, and persisted result digest all verify.

When `HostStrategyEvidenceAuthority` is supplied, CapriHostRuntime composes a `SQLiteStrategyStore` over the same task store. If a strategy store is supplied instead, its evidence verifier callback must be bound to that exact authority instance. The strategy registry, evidence authority, manifest store, task store and host identity resolver all enforce the same 256-character principal-ID bound.

The embedding host should construct `SQLiteStrategyEvidenceManifestStore` with the execution journal's `classify_task_family` and `validate_source_events` callbacks, then bind its `attest_manifest` and `verify_manifest` methods into `HostStrategyEvidenceAuthority`. The strategy store is therefore wired to a host-verified manifest and a host-signed evidence verifier rather than model-supplied assertions.

Activation and rollback are decided by Capri under the host's standing authority (owner directive 2026-11-27): `activate_strategy()` and `rollback_strategy()` take a typed `StrategyActivationRequest` bound to the authenticated principal, and the registry enforces generation CAS, fingerprint checks and the append-only event chain for every transition. Strategy activation remains separate from task execution and evidence collection.

The runtime does not generate, persist, or provision production HMAC keys or collector credentials. The embedding host must supply non-exportable host-held MAC providers and authentication, classification, strategy-resolution, and result-verification callbacks. Tests may use ephemeral in-memory keys; that is not production key management.

## Goal reports and owner acceptance

Authenticated hosts can call `get_goal_report(credential, goal_id)` for a read-only, principal-scoped `GoalReport`. The projection separates task completion from the owner's acceptance decision and reports progress, partial work, cancellation, reconciliation, and uncertain outcomes.

- `completion_status` distinguishes not-started/planning/ready, in-progress, waiting-for-budget, activation-pending, reconciliation-pending, awaiting owner verification, acceptance-transition-pending, completed, failed, cancelled, paused, and uncertain states.
- `owner_acceptance_status` is `not_recorded`, `pending`, `accepted`, `rejected`, or a pending-transition/mismatch state.
- Evidence references are bounded; the latest owner-acceptance decision is retained in the window so the displayed decision remains auditable. Raw task results, task-plan inputs, goal constraints, and exception text are not included.
- A missing linked task, inconsistent progress, or unresolved side effect is reported as uncertain rather than successful.
- Report generation performs no reconciliation or lifecycle transition. Call `reconcile_goal()` explicitly after task completion, then use `verify_goal()` for the authenticated owner's acceptance decision.

The report is a status projection, not an independent verification of external evidence. A durable evidence reference records what the owner supplied; the host remains responsible for checking that reference before accepting the outcome.

## Composition

The host supplies:

The SQLite session store's `max_output_chars` must be at least the greater of the orchestrator's `max_output_chars` and `max_tool_message_bytes`; `max_tool_chars` must cover `max_tool_message_bytes`. CapriHostRuntime validates these limits at construction and fails early if they are incompatible.

1. A trusted `HostAuthorityResolver` whose authentication callback maps opaque credentials to stable principal IDs and whose permission callback returns current least-privilege grants.
2. A private `SQLiteSessionStore`.
3. A configured `ToolOrchestrator`, including the model adapter and `ToolExecutionBridge`.
4. A matching `ProvenanceIssuer` and `ProvenanceVerifier` configured with bounded expiry, replay protection, and a durable replay store. The verifier must use the exact trust root of the issuer, and its maximum age cannot exceed the issuer TTL. The built-in `FileReplayStore` is durable on supported POSIX hosts; a custom shared database store must explicitly advertise `durable = True`.
5. An enabled `InstructionOverrideGuard` on the exact `ToolExecutor` used by the orchestrator's bridge. The host runtime validates this composition at construction.
6. Optionally, a memory resolver with signature `(principal_id, session_id, user_text) -> UntrustedMemoryContext | None`. It must enforce principal-scoped memory access. The resolver runs only after authentication, session ownership, and input validation succeed.
7. Optionally, a knowledge-graph resolver with signature `(principal_id, session_id, user_text) -> UntrustedKnowledgeContext | None`. It must enforce principal-scoped graph access and return only bounded, untrusted context. It runs only after authentication, session ownership, and input validation succeed.
8. Optionally, a `SQLiteTaskStore` for authenticated task creation/read/cancellation.
9. Optionally, a `TaskWorker`. The host explicitly runs it through `run_task_worker(stop_event)` under its own process supervisor. If both are supplied, they must point to the same database.

The default `security_mode="required"` fails closed if any of the provenance or input-guard components are missing or inconsistent. The issuer, verifier, and guard references are read-only after construction, and the guard policy object is immutable. The explicit `security_mode="compatibility"` opt-out exists only for isolated tests and legacy migrations; do not use it for production hosts.

For every proposed tool call, the host reauthenticates the same credential and issues a fresh signed seal bound to a bridge-generated operation ID. The bridge preflights all per-call contexts before any handler runs, rejects principal changes and permission expansion relative to the authenticated turn, and never uses the model's call ID as an authority identifier. This avoids reusing a one-time replay-protected seal across multiple tool calls.

The instruction-override guard is defense-in-depth over tool-argument strings. It is not a semantic classifier and does not provide complete protection against indirect prompt injection in retrieved memory or knowledge-graph content. Host permissions remain the authority boundary: untrusted context cannot add permissions. Higher-risk tools still require host-side resource authorization and any required owner approval policy.

Example:

```python
from nacl.signing import SigningKey

from capri_runtime import (
    CapriHostRuntime,
    HostAuthorityResolver,
    OpenAIResponsesAdapter,
    SQLiteSessionStore,
    ToolExecutionBridge,
    ToolExecutor,
    ToolOrchestrator,
    ToolRegistry,
)
from capri_runtime.instruction_override_guard import InstructionOverrideGuard
from capri_runtime.trust_boundary import FileReplayStore, ProvenanceIssuer, ProvenanceVerifier

# Replace this placeholder with the host's secret-manager integration.
# Reuse a stable, host-held key; do not generate a new key on each restart.
signing_key: SigningKey = load_host_held_provenance_signing_key()
issuer = ProvenanceIssuer(
    bytes(signing_key), issuer_id="capri-host", default_ttl_seconds=900,
)
verifier = ProvenanceVerifier(
    bytes(signing_key.verify_key),
    expected_issuer_id="capri-host",
    replay_protection=True,
    max_age_seconds=900,
    replay_store=FileReplayStore("/private/capri/provenance-replay.store"),
)
authority = HostAuthorityResolver(
    authenticate=authenticate_opaque_credential,
    permissions_for=load_current_permissions,
    provenance_issuer=issuer,
)
sessions = SQLiteSessionStore("/private/capri/sessions.sqlite3", max_output_chars=131072)
adapter = OpenAIResponsesAdapter.from_environment()
bridge = ToolExecutionBridge(ToolExecutor(
    ToolRegistry(), audit_sink,
    provenance_verifier=verifier,
    input_guard=InstructionOverrideGuard(),
))
orchestrator = ToolOrchestrator(adapter, bridge)
host = CapriHostRuntime(authority, sessions, orchestrator)

session = host.create_session(request_credential)
result = host.run_turn(request_credential, session.session_id, "Hello")
```

The OpenAI adapter reads `OPENAI_API_KEY` and `CAPRI_OPENAI_MODEL` only when explicitly constructed from the environment. Its first model call can incur separate API charges. This documentation and test suite make no provider request and do not provision credentials.


`FileReplayStore` relies on POSIX file locking. On platforms where it is unavailable, supply a shared database-backed replay store that implements atomic nonce consumption and explicitly sets `durable = True`. That flag is a host implementation contract, not a runtime proof that a custom store is correctly durable. Keep its storage private and shared by every host process that verifies provenance.

## Execution and worker boundaries

`CapriHostRuntime` returns the committed `OrchestrationResult`. Per the owner's 2026-11-27 directive there is no approval workflow anywhere in the runtime: Capri is the sole decision-maker and executes under the host's trusted permission checks. Do not treat a model-generated tool call as host authority.

The optional task worker is not automatically started. `run_task_worker(stop_event)` blocks in the current process until the host sets the stop event. Use a real process supervisor for restart policy, shutdown, logs, and health checks. Task handlers must remain idempotent and enforce their own authorization.

## Validation and limitations

The host-runtime tests cover:
- Principal-owned session creation and persistence.
- Cross-principal denial for reads, turns, and close.
- Denial before memory retrieval or model invocation.
- Ownership-scoped durable lease and commit paths.
- Principal-scoped task creation, retrieval, and cancellation; cross-principal task access is denied.
- Closed-session behavior, invalid inputs, and redacted memory resolver errors.

These tests establish application-level session and task ownership boundaries, not complete tenant isolation. Before external multi-user deployment, add authentication integration tests, principal-handler resource ACL tests, memory-provider ACL tests, rate limiting, per-principal provider budgets, approval UX, structured observability, encrypted backup storage, retention and restore drills, and deployment hardening.

## Nexus worker reservation gateway

When a process-local `InMemoryWorkerRegistry` is configured with the required worker identity, descriptor, supervisor-observer, host-load and task-policy resolvers, `CapriHostRuntime` exposes a host-only reservation lifecycle:

- `reserve_worker_candidate(credential, task_id, capability, protocol_version)` verifies the authenticated principal owns the task, applies the host allow-list, and returns a `HostWorkerReservation` or `None`.
- `commit_worker_reservation(credential, observer_credential, reservation)` rechecks task ownership and policy, authenticates the supervisor, refreshes host-observed load, and commits the pending hold.
- `release_worker_reservation(observer_credential, reservation)` requires supervisor authorization. Pending holds can be released before dispatch; committed holds require the host-observed in-flight count and atomically hand the slot back to that count.

The wrapper binds the registry token to principal/task/capability/protocol in process-local host context. Cross-principal or cross-task rebinding is rejected. Do not expose these methods or the wrapper to the model as tools. The gateway still does not dispatch, launch worker processes, implement IPC, accept worker responses, or provide OS isolation.

When a worker registry is configured, the runtime requires a host-provided `worker_lifecycle_audit_sink` implementing `AuditSink`. It writes structured events for registration, heartbeat, failure, reservation creation, commit, release, and denied/missing reservation transitions. Records bind canonical metadata to a SHA-256 digest and include worker/resource ID, task ID, capability, protocol, descriptor revision, host-observed load, expiry and a hash of the opaque reservation token; raw tokens and credentials are never stored. Use `SQLiteSecurityStore` as the durable append-only production sink; `InMemoryAuditSink` is for tests/development only. Each state-changing worker operation is bracketed by a durable pending-operation marker, then its structured event is appended, then the marker is cleared. A crash or audit-write failure leaves a persistent marker. Startup also detects unmatched reservation-created/committed events. In either case, host construction is blocked until the operator verifies worker process/load state, confirms all host processes using the database are stopped or otherwise quiescent, and calls `acknowledge_worker_lifecycle_reconciliation(note)` on the audit sink; that acknowledgement itself is appended and clears the reconciliation gate. This is a host-only operation, never a model tool. If persistence fails, the current runtime also marks the worker gateway unhealthy and blocks further worker operations. SQLite audit rows have update/delete guards and metadata-digest validation. The registry and reservation context remain process-local. Quarantine, recovery and retirement audit transitions must be added alongside their future supervisor APIs; the host must reconcile registry state after restart.
