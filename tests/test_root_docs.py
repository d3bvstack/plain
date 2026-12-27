#!/usr/bin/env python3
"""Tests for root AGENTS.md and README.md doc consistency, project file inventory, and missing info prevention.

When the pack runs standalone (its own CI), no host project exists above it;
host-specific tests are skipped. Inside a host checkout, run from its root:
    python3 -m unittest discover -s .opencode/tests -v
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]


def find_host_root() -> Path | None:
    """Find an installed host project above the pack root."""
    start = PACK_ROOT.parent
    markers = ("package.json", "AGENTS.md", "README.md", ".agent/spec.md")
    for candidate in (start, *start.parents):
        if all((candidate / marker).is_file() for marker in markers):
            return candidate
    return None


HOST_ROOT = find_host_root()
AGENTS_PATH = HOST_ROOT / "AGENTS.md" if HOST_ROOT else None
README_PATH = HOST_ROOT / "README.md" if HOST_ROOT else None
PACKAGE_JSON = HOST_ROOT / "package.json" if HOST_ROOT else None
SPEC_PATH = HOST_ROOT / ".agent/spec.md" if HOST_ROOT else None
CONTRACT_PATH = HOST_ROOT / ".agent/contracts/graph.md" if HOST_ROOT else None
DESIGN_PATH = HOST_ROOT / "DESIGN.md" if HOST_ROOT else None
GLOSSARY_PATH = HOST_ROOT / ".agent/glossary.md" if HOST_ROOT else None
DECISIONS_PATH = HOST_ROOT / ".agent/decisions.log" if HOST_ROOT else None
PROJECT_MANIFEST_SCRIPT = HOST_ROOT / "scripts" / "generate-project-manifest.py" if HOST_ROOT else None


@unittest.skipUnless(HOST_ROOT, "no host project above pack; root doc checks apply only inside a host checkout")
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

        expected_commands = ["lint", "typecheck", "test", "build"]
        for cmd in expected_commands:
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
            self.assertTrue(path.exists(), f"Critical file referenced in docs must exist: {path.relative_to(HOST_ROOT)}")

    def test_project_manifest_in_sync(self):
        """Root project file inventory sections in README.md and AGENTS.md must be in sync and TODO-free."""
        self.assertTrue(PROJECT_MANIFEST_SCRIPT.exists(), "scripts/generate-project-manifest.py must exist")
        proc = subprocess.run(
            [sys.executable, str(PROJECT_MANIFEST_SCRIPT), "--check"],
            cwd=HOST_ROOT,
            capture_output=True,
            text=True,
        )
        msg = (proc.stdout + "\n" + proc.stderr).strip()
        self.assertEqual(proc.returncode, 0, f"Project file inventory out of sync or has TODOs:\n{msg}")

    def test_inventory_lives_under_repository_layout(self):
        for path in (AGENTS_PATH, README_PATH):
            text = path.read_text(encoding="utf-8")
            marker = text.find("<!-- project-inventory:start -->")
            self.assertGreater(marker, -1, f"missing project inventory in {path.name}")
            pattern = re.compile(r"^## Repository layout$", re.M)
            layouts = [m.start() for m in pattern.finditer(text)]
            self.assertTrue(layouts, f"missing Repository layout in {path.name}")
            self.assertTrue(
                any(layout < marker for layout in layouts),
                f"project inventory must follow a Repository layout heading in {path.name}",
            )
            self.assertNotIn("## Project file inventory (generated)", text, f"old inventory heading left in {path.name}")

    def test_inventory_excludes_gitignored_paths(self):
        for path in (AGENTS_PATH.read_text(encoding="utf-8"), README_PATH.read_text(encoding="utf-8")):
            marker = path.split("<!-- project-inventory:start -->", 1)[1].split("<!-- project-inventory:end -->", 1)[0]
            self.assertNotIn(".agent/logs/", marker, "gitignored .agent/logs/ must not appear in project inventory")


if __name__ == "__main__":
    unittest.main()
