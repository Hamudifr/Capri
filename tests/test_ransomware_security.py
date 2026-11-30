"""Tests for S140 ransomware defense."""

import unittest

from capri_runtime.ransomware_security import (
    EncryptionReport,
    RansomwareError,
    RansomwareIncident,
    RecoveryPosture,
    check_exfiltration,
    score_ransomware_risk,
    assess_recovery,
)


class TestIncident(unittest.TestCase):
    def test_create(self):
        i = RansomwareIncident("r1")
        self.assertEqual(i.incident_id, "r1")

    def test_requires_id(self):
        with self.assertRaises(RansomwareError):
            RansomwareIncident("")


class TestEncryption(unittest.TestCase):
    def test_progress(self):
        r = EncryptionReport(files_total=100, files_encrypted=50)
        self.assertAlmostEqual(r.progress, 0.5)

    def test_encrypted_exceeds_total(self):
        with self.assertRaises(RansomwareError):
            EncryptionReport(files_total=10, files_encrypted=20)

    def test_no_files(self):
        r = EncryptionReport()
        self.assertEqual(r.progress, 0.0)


class TestRecovery(unittest.TestCase):
    def test_no_backups(self):
        posture = RecoveryPosture(backups_available=False)
        v = assess_recovery(EncryptionReport(10, 5), posture)
        self.assertFalse(v.recoverable)
        self.assertIn("no-backups-available", v.reasons)

    def test_immutable_backups(self):
        posture = RecoveryPosture(backups_available=True,
                                  backups_immutable=True,
                                  last_restore_tested=1.0)
        v = assess_recovery(EncryptionReport(10, 1), posture)
        self.assertTrue(v.recoverable)
        self.assertNotIn("backups-not-immutable", v.reasons)

    def test_non_immutable(self):
        posture = RecoveryPosture(backups_available=True,
                                  backups_immutable=False,
                                  last_restore_tested=1.0)
        v = assess_recovery(EncryptionReport(10, 1), posture)
        self.assertIn("backups-not-immutable", v.reasons)

    def test_untested_restore(self):
        posture = RecoveryPosture(backups_available=True,
                                  backups_immutable=True,
                                  last_restore_tested=60.0)
        v = assess_recovery(EncryptionReport(10, 1), posture)
        self.assertIn("restore-not-recently-tested", v.reasons)


class TestExfiltration(unittest.TestCase):
    def test_no_exfiltration(self):
        v = check_exfiltration(RansomwareIncident("r1"))
        self.assertFalse(v.exfiltrated)

    def test_data_stolen(self):
        v = check_exfiltration(RansomwareIncident("r1"), stolen_gb=10.0)
        self.assertTrue(v.exfiltrated)
        self.assertTrue(v.data_stolen)
        self.assertIn("data-stolen", v.reasons)

    def test_double_extortion(self):
        inc = RansomwareIncident("r1", double_extortion=True)
        v = check_exfiltration(inc)
        self.assertTrue(v.exfiltrated)
        self.assertIn("double-extortion-demand", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        inc = RansomwareIncident("r1")
        report = EncryptionReport(files_total=100, files_encrypted=1)
        exfil = check_exfiltration(inc)
        posture = RecoveryPosture(backups_available=True,
                                  backups_immutable=True,
                                  last_restore_tested=1.0)
        recovery = assess_recovery(report, posture)
        r = score_ransomware_risk(inc, report, exfil, recovery)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_encryption_progress(self):
        inc = RansomwareIncident("r1")
        report = EncryptionReport(files_total=100, files_encrypted=90)
        posture = RecoveryPosture(backups_available=True,
                                  backups_immutable=True,
                                  last_restore_tested=1.0)
        recovery = assess_recovery(report, posture)
        r = score_ransomware_risk(inc, report, check_exfiltration(inc),
                                  recovery)
        self.assertIn("high-encryption-progress", r.factors)

    def test_exfiltration_boost(self):
        inc = RansomwareIncident("r1")
        report = EncryptionReport(100, 1)
        posture = RecoveryPosture(backups_available=True,
                                  backups_immutable=True,
                                  last_restore_tested=1.0)
        recovery = assess_recovery(report, posture)
        r = score_ransomware_risk(inc, report, check_exfiltration(inc, 5.0),
                                  recovery)
        self.assertIn("data-stolen", r.factors)

    def test_no_recovery(self):
        inc = RansomwareIncident("r1")
        report = EncryptionReport(100, 1)
        exfil = check_exfiltration(inc)
        posture = RecoveryPosture(backups_available=False)
        recovery = assess_recovery(report, posture)
        r = score_ransomware_risk(inc, report, exfil, recovery)
        self.assertIn("no-backups-available", r.factors)

    def test_critical(self):
        inc = RansomwareIncident("r1", double_extortion=True)
        report = EncryptionReport(files_total=100, files_encrypted=100)
        exfil = check_exfiltration(inc, stolen_gb=10.0)
        posture = RecoveryPosture(backups_available=False)
        recovery = assess_recovery(report, posture)
        r = score_ransomware_risk(inc, report, exfil, recovery)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
