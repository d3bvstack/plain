# OpenCode Pack Conventions (reference)

Concrete conventions for this repo, verified against the current pack layout. Update this file when the pack's wiring changes.

## Directory map

- `agents/<name>.md` — agent definitions (primary/subagent).
- `skills/<category>/<name>/SKILL.md` — skills, discovered by category.
- `commands/<name>.md` — slash-command prompts.
- `scripts/*.py` — centralized deterministic validators/helpers (stdlib Python, executable).
- `plugins/<name>/` — optional OpenCode plugins (auto-discovered).
- `protocol/` — envelope spec/schema (`envelopes.md`, `envelopes.schema.json`).
- `opencode.jsonc` — runtime config (default agent, permissions, instructions, agent model bindings).
- `AGENTS.md` — pack invariants (loaded via config `instructions`).

## Skill format

Path: `skills/<category>/<name>/SKILL.md` (directory name = `name`).

```yaml
---
name: <kebab-case-name>
description: Use when ... Not for ...   # third-person, specific trigger + non-trigger
---
```

Body: concise instructions. Put deep detail in `references/` (one level deep). Put deterministic logic in `scripts/` (skill-local) or `scripts/` at repo root (pack-gating). Existing categories: `exploration`, `github`, `planning`, `quality`, `writing` (add a new category only when it clearly fits).

## Agent format

Path: `agents/<name>.md`.

```yaml
---
description: <one-line role>
mode: primary | subagent
steps: <N>                 # subagents; enforces turn budget (builder 60, read-only 25)
permissions:
  - action: "*"
    resource: "*"
    effect: deny           # deny-all first, then allow needed actions
  # ... explicit allows/denies; last match wins
---
```

Follow existing agents as templates:
- `builder.md` — write-isolated subagent (`mode: subagent`, `steps: 60`, edits allowed except protected paths, shell allowed but git push/commit/merge/etc denied, `subagent`/`question`/`execute` denied).
- `explorer.md` / `comment-sweeper.md` — read-only subagents (`steps: 25`, `edit`/`shell` denied except read-only git for reviewer/sweeper patterns as needed).
- `verifier.md` — read-only adversarial reviewer (read-only git allowed; no edits).
- `coordinator.md` — primary; only agent that may use `question`; `subagent` allowed only for named pack subagents.

Subagent prompt/output contract: prompt is a single `TASK` JSON envelope; final message is a single `RES` or `VER` envelope (see `protocol/envelopes.md`). No prose, no questions.

## Adding or changing a subagent (wiring checklist)

A new subagent requires all of these (the guard hardcodes pack agents):
1. `agents/<name>.md` — frontmatter + role + output contract.
2. `agents/coordinator.md` — add `subagent` permission allow for `<name>` (and update dispatch template guidance if needed).
3. `AGENTS.md` — update topology/invariant text that names pack agents.
4. `plugins/coordinator-guard/index.ts` — add to `PACK_AGENTS` with its mode (`write_isolated` or `read_only`), and extend any role-specific rules (e.g. read-only agents must have `rw: []`, builder-only overlap checks). Without this, dispatch is ungated/misaligned.
5. `opencode.jsonc` (optional) — model binding example/comment.
6. `protocol/envelopes.md` / validator (`scripts/validate-envelope.py`) — only if envelope rules change (usually not needed for a new agent).

Prefer not adding a subagent; extend coordinator+skill or an existing role when possible.

## Command format

Path: `commands/<name>.md`.

```yaml
---
description: <what it does>
subagent: false | true
---
```

Body is the prompt/instructions (may include `$ARGUMENTS` and shell interpolations like ``!`git status --short` `` as in existing commands).

## Deterministic checks (existing)

- `python3 scripts/validate-skill.py <skill-dir>` — skill frontmatter/structure.
- `python3 scripts/validate-envelope.py <file>` — TASK/RES/VER envelope shape.
- `python3 scripts/validate-tree.py .agent/tree.json` — ledger tree.
- `python3 scripts/check-diff.py <TASK.json>` — diff scope against TASK `rw`.
- `python3 scripts/design-tree.py validate` — design tree (when used).

Run the checks relevant to what you changed; report exact command and result.
