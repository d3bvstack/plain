#!/usr/bin/env python3
"""Check the working-tree diff against a TASK envelope's scope.

Usage: check-diff.py <TASK.json> [--base REF] [--allow GLOB]...

Changed files (vs --base, default HEAD, plus untracked) must not touch
protected paths or the task's `ro` globs, and — when the task's `rw` is
non-empty — must match an `rw` glob. `--allow` takes repeatable path/glob
exceptions for coordinator-assigned files outside `rw` (e.g. the ledger
updates the coordinator itself makes during integration).

Prints "OK <changed> files within scope" or the violations; exit 1 on
failure. Stdlib only. Run from the project root (the git repo).
"""
import argparse
import json
import re
import subprocess
import sys

PROTECTED = [
    ".opencode/**",
    "specs/**",
    ".agent/spec.md",
    ".agent/contracts/**",
    ".agent/decisions.log",
    ".agent/tree.json",
    ".agent/design-tree.json",
    ".agent/glossary.md",
]


def glob_to_re(glob):
    out, i = ["^"], 0
    while i < len(glob):
        c = glob[i]
        if c == "*":
            if glob[i:i + 2] == "**":  # crosses directories
                out.append(".*")
                i += 2
                if i < len(glob) and glob[i] == "/":
                    out.append("/?")
                    i += 1
            else:
                out.append("[^/]*")
                i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    out.append("$")
    return re.compile("".join(out))


def matches(path, globs):
    return any(glob_to_re(g).match(path) for g in globs)


def changed_files(base):
    def git(*args):
        r = subprocess.run(["git", *args], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"check-diff: git {' '.join(args)} failed: {r.stderr.strip()}")
        return [l for l in r.stdout.splitlines() if l]
    files = git("diff", "--name-only", base)
    files += git("ls-files", "--others", "--exclude-standard")
    return list(dict.fromkeys(files))


LEDGER_ALLOW = [
    ".agent/spec.md",
    ".agent/contracts/**",
    ".agent/decisions.log",
    ".agent/tree.json",
    ".agent/design-tree.json",
    ".agent/glossary.md",
    ".agent/logs/**",
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task", help="TASK envelope JSON file")
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--allow", action="append", default=[],
                    help="path/glob allowed outside rw (repeatable)")
    ap.add_argument("--allow-ledger", action="store_true",
                    help="allow coordinator-owned .agent ledger files (spec/contracts/decisions/tree/logs); does NOT allow .opencode/** or specs/**")
    args = ap.parse_args()

    try:
        task = json.load(open(args.task))
    except (OSError, json.JSONDecodeError) as e:
        print(f"INVALID: cannot read TASK {args.task}: {e}")
        return 1
    if task.get("t") != "TASK":
        print("INVALID: check-diff.py expects a TASK envelope")
        return 1

    rw = task.get("rw") or []
    ro = list(PROTECTED) + (task.get("ro") or [])
    allow = list(args.allow) + (LEDGER_ALLOW if args.allow_ledger else [])
    files = changed_files(args.base)

    violations = []
    for f in files:
        if matches(f, allow):
            continue
        if matches(f, ro):
            violations.append(f"{f}: protected/ro path")
        elif rw and not matches(f, rw):
            violations.append(f"{f}: outside task rw {rw}")
    if violations:
        print(f"INVALID task {task.get('id')} ({len(files)} changed files):")
        for v in violations:
            print(f"  - {v}")
        return 1
    print(f"OK task {task.get('id')} {len(files)} changed files within scope")
    return 0


if __name__ == "__main__":
    sys.exit(main())
