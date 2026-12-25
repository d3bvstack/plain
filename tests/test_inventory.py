import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "generate-pack-manifest.py"


class InventoryTests(unittest.TestCase):
    def test_manifest_in_sync(self):
        """Pack manifest sections must reflect files on disk.

        If this fails, run:
            python3 scripts/generate-pack-manifest.py
        then fill any new TODO purpose/consumers fields in README.md/AGENTS.md.
        """
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        msg = (proc.stdout + "\n" + proc.stderr).strip()
        self.assertEqual(proc.returncode, 0, msg)


if __name__ == "__main__":
    unittest.main()
