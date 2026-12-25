#!/usr/bin/env python3
"""Validate an Agent Skill directory/SKILL.md against this pack's conventions.

Usage: validate-skill.py <skill-dir-or-SKILL.md> [...]
Prints "OK <name> <path>" per skill and exits 0, or prints violations and exits 1.
Stdlib only. Checks are intentionally mechanical; judgment calls stay in the skill.
"""
import re
import sys
from pathlib import Path

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)
# Minimal YAML: "key: value" lines (single-line scalars). Enough for skill frontmatter.
KV_RE = re.compile(r"\A([A-Za-z0-9_-]+):[ \t]*(.*)\Z")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
ALLOWED_TOP = {"SKILL.md", "scripts", "references", "assets", "tests", "schemas"}


def parse_frontmatter(text):
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None, "missing YAML frontmatter (expected leading --- block)"
    raw = m.group(1)
    meta = {}
    for i, line in enumerate(raw.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        km = KV_RE.match(line)
        if not km:
            return None, f"frontmatter line {i} is not a simple 'key: value': {line!r}"
        key, value = km.group(1), km.group(2).strip()
        # strip optional surrounding quotes
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        meta[key] = value
    body = text[m.end():]
    return (meta, body), None


def validate_one(target):
    path = Path(target)
    if path.is_dir():
        skill_md = path / "SKILL.md"
        skill_dir = path
    elif path.name == "SKILL.md":
        skill_md = path
        skill_dir = path.parent
    else:
        return [f"{target}: expected a skill directory or a SKILL.md file"]

    errors = []
    if not skill_md.is_file():
        return [f"{skill_dir}: missing SKILL.md"]

    text = skill_md.read_text(encoding="utf-8")
    parsed, err = parse_frontmatter(text)
    if err:
        return [f"{skill_md}: {err}"]
    meta, body = parsed

    name = meta.get("name")
    desc = meta.get("description")
    if not isinstance(name, str) or not name.strip():
        errors.append("frontmatter: 'name' is required and must be non-empty")
    else:
        if name != skill_dir.name:
            errors.append(f"frontmatter: name {name!r} must match directory name {skill_dir.name!r}")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
            errors.append(f"frontmatter: name {name!r} should be lowercase kebab-case")

    if not isinstance(desc, str) or not desc.strip():
        errors.append("frontmatter: 'description' is required and must be non-empty")
    else:
        if "use when" not in desc.lower():
            errors.append("frontmatter: description must state when to use (include 'Use when ...')")
        if len(desc) > 360:
            errors.append(f"frontmatter: description is {len(desc)} chars (keep it sharp, <=360)")

    if not body.strip():
        errors.append("body is empty (SKILL.md must contain instructions)")

    # Progressive disclosure: references/ is one level deep.
    refs = skill_dir / "references"
    if refs.exists():
        if not refs.is_dir():
            errors.append("references/ must be a directory")
        else:
            for p in refs.rglob("*"):
                if p.is_dir():
                    # allow the references dir itself only
                    if p != refs:
                        errors.append(f"references/ must be one level deep; found nested dir {p.relative_to(skill_dir)}")
                        break
            for p in refs.rglob("*"):
                if p.is_file() and p.parent != refs:
                    errors.append(f"references/ must be one level deep; found nested file {p.relative_to(skill_dir)}")
                    break

    # Local relative link targets (references/scripts/assets/schemas) must exist.
    for m in LINK_RE.finditer(text):
        target_link = m.group(1).strip()
        if not target_link or "://" in target_link or target_link.startswith("#") or target_link.startswith("mailto:"):
            continue
        # strip anchor
        link_path = target_link.split("#", 1)[0]
        if not link_path:
            continue
        # only check links that point into known skill subdirs or local files
        first = Path(link_path).parts[0] if Path(link_path).parts else ""
        if first not in {"references", "scripts", "assets", "schemas", "tests", "SKILL.md"} and not link_path.endswith(".md"):
            continue
        resolved = (skill_dir / link_path).resolve()
        # stay inside skill dir
        try:
            resolved.relative_to(skill_dir.resolve())
        except ValueError:
            errors.append(f"link escapes skill directory: {target_link}")
            continue
        if not resolved.exists():
            errors.append(f"broken local link: {target_link}")

    # Flag unexpected top-level entries (soft nudge via error only for obvious junk? no)
    for p in skill_dir.iterdir():
        if p.name.startswith(".") or p.name == "__pycache__":
            continue
        if p.name not in ALLOWED_TOP:
            errors.append(f"unexpected top-level entry {p.name!r} (allowed: {sorted(ALLOWED_TOP)})")

    if errors:
        return [f"{skill_md}: {e}" for e in errors]
    return []


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    all_errors = []
    ok = []
    for target in argv[1:]:
        errs = validate_one(target)
        if errs:
            all_errors.extend(errs)
        else:
            path = Path(target)
            skill_dir = path if path.is_dir() else path.parent
            name = "(unknown)"
            sm = skill_dir / "SKILL.md"
            parsed, _ = parse_frontmatter(sm.read_text(encoding="utf-8"))
            if parsed:
                name = parsed[0].get("name", name)
            ok.append(f"OK {name} {skill_dir}")
    if all_errors:
        for e in all_errors:
            print(e, file=sys.stderr)
        return 1
    for line in ok:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
