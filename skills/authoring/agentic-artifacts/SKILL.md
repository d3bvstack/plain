---
name: agentic-artifacts
description: Use when creating or revising OpenCode agents, skills, commands, hooks/plugins, or their validators in this repo. Covers pack conventions, deterministic enforcement, and verification. Not for normal feature implementation.
---

# Skill: agentic-artifacts

Design and deliver focused, production-grade agentic artifacts for this OpenCode pack: skills, agents, commands, scripts/validators, schemas, and plugins. Favor mechanically checked artifacts over prose-only rules. Keep scope bound to the requested problem.

Read [references/opencode-conventions.md](references/opencode-conventions.md) before creating or changing an agent, command, or pack wiring (permissions/guard/config). Load `contract-first` when the work spans multiple files/modules.

## Enforcement hierarchy (use the highest that fits)

When a requirement can be checked mechanically, enforce it; do not only document it:
1. **Structure/invariants** — make invalid states unrepresentable.
2. **Types & schemas** — JSON Schema / strict frontmatter / typed inputs.
3. **Validators & static checks** — scripts that emit actionable errors stating the exact fix (stdlib Python, like existing `scripts/*.py`).
4. **Automated tests / evals** — pass + fail-on-real-mistake cases (only where a harness exists; otherwise provide exact commands).
5. **Documentation** — last, for judgment calls and context only.

If a rule cannot be mechanically checked, say why.

## Workflow

1. **Frame.** State purpose, trigger (positive and negative), non-goals, assumptions, and the simplest viable primitive. Default order: script/validator or command > skill > agent change > new agent. Do not add a new agent unless a genuinely distinct runtime role needs isolation/permissions/lifecycle (AGENTS.md invariant 1).
2. **Map to this repo.** Pick exact paths (see reference). Reuse existing patterns; do not invent parallel conventions. Keep reusable logic generic; put repo-local facts in config/ledger/docs, not hardcoded in portable skills.
3. **Design the contract first.** Define inputs, outputs, schema/frontmatter, permissions, failure modes, and what is enforced vs. judgment. For skills: sharp third-person `description` with "Use when..." and "Not for..."; keep `SKILL.md` lean; put deep detail in `references/` (one level deep) and deterministic logic in `scripts/`.
4. **Build the minimal bundle.** Create only needed files. For a skill:
   ```text
   skills/<category>/<name>/
   ├── SKILL.md        # required: frontmatter (name, description) + instructions
   ├── references/     # optional, one level deep
   ├── scripts/        # optional deterministic helpers
   ├── assets/         # optional templates/fixtures
   └── tests/          # optional smoke/eval cases
   ```
   Prefer centralized validators in `scripts/` when they gate the pack/CI; keep skill-local scripts for skill-specific helpers.
5. **Verify honestly.** Run relevant validators/checks and report exact commands + results. Never claim a check ran if it did not. Minimum for a new/changed skill: `python3 scripts/validate-skill.py skills/<category>/<name>`. For envelope/ledger/guard changes, run the matching existing validator/tests.

## Adaptation rules (this pack)

- **Coordinator-only user surface.** No new primary/user-facing agent. Subagents return only JSON envelopes (`TASK`/`RES`/`VER`), no prose, no `question`, no spawning.
- **Protected paths.** `.opencode/**`, `specs/**`, and `.agent/` ledger files are protected (invariant 3). `builder` cannot edit `.opencode/**`; coordinator performs such edits inline when assigned.
- **New subagent = wiring, not just a file.** Agent frontmatter + coordinator `subagent` allow + AGENTS.md topology text + `coordinator-guard` `PACK_AGENTS`/mode/rw rules + optional `opencode.jsonc` model binding. Missing wiring means denied or ungated dispatch.
- **No unverified claims / no secrets / least privilege.** State trade-offs, non-goals, and unverified gaps plainly.

## Done when

- Artifact path/name/frontmatter matches conventions and validator passes.
- Triggers are specific (positive and negative); scope and non-goals stated.
- Every mechanically-checkable rule has a validator/schema/test or an explicit reason it cannot.
- Verification commands were run (or listed as unexecuted with expected pass/fail).
