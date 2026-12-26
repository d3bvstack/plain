#!/usr/bin/env python3
"""Tests for root AGENTS.md and README.md doc consistency and missing info prevention.
Run from repository root: python3 -m unittest discover -s .opencode/tests -v
"""
import json
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AGENTS_PATH = ROOT / "AGENTS.md"
README_PATH = ROOT / "README.md"
PACKAGE_JSON = ROOT / "package.json"
SPEC_PATH = ROOT / ".agent/spec.md"
CONTRACT_PATH = ROOT / ".agent/contracts/graph.md"
DESIGN_PATH = ROOT / "DESIGN.md"
GLOSSARY_PATH = ROOT / ".agent/glossary.md"
DECISIONS_PATH = ROOT / ".agent/decisions.log"


class RootDocsTests(unittest.TestCase):
    def test_agents_md_mandatory_sections(self):
        self.assertTrue(AGENTS_PATH.exists(), "AGENTS.md must exist at root")
        content = AGENTS_PATH.read_text(encoding="utf-8")
        mandatory_headings = [
            "What this project is",
            "Sources of truth",
            "Settled decisions",
            "Working rules",
        ]
        for heading in mandatory_headings:
            self.assertIn(heading, content, f"AGENTS.md missing mandatory section: '{heading}'")

    def test_readme_md_mandatory_sections(self):
        self.assertTrue(README_PATH.exists(), "README.md must exist at root")
        content = README_PATH.read_text(encoding="utf-8")
        mandatory_headings = [
            "What it is",
            "Planned scope for version 1",
            "Tech stack",
            "Repository layout",
        ]
        for heading in mandatory_headings:
            self.assertIn(heading, content, f"README.md missing mandatory section: '{heading}'")

    def test_package_json_commands_sync(self):
        self.assertTrue(PACKAGE_JSON.exists(), "package.json must exist")
        pkg = json.loads(PACKAGE_JSON.read_text(encoding="utf-8"))
        scripts = pkg.get("scripts", {})

        agents_content = AGENTS_PATH.read_text(encoding="utf-8")
        # Check commands mentioned in AGENTS.md working rules
        expected_commands = ["lint", "typecheck", "test", "build"]
        for cmd in expected_commands:
            # Check that either the npm script exists or the exact command is referenced
            self.assertIn(cmd, scripts, f"Command '{cmd}' referenced in working rules must exist in package.json scripts")

    def test_critical_files_existence(self):
        critical_files = [
            SPEC_PATH,
            CONTRACT_PATH,
            DESIGN_PATH,
            GLOSSARY_PATH,
            DECISIONS_PATH,
        ]
        for path in critical_files:
            self.assertTrue(path.exists(), f"Critical file referenced in docs must exist: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
