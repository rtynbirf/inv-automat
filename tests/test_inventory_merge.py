#!/usr/bin/env python3
"""Regression tests for the Core/Search repository inventory union."""
import unittest

from automat import inv_mechanism as M


class InventoryNameMerge(unittest.TestCase):
    def test_core_only_repository_is_not_dropped(self):
        core = [{"name": "alpha"}, {"name": "beta"}]
        search = [{"name": "alpha"}]
        self.assertEqual(M.merge_repo_names(core, search), ["alpha", "beta"])

    def test_names_are_deduplicated_case_insensitively(self):
        core = [{"name": "Singulyar"}]
        search = [{"name": "singulyar"}, {"name": "other"}]
        self.assertEqual(M.merge_repo_names(core, search), ["other", "Singulyar"])

    def test_name_differences_are_reported_exactly(self):
        core = [{"name": "alpha"}, {"name": "beta"}]
        search = [{"name": "alpha"}, {"name": "gamma"}]
        self.assertEqual(M.repo_name_diff(core, search), {
            "comparable": True, "core_only": ["beta"], "search_only": ["gamma"]})

    def test_canonical_commit_total_excludes_search_only_rows(self):
        gitdata = {
            "core": {"commits": 4},
            "search-only": {"commits": 10},
            "failed": {"error": "clone failed"},
        }
        self.assertEqual(M.sum_commits(gitdata, ["core", "failed"]), 4)
        self.assertEqual(M.sum_commits(gitdata), 14)

    def test_missing_core_falls_back_without_fake_difference(self):
        search = [{"name": "alpha"}]
        self.assertEqual(M.merge_repo_names(None, search), ["alpha"])
        self.assertEqual(M.repo_name_diff(None, search), {
            "comparable": False, "core_only": [], "search_only": []})


if __name__ == "__main__":
    unittest.main(verbosity=2)
