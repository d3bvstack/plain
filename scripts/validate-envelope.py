#!/usr/bin/env python3
"""Validate a TASK/RES/VER envelope against protocol/envelopes.md.

Usage: validate-envelope.py [file]   (reads stdin when no file is given)
Prints "OK <t> <id>" and exits 0, or prints violations and exits 1.
Stdlib only. A single surrounding ```json fence is tolerated.
"""
import json
import re
import sys

STATUSES = {"PASS", "FAIL", "ESCALATE", "BUDGET"}
VERDICTS = {"PASS", "FAIL", "ESCALATE"}
MODES = {"write_isolated", "read_only"}
VERIFY = {"none", "gate", "always"}
BLK_KINDS = {
    "contract_conflict", "spec_ambiguity", "env_missing",
    "repeated_failure", "unsafe_action", "merge_conflict",
}
SEVERITIES = {"C", "H", "M", "L"}
CATEGORIES = {"cor", "sec", "ctr", "con", "mnt", "tst", "prf"}
CHK_KEYS = {"build", "type", "lint", "test"}
# Per-agent `steps` ceilings (agents/*.md frontmatter), keyed by TASK.mode.
# bud.turns must stay below the ceiling so the child still has a turn left
# to emit its RES/VER envelope.
STEPS_BY_MODE = {"write_isolated": 60, "read_only": 25}
ALLOWED_KEYS = {
    "TASK": {"t", "id", "p", "d", "mode", "obj", "refs", "rw", "ro", "skills",
             "done", "verify", "bud"},
    "RES": {"t", "id", "st", "diff", "chg", "chk", "notes", "data", "blk", "tok"},
    "VER": {"t", "id", "v", "def", "notes", "blk", "tok"},
}
BLK_KEYS = {"k", "ref", "ask", "delta"}


def word_count(notes):
    if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
        return None
    return sum(len(n.split()) for n in notes)


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check_blk(blk, errors):
    if blk is None:
        return
    if not isinstance(blk, dict):
        errors.append("blk must be an object or null")
        return
    if not set(blk) <= BLK_KEYS:
        errors.append(f"blk keys must be a subset of {sorted(BLK_KEYS)}")
    if "delta" in blk and not isinstance(blk["delta"], str):
        errors.append("blk.delta must be a string")
    if blk.get("k") not in BLK_KINDS:
        errors.append(f"blk.k must be one of {sorted(BLK_KINDS)}")
    if not isinstance(blk.get("ref"), str):
        errors.append("blk.ref must be a string")
    if not (isinstance(blk.get("ask"), str) and blk["ask"].strip()):
        errors.append("blk.ask must be a non-empty string")


def check_notes(env, cap, errors):
    if "notes" not in env:
        return
    wc = word_count(env.get("notes"))
    if wc is None:
        errors.append("notes must be an array of strings")
    elif wc > cap:
        errors.append(f"notes totals {wc} words, cap is {cap}")


