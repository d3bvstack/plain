#!/usr/bin/env python3
"""Generate/check the pack inventory section in README.md and AGENTS.md.

Usage:
  python3 scripts/generate-pack-manifest.py          # update files in place
  python3 scripts/generate-pack-manifest.py --check  # exit 1 if out of sync

The generated section lives between <!-- inventory:start --> and
<!-- inventory:end --> markers and contains a JSON manifest. Existing per-file
entries are merged by path so human-written definitions/clarifications survive.
New files get stub entries with "TODO: define purpose" and the script prints a
reminder to fill them in.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
AGENTS = ROOT / "AGENTS.md"
START = "<!-- inventory:start -->"
END = "<!-- inventory:end -->"

ROOT_FILES = [
    ".gitignore",
    "AGENTS.md",
    "LICENSE",
    "README.md",
    "opencode.jsonc",
]
# Known top-level dirs to scan when present. Unknown top-level dirs/files are
# also reported (so new areas are not silently missed) unless ignored.
SCAN_DIRS = ["agents", "commands", "ledger", "plugins", "protocol", "scripts", "skills", "tests"]
IGNORE_DIR_NAMES = {
    "__pycache__", ".git", ".opencode", ".agent", ".artifacts", "node_modules",
    ".venv", "venv", ".idea", ".vscode",
}
IGNORE_SUFFIXES = {".pyc", ".swp", ".swo", ".tmp", ".bak"}
IGNORE_FILE_NAMES = {".DS_Store", "Thumbs.db"}
# Hidden names allowed as real pack content (dotdirs/files that may be tracked).
ALLOW_HIDDEN_NAMES = {".gitignore", ".gitkeep", ".gitattributes", ".editorconfig", ".github"}


def _ignored(rel: Path) -> bool:
    if any(part in IGNORE_DIR_NAMES for part in rel.parts):
        return True
    name = rel.name
    if name in IGNORE_FILE_NAMES:
        return True
    # Ignore hidden junk files/dirs, but keep known pack-relevant dotfiles.
    if name.startswith(".") and name not in ALLOW_HIDDEN_NAMES:
        return True
    if rel.suffix in IGNORE_SUFFIXES:
        return True
    if name.endswith("~"):
        return True
    return False


def iter_pack_files() -> list[str]:
    paths: set[str] = set()
    # Explicit root files.
    for name in ROOT_FILES:
        p = ROOT / name
        if p.is_file():
            paths.add(name)
    # Scan known dirs, plus any unknown top-level entries (detect drift).
    top_entries = sorted(ROOT.iterdir(), key=lambda p: p.name)
    for entry in top_entries:
        rel = entry.relative_to(ROOT)
        if _ignored(rel):
            continue
        if entry.is_file():
            # Unknown root file: include so --check detects it.
            paths.add(rel.as_posix())
            continue
        if not entry.is_dir():
            continue
        # Directory (known or unknown): walk it.
        for p in entry.rglob("*"):
            if not p.is_file():
                continue
            child_rel = p.relative_to(ROOT)
            if _ignored(child_rel):
                continue
            paths.add(child_rel.as_posix())
    return sorted(paths)


def infer_kind(path: str) -> str:
    p = Path(path)
    if p.parts[0] == "agents":
        return "agent"
    if p.parts[0] == "commands":
        return "command"
    if p.parts[0] == "skills" and p.name == "SKILL.md":
        return "skill"
    if p.parts[0] == "skills":
        return "skill-asset"
    if p.parts[0] == "scripts":
        return "test" if p.name.startswith("test_") else "script"
    if p.parts[0] == "tests":
        return "test"
    if p.parts[0] == "protocol" and p.suffix == ".json":
        return "schema"
    if p.parts[0] == "protocol":
        return "protocol"
    if p.parts[0] == "plugins":
        return "plugin"
    if p.parts[0] == "ledger" and p.suffix == ".json":
        return "schema"
    if p.parts[0] == "ledger":
        return "ledger"
    if p.suffix in {".md"}:
        return "doc"
    if p.suffix in {".jsonc", ".json"} or p.name == ".gitignore":
        return "config"
    return "file"


def infer_id(path: str, kind: str) -> str | None:
    p = Path(path)
    if kind == "agent":
        return p.stem
    if kind == "skill" and p.name == "SKILL.md":
        return p.parent.name
    if kind == "command":
        return f"/{p.stem}"
    return None


def infer_installed_path(path: str) -> str | None:
    if path in {"README.md", "LICENSE", ".gitignore"}:
        return None
    if path.startswith("tests/"):
        return None
    return f".opencode/{path}"


def stub_entry(path: str) -> dict:
    kind = infer_kind(path)
    entry: dict = {
        "path": path,
        "kind": kind,
        "id": infer_id(path, kind),
        "installed_path": infer_installed_path(path),
        "required": False,
        "consumers": ["TODO: define consumers"],
        "purpose": "TODO: define purpose",
    }
    if kind == "skill" and Path(path).name == "SKILL.md":
        parts = Path(path).parts
        if len(parts) >= 3:
            entry["domain"] = parts[1]
    return entry


def build_structure(paths: list[str]) -> dict[str, list[str]]:
    structure: dict[str, list[str]] = {}
    for path in paths:
        top = path.split("/", 1)[0] if "/" in path else "(root)"
        structure.setdefault(top, []).append(path)
    return structure


def merge_manifest(existing: dict | None, paths: list[str]) -> dict:
    existing = existing or {}
    existing_files = {
        e["path"]: e
        for e in existing.get("files", [])
        if isinstance(e, dict) and isinstance(e.get("path"), str)
    }
    files = []
    new_paths = []
    for path in paths:
        if path in existing_files:
            files.append(existing_files[path])
        else:
            files.append(stub_entry(path))
            new_paths.append(path)
    # preserve top-level keys, update generated ones
    manifest = {}
    for k, v in existing.items():
        if k not in {"files", "file_count", "structure"}:
            manifest[k] = v
    # ensure baseline keys exist
    manifest.setdefault("pack", "lean-multi-agent")
    manifest.setdefault("version", "1.5.0")
    manifest.setdefault("installed_root", ".opencode")
    manifest.setdefault("ledger_root_in_host_project", ".agent")
    manifest["file_count"] = len(paths)
    manifest["structure"] = build_structure(paths)
    manifest["files"] = files
    return manifest, new_paths


def render_block(manifest: dict, compact: bool = False) -> str:
    if compact:
        data = {
            "file_count": manifest.get("file_count"),
            "structure": manifest.get("structure"),
            "note": "Per-file definitions live in README.md manifest (canonical). Run scripts/generate-pack-manifest.py to refresh.",
        }
        body = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    else:
        body = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    return f"{START}\n```json\n{body}```\n{END}"


BLOCK_RE = re.compile(
    r"<!-- inventory:start -->.*?<!-- inventory:end -->",
    re.DOTALL,
)


def extract_manifest(text: str) -> dict | None:
    m = BLOCK_RE.search(text)
    if not m:
        return None
    block = m.group(0)
    jm = re.search(r"```json\s*(.*?)```", block, re.DOTALL)
    if not jm:
        return None
    try:
        return json.loads(jm.group(1))
    except json.JSONDecodeError:
        return None


def replace_or_append(text: str, new_block: str, heading: str) -> str:
    if BLOCK_RE.search(text):
        return BLOCK_RE.sub(new_block, text, count=1)
    # append a section
    suffix = f"\n\n{heading}\n\n{new_block}\n"
    return text.rstrip() + suffix


def update_file(path: Path, paths: list[str], heading: str, check: bool, *, compact: bool = False, canonical: dict | None = None) -> tuple[bool, list[str]]:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    existing = extract_manifest(text)
    source = canonical if canonical is not None else existing
    manifest, new_paths = merge_manifest(source, paths)
    new_block = render_block(manifest, compact=compact)
    new_text = replace_or_append(text, new_block, heading)
    changed = new_text != text
    if changed and not check:
        path.write_text(new_text, encoding="utf-8")
    return changed, new_paths


def main(argv: list[str]) -> int:
    check = "--check" in argv
    paths = iter_pack_files()
    # README is canonical (rich per-file definitions).
    readme_existing = extract_manifest(README.read_text(encoding="utf-8") if README.exists() else "")
    canonical_manifest, new_paths = merge_manifest(readme_existing, paths)
    readme_changed, _ = update_file(
        README, paths, "## Pack inventory (generated)", check, compact=False, canonical=canonical_manifest
    )
    agents_changed, _ = update_file(
        AGENTS, paths, "## Pack inventory (generated)", check, compact=True, canonical=canonical_manifest
    )
    changed_any = readme_changed or agents_changed
    all_new = new_paths

    if check:
        if changed_any:
            print("inventory out of sync: README.md/AGENTS.md do not match pack files", file=sys.stderr)
            print("run: python3 scripts/generate-pack-manifest.py", file=sys.stderr)
            if all_new:
                print("new/unreflected files:", file=sys.stderr)
                for p in all_new:
                    print(f"  - {p}", file=sys.stderr)
                print("after regenerating, fill 'purpose'/'consumers' for TODO entries.", file=sys.stderr)
            return 1
        print(f"OK inventory in sync ({len(paths)} files)")
        return 0

    # write mode
    if changed_any:
        print(f"updated inventory ({len(paths)} files)")
    else:
        print(f"inventory already up to date ({len(paths)} files)")
    if all_new:
        print("new files added with TODO definitions (fill them in):")
        for p in all_new:
            print(f"  - {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
