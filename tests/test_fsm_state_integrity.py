#!/usr/bin/env python3
"""Regression tests for fail-closed FSM state recovery."""
import json
import os
import tempfile
import unittest

from automat.inv_automat import Automat


class StateIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.machine = Automat.__new__(Automat)
        self.machine.state_path = os.path.join(self.tmp.name, "state.json")
        self.machine.ledger_path = os.path.join(self.tmp.name, "ledger.jsonl")

    def write_state(self, value):
        with open(self.machine.state_path, "w", encoding="utf-8") as stream:
            json.dump(value, stream)

    def write_transition(self, target="BOOT"):
        with open(self.machine.ledger_path, "w", encoding="utf-8") as stream:
            stream.write(json.dumps({
                "from": "IDLE", "guard": "start", "to": target,
                "run_id": "test-run"
            }) + "\n")

    def test_missing_state_and_ledger_is_first_boot(self):
        self.assertEqual(self.machine._load_state()["state"], "IDLE")

    def test_missing_state_with_ledger_halts(self):
        self.write_transition()
        state = self.machine._load_state()
        self.assertEqual(state["state"], "HALT")
        self.assertIn("state_missing", state["integrity_error"])

    def test_corrupt_json_halts(self):
        with open(self.machine.state_path, "w", encoding="utf-8") as stream:
            stream.write("{truncated")
        self.assertEqual(self.machine._load_state()["state"], "HALT")

    def test_unknown_state_halts(self):
        self.write_state({"state": "MAGIC", "history": []})
        self.assertEqual(self.machine._load_state()["state"], "HALT")

    def test_state_ledger_disagreement_halts(self):
        self.write_transition("BOOT")
        self.write_state({"state": "IDLE", "history": []})
        state = self.machine._load_state()
        self.assertEqual(state["state"], "HALT")
        self.assertIn("disagrees", state["integrity_error"])

    def test_consistent_completed_state_starts_next_run(self):
        self.write_transition("DONE")
        self.write_state({"state": "DONE", "history": []})
        self.assertEqual(self.machine._load_state()["state"], "IDLE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
