#!/usr/bin/env python3
"""Offline regression tests for DOM FSM journal integrity and retry safety."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from ДОМ import avtomat as A


class DomJournalSafety(unittest.TestCase):
    def test_append_refuses_to_extend_a_broken_chain(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / A.JOURNAL_FILENAME
            path.write_text('{broken json\\n', encoding="utf-8")
            before = path.read_text(encoding="utf-8")
            with self.assertRaises(ValueError):
                A.journal_append(path, {"тип": "амнистия", "карточка": "x"})
            self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_duplicate_amnesty_record_is_recognized(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / A.JOURNAL_FILENAME
            record = {"дата": "2026-12-08", "тип": "амнистия", "карточка": "x",
                      "шаг": "признание", "дата_конца_новая": "2026-12-22"}
            A.journal_append(path, record)
            self.assertTrue(A.journal_has_amnesty(path, "x", "признание", "2026-12-22"))
            self.assertFalse(A.journal_has_amnesty(path, "x", "другой шаг", "2026-12-22"))

    def test_amnesty_command_is_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dom = root / "ДОМ"
            cards = root / "kartochki"
            dom.mkdir()
            cards.mkdir()
            source_fsm = Path(A.__file__).resolve().parent / A.CANON_FILENAME
            (dom / A.CANON_FILENAME).write_text(source_fsm.read_text(encoding="utf-8"), encoding="utf-8")
            today = date(2026, 12, 8)
            card = {"id": "test-card", "статус": "ПИЛОТ", "исполнители": ["A"],
                    "дата_конца": (today - timedelta(days=1)).isoformat()}
            card_path = cards / "test.json"
            card_path.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
            with patch.object(A, "find_dom", return_value=dom):
                self.assertEqual(A.run_amnesty(root, "test-card", "признание", today), A.EXIT_OK)
                after_first = card_path.read_text(encoding="utf-8")
                journal_first = (dom / A.JOURNAL_FILENAME).read_text(encoding="utf-8")
                self.assertEqual(A.run_amnesty(root, "test-card", "признание", today), A.EXIT_OK)
            self.assertEqual(card_path.read_text(encoding="utf-8"), after_first)
            self.assertEqual((dom / A.JOURNAL_FILENAME).read_text(encoding="utf-8"), journal_first)
            self.assertTrue(A.journal_chain_verify(dom / A.JOURNAL_FILENAME)[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
