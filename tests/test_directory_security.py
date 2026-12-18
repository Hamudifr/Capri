"""Tests for capri_runtime.directory_security (S128)."""

import unittest

from capri_runtime.directory_security import (
    DirectoryObject,
    DirectoryRisk,
    DirectorySecurityError,
    DirectoryService,
    DelegationVerdict,
    KerberosTicket,
    PrivilegePath,
    check_delegation,
    find_privilege_paths,
    score_directory_risk,
)


class TestDirectory(unittest.TestCase):

    def test_bad_type(self):
        with self.assertRaises(DirectorySecurityError):
            DirectoryObject("x", "forest")

    def test_nested_membership(self):
        service = DirectoryService("ad")
        service.add(DirectoryObject("all-staff", "group",
                                    members={"devs"}))
        service.add(DirectoryObject("devs", "group",
                                    members={"alice", "bob"}))
        service.add(DirectoryObject("alice", "user"))
        service.add(DirectoryObject("bob", "user"))
        members = service.members_of("all-staff")
        self.assertEqual(members, {"devs", "alice", "bob"})

    def test_unknown_object(self):
        service = DirectoryService("ad")
        self.assertEqual(service.members_of("ghost"), set())


class TestTickets(unittest.TestCase):

    def test_ticket_valid(self):
        ticket = KerberosTicket("alice", "svc", "keyhash")
        self.assertTrue(ticket.is_valid(frozenset({"keyhash"})))

    def test_ticket_invalid(self):
        ticket = KerberosTicket("alice", "svc", "keyhash")
        self.assertFalse(ticket.is_valid(frozenset({"other"})))


class TestDelegation(unittest.TestCase):

    def test_allowed(self):
        account = DirectoryObject("svc", "service",
                                  delegated_services={"sql"})
        verdict: DelegationVerdict = check_delegation(
            account, "sql", frozenset({"sql"}))
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "delegation-allowed")

    def test_denied(self):
        account = DirectoryObject("svc", "service")
        verdict = check_delegation(account, "sql", frozenset())
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "delegation-not-allowed")


class TestPrivilegePaths(unittest.TestCase):

    def test_find_path(self):
        service = DirectoryService("ad")
        service.add(DirectoryObject("all", "group", members={"devs"}))
        service.add(DirectoryObject("devs", "group",
                                    members={"alice"}))
        service.add(DirectoryObject("alice", "user",
                                    members={"file-server"}))
        service.add(DirectoryObject("file-server", "computer"))
        paths: list[PrivilegePath] = find_privilege_paths(
            service, "alice", "file-server")
        self.assertEqual(len(paths), 1)
        self.assertEqual(paths[0].principal, "alice")
        self.assertEqual(paths[0].resource, "file-server")

    def test_no_path(self):
        service = DirectoryService("ad")
        service.add(DirectoryObject("alice", "user"))
        service.add(DirectoryObject("file-server", "computer"))
        paths = find_privilege_paths(service, "alice", "file-server")
        self.assertEqual(paths, [])


class TestRisk(unittest.TestCase):

    def test_clean(self):
        service = DirectoryService("ad")
        risk: DirectoryRisk = score_directory_risk(service)
        self.assertEqual(risk.level, "low")

    def test_weak_delegation(self):
        service = DirectoryService("ad")
        risk = score_directory_risk(service, weak_delegations=1,
                                    exposed_paths=1)
        self.assertGreaterEqual(risk.score, 40.0)
        self.assertEqual(risk.level, "high")

    def test_broad_service_group(self):
        service = DirectoryService("ad")
        service.add(DirectoryObject("svc", "service",
                                    members={f"m{i}" for i in range(6)}))
        risk = score_directory_risk(service)
        self.assertIn("broad-service-group", risk.factors)


if __name__ == "__main__":
    unittest.main()
