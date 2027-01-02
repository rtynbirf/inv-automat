#!/usr/bin/env python3
"""Contract tests: inventory workflow must preserve generated evidence."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "inv-automat.yml"


class InventoryWorkflowContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")

    def test_inventory_push_trigger_is_scoped_to_work_branch(self):
        trigger_block = self.text.split("\npermissions:", 1)[0]
        self.assertIn("workflow_dispatch:", trigger_block)
        self.assertIn("schedule:", trigger_block)
        self.assertIn("  push:\n    branches:\n      - fix/dom-avtomat-workflow-2026-12-08", trigger_block)

    def test_generated_json_html_and_ledger_are_uploaded(self):
        self.assertRegex(self.text, r"(?m)^\s*uses:\s*actions/upload-artifact@[0-9a-f]{40}\s+# v[0-9]")
        for path in (
            "docs/inventory.json",
            "docs/index.html",
            "automat/ledger/runs.jsonl",
            "automat/state.json",
        ):
            with self.subTest(path=path):
                self.assertIn(path, self.text)

    def test_evidence_upload_runs_even_after_failure(self):
        self.assertIn("name: Сохранить артефакты инвентаризации\n        if: always()", self.text)
        self.assertIn("if-no-files-found: warn", self.text)

    def test_evidence_publication_merges_append_only_without_force(self):
        self.assertIn('git reset --hard "origin/$BRANCH"', self.text)
        self.assertIn('seen = set(remote)', self.text)
        self.assertIn('git push origin "HEAD:$BRANCH"', self.text)
        self.assertNotIn("git push --force", self.text)

    def test_inventory_runs_are_serialized_per_ref(self):
        self.assertIn("concurrency:\n  group: automaton-state-${{ github.ref }}\n  cancel-in-progress: false", self.text)

    def test_smoke_push_trigger_is_scoped_to_work_branch(self):
        smoke = (ROOT / ".github" / "workflows" / "smoke.yml").read_text(encoding="utf-8")
        trigger_block = smoke.split("\npermissions:", 1)[0]
        self.assertIn("  push:\n    branches:\n      - fix/dom-avtomat-workflow-2026-12-08", trigger_block)


if __name__ == "__main__":
    unittest.main(verbosity=2)
