#!/usr/bin/env python3
"""Regression tests for semantic claim verification."""
import datetime
import unittest

from automat import inv_mechanism as M


class ClaimVerificationSemantics(unittest.TestCase):
    def verify(self, qty, value, scope, quote, facts=None, deep_map=None):
        claim = {"qty": qty, "value": value, "plus": False,
                 "scope": scope, "quote": quote}
        return M.verify_claim(claim, facts or {}, deep_map or {})

    def test_repo_subscribers_are_not_account_followers(self):
        result = self.verify(
            "followers", 3, "nous", "3 подписчика", {"followers": 1})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")
        self.assertIsNone(result["fact"])

    def test_embedded_fleet_snapshot_is_not_repo_commit_count(self):
        result = self.verify(
            "commits", 13960, "genesis-v05",
            "data/genesis-v04.json — реальные находки флота rtynbirf: 85 репо, 13960 коммитов",
            {"per_repo": {"genesis-v05": 46}})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")

    def test_mirror_snapshot_is_not_vault_commit_count(self):
        result = self.verify(
            "commits", 2387, "mirror-vault",
            "mirror-part-S1..S4-singulyar — тяжёлое тело singulyar (2387 коммитов)",
            {"per_repo": {"mirror-vault": 19}})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")

    def test_fund_tracks_are_not_total_corpus_songs(self):
        result = self.verify(
            "songs", 68, "singulyar",
            "Песни фонда — 68; очередь data/фонд.json",
            deep_map={("singulyar", "songs"): {"value": 61, "method": "corpus index"}})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")

    def test_pipeline_languages_are_not_total_corpus_languages(self):
        result = self.verify(
            "languages", 197, "singulyar",
            "Языки флагмана 197 (цель 200), конвейер: 157 реальных + 40",
            deep_map={("singulyar", "languages"): {"value": 12, "method": "corpus index"}})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")

    def test_bridge_filter_languages_are_not_total_corpus_languages(self):
        result = self.verify(
            "languages", 18, "singulyar",
            "языки 18, фильтр моста 9, голос 6",
            deep_map={("singulyar", "languages"): {"value": 12, "method": "corpus index"}})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")

    def test_supplemental_tools_are_not_the_whole_catalog(self):
        result = self.verify(
            "tools", 107, "polymath-tools-atlas",
            "Дополнения ПОЛИМАТа: 107 инструментов",
            deep_map={("polymath-tools-atlas", "tools"): {"value": 665, "method": "json-list"}})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")

    def test_stale_corpus_index_cannot_fail_a_current_claim(self):
        result = self.verify(
            "songs", 68, "singulyar", "Всего в корпусе 68 песен",
            deep_map={("singulyar", "songs"): {
                "value": 61,
                "method": "индекс корпуса RUVSON (сборка 2026-10-12)"}})
        self.assertEqual(result["verdict"], "UNVERIFIABLE")
        self.assertIn("устарел", result["note"])

    def test_global_commit_total_uses_all_authors_not_author_search(self):
        result = self.verify(
            "commits", 16040, "global", "коммитов всего 16040",
            {"commits_author_search": 10633, "commits_sum_clones": 21498})
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["fact"], 21498)
        self.assertIn("не используется для total", result["note"])

    def test_current_repo_commit_claim_still_verifies(self):
        result = self.verify(
            "commits", 4, "singulyar", "4 коммита в этом репозитории",
            {"per_repo": {"singulyar": 5}})
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["fact"], 5)

    def test_today_deep_evidence_is_not_stale(self):
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        self.assertIsNone(M._stale_deep_evidence_date(
            {"method": "corpus index (сборка " + today + ")"}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
