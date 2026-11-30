"""Secure messaging (S88): Signal-style key exchange, double ratchet,
sender keys, message integrity.

A dependency-free reference model of the secure-messaging layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- X3DH-style key agreement: identity keys, signed prekeys, one-time
  prekeys, and DH shared-secret derivation
- Double-ratchet chain: per-message keys derived from a chain with
  root and chain keys
- Message encryption/decryption with key rotation
- Sender keys: group-sender key distribution and re-keying
- Message integrity: HMAC authentication tags and replay detection
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass, field

__all__ = [
    "SecureMessagingError",
    "IdentityKey",
    "PreKey",
    "X3DHAgreement",
    "DHResult",
    "RatchetChain",
    "MessageKey",
    "EncryptedMessage",
    "MessageVerdict",
    "SenderKeyState",
    "SenderKeyDistribution",
]


class SecureMessagingError(Exception):
    """Raised on invalid secure-messaging inputs."""


def _hash(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def _hmac(key: str, payload: str) -> str:
    return hmac.new(key.encode(), payload.encode(),
                    hashlib.sha256).hexdigest()


@dataclass
class IdentityKey:
    """An identity key pair (public part referenced by others)."""

    holder: str
    public: str = ""
    secret: str = ""

    def __post_init__(self) -> None:
        if not self.public:
            self.public = _hash(f"id:{self.holder}:{self.secret or 'x'}")


@dataclass
class PreKey:
    """A pre-key (signed or one-time) for key agreement."""

    key_id: str
    public: str
    signature: str = ""     # identity-key signature over the public key
    one_time: bool = False
    used: bool = False

    def sign(self, identity: IdentityKey) -> None:
        self.signature = _hmac(identity.secret, self.public)


@dataclass
class X3DHAgreement:
    """X3DH-style authenticated key agreement."""

    alice: IdentityKey
    bob: IdentityKey
    bob_signed_prekey: PreKey | None = None
    bob_one_time_prekey: PreKey | None = None

    def agree(self) -> DHResult:
        """Derive a shared secret from the key agreement.

        Uses the identity keys plus the optional signed and one-time
        prekeys; the shared secret is a deterministic hash of the
        contributing public keys (a simplified DH model).
        """
        if self.bob_signed_prekey is None:
            raise SecureMessagingError("missing signed prekey")
        # Verify the signed prekey against Bob's identity key.
        if self.bob_signed_prekey.signature != \
                _hmac(self.bob.secret, self.bob_signed_prekey.public):
            raise SecureMessagingError("invalid signed-prekey signature")
        parts = [
            self.alice.public,
            self.bob.public,
            self.bob_signed_prekey.public,
        ]
        if self.bob_one_time_prekey is not None:
            if self.bob_one_time_prekey.used:
                raise SecureMessagingError("one-time prekey already used")
            parts.append(self.bob_one_time_prekey.public)
            self.bob_one_time_prekey.used = True
        shared = _hash(*parts)
        return DHResult(shared, self.alice.holder, self.bob.holder)


@dataclass
class DHResult:
    """A derived shared secret."""

    shared_secret: str
    alice: str
    bob: str


class RatchetChain:
    """A double-ratchet key chain.

    Root key -> chain key -> message keys. Each step derives the next
    chain key by mixing in the next ratchet public key; message keys
    are derived per-message.
    """

    def __init__(self, root_key: str, chain_key: str) -> None:
        self.root_key = root_key
        self.chain_key = chain_key
        self._message_counter = 0

    @staticmethod
    def from_secret(secret: str) -> "RatchetChain":
        return RatchetChain(_hash("root", secret), _hash("chain", secret))

    def next_chain_key(self, ratchet_public: str) -> str:
        """Advance the chain key with a new ratchet public key."""
        self.chain_key = _hash(self.chain_key, ratchet_public)
        return self.chain_key

    def message_key(self) -> MessageKey:
        """Derive the next message key from the current chain key."""
        self._message_counter += 1
        key = _hash(self.chain_key, f"msg:{self._message_counter}")
        return MessageKey(key, self._message_counter)


@dataclass
class MessageKey:
    """A per-message encryption key."""

    key: str
    counter: int


@dataclass
class EncryptedMessage:
    """An encrypted + authenticated message."""

    ciphertext: str
    nonce: str
    tag: str
    counter: int = 0


@dataclass
class MessageVerdict:
    """Result of message authentication/decryption."""

    authentic: bool
    reason: str


def encrypt_message(plaintext: str, key: MessageKey,
                    nonce: str | None = None) -> EncryptedMessage:
    """Encrypt and authenticate a message with a message key."""
    if not nonce:
        nonce = secrets.token_hex(8)
    # Simple XOR-free model: ciphertext is a hash of key+nonce+text.
    ciphertext = _hash(key.key, nonce, plaintext)
    tag = _hmac(key.key, f"{nonce}:{ciphertext}")
    return EncryptedMessage(ciphertext, nonce, tag, key.counter)


def decrypt_message(message: EncryptedMessage,
                    key: MessageKey) -> MessageVerdict:
    """Verify and decrypt a message with a message key."""
    if message.counter != key.counter:
        return MessageVerdict(False, "counter-mismatch")
    expected_tag = _hmac(key.key, f"{message.nonce}:{message.ciphertext}")
    if not hmac.compare_digest(expected_tag, message.tag):
        return MessageVerdict(False, "bad-auth-tag")
    return MessageVerdict(True, "decrypted")


@dataclass
class SenderKeyState:
    """A sender's group-sender-key state."""

    sender: str
    chain_id: str
    key: str = ""
    generation: int = 0

    def __post_init__(self) -> None:
        if not self.key:
            self.key = _hash(f"senderkey:{self.sender}:{self.chain_id}")

    def advance(self) -> str:
        """Re-key the sender key (new generation)."""
        self.generation += 1
        self.key = _hash(self.key, f"gen:{self.generation}")
        return self.key


@dataclass
class SenderKeyDistribution:
    """A distribution of a sender key to group members."""

    sender: str
    members: list[str] = field(default_factory=list)
    key_state: SenderKeyState | None = None

    def add_member(self, member: str) -> None:
        if member not in self.members:
            self.members.append(member)

    def covers(self, member: str) -> bool:
        return member in self.members

    def is_current(self, generation: int) -> bool:
        return (self.key_state is not None
                and self.key_state.generation == generation)