def validate(env):
    errors = []
    if not isinstance(env, dict):
        return ["envelope must be a JSON object"]
    t = env.get("t")
    if t not in ("TASK", "RES", "VER"):
        return [f't must be "TASK", "RES", or "VER", got {t!r}']
    if not (isinstance(env.get("id"), str) and env["id"].strip()):
        errors.append("id must be a non-empty string")
    extra = set(env) - ALLOWED_KEYS[t]
    if extra:
        errors.append(f"disallowed keys for {t}: {sorted(extra)}")

    if t == "TASK":
        if not (isinstance(env.get("p"), str) and env["p"].strip()):
            errors.append("p must be a non-empty string")
        if not (is_int(env.get("d")) and env["d"] == 1):
            errors.append("d must be 1 (depth is fixed at 1; subagents cannot spawn)")
        if env.get("mode") not in MODES:
            errors.append(f"mode must be one of {sorted(MODES)}")
        obj = env.get("obj")
        if not (isinstance(obj, str) and obj.strip()):
            errors.append("obj must be a non-empty string")
        elif len(obj) > 240:
            errors.append(f"obj is {len(obj)} chars, cap is 240")
        for key in ("refs", "rw", "ro", "skills", "done"):
            v = env.get(key)
            if not (isinstance(v, list)
                    and all(isinstance(x, str) and x.strip() for x in v)):
                errors.append(f"{key} must be an array of non-empty strings")
        if env.get("verify") not in VERIFY:
            errors.append(f"verify must be one of {sorted(VERIFY)}")
        bud = env.get("bud")
        if not isinstance(bud, dict):
            errors.append("bud must be an object {tok, turns, s}")
        else:
            if not set(bud) <= {"tok", "turns", "s"}:
                errors.append("bud keys must be a subset of ['s', 'tok', 'turns']")
            for k in ("tok", "turns", "s"):
                if not (is_int(bud.get(k)) and bud[k] >= 0):
                    errors.append(f"bud.{k} must be a non-negative integer")
            mode = env.get("mode")
            turns = bud.get("turns")
            if mode in STEPS_BY_MODE and is_int(turns) and turns >= STEPS_BY_MODE[mode]:
                errors.append(
                    f"bud.turns ({turns}) must be < {mode} steps ceiling "
                    f"({STEPS_BY_MODE[mode]}) so the child can still emit its envelope")

    elif t == "RES":
        if env.get("st") not in STATUSES:
            errors.append(f"st must be one of {sorted(STATUSES)}")
        if not (env.get("diff") is None or isinstance(env.get("diff"), str)):
            errors.append("diff must be a string or null")
        chg = env.get("chg")
        if not (isinstance(chg, list) and all(isinstance(x, str) for x in chg)):
            errors.append("chg must be an array of strings")
        chk = env.get("chk")
        if not isinstance(chk, dict):
            errors.append("chk must be an object {build, type, lint, test}")
        else:
            if not set(chk) <= CHK_KEYS:
                errors.append(f"chk keys must be a subset of {sorted(CHK_KEYS)} (missing keys read as null)")
            chk = {k: chk.get(k) for k in CHK_KEYS}
            for k in ("build", "type", "lint"):
                if chk.get(k) not in (0, 1, None):
                    errors.append(f"chk.{k} must be 0, 1, or null")
            test = chk.get("test")
            if not (test in (0, 1, None) or (isinstance(test, str)
                    and re.fullmatch(r"\d+/\d+", test))):
                errors.append('chk.test must be 0, 1, null, or "passed/total"')
            elif isinstance(test, str):
                passed, total = (int(x) for x in test.split("/"))
                if total == 0:
                    errors.append('chk.test "0/0" is meaningless; use null when no tests ran')
                elif passed > total:
                    errors.append(f'chk.test "{test}" claims more passed than total')
        check_notes(env, 120, errors)
        if not (env.get("data") is None or isinstance(env.get("data"), str)):
            errors.append("data must be a string or null")
        check_blk(env.get("blk"), errors)
        if env.get("st") == "ESCALATE" and env.get("blk") is None:
            errors.append("st=ESCALATE requires a non-null blk")
        chk_vals = {k: (chk or {}).get(k) for k in CHK_KEYS}
        test = chk_vals.get("test")
        test_failed = (isinstance(test, str) and "/" in test
                       and int(test.split("/")[0]) < int(test.split("/")[1]))
        if env.get("st") == "PASS" and (
                test_failed or test == 0
                or any(v == 0 for k, v in chk_vals.items() if k != "test")):
            errors.append("st=PASS with a failing chk value")

    else:  # VER
        if env.get("v") not in VERDICTS:
            errors.append(f"v must be one of {sorted(VERDICTS)}")
        defs = env.get("def")
        if not isinstance(defs, list):
            errors.append("def must be an array")
        else:
            for i, d in enumerate(defs):
                if not isinstance(d, dict):
                    errors.append(f"def[{i}] must be an object")
                    continue
                if not set(d) <= {"s", "c", "loc", "i", "ev", "fix"}:
                    errors.append(f"def[{i}] keys must be a subset of ['c', 'ev', 'fix', 'i', 'loc', 's']")
                if d.get("s") not in SEVERITIES:
                    errors.append(f"def[{i}].s must be one of {sorted(SEVERITIES)}")
                if d.get("c") not in CATEGORIES:
                    errors.append(f"def[{i}].c must be one of {sorted(CATEGORIES)}")
                for k in ("loc", "i", "ev", "fix"):
                    if not (isinstance(d.get(k), str) and d[k].strip()):
                        errors.append(f"def[{i}].{k} must be a non-empty string")
        check_notes(env, 80, errors)
        check_blk(env.get("blk"), errors)
        if env.get("v") == "PASS" and isinstance(defs, list) and any(
                isinstance(d, dict) and d.get("s") in ("C", "H") for d in defs):
            errors.append("v=PASS with a critical/high defect (calibration: zero C/H to pass)")
        if env.get("v") == "FAIL" and not defs:
            errors.append("v=FAIL requires a non-empty def")
        if env.get("v") == "ESCALATE" and env.get("blk") is None:
            errors.append("v=ESCALATE requires a non-null blk")

    if "tok" in env and not (is_int(env["tok"]) and env["tok"] >= 0):
        errors.append("tok must be a non-negative integer")
    return errors


def main():
    raw = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
    text = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    try:
        env = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"INVALID: not a single JSON envelope: {e}")
        return 1
    errors = validate(env)
    if errors:
        print("INVALID:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"OK {env['t']} {env['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
