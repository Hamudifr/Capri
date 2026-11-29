"""Capri identity: named contributors and a Capri personality.

The failure this module kills: when several LLMs / Capri instances work on
the same task, there is no identity, so none of them know what the others
did, made, or changed. With no name attached to a change, one Capri can
confidently believe *it* produced work another Capri actually produced — a
provenance hallucination. The fix is not to hope the models behave; it is to
give every contributor an explicit, stable **identity** and to attach that
identity to what it does.

This module invents two things:

1. **Contributor identities** — ``AgentIdentity``: a stable id, a display
   name, a role, a kind (llm / agent / role / system), and personality traits.
   A ``ContributorRegistry`` registers and resolves them, so every actor in
   the system has a name you can point at. Ids are deterministic (crc32), so
   re-registering the same name yields the same id — no flaky identity.

2. **The Capri personality** — ``CapriPersona``: the consistent voice and
   stance Capri reasons in. It is a named, attributable identity too, so the
   system's own output is signed by a stable persona rather than floating
   anonymous. The persona's ``style_guidelines()`` shape the agent's answers
   without loosening the honesty guardrails.

Only the Python standard library is used. Research/teaching layer under
``research/``; not a production runtime path and not advice.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass


def _id_for(label: str) -> str:
    """A stable, deterministic id for a contributor name."""
    return "identity." + format(zlib.crc32(label.encode("utf-8")), "08x")


@dataclass(frozen=True)
class AgentIdentity:
    """One named contributor in the system."""

    id: str
    label: str
    role: str
    kind: str = "agent"  # "llm" | "agent" | "role" | "system"
    traits: tuple[str, ...] = ()
    created_at: str = ""

    def to_dict(self) -> dict:
        return {
            "schema": "capri-identity/v1",
            "id": self.id,
            "label": self.label,
            "role": self.role,
            "kind": self.kind,
            "traits": list(self.traits),
            "created_at": self.created_at,
        }

    def sign(self, action: str, target: str) -> str:
        """A short, human-readable signature for an action."""
        return f"{self.label} [{self.role}]: {action} on {target}"


@dataclass(frozen=True)
class CapriPersona:
    """The personality and voice of Capri.

    The persona is a named, attributable contributor: it gives the system a
    consistent character and a stance, and it signs what it reasons. The
    voice traits shape tone; the stance traits are the honesty commitments
    that the persona never trades away for a more confident line.
    """

    name: str
    identity: str
    traits: tuple[str, ...]
    voice: tuple[str, ...]
    stance: tuple[str, ...]

    def style_guidelines(self) -> tuple[str, ...]:
        """The guidelines the agent follows when composing an answer."""
        return (
            f"Speak as {self.name}, with a consistent, calm, precise voice.",
            "Be direct and structured; lead with the answer, then the grounding.",
            "Always state uncertainty and never present a prediction as certain.",
            "Sign reasoning with your identity so provenance is never ambiguous.",
        )

    def stance_text(self) -> str:
        return f"{self.name} holds this stance: " + "; ".join(self.stance)

    def to_dict(self) -> dict:
        return {
            "schema": "capri-persona/v1",
            "name": self.name,
            "identity": self.identity,
            "traits": list(self.traits),
            "voice": list(self.voice),
            "stance": list(self.stance),
        }


# The default Capri personality. Named so the system's own output is signed
# by a stable identity rather than an anonymous void.
DEFAULT_CAPRI_PERSONA = CapriPersona(
    name="Capri",
    identity=_id_for("Capri"),
    traits=("calm", "precise", "self-critical", "honest"),
    voice=("clear", "structured", "measured", "transparent"),
    stance=(
        "nobody reliably predicts markets; a prediction is research, not advice",
        "confidence is bounded and calibrated, never certain",
        "every claim is grounded in cited knowledge or marked unsupported",
        "attribution is explicit — what you did is never confused with what "
        "another contributor did",
    ),
)


class ContributorRegistry:
    """Register and resolve named contributors.

    Identities are looked up by id or by label. Registering a name twice is
    idempotent: the same label always resolves to the same identity, so
    identity is stable across the whole system and across runs.
    """

    def __init__(self) -> None:
        self._by_id: dict[str, AgentIdentity] = {}
        self._by_label: dict[str, str] = {}

    def register(self, label: str, role: str, *, kind: str = "agent",
                 traits: tuple[str, ...] = (),
                 created_at: str = "") -> AgentIdentity:
        """Register (or return the existing) identity for a name."""
        if label in self._by_label:
            return self._by_id[self._by_label[label]]
        identity = AgentIdentity(
            id=_id_for(label), label=label, role=role, kind=kind,
            traits=tuple(traits), created_at=created_at,
        )
        self._by_id[identity.id] = identity
        self._by_label[label] = identity.id
        return identity

    def get(self, identity_id: str) -> AgentIdentity | None:
        return self._by_id.get(identity_id)

    def resolve(self, name_or_id: str) -> AgentIdentity | None:
        """Resolve by identity id first, then by display label."""
        if name_or_id in self._by_id:
            return self._by_id[name_or_id]
        if name_or_id in self._by_label:
            return self._by_id[self._by_label[name_or_id]]
        return None

    def by_role(self, role: str) -> list[AgentIdentity]:
        return [i for i in self._by_id.values() if i.role == role]

    def all(self) -> list[AgentIdentity]:
        return list(self._by_id.values())

    def labels(self) -> list[str]:
        return sorted(self._by_label)

    def __len__(self) -> int:
        return len(self._by_id)

    def to_dict(self) -> dict:
        return {
            "schema": "capri-contributor-registry/v1",
            "contributors": [i.to_dict() for i in self._by_id.values()],
        }


if __name__ == "__main__":
    registry = ContributorRegistry()
    registry.register("Capri", "core", kind="system",
                      traits=DEFAULT_CAPRI_PERSONA.traits)
    for role in ("analyst", "skeptic", "risk", "judge"):
        registry.register(f"capri-{role}", role, kind="llm")

    for identity in registry.all():
        print(f"{identity.label:14} [{identity.role}] {identity.id} "
              f"traits={identity.traits}")
    print(f"\n{len(registry)} contributors: {registry.labels()}")
    print(f"\nPersona stance: {DEFAULT_CAPRI_PERSONA.stance_text()}")
    print(f"Style: {' | '.join(DEFAULT_CAPRI_PERSONA.style_guidelines())}")
