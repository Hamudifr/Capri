"""Module regression ledger and audit - the propagation + exit-code gate, made deterministic.

ECC's ``module-regression`` skill governs cross-module regression with a
regression ledger (``REGRESSION.md``). Each module records its **downstream
consumers**, a **regression acceptance command**, and a **propagation rule**.
After a change, the changed module and every affected downstream consumer are
run, and the verdict is gated on the **exit codes** - delivery requires every
command to pass, and an affected ``unverified`` edge blocks an all-green
verdict until confirmed. Its buildable core is that **audit**: resolve which
modules must rerun from the changed set via the recorded downstream edges,
then gate the verdict on the observed exit codes.

This module turns that into a deterministic, count-backed ledger and audit.
`ModuleEntry` captures one module's downstream consumers, acceptance command,
and propagation rule. `RegressionLedger` accumulates entries and resolves the
**propagation** - the changed modules plus every transitively affected
downstream consumer. `run_audit` takes the resolved required modules and a map
of observed exit codes, and returns an `AuditReport` whose `passed` is true only
when every required command is green and no affected edge is unverified.

The point is that "did this change break a downstream module?" becomes a
computed verdict from recorded propagation and observed exit codes - not a
guess or a single-module check. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ModuleRegressionError(ValueError):
    """Module-regression input violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class ModuleEntry:
    """One module's regression record: downstream consumers, command, rule."""

    name: str
    downstream: tuple
    command: str
    rule: str

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise ModuleRegressionError("name is invalid")
        if contains_surrogate(self.name):
            raise ModuleRegressionError("name contains invalid Unicode")
        if type(self.downstream) is not tuple or any(
                type(c) is not str or not c.strip() for c in self.downstream):
            raise ModuleRegressionError("downstream must be a tuple of non-empty str")
        if type(self.command) is not str or not self.command.strip() or len(self.command) > 512:
            raise ModuleRegressionError("command is invalid")
        if type(self.rule) is not str or not self.rule.strip() or len(self.rule) > 512:
            raise ModuleRegressionError("rule is invalid")


@dataclass(frozen=True, slots=True)
class AuditReport:
    """The regression-audit verdict for a set of changed modules."""

    changed: tuple
    required: tuple
    run: tuple
    failures: tuple
    unverified: tuple
    passed: bool

    def __post_init__(self) -> None:
        for name in ("changed", "required", "run", "failures", "unverified"):
            value = getattr(self, name)
            if type(value) is not tuple or any(type(v) is not str for v in value):
                raise ModuleRegressionError(f"{name} must be a tuple of str")
        if isinstance(self.passed, bool) is False:
            raise ModuleRegressionError("passed must be a boolean")


@dataclass(slots=True)
class RegressionLedger:
    """A bounded registry of module regression entries."""

    max_modules: int = 128
    _entries: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.max_modules, bool) or not isinstance(self.max_modules, int) \
                or not 1 <= self.max_modules <= 512:
            raise ModuleRegressionError("max_modules must be an integer from 1 through 512")

    def add(self, entry: ModuleEntry) -> None:
        """Register a module entry, replacing any existing entry of the same name."""
        if type(entry) is not ModuleEntry:
            raise ModuleRegressionError("entry must be a ModuleEntry")
        if len(self._entries) >= self.max_modules and entry.name not in self._entries:
            oldest = next(iter(self._entries))
            del self._entries[oldest]
        self._entries[entry.name] = entry

    def get(self, name: str):
        return self._entries.get(name)

    @property
    def modules(self) -> tuple:
        return tuple(self._entries.values())

    @property
    def count(self) -> int:
        return len(self._entries)

    def required_for(self, changed) -> tuple:
        """Resolve the modules that must rerun: changed + transitive downstream."""
        if type(changed) is not tuple or any(
                type(c) is not str or not c for c in changed):
            raise ModuleRegressionError("changed must be a tuple of non-empty str")
        for name in changed:
            if name not in self._entries:
                raise ModuleRegressionError(f"changed module {name!r} is not in the ledger")
        seen = set()
        queue = list(changed)
        while queue:
            module = queue.pop()
            if module in seen:
                continue
            seen.add(module)
            entry = self._entries.get(module)
            if entry is not None:
                for consumer in entry.downstream:
                    if consumer not in seen:
                        queue.append(consumer)
        return tuple(sorted(seen))


def run_audit(ledger: RegressionLedger, changed, exit_codes,
              unverified_edges=()) -> AuditReport:
    """Run the regression audit for a set of changed modules.

    ``exit_codes`` maps a module name to its observed exit code (0 = green).
    ``unverified_edges`` is a set of ``(producer, consumer)`` pairs whose
    dependency could not be established mechanically; an affected unverified
    edge blocks an all-green verdict. The verdict is green only when every
    required command is green (exit code 0) and no required module is touched
    by an unverified edge.
    """
    if type(ledger) is not RegressionLedger:
        raise ModuleRegressionError("ledger must be a RegressionLedger")
    if type(exit_codes) is not dict:
        raise ModuleRegressionError("exit_codes must be a dict")
    if type(unverified_edges) is not tuple or any(
            type(e) is not tuple or len(e) != 2 or type(e[0]) is not str
            or type(e[1]) is not str for e in unverified_edges):
        raise ModuleRegressionError(
            "unverified_edges must be a tuple of (producer, consumer) str pairs")

    required = ledger.required_for(changed)
    run = tuple(m for m in required if m in exit_codes)
    failures = tuple(sorted(
        m for m in required
        if exit_codes.get(m, 1) != 0))  # missing command counts as a failure

    unverified_required = tuple(sorted({
        edge[1] for edge in unverified_edges
        if edge[0] in required or edge[1] in required}))

    passed = not failures and not unverified_required
    return AuditReport(tuple(sorted(changed)), required, run, failures,
                       unverified_required, passed)
