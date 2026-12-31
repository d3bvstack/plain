import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_LINES = 200


def line_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


class LineLimitTests(unittest.TestCase):
    def test_agents_md_under_line_limit(self):
        path = ROOT / "AGENTS.md"
        self.assertTrue(path.exists(), f"missing {path}")
        n = line_count(path)
        self.assertLessEqual(
            n,
            MAX_LINES,
            f"{path.relative_to(ROOT)} has {n} lines (max {MAX_LINES})",
        )

    def test_skill_files_under_line_limit(self):
        skill_files = sorted((ROOT / "skills").glob("**/SKILL.md"))
        self.assertTrue(skill_files, "no skill files found under skills/")
        over = []
        for path in skill_files:
            n = line_count(path)
            if n > MAX_LINES:
                over.append(f"{path.relative_to(ROOT)}: {n} lines")
        self.assertEqual(
            over,
            [],
            "skill files over line limit "
            f"(max {MAX_LINES}):\n" + "\n".join(over),
        )


if __name__ == "__main__":
    unittest.main()
