"""Restore-drill harness for composite checkpoints (#246).

Composes the existing seams end to end -- external store history +
signature verification, then the pure restore-pair validator -- so a host
can rehearse a restore decision before trusting it. This is a drill: it
mutates nothing, provisions no keys, opens no sockets, reads no
environment, and its report is explicitly *not* a production restore.
Production restore still needs host-supplied keys, an externally
administered store, cadence/fencing policy, and phase-5 host wiring.

Fail-closed: an unverifiable history, a missing latest checkpoint, or any
restore-pair error yields a rejected report naming the reason category;
exceptions from verification never become acceptance.
"""
from __future__ import annotations

from dataclasses import dataclass

from .audit_checkpoints import (
    CheckpointError, StreamPosition, verify_checkpoint_history,
)
from .checkpoint_restore_pair import RestoreCandidate, validate_restore_pair


@dataclass(frozen=True)
class RestoreDrillReport:
    accepted: bool
    classification: str  # exact | ahead | rejected
    errors: tuple[str, ...]
    generation: int | None
    registry_unanchored: int = 0
    lifecycle_unanchored: int = 0
    production_restore: bool = False  # always False: drill only

    def to_dict(self) -> dict:
        return {
            "accepted": self.accepted,
            "classification": self.classification,
            "errors": list(self.errors),
            "generation": self.generation,
            "registry_unanchored": self.registry_unanchored,
            "lifecycle_unanchored": self.lifecycle_unanchored,
            "production_restore": self.production_restore,
        }


def capture_restore_candidate(
    position: StreamPosition,
    *,
    capture_id: str,
    fenced: bool,
    anchor_sequence: int | None = None,
    anchor_head=None,
    pending_operation_markers: tuple[str, ...] = (),
) -> RestoreCandidate:
    """Build a candidate, resolving head_at_anchor via the host reader.

    ``anchor_head`` is a callable ``sequence -> head|None`` (the same
    anchor-aware reader the writer uses). When the candidate is ahead of
    the anchor and no reader/head is available, head_at_anchor stays None
    and the validator rejects -- never guessed.
    """
    head_at_anchor = None
    if anchor_sequence is not None and position.sequence > anchor_sequence:
        if callable(anchor_head):
            head_at_anchor = anchor_head(anchor_sequence)
    return RestoreCandidate(
        position=position,
        capture_id=capture_id,
        fenced=fenced,
        head_at_anchor=head_at_anchor,
        pending_operation_markers=tuple(pending_operation_markers),
    )


def run_restore_drill(
    *,
    store,
    verifier,
    scope_id: str,
    registry: RestoreCandidate | None,
    lifecycle: RestoreCandidate | None,
) -> RestoreDrillReport:
    """Verify external history, then validate the restored pair. Pure read."""
    try:
        latest = store.read_latest(scope_id)
    except Exception as exc:  # store contract failure: fail closed
        return RestoreDrillReport(
            False, "rejected",
            (f"external store read failed: {type(exc).__name__}",), None)
    if latest is None:
        return RestoreDrillReport(
            False, "rejected",
            ("external checkpoint store has no checkpoint for this scope",),
            None)
    history = []
    for generation in range(1, latest.generation + 1):
        stored = store.read_checkpoint(scope_id, generation)
        if stored is None:
            return RestoreDrillReport(
                False, "rejected",
                ("external checkpoint history has a generation gap",),
                latest.generation)
        history.append(stored)
    if history[-1].signed.checkpoint != latest.signed.checkpoint:
        return RestoreDrillReport(
            False, "rejected",
            ("external latest checkpoint is inconsistent with its history",),
            latest.generation)
    try:
        verify_checkpoint_history(history, verifier=verifier,
                                  expected_scope=scope_id)
    except CheckpointError as exc:
        return RestoreDrillReport(
            False, "rejected",
            (f"checkpoint history verification failed: {exc}",),
            latest.generation)
    result = validate_restore_pair(
        registry=registry, lifecycle=lifecycle,
        checkpoint=latest.signed.checkpoint, checkpoint_verified=True)
    return RestoreDrillReport(
        accepted=result.accepted,
        classification=result.classification,
        errors=result.errors,
        generation=latest.generation,
        registry_unanchored=result.registry_unanchored,
        lifecycle_unanchored=result.lifecycle_unanchored,
    )
