# Nexus Supervisor Operational Contract (#246 item 2)

Status: contract for the durable SQLite worker registry. This document
codifies behavior already enforced by `SQLiteWorkerRegistry`,
`CapriHostRuntime`, `SQLiteSecurityStore`, and `PosixSupervisorLock`, and
names the host duties code cannot perform. It is not a production cutover
approval: writer cadence/fencing and restore host configuration remain
host-owned gates on #246.

## Roles

- **Supervisor**: the single trusted host process that authenticates worker
  transports, observes load, and acknowledges reconciliation. Worker
  self-reports are never identity, health, or load evidence.
- **Host runtime**: fails closed at construction while lifecycle
  reconciliation is required.
- **Registry**: durable catalogue + reservation holds; advisory for
  dispatch, never an authorization grant.

## Restart acknowledgement procedure (exact order)

1. Fence the old supervisor: confirm every prior host process using the
   task/audit databases is stopped or quiescent. Acquire
   `PosixSupervisorLock` before acknowledging; a second supervisor must
   time out, not race the acknowledgement.
2. Externally verify worker process state and actual in-flight load.
   Uncertain in-flight work is treated as still running until the host
   proves otherwise; it is never assumed complete or abandoned.
3. Revalidate worker identity through the authenticated transport
   resolver. A worker ID from a payload, a stale descriptor, or a prior
   process's memory is not revalidation.
4. Call `acknowledge_worker_lifecycle_reconciliation(note)` on the audit
   sink with a non-empty bounded note naming what was verified. The
   acknowledgement is appended to the audit chain and clears the pending
   marker; an invalid note changes nothing and the gate stays closed.
5. Only then construct `CapriHostRuntime`, obtain fresh supervisor
   heartbeats with host-observed unreserved load, and resume reservation
   recovery. Committed reservations recovered after acknowledgement keep
   their original token and committed state.

Interrupted acknowledgement: if the process dies before the
acknowledgement transaction commits, the pending marker survives and the
next supervisor repeats from step 1. If it dies after commit but before
host construction, the acknowledgement event is durable; the next
supervisor still re-fences, revalidates identity, and takes fresh
heartbeats before dispatch. Acknowledgement never releases, expires, or
completes a reservation by itself.

## Quiescence requirements

- No acknowledgement while another supervisor may still write: the lock
  in step 1 is the fencing mechanism on POSIX hosts.
- No dispatch from a host constructed before acknowledgement, and no
  heartbeat/reservation mutation is accepted as a substitute for it.
- Backup/restore and schema work require the same quiescence; partial,
  v1, or unknown snapshots fail closed with no automatic repair.

## Identity revalidation and load semantics

- Registration binds the descriptor to the transport-authenticated worker
  ID; descriptor capabilities/priority/concurrency come from host policy,
  not worker advertisement.
- Heartbeat/failure observation requires the separate supervisor/monitor
  credential. A worker credential presented as supervisor is rejected.
- `observed_unreserved_in_flight` is host-observed load excluding every
  active reservation hold. It is sampled by the host resolver at
  heartbeat/commit/release time, never supplied by the worker, and a
  committed hold is released only by atomically replacing it with that
  observed count. Negative or non-integer load fails closed.

## Failure behavior

| Case | Behavior |
| --- | --- |
| Stale/missing/future heartbeat | Worker ineligible; commit of a pending hold fails closed. Fresh supervisor heartbeat required. |
| Unavailable/degraded worker | Failure threshold transitions state; quarantined/retired workers cannot heartbeat back into service. Quarantine clears only by host CAS plus fresh heartbeat. |
| Uncertain in-flight work | Committed hold persists across restarts and TTL; only explicit completion/reconciliation release with observed load clears it. |
| Pending reservation expiry | Bounded TTL (1-60s); expiry is persisted/audited, capacity returns, expired token cannot commit or release as live. |
| Committed reservation recovery | Survives repeated restarts, never auto-expires, recovered by task lookup after acknowledgement, release requires observed unreserved load. |
| Worker loss during reconciliation | Identity/heartbeat revalidation fails, worker stays ineligible, committed holds remain accounted; supervisor must not ack on assumption. |
| Concurrent supervisors | `PosixSupervisorLock` admits one; contenders time out. SQLite writer serialization prevents capacity overbooking across instances. |
| Interrupted acknowledgement | See above: gate state is durable either way; procedure repeats from fencing. |

## Evidence map

- Repeated restarts + committed recovery:
  `tests/test_durable_worker_restart.py`
  (`test_committed_reservation_survives_repeated_supervisor_restarts`,
  `test_restart_requires_durable_supervisor_reconciliation_before_recovery`).
- Concurrent supervisors / lock fencing: `tests/test_supervisor_lock.py`,
  `tests/test_supervisor_operational_contract_246.py`.
- Pending expiry vs committed persistence, cross-instance capacity:
  `tests/test_sqlite_worker_registry.py`.
- Interrupted/invalid acknowledgement and worker-loss-during-reconciliation:
  `tests/test_supervisor_operational_contract_246.py`.

## Remaining host gates (not closed by this contract)

The checkpoint writer coordinator (phase 4) is implemented in
`capri_runtime/checkpoint_writer.py` with cadence policy, generation-fenced
append, idempotent timeout recovery, and explicit health state. Production
cadence choice, host fencing-lease integration and writer scheduling,
restore drills on the production host, and any dispatch enablement
decision remain open on #246.
