#!/usr/bin/env python3
"""Contract checks for the dom-avtomat GitHub Actions workflow.

Run: python3 -m unittest discover -s tests
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "dom-avtomat.yml"


class DomAvtomatWorkflowContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")

    def test_schedule_is_a_five_field_cron(self):
        match = re.search(r'^\s*- cron:\s*"([^"]+)"\s*$', self.text, re.MULTILINE)
        self.assertIsNotNone(match, "schedule must contain one quoted cron value")
        self.assertEqual(len(match.group(1).split()), 5)
        self.assertEqual(match.group(1), "45 5 * * *")

    def test_only_declared_non_push_triggers_remain(self):
        trigger_block = self.text.split("\npermissions:", 1)[0]
        self.assertRegex(trigger_block, r"(?m)^  schedule:$")
        self.assertRegex(trigger_block, r"(?m)^  workflow_dispatch:$")
        self.assertNotRegex(trigger_block, r"(?m)^  push:")

    def test_github_expressions_are_not_corrupted(self):
        self.assertIn("${{ github.token }}", self.text)
        self.assertIn("${{ github.repository }}", self.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
