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

The default `security_mode="required"` fails closed at construction if signed provenance (matching issuer/verifier, bounded expiry, durable replay protection, replay-age validation) or an enabled `InstructionOverrideGuard` on the orchestrator bridge executor is missing or inconsistent. The explicit `security_mode="compatibility"` opt-out exists only for isolated tests and legacy migrations; do not use it for production hosts.

The host supplies:

The SQLite session store's `max_output_chars` must be at least the greater of the orchestrator's `max_output_chars` and `max_tool_message_bytes`; `max_tool_chars` must cover `max_tool_message_bytes`. CapriHostRuntime validates these limits at construction and fails early if they are incompatible.

1. A trusted `HostAuthorityResolver` whose authentication callback maps opaque credentials to stable principal IDs and whose permission callback returns current least-privilege grants.
2. A private `SQLiteSessionStore`.
3. A configured `ToolOrchestrator`, including the model adapter and `ToolExecutionBridge`.
4. Optionally, a memory resolver with signature `(principal_id, session_id, user_text) -> UntrustedMemoryContext | None`. It must enforce principal-scoped memory access. The resolver runs only after authentication, session ownership, and input validation succeed.
5. Optionally, a knowledge-graph resolver with signature `(principal_id, session_id, user_text) -> UntrustedKnowledgeContext | None`. It must enforce principal-scoped graph access and return only bounded, untrusted context. It runs only after authentication, session ownership, and input validation succeed.
6. Optionally, a `SQLiteTaskStore` for authenticated task creation/read/cancellation.
7. Optionally, a `TaskWorker`. The host explicitly runs it through `run_task_worker(stop_event)` under its own process supervisor. If both are supplied, they must point to the same database.

Example:

```python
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

authority = HostAuthorityResolver(
    authenticate=authenticate_opaque_credential,
    permissions_for=load_current_permissions,
)
sessions = SQLiteSessionStore("/private/capri/sessions.sqlite3", max_output_chars=131072)
adapter = OpenAIResponsesAdapter.from_environment()
bridge = ToolExecutionBridge(ToolExecutor(ToolRegistry(), audit_sink))
orchestrator = ToolOrchestrator(adapter, bridge)
host = CapriHostRuntime(authority, sessions, orchestrator)

session = host.create_session(request_credential)
result = host.run_turn(request_credential, session.session_id, "Hello")
```

The OpenAI adapter reads `OPENAI_API_KEY` and `CAPRI_OPENAI_MODEL` only when explicitly constructed from the environment. Its first model call can incur separate API charges. This documentation and test suite make no provider request and do not provision credentials.

## Memory bridge composition

```python
from capri_runtime import (
    CapriHostRuntime,
    CompositeMemorySearchProvider,
    MemoryBridge,
    SQLiteMemoryStore,
    create_notion_memory_adapter_from_environment,
    create_notion_knowledge_graph_provider_from_environment,
)

local_memory = SQLiteMemoryStore("/private/capri/memory.sqlite3")
notion_memory = create_notion_memory_adapter_from_environment()
notion_graph = create_notion_knowledge_graph_provider_from_environment(
    neuron_data_source_id="YOUR_NEURONS_DATA_SOURCE_ID",
    synapse_data_source_id="YOUR_SYNAPSES_DATA_SOURCE_ID",
)

# Keep one composed provider per authorized principal. The callback is trusted
# host code, not a model tool or a value supplied by the request.
owner_memory = CompositeMemorySearchProvider((local_memory, notion_memory))

def memory_provider_for_principal(principal_id, session_id, user_text):
    return owner_memory if principal_id == OWNER_PRINCIPAL_ID else None

def knowledge_provider_for_principal(principal_id, session_id, user_text):
    return notion_graph if principal_id == OWNER_PRINCIPAL_ID else None

memory_bridge = MemoryBridge(
    memory_provider_for_principal=memory_provider_for_principal,
    knowledge_provider_for_principal=knowledge_provider_for_principal,
)
host = CapriHostRuntime(
    authority,
    sessions,
    orchestrator,
    **memory_bridge.host_kwargs(),
)
```

The host authenticates the credential and verifies session ownership before either resolver runs. `CompositeMemorySearchProvider` merges SQLite and Notion search results using Capri's shared relevance scorer. Duplicate IDs use the newest revision; conflicting records with the same revision timestamp fail closed. The bridge delivers memory and graph results through the existing separate untrusted-context adapter methods. It does not merge them into transcript history or trusted instructions.

**Principal isolation is the host's responsibility.** The example is for one configured owner. A multi-user host must return a principal-specific provider (or an ACL-enforcing wrapper) for each authenticated principal. A shared SQLite store or workspace-wide Notion data source is not automatically tenant-isolated by this bridge. Do not expose provider selection or raw records as model tools.

The memory query is bounded to 500 characters and the graph query to 4,000 characters; long requests retain both their opening and closing text for retrieval while the model still receives the full user request. GitHub documents can be represented as sourced memory records or graph evidence with their canonical GitHub URLs. This is source-linked retrieval, **not an automatic GitHub crawler or continuous GitHub-to-Notion synchronization service**.

The Notion factories require host-provided credentials/configuration. Construction and offline tests do not make a Notion or model-provider request. The OpenAI adapter's first live request may incur API charges; do not make one without explicit authorization.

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
