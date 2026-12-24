# Ledger: pack templates and reference schemas

This directory holds seed files for a host project's `.agent/` ledger and
reference schemas for two of those files. The directory has two parts. The
rule is strict. Copy `templates/` into `.agent/`. Never copy `schemas/`.

## Scaffold rule

When a multi-step task first needs a ledger, the coordinator copies the
contents of `templates/` verbatim into the project's `.agent/`.
Installed-relative paths stay exact. The coordinator owns those files
after the copy. `schemas/` and this README stay in the pack at
`.opencode/ledger/`. Never copy them into `.agent/`.

Installed `.agent/` paths are a stable contract. The `coordinator-guard`
plugin, builder permission denies, `scripts/check-diff.py`, and script
defaults hardcode those paths. Reorganizing this directory must not rename
an installed path. Change the pack path and the mapping below instead.

## Map

| Pack path | Installed path | What it is | Writer / validator |
|---|---|---|---|
| `templates/spec.md` | `.agent/spec.md` | Versioned spec (`spec:<id>@v<n>`) | Coordinator only |
| `templates/contracts/README.md` | `.agent/contracts/README.md` | Contract-module conventions (`ctr:<mod>@v<n>`) | Coordinator only |
| `templates/decisions.log` | `.agent/decisions.log` | Append-only ADR log (`adr:<n> \| …`) | Coordinator appends |
| `templates/tree.json` | `.agent/tree.json` | Spine task DAG (seed: `root_id: root`, empty `nodes`) | Plugin upserts nodes; coordinator owns structure; `scripts/validate-tree.py` + `schemas/tree.schema.json` |
| `templates/design-tree.json` | `.agent/design-tree.json` | Grilling decision tree (seed: empty `nodes`). Do not confuse it with the task DAG above. | Coordinator only through `scripts/design-tree.py`. Never hand-edit it. `schemas/design-tree.schema.json` |
| `templates/glossary.md` | `.agent/glossary.md` | Canonical project terms | Coordinator only |
| `templates/logs/.gitkeep` | `.agent/logs/.gitkeep` | Keeps the log directory in git | None. `log:<task_id>` files land here at runtime. |
| `schemas/tree.schema.json` | None. Pack-only reference. | JSON Schema for `.agent/tree.json` (draft 2020-12) | Enforced by `scripts/validate-tree.py` |
| `schemas/design-tree.schema.json` | None. Pack-only reference. | JSON Schema for `.agent/design-tree.json` (draft 2020-12) | Cross-node invariants enforced by `scripts/design-tree.py validate` |

The schemas' `$id` values are stable identifiers. They are not file paths.
Moving a schema file does not change its `$id`.

The host project generates these files at runtime. The pack never seeds
them: `.agent/logs/<task_id>.log` and `.artifacts/<id>.json`.
