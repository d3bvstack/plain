#!/usr/bin/env python3
"""Tests for scripts/validate-envelope.py, validate-tree.py, check-diff.py, design-tree.py.
Run from the pack root: python3 -m unittest discover -s tests -v
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")


def write(path, content):
    with open(path, "w") as f:
        f.write(content)


def run(script, inp=None, cwd=None):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script)],
                          input=inp, capture_output=True, text=True, cwd=cwd)


TASK = {
    "t": "TASK", "id": "sub-01", "p": "root", "d": 1, "mode": "write_isolated",
    "obj": "Do the thing", "refs": [], "rw": ["src/**"], "ro": [],
    "skills": [], "done": ["true"], "verify": "gate",
    "bud": {"tok": 1000, "turns": 20, "s": 60},
}
RES = {
    "t": "RES", "id": "sub-01", "st": "PASS", "diff": "working-tree",
    "chg": ["src/a.ts"], "chk": {"build": 1, "type": 1, "lint": 1, "test": "3/3"},
    "notes": ["ok"], "data": None, "blk": None,
}
VER = {"t": "VER", "id": "sub-01", "v": "PASS", "def": [], "notes": [], "blk": None}


def env(**patch):
    base = json.loads(json.dumps(TASK))
    base.update(patch)
    return json.dumps(base)


class EnvelopeTests(unittest.TestCase):
    def check(self, payload):
        return run("validate-envelope.py", payload)

    def test_valid_examples_pass(self):
        for payload in (json.dumps(TASK), json.dumps(RES), json.dumps(VER)):
            r = self.check(payload)
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_extra_key_rejected(self):
        r = self.check(env(notes=["builder rationale smuggling"]))
        self.assertEqual(r.returncode, 1)
        self.assertIn("disallowed keys", r.stdout)

    def test_depth_must_be_one(self):
        self.assertEqual(self.check(env(d=0)).returncode, 1)
        self.assertEqual(self.check(env(d=2)).returncode, 1)

    def test_bud_turns_below_steps_ceiling(self):
        r = self.check(env(bud={"tok": 0, "turns": 60, "s": 0}))
        self.assertEqual(r.returncode, 1)
        self.assertIn("bud.turns", r.stdout)
        r = self.check(env(mode="read_only", bud={"tok": 0, "turns": 25, "s": 0}))
        self.assertEqual(r.returncode, 1)

    def test_pass_with_partial_test_string_rejected(self):
        bad = dict(RES, chk={"test": "0/14"})
        r = self.check(json.dumps(bad))
        self.assertEqual(r.returncode, 1)
        self.assertIn("failing chk", r.stdout)

    def test_test_string_overclaimed_rejected(self):
        bad = dict(RES, st="FAIL", chk={"test": "15/14"})
        self.assertEqual(self.check(json.dumps(bad)).returncode, 1)

    def test_pass_with_high_defect_rejected(self):
        bad = {**VER, "def": [{"s": "H", "c": "sec", "loc": "a.ts:1",
                               "i": "x", "fix": "y"}]}
        r = self.check(json.dumps(bad))
        self.assertEqual(r.returncode, 1)
        self.assertIn("critical/high", r.stdout)


def node(**patch):
    n = {"id": "root", "parent": None, "status": "PASS", "obj": "root",
         "deps": [], "rw": [], "ro": [], "refs": [], "verify": "gate",
         "receipt": None, "verdict": None, "log_ref": None, "summary": ""}
    n.update(patch)
    return n


def tree(nodes):
    return {"schema_version": "1.0", "root_id": "root",
            "spec_ref": "spec:main@v1", "updated_at": "2026-01-01T00:00:00Z",
            "nodes": nodes}


class TreeTests(unittest.TestCase):
    def check(self, payload):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(payload, f)
            path = f.name
        try:
            return subprocess.run(
                [sys.executable, os.path.join(SCRIPTS, "validate-tree.py"), path],
                capture_output=True, text=True)
        finally:
            os.unlink(path)

    def test_template_tree_valid(self):
        r = subprocess.run([sys.executable,
                            os.path.join(SCRIPTS, "validate-tree.py"),
                            os.path.join(ROOT, "ledger", "templates", "tree.json")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_glob_overlap_among_running_rejected(self):
        t = tree({
            "root": node(),
            "a": node(id="a", parent="root", status="RUNNING", rw=["src/**"]),
            "b": node(id="b", parent="root", status="RUNNING", rw=["src/auth/*"]),
        })
        r = self.check(t)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("overlapping rw", r.stdout)

    def test_disjoint_running_accepted(self):
        t = tree({
            "root": node(),
            "a": node(id="a", parent="root", status="RUNNING", rw=["src/**"]),
            "b": node(id="b", parent="root", status="RUNNING", rw=["tests/**"]),
        })
        self.assertEqual(self.check(t).returncode, 0)

    def test_dependency_cycle_rejected(self):
        t = tree({
            "root": node(),
            "a": node(id="a", parent="root", deps=["b"]),
            "b": node(id="b", parent="root", deps=["a"]),
        })
        r = self.check(t)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("cycle", r.stdout)


class DesignTreeTests(unittest.TestCase):
    def dt(self, path, *args, expect=0):
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "design-tree.py"),
                            "--file", path, *args],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, expect, r.stdout + r.stderr)
        return r

    def seeded(self):
        path = os.path.join(tempfile.mkdtemp(), "design-tree.json")
        self.dt(path, "init", "--id", "auth-refresh", "--topic", "Token refresh design")
        return path

    def test_template_tree_valid(self):
        r = subprocess.run([sys.executable,
                            os.path.join(SCRIPTS, "design-tree.py"),
                            "--file", os.path.join(ROOT, "ledger", "templates", "design-tree.json"),
                            "validate"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_round_flow_frontier_and_confirm(self):
        path = self.seeded()
        r = self.dt(path, "add", "--title", "Reuse window", "--question", "How long?",
                    "--recommendation", "30s")
        root = re.search(r"dec-\d+-\S+", r.stdout).group(0)
        r = self.dt(path, "add", "--title", "On reuse", "--question", "Then what?",
                    "--parent", root)
        child = re.search(r"dec-\d+-\S+", r.stdout).group(0)
        # The child sits behind its open parent. It is not on the frontier.
        # The script refuses settle.
        front = json.loads(self.dt(path, "frontier").stdout)
        self.assertEqual([f["id"] for f in front], [root])
        self.dt(path, "settle", child, "--answer", "Revoke family", expect=1)
        # The script refuses confirm while nodes are open.
        self.dt(path, "confirm", expect=1)
        self.dt(path, "settle", root, "--answer", "30s", "--rationale", "Matches prior art")
        front = json.loads(self.dt(path, "frontier").stdout)
        self.assertEqual([f["id"] for f in front], [child])
        self.dt(path, "settle", child, "--answer", "Revoke family")
        self.dt(path, "confirm")
        r = self.dt(path, "validate")
        self.assertIn("OK auth-refresh 2 nodes (2 settled, 0 open, 0 deferred)", r.stdout)
        # Any later mutation clears confirmation.
        self.dt(path, "reopen", root)
        tree = json.load(open(path))
        self.assertFalse(tree["confirmed"])
        self.assertEqual(tree["nodes"][child]["status"], "open")  # cascade

    def test_defer_blocks_dependents_until_reopened(self):
        path = self.seeded()
        r = self.dt(path, "add", "--title", "Storage", "--question", "Where?")
        root = re.search(r"dec-\d+-\S+", r.stdout).group(0)
        r = self.dt(path, "add", "--title", "Migration", "--question", "How?",
                    "--needs", root)
        dep = re.search(r"dec-\d+-\S+", r.stdout).group(0)
        self.dt(path, "defer", root, "--rationale", "Blocked on vendor decision")
        front = json.loads(self.dt(path, "frontier").stdout)
        self.assertEqual(front, [])  # A deferred parent is not settled.
        # Confirm allows no open nodes. Park the blocked dependent too.
        # Its rationale can cite the parked prerequisite.
        self.dt(path, "confirm", expect=1)
        self.dt(path, "defer", dep, "--rationale", "Blocked by parked storage decision")
        self.dt(path, "confirm")  # No node is open. The script allows confirm.
        self.dt(path, "reopen", root)
        front = json.loads(self.dt(path, "frontier").stdout)
        self.assertEqual([f["id"] for f in front], [root])
        self.assertNotIn(dep, [f["id"] for f in front])

    def test_hand_edited_violations_rejected(self):
        path = self.seeded()
        r = self.dt(path, "add", "--title", "A", "--question", "qa")
        a = re.search(r"dec-\d+-\S+", r.stdout).group(0)
        r = self.dt(path, "add", "--title", "B", "--question", "qb", "--parent", a)
        b = re.search(r"dec-\d+-\S+", r.stdout).group(0)
        tree = json.load(open(path))
        # Settle the child under an open parent. Also test a settled node
        # with no rationale.
        tree["nodes"][b].update(status="settled", answer="x", rationale="y")
        json.dump(tree, open(path, "w"))
        r = self.dt(path, "validate", expect=1)
        self.assertIn("parent", r.stdout + r.stderr)
        # Create a needs cycle.
        tree = json.load(open(path))
        tree["nodes"][b].update(status="open", answer=None, rationale=None)
        tree["nodes"][a]["needs"] = [b]
        tree["nodes"][b]["needs"] = [a]
        json.dump(tree, open(path, "w"))
        r = self.dt(path, "validate", expect=1)
        self.assertIn("cycle", r.stdout + r.stderr)
        # Confirm the tree with an open node.
        tree = json.load(open(path))
        tree["nodes"][a]["needs"] = []
        tree["nodes"][b]["needs"] = []
        tree["confirmed"] = True
        json.dump(tree, open(path, "w"))
        r = self.dt(path, "validate", expect=1)
        self.assertIn("confirmed", r.stdout + r.stderr)


class CheckDiffTests(unittest.TestCase):
    def git(self, cwd, *args):
        subprocess.run(["git", *args], cwd=cwd, check=True,
                       capture_output=True, text=True)

    def repo(self, files):
        d = tempfile.mkdtemp()
        self.git(d, "init", "-q")
        self.git(d, "config", "user.email", "t@t.t")
        self.git(d, "config", "user.name", "t")
        for path, content in files.items():
            full = os.path.join(d, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            write(full, content)
        self.git(d, "add", "-A")
        self.git(d, "commit", "-qm", "init")
        return d

    def task_file(self, d, task):
        p = os.path.join(d, "task.json")
        with open(p, "w") as f:
            json.dump(task, f)
        return p

    def test_within_scope_and_protected(self):
        d = self.repo({"src/a.ts": "1\n", "specs/api.md": "x\n"})
        task = dict(TASK, rw=["src/**"])
        p = self.task_file(d, task)
        write(os.path.join(d, "src/a.ts"), "2\n")
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "check-diff.py"), p],
            capture_output=True, text=True, cwd=d)
        # task.json itself is untracked and outside rw -> violation expected
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("task.json", r.stdout)
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "check-diff.py"), p,
             "--allow", "task.json"],
            capture_output=True, text=True, cwd=d)
        self.assertEqual(r.returncode, 0, r.stdout)
        # protected path touched via modification
        write(os.path.join(d, "specs/api.md"), "y\n")
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "check-diff.py"), p,
             "--allow", "task.json"],
            capture_output=True, text=True, cwd=d)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("protected", r.stdout)

    def test_allow_ledger_flag(self):
        d = self.repo({"src/a.ts": "1\n"})
        os.makedirs(os.path.join(d, ".agent"), exist_ok=True)
        write(os.path.join(d, ".agent/tree.json"), "{}\n")
        self.git(d, "add", "-A")
        self.git(d, "commit", "-qm", "add ledger")
        task = dict(TASK, rw=["src/**"])
        p = self.task_file(d, task)
        write(os.path.join(d, "src/a.ts"), "2\n")
        write(os.path.join(d, ".agent/tree.json"), '{"x":1}\n')
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "check-diff.py"), p,
             "--allow", "task.json"],
            capture_output=True, text=True, cwd=d)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(".agent/tree.json", r.stdout)
        r = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "check-diff.py"), p,
             "--allow", "task.json", "--allow-ledger"],
            capture_output=True, text=True, cwd=d)
        self.assertEqual(r.returncode, 0, r.stdout)


def agent_rules(agent):
    """Parse (action, resource, effect) permission rules from agents/<agent>.md frontmatter."""
    text = open(os.path.join(ROOT, "agents", agent + ".md")).read()
    fm = text.split("---", 2)[1]
    rules, cur = [], {}
    for line in fm.splitlines():
        m = re.match(r'\s*- action: (?:"([^"]*)"|(\S+))', line)
        if m:
            if cur:
                rules.append(cur)
            cur = {"action": m.group(1) if m.group(1) is not None else m.group(2)}
            continue
        m = re.match(r'\s+(resource|effect): (?:"([^"]*)"|(\S+))', line)
        if m and cur:
            cur[m.group(1)] = m.group(2) if m.group(2) is not None else m.group(3)
    if cur:
        rules.append(cur)
    return rules


def effect(rules, action, resource):
    """Last matching rule wins (OpenCode V2 permission semantics)."""
    result = None
    for r in rules:
        if fnmatch.fnmatchcase(action, r["action"]) and \
                fnmatch.fnmatchcase(resource, r["resource"]):
            result = r["effect"]
    return result


class AgentPermissionTests(unittest.TestCase):
    # Regression guard: an `execute` deny in V2 lists Code Mode (MCP) tools
    # directly; subagents must deny-all first so no MCP/plugin tool schema
    # (recursive ones break some providers) reaches the model payload.
    def test_subagents_deny_all_first_and_deny_execute(self):
        for agent in ("builder", "explorer", "verifier", "comment-sweeper"):
            rules = agent_rules(agent)
            self.assertEqual(rules[0], {"action": "*", "resource": "*", "effect": "deny"}, agent)
            self.assertEqual(effect(rules, "execute", "*"), "deny", agent)
            self.assertEqual(effect(rules, "figma_use_figma", "*"), "deny", agent)
            self.assertEqual(effect(rules, "github_search_issues", "*"), "deny", agent)
            self.assertEqual(effect(rules, "subagent", "builder"), "deny", agent)
            self.assertEqual(effect(rules, "read", "src/a.ts"), "allow", agent)

    def test_builder_protected_paths_and_git_still_denied(self):
        rules = agent_rules("builder")
        self.assertEqual(effect(rules, "edit", "src/a.ts"), "allow")
        for p in (".opencode/agents/builder.md", "specs/api.md", ".agent/spec.md",
                  ".agent/contracts/x.md", ".agent/decisions.log", ".agent/tree.json",
                  ".agent/design-tree.json", ".agent/glossary.md"):
            self.assertEqual(effect(rules, "edit", p), "deny", p)
        self.assertEqual(effect(rules, "shell", "true"), "allow")
        self.assertEqual(effect(rules, "shell", "git push origin main"), "deny")
        self.assertEqual(effect(rules, "shell", "git commit -m x"), "deny")

    def test_explorer_and_verifier_read_only(self):
        ex = agent_rules("explorer")
        self.assertEqual(effect(ex, "edit", "src/a.ts"), "deny")
        self.assertEqual(effect(ex, "shell", "git status"), "deny")
        for agent in ("verifier", "comment-sweeper"):
            rules = agent_rules(agent)
            self.assertEqual(effect(rules, "edit", "src/a.ts"), "deny", agent)
            self.assertEqual(effect(rules, "shell", "true"), "deny", agent)
            for cmd in ("git diff HEAD", "git status --short", "git log -1", "git show HEAD"):
                self.assertEqual(effect(rules, "shell", cmd), "allow", (agent, cmd))

    def test_comment_sweeper_shape_and_coordinator_allowlist(self):
        # steps must equal the validator's read_only ceiling (25), or
        # validate-envelope.py would reject legal bud.turns values.
        text = open(os.path.join(ROOT, "agents", "comment-sweeper.md")).read()
        fm = text.split("---", 2)[1]
        self.assertIn("mode: subagent", fm)
        m = re.search(r"^steps: (\d+)$", fm, re.M)
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), 25)
        # The coordinator may spawn it, and the guard plugin knows its mode.
        coord = open(os.path.join(ROOT, "agents", "coordinator.md")).read()
        self.assertIn("resource: comment-sweeper", coord)
        plugin = open(os.path.join(ROOT, "plugins", "coordinator-guard", "index.ts")).read()
        self.assertIn('["comment-sweeper", "read_only"]', plugin)


class OpenIssueSkillTests(unittest.TestCase):
    # The skill is prose, so shape tests pin the layout contract (leaf dir
    # equals frontmatter name, unique across domains) and the workflow steps
    # the issue requires. Inventory sync guards the README manifest drift
    # fixed alongside the skill.
    def skill_text(self):
        path = os.path.join(ROOT, "skills", "github", "open-issue", "SKILL.md")
        self.assertTrue(os.path.isfile(path), path)
        return open(path).read()

    def test_skill_shape_and_leaf_uniqueness(self):
        text = self.skill_text()
        fm = text.split("---", 2)[1]
        self.assertIn("name: open-issue", fm)
        m = re.search(r"^description: (.+)$", fm, re.M)
        self.assertIsNotNone(m)
        self.assertTrue(m.group(1).startswith("Use when"), m.group(1))
        leaves = []
        skills_root = os.path.join(ROOT, "skills")
        for domain, _dirs, files in os.walk(skills_root):
            if "SKILL.md" in files:
                leaves.append(os.path.basename(domain))
        self.assertEqual(len(leaves), len(set(leaves)), leaves)
        self.assertIn("open-issue", leaves)

    def test_skill_covers_template_duplicate_create_report_flow(self):
        text = self.skill_text()
        for needle in (".github/ISSUE_TEMPLATE/", "title` prefix", "labels",
                       "required", "bug report", "feature request", "task form",
                       "Search existing issues", "duplicate",
                       "Create the issue through the GitHub MCP",
                       "Read the created issue back", "issue number", "URL",
                       "coordinator"):
            self.assertIn(needle, text, needle)
        # Subagents deny MCP tools, so creation must stay with the coordinator.
        self.assertIn("never delegate issue creation to a subagent", text)

    def test_readme_inventory_in_sync_with_tracked_files(self):
        md = open(os.path.join(ROOT, "README.md")).read()
        fence = chr(96) * 3
        block = re.search(r"inventory:start.*?" + fence + r"json(.*?)"
                          + fence, md, re.S).group(1)
        listed = sorted(f["path"] for f in json.loads(block)["files"])
        tracked = sorted(subprocess.check_output(
            ["git", "ls-files"], cwd=ROOT, text=True).split())
        self.assertEqual(listed, tracked)


if __name__ == "__main__":
    unittest.main()
