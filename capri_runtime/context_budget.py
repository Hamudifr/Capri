"""Context budget audit - the bounded static-context accounting, made deterministic.

ECC's ``context-budget`` skill manages context-window usage: for a live request
it routes to the provider's native meter, but for an explicit installation
audit it performs a **bounded, read-only** static component audit that classifies
components by class, estimates eager/discovery overhead by class, and reports
the heaviest entries and headroom. Its buildable core is that **accounting**:
components classified into categories, byte sizes summed per category, and each
category's share of the total - with the invariant that the categories add up
to the whole (unclassified absorbs the remainder).

This module turns that accounting into a deterministic, count-backed budget.
`ContextComponent` captures one named context component with its byte size and
category. `ContextBudget` accumulates components into a **bounded** per-class
inventory (FIFO eviction past the cap, mirroring the skill's "cap inventory
output at 50 entries per component class"), and computes the total, the
per-category byte breakdown and shares (which always sum to the total), the
heaviest components, and the headroom against a declared capacity.

The point is that "how much context does this use?" becomes a measurable,
accounted claim with an explicit, sum-consistent breakdown - not a vague
estimate. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class ContextBudgetError(ValueError):
    """Context budget input violates the bounded contract."""


#: The valid context component categories, matching the skill's component
#: classes (eager-discovery metadata plus the residual bucket).
CONTEXT_CATEGORIES = frozenset(
    ("agent_metadata", "skill_metadata", "command_metadata", "tool_schema",
     "instruction_file", "other", "unclassified")
)


@dataclass(frozen=True, slots=True)
class ContextComponent:
    """One named context component with a byte size and a category."""

    name: str
    size_bytes: int
    category: str

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 256:
            raise ContextBudgetError("name is invalid")
        if contains_surrogate(self.name):
            raise ContextBudgetError("name contains invalid Unicode")
        if isinstance(self.size_bytes, bool) or not isinstance(self.size_bytes, int):
            raise ContextBudgetError("size_bytes must be an integer")
        if self.size_bytes < 0:
            raise ContextBudgetError("size_bytes must be non-negative")
        if self.category not in CONTEXT_CATEGORIES:
            raise ContextBudgetError(f"category must be one of {sorted(CONTEXT_CATEGORIES)}")


@dataclass(slots=True)
class ContextBudget:
    """A bounded context-overhead budget with a sum-consistent breakdown."""

    capacity_bytes: int
    max_per_category: int = 50
    _components: list = field(default_factory=list)
    _evicted: int = 0

    def __post_init__(self) -> None:
        if isinstance(self.capacity_bytes, bool) or not isinstance(self.capacity_bytes, int):
            raise ContextBudgetError("capacity_bytes must be an integer")
        if self.capacity_bytes < 0:
            raise ContextBudgetError("capacity_bytes must be non-negative")
        if isinstance(self.max_per_category, bool) or not isinstance(self.max_per_category, int):
            raise ContextBudgetError("max_per_category must be an integer")
        if not 1 <= self.max_per_category <= 512:
            raise ContextBudgetError("max_per_category must be from 1 through 512")

    def add(self, component: ContextComponent) -> None:
        """Record a component, FIFO-evicting past the per-category cap."""
        if type(component) is not ContextComponent:
            raise ContextBudgetError("component must be a ContextComponent")
        self._components.append(component)
        matching = [c for c in self._components if c.category == component.category]
        if len(matching) > self.max_per_category:
            # FIFO: evict the oldest excess, keep the most recent entries.
            excess = len(matching) - self.max_per_category
            for c in matching[:excess]:
                self._components.remove(c)
                self._evicted += 1

    def add_all(self, components) -> int:
        """Record a batch, returning the number recorded."""
        if type(components) is not tuple or any(
                type(c) is not ContextComponent for c in components):
            raise ContextBudgetError("components must be a tuple of ContextComponent")
        for component in components:
            self.add(component)
        return len(components)

    @property
    def components(self) -> tuple:
        return tuple(self._components)

    @property
    def evicted(self) -> int:
        return self._evicted

    @property
    def total_bytes(self) -> int:
        """Total bytes across all recorded components."""
        return sum(c.size_bytes for c in self._components)

    @property
    def category_bytes(self) -> dict:
        """Bytes per category, including zero-valued categories."""
        return {cat: sum(c.size_bytes for c in self._components if c.category == cat)
                for cat in sorted(CONTEXT_CATEGORIES)}

    @property
    def shares(self) -> dict:
        """Fraction of the total bytes each category holds (0.0 when empty)."""
        total = self.total_bytes
        return {cat: (bytes_ / total if total else 0.0)
                for cat, bytes_ in self.category_bytes.items()}

    @property
    def categories_sum_to_total(self) -> bool:
        """Invariant: the categories' byte totals equal the overall total."""
        return sum(self.category_bytes.values()) == self.total_bytes

    @property
    def heaviest(self) -> tuple:
        """The recorded components, largest first (then by name)."""
        return tuple(sorted(self._components,
                            key=lambda c: (-c.size_bytes, c.name)))

    def heaviest_n(self, n: int) -> tuple:
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ContextBudgetError("n must be a non-negative integer")
        return self.heaviest[:n]

    @property
    def headroom(self) -> int:
        """Remaining capacity (capacity - used), floored at zero."""
        return max(self.capacity_bytes - self.total_bytes, 0)

    @property
    def utilization(self) -> float:
        """Fraction of capacity used (0.0 when the capacity is zero)."""
        if self.capacity_bytes == 0:
            return 0.0
        return min(self.total_bytes / self.capacity_bytes, 1.0)

    @property
    def fits(self) -> bool:
        return self.total_bytes <= self.capacity_bytes

    def report(self, top: int = 5) -> dict:
        """A compact accounting report: totals, breakdown, heaviest, headroom."""
        return {
            "capacity_bytes": self.capacity_bytes,
            "total_bytes": self.total_bytes,
            "category_bytes": self.category_bytes,
            "shares": self.shares,
            "categories_sum_to_total": self.categories_sum_to_total,
            "heaviest": [(c.name, c.size_bytes, c.category)
                         for c in self.heaviest_n(top)],
            "headroom_bytes": self.headroom,
            "utilization": round(self.utilization, 6),
            "evicted": self._evicted,
        }
