"""Test/development helpers for trust-provenance-sealed execution contexts.

After the provenance-integrity hardening, the ``ToolExecutor`` honors an
``ExecutionContext``'s ``trust_level`` ONLY when it is backed by a valid
``ProvenanceSeal`` produced by a trusted ``TrustProvenanceEstablisher``. An
untrusted caller that constructs a context directly (no seal) is failed closed
to ``DATA``.

These helpers let trusted test fixtures produce properly sealed contexts and
executors, mirroring how the real host runtime configures the establisher.
They are a development convenience, not a production trust root.
"""
from __future__ import annotations

import os

from .tools import ExecutionContext, ToolExecutor
from .trust_boundary import TrustLevel, TrustProvenanceEstablisher

__all__ = ["make_establisher", "trusted_context", "trusted_executor"]


def make_establisher() -> TrustProvenanceEstablisher:
    """Create a process-local establisher with a random key (test convenience)."""
    return TrustProvenanceEstablisher(os.urandom(32))


def trusted_context(
    principal_id: str,
    permissions,
    *,
    establisher: TrustProvenanceEstablisher,
    trust_level: TrustLevel = TrustLevel.USER,
    operation_id: str | None = None,
) -> ExecutionContext:
    """Build a properly sealed (trusted) execution context.

    The trust provenance is established by the trusted ``establisher``, not by
    the caller. This is the only way to produce a context the executor will
    treat as authorizing.
    """
    seal = establisher.establish(trust_level)
    return ExecutionContext(
        principal_id, frozenset(permissions), operation_id, trust_level, seal
    )


def trusted_executor(registry, audit_sink, *, establisher: TrustProvenanceEstablisher, **kwargs):
    """Build a ToolExecutor configured with the provenance establisher."""
    return ToolExecutor(registry, audit_sink, provenance_establisher=establisher, **kwargs)
