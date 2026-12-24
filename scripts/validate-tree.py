#!/usr/bin/env python3
"""Validate .agent/tree.json (Spine task DAG) against ledger/schemas/tree.schema.json.

Usage: validate-tree.py [path]   (defaults to .agent/tree.json)
Checks structure, status/receipt/verdict enums, dependency existence,
parent links, and pairwise rw disjointness among RUNNING siblings.
Prints "OK <root_id> <n> nodes" or violations; exit 1 on failure. Stdlib only.
"""
import fnmatch
import json
import sys

STATUSES = {"PENDING", "RUNNING", "CHECKING", "VERIFYING", "PASS", "FAIL", "ESCALATE", "BUDGET"}
VERIFY = {"none", "gate", "always"}
VERDICTS = {"PASS", "FAIL", "ESCALATE", None}


def globs_overlap(a, b):
    """Conservative glob-overlap test: True when two rw globs may match a
    common path. Exact equality, nested literal prefixes (``src/**`` vs
    ``src/auth/*``), or either glob matching the other's literal prefix."""
    if a == b:
        return True
    pa, pb = a.split("*")[0], b.split("*")[0]
    if pa.startswith(pb) or pb.startswith(pa):
        return True
    return fnmatch.fnmatchcase(pb, a) or fnmatch.fnmatchcase(pa, b)
REQUIRED_NODE = ["id", "parent", "status", "obj", "deps", "rw", "ro", "refs",
                 "verify", "receipt", "verdict", "log_ref", "summary"]


def validate(tree):
    errors = []
    if not isinstance(tree, dict):
        return ["tree must be a JSON object"]
    if tree.get("schema_version") != "1.0":
        errors.append('schema_version must be "1.0"')
    for k in ("root_id", "spec_ref", "updated_at"):
        if not (isinstance(tree.get(k), str) and tree[k].strip()):
            errors.append(f"{k} must be a non-empty string")
    nodes = tree.get("nodes")
    if not isinstance(nodes, dict):
        return errors + ["nodes must be an object keyed by task id"]

    for nid, n in nodes.items():
        if not isinstance(n, dict):
            errors.append(f"nodes.{nid} must be an object")
            continue
        for k in REQUIRED_NODE:
            if k not in n:
                errors.append(f"nodes.{nid} missing required field {k}")
        if n.get("id") != nid:
            errors.append(f"nodes.{nid}.id does not match its key")
        obj = n.get("obj")
        if isinstance(obj, str) and len(obj) > 240:
            errors.append(f"nodes.{nid}.obj is {len(obj)} chars, cap is 240")
        summary = n.get("summary")
        if isinstance(summary, str) and len(summary) > 1000:
            errors.append(f"nodes.{nid}.summary is {len(summary)} chars, cap is 1000")
        if n.get("parent") == nid:
            errors.append(f"nodes.{nid} is its own parent")
        if n.get("status") not in STATUSES:
            errors.append(f"nodes.{nid}.status invalid: {n.get('status')!r}")
        if n.get("verify") not in VERIFY:
            errors.append(f"nodes.{nid}.verify must be one of {sorted(VERIFY)}")
        if n.get("verdict") not in VERDICTS:
            errors.append(f"nodes.{nid}.verdict invalid: {n.get('verdict')!r}")
        for k in ("deps", "rw", "ro", "refs"):
            v = n.get(k)
            if not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                errors.append(f"nodes.{nid}.{k} must be an array of strings")
        for d in n.get("deps") or []:
            if d not in nodes:
                errors.append(f"nodes.{nid} depends on unknown node {d!r}")
        p = n.get("parent")
        if p is not None and p not in nodes:
            errors.append(f"nodes.{nid} parent {p!r} not in nodes")

    # Dependency cycles (deps must form a DAG).
    WHITE, GREY, BLACK = 0, 1, 2
    color = {nid: WHITE for nid in nodes}

    def visit(nid, stack):
        color[nid] = GREY
        for dep in (nodes[nid].get("deps") or []) if isinstance(nodes.get(nid), dict) else []:
            if dep not in nodes:
                continue  # already reported above
            if color[dep] == GREY:
                errors.append(f"dependency cycle: {' -> '.join(stack + [dep])}")
            elif color[dep] == WHITE:
                visit(dep, stack + [dep])
        color[nid] = BLACK

    for nid in list(nodes):
        if color[nid] == WHITE and isinstance(nodes[nid], dict):
            visit(nid, [nid])

    running = [n for n in nodes.values()
               if isinstance(n, dict) and n.get("status") == "RUNNING"]
    for i in range(len(running)):
        for j in range(i + 1, len(running)):
            a, b = running[i], running[j]
            pairs = sorted({(g1, g2) for g1 in (a.get("rw") or [])
                            for g2 in (b.get("rw") or []) if globs_overlap(g1, g2)})
            if pairs:
                errors.append(
                    f"parallel RUNNING nodes {a.get('id')} and {b.get('id')} "
                    f"have overlapping rw globs: {pairs}")
    return errors


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else ".agent/tree.json"
    try:
        tree = json.load(open(path))
    except FileNotFoundError:
        print(f"INVALID: {path} not found")
        return 1
    except json.JSONDecodeError as e:
        print(f"INVALID: {path} is not valid JSON: {e}")
        return 1
    errors = validate(tree)
    if errors:
        print("INVALID:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"OK {tree['root_id']} {len(tree['nodes'])} nodes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
