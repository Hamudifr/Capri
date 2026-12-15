"""Tests for S172 storage and data-at-rest encryption security."""

import unittest

from capri_runtime.storage_security import (
    ObjectBucket,
    SnapshotRecord,
    StorageError,
    StorageVolume,
    check_bucket,
    check_snapshot,
    check_volume,
    score_storage_risk,
)


class TestModel(unittest.TestCase):
    def test_volume(self):
        v = StorageVolume("vol1", True, True, True, True)
        self.assertEqual(v.volume_id, "vol1")

    def test_volume_requires_id(self):
        with self.assertRaises(StorageError):
            StorageVolume("", True, True, True, True)

    def test_bucket(self):
        b = ObjectBucket("b1", False, False, True, True)
        self.assertEqual(b.bucket_id, "b1")

    def test_snapshot(self):
        s = SnapshotRecord("snap1", "vol1", True, True, True)
        self.assertEqual(s.snapshot_id, "snap1")


class TestVolume(unittest.TestCase):
    def test_safe(self):
        v = check_volume(StorageVolume("vol1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_volume(StorageVolume("vol1", False, False, True, True))
        self.assertIn("volume-unencrypted", v.reasons)

    def test_key_not_wrapped(self):
        v = check_volume(StorageVolume("vol1", True, False, True, True))
        self.assertIn("key-not-wrapped", v.reasons)

    def test_unrestricted_access(self):
        v = check_volume(StorageVolume("vol1", True, True, False, True))
        self.assertIn("volume-access-unrestricted", v.reasons)

    def test_snapshot_disabled(self):
        v = check_volume(StorageVolume("vol1", True, True, True, False))
        self.assertIn("snapshot-disabled", v.reasons)


class TestBucket(unittest.TestCase):
    def test_safe(self):
        v = check_bucket(ObjectBucket("b1", False, False, True, True))
        self.assertTrue(v.safe)

    def test_public_read(self):
        v = check_bucket(ObjectBucket("b1", True, False, True, True))
        self.assertIn("bucket-public-read", v.reasons)

    def test_public_write(self):
        v = check_bucket(ObjectBucket("b1", False, True, True, True))
        self.assertIn("bucket-public-write", v.reasons)

    def test_not_versioned(self):
        v = check_bucket(ObjectBucket("b1", False, False, False, True))
        self.assertIn("bucket-not-versioned", v.reasons)

    def test_unencrypted(self):
        v = check_bucket(ObjectBucket("b1", False, False, True, False))
        self.assertIn("bucket-unencrypted", v.reasons)


class TestSnapshot(unittest.TestCase):
    def test_safe(self):
        v = check_snapshot(SnapshotRecord("s1", "v1", True, True, True))
        self.assertTrue(v.safe)

    def test_inconsistent(self):
        v = check_snapshot(SnapshotRecord("s1", "v1", False, True, True))
        self.assertIn("snapshot-inconsistent", v.reasons)

    def test_unencrypted(self):
        v = check_snapshot(SnapshotRecord("s1", "v1", True, False, True))
        self.assertIn("snapshot-unencrypted", v.reasons)

    def test_restore_untested(self):
        v = check_snapshot(SnapshotRecord("s1", "v1", True, True, False))
        self.assertIn("restore-not-tested", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        vol = check_volume(StorageVolume("vol1", True, True, True, True))
        bkt = check_bucket(ObjectBucket("b1", False, False, True, True))
        snap = check_snapshot(SnapshotRecord("s1", "vol1", True, True, True))
        return score_storage_risk(vol, bkt, snap, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_exfiltration(self):
        vol = check_volume(StorageVolume("vol1", True, True, True, True))
        bkt = check_bucket(ObjectBucket("b1", False, False, True, True))
        snap = check_snapshot(SnapshotRecord("s1", "vol1", True, True, True))
        r = score_storage_risk(vol, bkt, snap, True)
        self.assertIn("data-exfiltration", r.factors)

    def test_bad_bucket(self):
        vol = check_volume(StorageVolume("vol1", True, True, True, True))
        bkt = check_bucket(ObjectBucket("b1", True, True, False, False))
        snap = check_snapshot(SnapshotRecord("s1", "vol1", True, True, True))
        r = score_storage_risk(vol, bkt, snap, False)
        self.assertIn("bucket-public-write", r.factors)

    def test_critical(self):
        vol = check_volume(StorageVolume("vol1", False, False, False, False))
        bkt = check_bucket(ObjectBucket("b1", True, True, False, False))
        snap = check_snapshot(SnapshotRecord("s1", "vol1", False, False,
                                             False))
        r = score_storage_risk(vol, bkt, snap, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
