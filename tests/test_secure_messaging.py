"""Tests for S88 — secure messaging."""

from __future__ import annotations

import unittest

from capri_runtime.secure_messaging import (
    DHResult,
    EncryptedMessage,
    IdentityKey,
    MessageKey,
    MessageVerdict,
    PreKey,
    RatchetChain,
    SecureMessagingError,
    SenderKeyDistribution,
    SenderKeyState,
    X3DHAgreement,
    decrypt_message,
    encrypt_message,
)


class TestX3DH(unittest.TestCase):
    def test_agreement(self) -> None:
        alice = IdentityKey("alice", secret="a-secret")
        bob = IdentityKey("bob", secret="b-secret")
        sp = PreKey("sp1", "sp-public")
        sp.sign(bob)
        otp = PreKey("otp1", "otp-public", one_time=True)
        result: DHResult = X3DHAgreement(
            alice, bob, sp, otp).agree()
        self.assertEqual(result.alice, "alice")
        self.assertEqual(result.bob, "bob")
        self.assertTrue(result.shared_secret)

    def test_one_time_prekey_reuse(self) -> None:
        alice = IdentityKey("alice", secret="a")
        bob = IdentityKey("bob", secret="b")
        sp = PreKey("sp1", "sp-pub")
        sp.sign(bob)
        otp = PreKey("otp1", "otp-pub", one_time=True)
        agreement = X3DHAgreement(alice, bob, sp, otp)
        agreement.agree()
        with self.assertRaises(SecureMessagingError):
            agreement.agree()

    def test_missing_signed_prekey(self) -> None:
        alice = IdentityKey("alice", secret="a")
        bob = IdentityKey("bob", secret="b")
        with self.assertRaises(SecureMessagingError):
            X3DHAgreement(alice, bob).agree()

    def test_bad_prekey_signature(self) -> None:
        alice = IdentityKey("alice", secret="a")
        bob = IdentityKey("bob", secret="b")
        sp = PreKey("sp1", "sp-pub")
        sp.signature = "forged"
        with self.assertRaises(SecureMessagingError):
            X3DHAgreement(alice, bob, sp).agree()


class TestRatchet(unittest.TestCase):
    def test_message_keys(self) -> None:
        chain = RatchetChain.from_secret("shared")
        key1 = chain.message_key()
        key2 = chain.message_key()
        self.assertNotEqual(key1.key, key2.key)
        self.assertEqual(key2.counter, 2)

    def test_chain_advance(self) -> None:
        chain = RatchetChain.from_secret("shared")
        before = chain.chain_key
        chain.next_chain_key("ratchet-pub")
        self.assertNotEqual(before, chain.chain_key)


class TestMessages(unittest.TestCase):
    def test_roundtrip(self) -> None:
        chain = RatchetChain.from_secret("shared")
        key = chain.message_key()
        msg = encrypt_message("hello", key)
        verdict: MessageVerdict = decrypt_message(msg, key)
        self.assertTrue(verdict.authentic)

    def test_tampered_tag(self) -> None:
        chain = RatchetChain.from_secret("shared")
        key = chain.message_key()
        msg = encrypt_message("hello", key)
        msg.tag = "tampered"
        verdict = decrypt_message(msg, key)
        self.assertFalse(verdict.authentic)
        self.assertEqual(verdict.reason, "bad-auth-tag")

    def test_wrong_counter(self) -> None:
        chain = RatchetChain.from_secret("shared")
        key1 = chain.message_key()
        chain.message_key()  # advance
        msg = encrypt_message("hello", key1)
        verdict = decrypt_message(msg, key1)
        self.assertTrue(verdict.authentic)
        # Using a later key on an earlier message.
        key2 = chain.message_key()
        verdict2 = decrypt_message(msg, key2)
        self.assertFalse(verdict2.authentic)
        self.assertEqual(verdict2.reason, "counter-mismatch")


class TestSenderKeys(unittest.TestCase):
    def test_rekey(self) -> None:
        state = SenderKeyState("sender", "chain-1")
        first = state.key
        state.advance()
        self.assertNotEqual(first, state.key)
        self.assertEqual(state.generation, 1)

    def test_distribution(self) -> None:
        dist = SenderKeyDistribution("sender", key_state=SenderKeyState("sender", "c1"))
        dist.add_member("a")
        dist.add_member("b")
        self.assertTrue(dist.covers("a"))
        self.assertFalse(dist.covers("c"))
        self.assertTrue(dist.is_current(dist.key_state.generation))


if __name__ == "__main__":
    unittest.main()
