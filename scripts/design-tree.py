#!/usr/bin/env python3
"""Own .agent/design-tree.json (the grilling decision tree) programmatically.

Usage: design-tree.py [--file PATH] <command> [args]
  init --id SLUG --topic "..." [--force]
  add --title "..." --question "..." [--recommendation "..."] [--kind decision|fact]
      [--parent ID] [--needs ID,ID...] [--ref REF...]
  frontier                     (JSON list of askable-now nodes to stdout)
  settle ID --answer "..." [--rationale "..."]
  defer ID --rationale "..."   (user-parked; blocks dependents)
  reopen ID                    (cascades to descendants + dependents)
  confirm                      (only when no node is open)
  show [--id ID]               (human tree to stdout)
  validate                     ("OK <id> <n> nodes (<s> settled, <o> open, <d> deferred)")

The coordinator never hand-edits the JSON. Every mutation goes through this
CLI. The CLI validates the whole tree before it writes atomically. Every
mutation clears `confirmed`. A node is on the frontier when the node is
open, the parent is settled or absent, and every node in `needs` is
settled. The CLI allows settle only from the frontier. Parent and `needs`
ordering therefore holds. `validate` re-checks the whole file, including
hand-edited files, for Tier 0. The CLI uses only the stdlib.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone

STATUSES = {"open", "settled", "deferred"}
KINDS = {"decision", "fact"}
REQUIRED_NODE = ["id", "title", "question", "recommendation", "kind", "parent",
                 "status", "answer", "rationale", "needs", "refs", "updated_at"]
REQUIRED_TOP = ["schema_version", "id", "topic", "seq", "confirmed",
                "created_at", "updated_at", "nodes"]


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40].strip("-") or "node"


def fail(msg):
    print(f"INVALID: {msg}")
    sys.exit(1)


def check_tree(tree):
    """Cross-node invariants a JSON Schema cannot express. It returns errors."""
    errors = []
    if not isinstance(tree, dict):
        return ["design tree must be a JSON object"]
    for k in REQUIRED_TOP:
        if k not in tree:
            errors.append(f"missing required field {k}")
    if tree.get("schema_version") != "1.0":
        errors.append('schema_version must be "1.0"')
    for k in ("id", "topic", "created_at", "updated_at"):
        if not (isinstance(tree.get(k), str) and tree[k].strip()):
            errors.append(f"{k} must be a non-empty string")
    if not (isinstance(tree.get("seq"), int) and not isinstance(tree.get("seq"), bool)
            and tree["seq"] >= 0):
        errors.append("seq must be a non-negative integer")
    if not isinstance(tree.get("confirmed"), bool):
        errors.append("confirmed must be a boolean")
    nodes = tree.get("nodes")
    if not isinstance(nodes, dict):
        return errors + ["nodes must be an object keyed by node id"]

    def node(nid):
        n = nodes.get(nid)
        return n if isinstance(n, dict) else {}

    for nid, n in nodes.items():
        if not isinstance(n, dict):
            errors.append(f"nodes.{nid} must be an object")
            continue
        for k in REQUIRED_NODE:
            if k not in n:
                errors.append(f"nodes.{nid} missing required field {k}")
        if n.get("id") != nid:
            errors.append(f"nodes.{nid}.id does not match its key")
        for k in ("title", "question", "updated_at"):
            if not (isinstance(n.get(k), str) and n[k].strip()):
                errors.append(f"nodes.{nid}.{k} must be a non-empty string")
        for k in ("recommendation", "answer", "rationale"):
            if not (n.get(k) is None or isinstance(n.get(k), str)):
                errors.append(f"nodes.{nid}.{k} must be a string or null")
        if n.get("kind") not in KINDS:
            errors.append(f"nodes.{nid}.kind invalid: {n.get('kind')!r}")
        if n.get("status") not in STATUSES:
            errors.append(f"nodes.{nid}.status invalid: {n.get('status')!r}")
        for k in ("needs", "refs"):
            v = n.get(k)
            if not (isinstance(v, list) and all(
                    isinstance(x, str) and x.strip() for x in v)):
                errors.append(f"nodes.{nid}.{k} must be an array of non-empty strings")
        p = n.get("parent")
        if p is not None and p not in nodes:
            errors.append(f"nodes.{nid} parent {p!r} not in nodes")
        if p == nid:
            errors.append(f"nodes.{nid} is its own parent")
        for d in n.get("needs") or []:
            if d == nid:
                errors.append(f"nodes.{nid} needs itself")
            elif d not in nodes:
                errors.append(f"nodes.{nid} needs unknown node {d!r}")
        st = n.get("status")
        if st == "settled":
            if not (isinstance(n.get("answer"), str) and n["answer"].strip()):
                errors.append(f"nodes.{nid} is settled but has no answer")
            if not (isinstance(n.get("rationale"), str) and n["rationale"].strip()):
                errors.append(f"nodes.{nid} is settled but has no rationale")
            if p is not None and node(p).get("status") != "settled":
                errors.append(
                    f"nodes.{nid} is settled but parent {p!r} is "
                    f"{node(p).get('status')!r} (settle parents first)")
            for d in n.get("needs") or []:
                if node(d).get("status") != "settled":
                    errors.append(
                        f"nodes.{nid} is settled but needs {d!r} is "
                        f"{node(d).get('status')!r}")
        elif st == "open":
            if n.get("answer") is not None or n.get("rationale") is not None:
                errors.append(f"nodes.{nid} is open but carries an answer/rationale")
        elif st == "deferred":
            if n.get("answer") is not None:
                errors.append(f"nodes.{nid} is deferred but carries an answer")
            if not (isinstance(n.get("rationale"), str) and n["rationale"].strip()):
                errors.append(f"nodes.{nid} is deferred but has no rationale")

    # Check parent-chain and needs cycles. Both graphs must be acyclic.
    def find_cycles(key):
        WHITE, GREY, BLACK = 0, 1, 2
        color = {nid: WHITE for nid in nodes}

        def visit(nid, stack):
            color[nid] = GREY
            n = node(nid)
            nxt = []
            if key == "parent":
                if n.get("parent") in nodes:
                    nxt = [n["parent"]]
            else:
                nxt = [d for d in (n.get("needs") or []) if d in nodes]
            for m in nxt:
                if color[m] == GREY:
                    errors.append(f"{key} cycle: {' -> '.join(stack + [m])}")
                elif color[m] == WHITE:
                    visit(m, stack + [m])
            color[nid] = BLACK

        for nid in list(nodes):
            if color[nid] == WHITE:
                visit(nid, [nid])

    find_cycles("parent")
    find_cycles("needs")
    if tree.get("confirmed") is True:
        open_ids = [nid for nid, n in nodes.items()
                    if isinstance(n, dict) and n.get("status") == "open"]
        if open_ids:
            errors.append(
                f"confirmed tree still has open nodes: {sorted(open_ids)}")
    return errors


def frontier_ids(tree):
    """Open nodes whose parent and `needs` are all settled, in creation order."""
    nodes = tree["nodes"]
    out = []
    for nid, n in nodes.items():
        if n.get("status") != "open":
            continue
        p = n.get("parent")
        if p is not None and nodes[p].get("status") != "settled":
            continue
        if all(nodes[d].get("status") == "settled" for d in n.get("needs") or []
               if d in nodes):
            out.append(nid)
    return out


def load(path, must_exist=True):
    if not os.path.exists(path):
        if must_exist:
            fail(f"{path} not found (run `init` first)")
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        fail(f"{path} is not valid JSON: {e}")


def save(path, tree):
    errors = check_tree(tree)
    if errors:
        fail("refusing to write invalid design tree:\n  - " + "\n  - ".join(errors))
    tree["updated_at"] = now()
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp("design-tree-", dir=d)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(tree, f, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def mutate(tree):
    tree["confirmed"] = False
    return tree


def get_node(tree, nid):
    n = tree["nodes"].get(nid)
    if n is None:
        fail(f"unknown node {nid!r}")
    return n


def cmd_init(args):
    if os.path.exists(args.file) and not args.force:
        fail(f"{args.file} already exists (use --force to re-initialize)")
    tree = {"schema_version": "1.0", "id": slugify(args.id), "topic": args.topic,
            "seq": 0, "confirmed": False, "created_at": now(),
            "updated_at": now(), "nodes": {}}
    save(args.file, tree)
    print(f"OK init {tree['id']} -> {args.file}")


def cmd_add(args):
    tree = load(args.file)
    if args.parent is not None:
        get_node(tree, args.parent)
    needs = [x for x in re.split(r"[,\s]+", args.needs or "") if x]
    for d in needs:
        get_node(tree, d)
    tree["seq"] += 1
    nid = f"dec-{tree['seq']:03d}-{slugify(args.title)}"
    if nid in tree["nodes"]:
        fail(f"generated id {nid!r} already exists")
    tree["nodes"][nid] = {
        "id": nid, "title": args.title, "question": args.question,
        "recommendation": args.recommendation or None, "kind": args.kind,
        "parent": args.parent, "status": "open", "answer": None,
        "rationale": None, "needs": needs, "refs": args.ref or [],
        "updated_at": now(),
    }
    save(args.file, mutate(tree))
    print(f"OK add {nid}")


def cmd_frontier(args):
    tree = load(args.file)
    nodes = tree["nodes"]
    out = [{"id": nid, "title": nodes[nid]["title"],
            "question": nodes[nid]["question"],
            "recommendation": nodes[nid]["recommendation"],
            "kind": nodes[nid]["kind"], "parent": nodes[nid]["parent"],
            "needs": nodes[nid]["needs"], "refs": nodes[nid]["refs"]}
           for nid in frontier_ids(tree)]
    print(json.dumps(out, indent=2))


def cmd_settle(args):
    tree = load(args.file)
    n = get_node(tree, args.id)
    if n["status"] != "open":
        fail(f"node {args.id!r} is {n['status']}, not open")
    if args.id not in frontier_ids(tree):
        fail(f"node {args.id!r} is not on the frontier. "
             f"Its parent or needs nodes are unsettled. "
             f"Settle prerequisites first")
    rationale = args.rationale or args.answer
    n.update(status="settled", answer=args.answer, rationale=rationale,
             updated_at=now())
    save(args.file, mutate(tree))
    print(f"OK settle {args.id}")


def cmd_defer(args):
    tree = load(args.file)
    n = get_node(tree, args.id)
    if n["status"] != "open":
        fail(f"node {args.id!r} is {n['status']}, not open")
    n.update(status="deferred", rationale=args.rationale, updated_at=now())
    save(args.file, mutate(tree))
    print(f"OK defer {args.id}")


def cmd_reopen(args):
    tree = load(args.file)
    get_node(tree, args.id)
    nodes = tree["nodes"]
    # Build the closure from the target, descendants, and transitive
    # dependents. Include subtrees of dependents.
    hit, frontier = {args.id}, [args.id]
    while frontier:
        cur = frontier.pop()
        for nid, n in nodes.items():
            if nid in hit:
                continue
            if n.get("parent") == cur or cur in (n.get("needs") or []):
                hit.add(nid)
                frontier.append(nid)
    for nid in sorted(hit):
        n = nodes[nid]
        if n["status"] != "open":
            n.update(status="open", answer=None, rationale=None, updated_at=now())
    save(args.file, mutate(tree))
    print(f"OK reopen {args.id} (reset {len(hit)} node(s): "
          f"{', '.join(sorted(hit))})")


def cmd_confirm(args):
    tree = load(args.file)
    open_ids = [nid for nid, n in tree["nodes"].items() if n["status"] == "open"]
    if open_ids:
        fail(f"cannot confirm: open nodes remain {sorted(open_ids)} "
             f"(frontier: {frontier_ids(tree) or 'none'})")
    tree["confirmed"] = True
    save(args.file, tree)
    print(f"OK confirm {tree['id']}")


def cmd_show(args):
    tree = load(args.file)
    nodes = tree["nodes"]
    if args.id:
        get_node(tree, args.id)
    children = {}
    for nid, n in nodes.items():
        children.setdefault(n.get("parent"), []).append(nid)
    lines = [f"{tree['id']}: {tree['topic']} "
             f"({'CONFIRMED' if tree['confirmed'] else 'open'})"]

    def walk(nid, depth, seen):
        if nid in seen:
            lines.append("  " * depth + f"{nid} (cycle)")
            return
        n = nodes[nid]
        extra = []
        if n["needs"]:
            extra.append("needs " + ",".join(n["needs"]))
        line = ("  " * depth + f"[{n['status']}] {nid} - {n['title']}"
                + (f" ({'; '.join(extra)})" if extra else ""))
        lines.append(line)
        if n["status"] == "settled":
            lines.append("  " * (depth + 1) + f"decision: {n['answer']}")
        elif n["status"] == "deferred":
            lines.append("  " * (depth + 1) + f"parked: {n['rationale']}")
        for c in children.get(nid, []):
            walk(c, depth + 1, seen | {nid})

    root_ids = [args.id] if args.id else children.get(None, [])
    for r in root_ids:
        walk(r, 1, set())
    print("\n".join(lines))


def cmd_validate(args):
    tree = load(args.file)
    errors = check_tree(tree)
    if errors:
        fail("violations:\n  - " + "\n  - ".join(errors))
    c = {"settled": 0, "open": 0, "deferred": 0}
    for n in tree["nodes"].values():
        c[n["status"]] += 1
    print(f"OK {tree['id']} {len(tree['nodes'])} nodes "
          f"({c['settled']} settled, {c['open']} open, {c['deferred']} deferred)")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", default=".agent/design-tree.json",
                    help="design tree path (default .agent/design-tree.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--id", required=True)
    p.add_argument("--topic", required=True)
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--question", required=True)
    p.add_argument("--recommendation")
    p.add_argument("--kind", choices=sorted(KINDS), default="decision")
    p.add_argument("--parent")
    p.add_argument("--needs", help="comma/space-separated node ids")
    p.add_argument("--ref", action="append", default=[])
    p.set_defaults(fn=cmd_add)

    sub.add_parser("frontier").set_defaults(fn=cmd_frontier)

    p = sub.add_parser("settle")
    p.add_argument("id")
    p.add_argument("--answer", required=True)
    p.add_argument("--rationale")
    p.set_defaults(fn=cmd_settle)

    p = sub.add_parser("defer")
    p.add_argument("id")
    p.add_argument("--rationale", required=True)
    p.set_defaults(fn=cmd_defer)

    p = sub.add_parser("reopen")
    p.add_argument("id")
    p.set_defaults(fn=cmd_reopen)

    sub.add_parser("confirm").set_defaults(fn=cmd_confirm)

    p = sub.add_parser("show")
    p.add_argument("--id")
    p.set_defaults(fn=cmd_show)

    sub.add_parser("validate").set_defaults(fn=cmd_validate)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
