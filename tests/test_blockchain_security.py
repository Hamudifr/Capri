"""Tests for S82 — blockchain & cryptocurrency security."""

from __future__ import annotations

import unittest

from capri_runtime.blockchain_security import (
    AddressRiskModel,
    BlockchainError,
    ConsensusState,
    SmartContract,
    Transaction,
    Wallet,
    audit_contract,
    check_transaction,
    evaluate_consensus,
    score_address,
)


class TestWallet(unittest.TestCase):
    def test_address_derivation(self) -> None:
        wallet = Wallet("w1", "secret")
        addr0 = wallet.address(0)
        addr1 = wallet.address(1)
        self.assertTrue(addr0.startswith("0x"))
        self.assertNotEqual(addr0, addr1)
        self.assertEqual(wallet.address(0), addr0)  # deterministic

    def test_invalid_index(self) -> None:
        wallet = Wallet("w1", "secret")
        with self.assertRaises(BlockchainError):
            wallet.address(-1)

    def test_sign(self) -> None:
        wallet = Wallet("w1", "secret")
        self.assertEqual(
            wallet.sign("payload"), wallet.sign("payload"))
        self.assertNotEqual(wallet.sign("a"), wallet.sign("b"))


class TestTransactions(unittest.TestCase):
    def test_safe(self) -> None:
        tx = Transaction("tx1", "0xA", "0xB", 1.0)
        verdict = check_transaction(tx)
        self.assertTrue(verdict.safe)

    def test_nonce_replay(self) -> None:
        tx = Transaction("tx1", "0xA", "0xB", 1.0, nonce=5)
        verdict = check_transaction(tx, processed_nonces={5})
        self.assertFalse(verdict.safe)
        self.assertIn("nonce-replay:5", verdict.reasons)

    def test_bad_signature(self) -> None:
        wallet = Wallet("w1", "secret")
        tx = Transaction("tx1", "0xA", "0xB", 1.0, signature="wrong")
        verdict = check_transaction(tx, wallet)
        self.assertFalse(verdict.safe)
        self.assertIn("bad-signature", verdict.reasons)

    def test_good_signature(self) -> None:
        wallet = Wallet("w1", "secret")
        tx = Transaction("tx1", "0xA", "0xB", 1.0,
                         signature=wallet.sign("tx1"))
        self.assertTrue(check_transaction(tx, wallet).safe)

    def test_fee_too_low(self) -> None:
        tx = Transaction("tx1", "0xA", "0xB", 1.0)
        verdict = check_transaction(tx, min_fee=0.01)
        self.assertFalse(verdict.safe)
        self.assertIn("fee-too-low", verdict.reasons)


class TestSmartContracts(unittest.TestCase):
    def test_reentrancy(self) -> None:
        contract = SmartContract("Token", external_call=True)
        verdict = audit_contract(contract)
        self.assertTrue(verdict.vulnerable)
        self.assertIn("reentrancy", verdict.flags)

    def test_overflow_and_access(self) -> None:
        contract = SmartContract("C", unsigned_math=True,
                                 unchecked_admin=True)
        verdict = audit_contract(contract)
        self.assertIn("integer-overflow", verdict.flags)
        self.assertIn("missing-access-control", verdict.flags)

    def test_clean_contract(self) -> None:
        verdict = audit_contract(SmartContract("Safe"))
        self.assertFalse(verdict.vulnerable)


class TestConsensus(unittest.TestCase):
    def test_fifty_one(self) -> None:
        verdict = evaluate_consensus(ConsensusState(10, 0.6))
        self.assertTrue(verdict.vulnerable)
        self.assertEqual(verdict.reason, "fifty-one-percent")

    def test_selfish_mining(self) -> None:
        verdict = evaluate_consensus(
            ConsensusState(chain_length=12, attacker_share=0.4,
                           honest_length=10))
        self.assertTrue(verdict.vulnerable)
        self.assertEqual(verdict.reason, "selfish-mining")

    def test_safe(self) -> None:
        verdict = evaluate_consensus(
            ConsensusState(chain_length=10, attacker_share=0.3,
                           honest_length=10))
        self.assertFalse(verdict.vulnerable)


class TestAddressRisk(unittest.TestCase):
    def test_blacklisted(self) -> None:
        model = AddressRiskModel(blacklist=frozenset({"0xEVIL"}))
        risk = score_address("0xEVIL", model)
        self.assertEqual(risk.risk_level, "critical")
        self.assertIn("blacklisted", risk.labels)

    def test_cluster(self) -> None:
        model = AddressRiskModel(
            cluster_sizes={"0xBIG": 200})
        risk = score_address("0xBIG", model)
        self.assertIn("large-cluster", risk.labels)

    def test_benign(self) -> None:
        risk = score_address("0xGOOD", AddressRiskModel())
        self.assertEqual(risk.risk_level, "low")


if __name__ == "__main__":
    unittest.main()
