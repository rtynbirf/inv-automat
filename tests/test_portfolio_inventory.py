#!/usr/bin/env python3
"""Regression tests for the cross-owner portfolio inventory projection."""
import json
import unittest

from automat import inv_mechanism as M


class FakeHttp:
    def __init__(self, responses):
        self.responses = responses
        self.urls = []

    def get(self, url, accept=None, timeout=45):
        self.urls.append(url)
        value = self.responses.get(url)
        if isinstance(value, Exception):
            raise value
        if value is None:
            return 404, b"", {}
        return 200, json.dumps(value).encode("utf-8"), {}


class PortfolioInventoryTests(unittest.TestCase):
    def test_unions_user_and_public_org_repositories_and_resolves_heads(self):
        personal = [{
            "id": 1, "name": "personal", "full_name": "rtynbirf/personal",
            "owner": {"login": "rtynbirf"}, "default_branch": "main",
            "private": False, "archived": False, "fork": False,
        }]
        org_repo = {
            "id": 2, "name": "genesis", "full_name": "genesis-engine-project/genesis",
            "owner": {"login": "genesis-engine-project"},
            "default_branch": "main", "private": False,
            "archived": False, "fork": False,
        }
        urls = {
            f"{M.API}/users/rtynbirf/orgs?per_page=100&page=1":
                [{"login": "genesis-engine-project"}],
            f"{M.API}/orgs/genesis-engine-project/repos?type=public&per_page=100&page=1":
                [org_repo],
            f"{M.API}/repos/genesis-engine-project/genesis/commits/main":
                {"sha": "a" * 40},
            f"{M.API}/repos/rtynbirf/personal/commits/main":
                {"sha": "b" * 40},
        }
        http = FakeHttp(urls)
        rows = M.portfolio_inventory(http, "rtynbirf", personal_repos=personal)
        self.assertEqual(
            [x["repository"] for x in rows],
            ["genesis-engine-project/genesis", "rtynbirf/personal"])
        self.assertEqual(rows[0]["head_sha"], "a" * 40)
        self.assertEqual(rows[0]["head_status"], "RESOLVED")
        self.assertEqual(rows[1]["head_status"], "RESOLVED")

    def test_case_insensitive_duplicate_is_not_duplicated(self):
        personal = [{
            "id": 2, "name": "genesis", "full_name": "GENESIS-ENGINE-PROJECT/GENESIS",
            "owner": {"login": "GENESIS-ENGINE-PROJECT"},
            "default_branch": "main", "private": False,
        }]
        org_repo = {
            "id": 2, "name": "genesis", "full_name": "genesis-engine-project/genesis",
            "owner": {"login": "genesis-engine-project"},
            "default_branch": "main", "private": False,
        }
        urls = {
            f"{M.API}/users/rtynbirf/orgs?per_page=100&page=1":
                [{"login": "genesis-engine-project"}],
            f"{M.API}/orgs/genesis-engine-project/repos?type=public&per_page=100&page=1":
                [org_repo],
            f"{M.API}/repos/GENESIS-ENGINE-PROJECT/GENESIS/commits/main":
                {"sha": "c" * 40},
        }
        rows = M.portfolio_inventory(FakeHttp(urls), "rtynbirf", personal_repos=personal)
        self.assertEqual(len(rows), 1)

    def test_declared_public_org_is_included_without_public_membership(self):
        personal = [{
            "id": 1, "name": "personal", "full_name": "rtynbirf/personal",
            "owner": {"login": "rtynbirf"}, "default_branch": "main",
            "private": False,
        }]
        org_repo = {
            "id": 2, "name": "genesis", "full_name": "genesis-engine-project/genesis",
            "owner": {"login": "genesis-engine-project"},
            "default_branch": "main", "private": False,
        }
        urls = {
            f"{M.API}/users/rtynbirf/orgs?per_page=100&page=1": [],
            f"{M.API}/orgs/genesis-engine-project/repos?type=public&per_page=100&page=1":
                [org_repo],
            f"{M.API}/repos/genesis-engine-project/genesis/commits/main":
                {"sha": "d" * 40},
            f"{M.API}/repos/rtynbirf/personal/commits/main":
                {"sha": "e" * 40},
        }
        rows = M.portfolio_inventory(
            FakeHttp(urls), "rtynbirf", personal_repos=personal,
            organization_logins=["genesis-engine-project"])
        self.assertEqual(len(rows), 2)
        self.assertIn("genesis-engine-project/genesis",
                      [row["repository"] for row in rows])

    def test_missing_required_repository_fails_closed(self):
        personal = [{
            "id": 1, "name": "personal", "full_name": "rtynbirf/personal",
            "owner": {"login": "rtynbirf"}, "default_branch": "main",
        }]
        urls = {
            f"{M.API}/users/rtynbirf/orgs?per_page=100&page=1": [],
            f"{M.API}/repos/rtynbirf/personal/commits/main":
                {"sha": "f" * 40},
        }
        with self.assertRaisesRegex(RuntimeError, "required portfolio repositories missing"):
            M.portfolio_inventory(
                FakeHttp(urls), "rtynbirf", personal_repos=personal,
                required_repositories=["genesis-engine-project/genesis"])

    def test_unavailable_org_inventory_raises_instead_of_claiming_complete(self):
        class BrokenHttp:
            def get(self, url, accept=None, timeout=45):
                return 403, b"forbidden", {}
        with self.assertRaises(RuntimeError):
            M.portfolio_inventory(BrokenHttp(), "rtynbirf", personal_repos=[])

    def test_unresolved_default_branch_is_explicit(self):
        personal = [{
            "id": 3, "name": "empty", "full_name": "rtynbirf/empty",
            "owner": {"login": "rtynbirf"}, "default_branch": "main",
        }]
        urls = {
            f"{M.API}/users/rtynbirf/orgs?per_page=100&page=1": [],
        }
        rows = M.portfolio_inventory(FakeHttp(urls), "rtynbirf", personal_repos=personal)
        self.assertEqual(rows[0]["head_sha"], None)
        self.assertEqual(rows[0]["head_status"], "EMPTY_OR_UNRESOLVED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
