# Lean Multi-Agent Framework for OpenCode

**Version 1.5.0**

A drop-in `.opencode/` pack for OpenCode: one primary orchestrator, four specialized subagents, eight on-demand skills, and six commands. Native OpenCode agents, permissions, and configuration enforce the structure. Deterministic gates add stdlib-only Python validators and one small optional plugin (`coordinator-guard`) that validates subagent dispatches before they run and captures child replies on completion. The pack works without the plugin (the coordinator runs the same validators by hand). The plugin only removes the possibility of forgetting.

> **Use this repo as `.opencode/`.** Clone or copy this repository into your project as the `.opencode/` directory (not as a separate app folder). OpenCode discovers its config, agents, commands, skills, and plugins from there.

## Install

Install this repo **as your project's `.opencode/` directory**.

### Clone (standalone)

From the target project's root:

```sh
git clone git@github.com:d3bvstack/plain.git .opencode
```

### Copy (standalone)

Copy this folder's contents into a project's `.opencode/` directory:

```sh
cp -R . <your-project>/.opencode/   # this folder becomes <your-project>/.opencode
```

### Git submodule (track this repo)

From the target project's root, add this repository as the `.opencode/` directory:

```sh
git submodule add git@github.com:d3bvstack/plain.git .opencode
git submodule update --init --recursive
```

To pull upstream pack updates later:

```sh
git submodule update --remote --merge .opencode
git add .opencode && git commit -m "chore: update opencode pack"
```

After either install method, start OpenCode in that project. `coordinator` is the default agent, the shared invariants in `AGENTS.md` load every session, and `/verify` is available as a command. Configuration changes reload without a restart.

## Layout: file and codebase inventory

Paths below are pack-relative (POSIX separators), exhaustive (41 tracked files), and explicit. no globs. Two views of the same facts: a human table, then a machine-readable manifest (parse the fenced JSON between the `inventory:start`/`inventory:end` markers). If they ever disagree, the manifest is wrong and must be fixed in the same commit as the file change.

### Discovery rules (how OpenCode finds things after install)

| Pattern (installed under `.opencode/`) | ID derived from | Loaded by |
|---|---|---|
| `opencode.jsonc` |. (single config) | OpenCode at startup; sets `default_agent`, `instructions[]`, permissions |
| `AGENTS.md`, `protocol/envelopes.md` |. | OpenCode `instructions[]` in `opencode.jsonc`, every session |
| `agents/<id>.md` | filename stem = agent id (`coordinator`, `builder`, `explorer`, `verifier`) | OpenCode agent registry (`mode:` + `permissions:` in frontmatter) |
| `commands/<name>.md` | filename stem = command (`/verify`, …) | OpenCode slash commands (`$ARGUMENTS` = user args) |
| `skills/<domain>/<id>/SKILL.md` | leaf dir = skill id = frontmatter `name:` (must match, unique across domains) | `skill` tool, on demand, matched on frontmatter `description:` |
| `plugins/coordinator-guard/index.ts` | plugin `id: "coordinator.guard"` | OpenCode plugin auto-discovery (optional; pack works without it) |
| `ledger/templates/<rest>` |. | **Not** loaded by OpenCode: templates the coordinator copies verbatim to the project's `.agent/<rest>` (see `ledger/README.md`) |
| `ledger/schemas/<rest>`, `ledger/README.md` |. | **Not** loaded or installed: pack-only reference schemas and the ledger index; never copied into `.agent/` |

### Human inventory (grouped, every file)

| Path | Kind | ID / entrypoint | Purpose |
|---|---|---|---|
| `README.md` | doc |. | This file; not installed/loaded at runtime |
| `.gitignore` | config |. | Python cache ignores for the pack repo itself; not loaded at runtime |
| `opencode.jsonc` | config | `default_agent: coordinator` | Default agent, `instructions[]`, `tool_output` caps, `experimental.subagent_depth: 1`, global shell permissions |
| `AGENTS.md` | instructions |. | Shared invariants every agent loads: topology, scope, protected paths, gates, escalation, termination |
| `agents/coordinator.md` | agent | `coordinator` (`mode: primary`, no `steps` cap) | Only user-facing agent: clarify/plan/delegate/check/integrate; may spawn the 4 subagents, may `question` |
| `agents/builder.md` | agent | `builder` (`mode: subagent`, `steps: 60`) | Implements one scoped change in `TASK.rw` files; never spawns/asks/commits |
| `agents/explorer.md` | agent | `explorer` (`mode: subagent`, `steps: 25`) | Read-only codebase mapping; edits/shell denied |
| `agents/verifier.md` | agent | `verifier` (`mode: subagent`, `steps: 25`) | Read-only adversarial diff review vs criteria; edits denied |
| `agents/comment-sweeper.md` | agent | `comment-sweeper` (`mode: subagent`, `steps: 25`) | Read-only classified comment/suppression inventory vs the `comment-sweep` keep-list; edits denied, findings only |
| `commands/verify.md` | command | `/verify` (`agent: verifier`, `subagent: true`) | Runs `verifier` on current diff; optional criteria in `$ARGUMENTS` |
| `commands/simplify.md` | command | `/simplify` (inline) | Behavior-preserving simplification pass over current diff |
| `commands/stacked-commits.md` | command | `/stacked-commits` (inline) | Sequences uncommitted changes into stacked reviewable commits; never pushes |
| `commands/api-docs.md` | command | `/api-docs` (`subagent: false`, inline) | Docs + idiomatic-naming pass over current diff |
| `commands/no-comments.md` | command | `/no-comments` (inline coordinator workflow) | Sweep a scope with `comment-sweeper`, audit findings, land accepted deletions/reshapes via `builder` |
| `commands/grill.md` | command | `/grill` (inline coordinator workflow) | Frontier-round grilling interview; settled decisions persist to `.agent/design-tree.json` via `scripts/design-tree.py` |
| `skills/exploration/codebase-map/SKILL.md` | skill | id `codebase-map`, domain `exploration` | Compact, ref-exact codebase maps before planning |
| `skills/planning/contract-first/SKILL.md` | skill | id `contract-first`, domain `planning` | Freeze spec/contracts/scope/acceptance before implementation; consumes a confirmed design tree |
| `skills/planning/grilling/SKILL.md` | skill | id `grilling`, domain `planning` | Frontier-round design-tree interview; facts vs decisions, script-owned persistence, confirmation gate |
| `skills/planning/domain-modeling/SKILL.md` | skill | id `domain-modeling`, domain `planning` | Glossary discipline + ADR bar, mapped to `.agent/glossary.md` / `decisions.log`; companion to `grilling`, standalone outside it |
| `skills/planning/to-github-issues/SKILL.md` | skill | id `to-github-issues`, domain `planning` | Manual-only: turn settled planning docs into confirmed, scoped GitHub Issues via the GitHub MCP `issues` toolset |
| `skills/quality/adversarial-review/SKILL.md` | skill | id `adversarial-review`, domain `quality` | Tier 2 skeptical review checklist + severity calibration |
| `skills/quality/comment-sweep/SKILL.md` | skill | id `comment-sweep`, domain `quality` | Comment keep-list, suppression triage, constraint-encoding ladder, coordinator audit/builder-fix procedure |
| `skills/quality/maintainability/SKILL.md` | skill | id `maintainability`, domain `quality` | Diff hygiene / anti-overengineering rules |
| `skills/writing/unslop/SKILL.md` | skill | id `unslop`, domain `writing` | Cut AI tells from writing; stable rule IDs |
| `protocol/envelopes.md` | protocol | envelope types `TASK`/`RES`/`VER` | Key legend, pointer refs (`path#L`, `sym:`, `git:`, `spec:`, `ctr:`, `artifact:`, `log:`), caps, budgets |
| `protocol/envelopes.schema.json` | schema | JSON Schema draft 2020-12, `$id` `…/schemas/envelopes.schema.json` | Reference schema for the 3 envelopes; `scripts/validate-envelope.py` is the enforced gate |
| `ledger/README.md` | doc | pack-only index (not installed) | Map of ledger templates/schemas to installed `.agent/` paths, writers, validators; scaffold rule |
| `ledger/templates/spec.md` | ledger-template | installed `.agent/spec.md` (`spec:<id>@v<n>`) | Versioned spec; coordinator-only writer |
| `ledger/templates/contracts/README.md` | ledger-template | installed `.agent/contracts/README.md` (`ctr:<mod>@v<n>`) | Contract-module conventions; coordinator-only writer |
| `ledger/templates/decisions.log` | ledger-template | installed `.agent/decisions.log` (`adr:<n> \| …`) | Append-only ADR log; coordinator appends |
| `ledger/templates/tree.json` | ledger-template | installed `.agent/tree.json` (seed `root_id: root`, empty `nodes`) | Spine task DAG; plugin upserts, coordinator owns structure |
| `ledger/templates/design-tree.json` | ledger-template | installed `.agent/design-tree.json` (seed empty `nodes`) | Grilling decision tree; mutated only via `scripts/design-tree.py`, never hand-edited |
| `ledger/templates/glossary.md` | ledger-template | installed `.agent/glossary.md` | Canonical project terms (domain-modeling skill); coordinator-written, terms only |
| `ledger/templates/logs/.gitkeep` | ledger-template | installed `.agent/logs/` | Keeps the otherwise-empty log dir in git; receives `log:<task_id>` files |
| `ledger/schemas/tree.schema.json` | schema | JSON Schema draft 2020-12, `$id` `…/schemas/tree.schema.json` (pack-only, never installed) | Reference schema for `.agent/tree.json`; enforced by `scripts/validate-tree.py` |
| `ledger/schemas/design-tree.schema.json` | schema | JSON Schema draft 2020-12, `$id` `…/schemas/design-tree.schema.json` (pack-only, never installed) | Reference schema for `.agent/design-tree.json`; cross-node invariants enforced by `scripts/design-tree.py validate` |
| `scripts/validate-envelope.py` | script | `validate-envelope.py [file\|stdin]` to `OK <t> <id>`, exit 0/1 | Stdlib-only TASK/RES/VER validator; coordinator Tier 0 gate + plugin delegate |
| `scripts/validate-tree.py` | script | `validate-tree.py [path=.agent/tree.json]` to `OK <root_id> <n> nodes`, exit 0/1 | Stdlib-only `tree.json` validator: structure, deps/cycles, RUNNING-sibling `rw` disjointness |
| `scripts/check-diff.py` | script | `check-diff.py <TASK.json> [--base REF] [--allow GLOB]… [--allow-ledger]` to `OK …`, exit 0/1 | Stdlib-only diff-vs-`TASK` scope check: protected paths, `ro`, outside-`rw` |
| `scripts/design-tree.py` | script | `design-tree.py [--file PATH] init\|add\|frontier\|settle\|defer\|reopen\|confirm\|show\|validate` to `OK …`, exit 0/1 | Stdlib-only CLI owner of `.agent/design-tree.json`: atomic validated writes, frontier computation, settle ordering by construction |
| `plugins/coordinator-guard/index.ts` | plugin | id `coordinator.guard` (optional) | `execute.before`/`execute.after` hooks + session events: pre-dispatch validation, child binding, reply capture to `.artifacts/<id>.json`, `tree.json` upserts; unexpected errors fail open, validation failures fail closed |
| `tests/test_validators.py` | test | classes `EnvelopeTests`, `TreeTests`, `DesignTreeTests`, `CheckDiffTests`, `AgentPermissionTests` (21 tests) | Stdlib `unittest` for all 4 scripts plus subagent permission ordering: `python3 -m unittest discover -s tests` |

Runtime-generated (in the *host project*, never in this pack): `.agent/logs/<task_id>.log` (oversized checker/test output, ref `log:<task_id>`) and `.artifacts/<id>.json` (captured child envelopes, ref `artifact:<id>`).

### Machine-readable manifest

Field legend: `path` (pack-relative) · `kind` · `id` (agent/skill/command/plugin id, else `null`) · `installed_path` (where it lands in the host project; `null` = not loaded at runtime) · `required` (pack fails/misbehaves without it) · `consumers` (who loads/calls it) · `purpose` (one clause).

<!-- inventory:start -->
```json
{
  "pack": "lean-multi-agent",
  "version": "1.5.0",
  "installed_root": ".opencode",
  "ledger_root_in_host_project": ".agent",
  "generated_in_host_project_not_in_pack": [
    ".agent/logs/<task_id>.log",
    ".artifacts/<id>.json"
  ],
  "file_count": 53,
  "structure": {
    ".github": [
      ".github/workflows/ci.yml"
    ],
    "(root)": [
      ".gitignore",
      "AGENTS.md",
      "LICENSE",
      "README.md",
      "opencode.jsonc"
    ],
    "agents": [
      "agents/builder.md",
      "agents/comment-sweeper.md",
      "agents/coordinator.md",
      "agents/explorer.md",
      "agents/verifier.md"
    ],
    "commands": [
      "commands/api-docs.md",
      "commands/grill.md",
      "commands/no-comments.md",
      "commands/simplify.md",
      "commands/stacked-commits.md",
      "commands/verify.md"
    ],
    "ledger": [
      "ledger/README.md",
      "ledger/schemas/design-tree.schema.json",
      "ledger/schemas/tree.schema.json",
      "ledger/templates/contracts/README.md",
      "ledger/templates/decisions.log",
      "ledger/templates/design-tree.json",
      "ledger/templates/glossary.md",
      "ledger/templates/logs/.gitkeep",
      "ledger/templates/spec.md",
      "ledger/templates/tree.json"
    ],
    "plugins": [
      "plugins/coordinator-guard/index.ts"
    ],
    "protocol": [
      "protocol/envelopes.md",
      "protocol/envelopes.schema.json"
    ],
    "scripts": [
      "scripts/check-diff.py",
      "scripts/design-tree.py",
      "scripts/generate-pack-manifest.py",
      "scripts/validate-envelope.py",
      "scripts/validate-skill.py",
      "scripts/validate-tree.py"
    ],
    "skills": [
      "skills/authoring/agents-md/SKILL.md",
      "skills/authoring/agents-md/references/agents-md-template.md",
      "skills/authoring/pack-artifacts/SKILL.md",
      "skills/authoring/pack-artifacts/references/opencode-conventions.md",
      "skills/exploration/codebase-map/SKILL.md",
      "skills/planning/contract-first/SKILL.md",
      "skills/planning/domain-modeling/SKILL.md",
      "skills/planning/grilling/SKILL.md",
      "skills/planning/to-github-issues/SKILL.md",
      "skills/quality/adversarial-review/SKILL.md",
      "skills/quality/comment-sweep/SKILL.md",
      "skills/quality/maintainability/SKILL.md",
      "skills/writing/unslop/SKILL.md"
    ],
    "tests": [
      "tests/test_inventory.py",
      "tests/test_line_limits.py",
      "tests/test_root_docs.py",
      "tests/test_validators.py"
    ]
  },
  "files": [
    {
      "path": ".github/workflows/ci.yml",
      "kind": "config",
      "id": null,
      "installed_path": ".opencode/.github/workflows/ci.yml",
      "required": false,
      "consumers": [
        "github-actions"
      ],
      "purpose": "CI workflow guarding PRs and pushes to master (compile scripts, unit tests, skill validation, manifest check)"
    },
    {
      "path": ".gitignore",
      "kind": "config",
      "id": null,
      "installed_path": null,
      "required": false,
      "consumers": [
        "git"
      ],
      "purpose": "ignore Python caches in pack repo"
    },
    {
      "path": "AGENTS.md",
      "kind": "instructions",
      "id": null,
      "installed_path": ".opencode/AGENTS.md",
      "required": true,
      "consumers": [
        "opencode:instructions[]",
        "all agents"
      ],
      "purpose": "shared invariants loaded every session"
    },
    {
      "path": "LICENSE",
      "kind": "config",
      "id": null,
      "installed_path": null,
      "required": false,
      "consumers": [
        "humans"
      ],
      "purpose": "pack license (MIT)"
    },
    {
      "path": "README.md",
      "kind": "doc",
      "id": null,
      "installed_path": null,
      "required": false,
      "consumers": [
        "humans",
        "machines-reading-docs"
      ],
      "purpose": "pack documentation and inventory"
    },
    {
      "path": "agents/builder.md",
      "kind": "agent",
      "id": "builder",
      "mode": "subagent",
      "steps": 60,
      "installed_path": ".opencode/agents/builder.md",
      "required": true,
      "consumers": [
        "opencode",
        "coordinator:TASK(mode=write_isolated)"
      ],
      "purpose": "implements one scoped change; protected-path edits denied"
    },
    {
      "path": "agents/comment-sweeper.md",
      "kind": "agent",
      "id": "comment-sweeper",
      "mode": "subagent",
      "steps": 25,
      "installed_path": ".opencode/agents/comment-sweeper.md",
      "required": false,
      "consumers": [
        "opencode",
        "coordinator:TASK(mode=read_only,rw=[])"
      ],
      "purpose": "read-only classified comment/suppression inventory; report only, never edits"
    },
    {
      "path": "agents/coordinator.md",
      "kind": "agent",
      "id": "coordinator",
      "mode": "primary",
      "steps": null,
      "installed_path": ".opencode/agents/coordinator.md",
      "required": true,
      "consumers": [
        "opencode"
      ],
      "purpose": "only user-facing agent; spawns builder/explorer/verifier; may question user"
    },
    {
      "path": "agents/explorer.md",
      "kind": "agent",
      "id": "explorer",
      "mode": "subagent",
      "steps": 25,
      "installed_path": ".opencode/agents/explorer.md",
      "required": true,
      "consumers": [
        "opencode",
        "coordinator:TASK(mode=read_only)"
      ],
      "purpose": "read-only codebase mapping"
    },
    {
      "path": "agents/verifier.md",
      "kind": "agent",
      "id": "verifier",
      "mode": "subagent",
      "steps": 25,
      "installed_path": ".opencode/agents/verifier.md",
      "required": true,
      "consumers": [
        "opencode",
        "coordinator:TASK(mode=read_only,rw=[])"
      ],
      "purpose": "read-only adversarial review vs acceptance criteria"
    },
    {
      "path": "commands/api-docs.md",
      "kind": "command",
      "id": "/api-docs",
      "frontmatter": {
        "subagent": false
      },
      "installed_path": ".opencode/commands/api-docs.md",
      "required": false,
      "consumers": [
        "opencode"
      ],
      "purpose": "inline docs and idiomatic-naming pass over current diff"
    },
    {
      "path": "commands/grill.md",
      "kind": "command",
      "id": "/grill",
      "frontmatter": {},
      "installed_path": ".opencode/commands/grill.md",
      "required": false,
      "consumers": [
        "opencode",
        "coordinator"
      ],
      "purpose": "coordinator workflow: grilling interview in frontier rounds; decisions persist via scripts/design-tree.py"
    },
    {
      "path": "commands/no-comments.md",
      "kind": "command",
      "id": "/no-comments",
      "frontmatter": {},
      "installed_path": ".opencode/commands/no-comments.md",
      "required": false,
      "consumers": [
        "opencode"
      ],
      "purpose": "coordinator workflow: comment-sweeper sweep, audit, builder fixes for accepted findings"
    },
    {
      "path": "commands/simplify.md",
      "kind": "command",
      "id": "/simplify",
      "frontmatter": {},
      "installed_path": ".opencode/commands/simplify.md",
      "required": false,
      "consumers": [
        "opencode"
      ],
      "purpose": "inline behavior-preserving simplification of current diff"
    },
    {
      "path": "commands/stacked-commits.md",
      "kind": "command",
      "id": "/stacked-commits",
      "frontmatter": {},
      "installed_path": ".opencode/commands/stacked-commits.md",
      "required": false,
      "consumers": [
        "opencode"
      ],
      "purpose": "sequence uncommitted changes into stacked commits; never pushes"
    },
    {
      "path": "commands/verify.md",
      "kind": "command",
      "id": "/verify",
      "frontmatter": {
        "agent": "verifier",
        "subagent": true
      },
      "installed_path": ".opencode/commands/verify.md",
      "required": false,
      "consumers": [
        "opencode"
      ],
      "purpose": "run verifier subagent on current diff"
    },
    {
      "path": "ledger/README.md",
      "kind": "doc",
      "id": null,
      "installed_path": null,
      "required": false,
      "consumers": [
        "coordinator",
        "humans"
      ],
      "purpose": "ledger index: templates/schemas to installed .agent/ mapping, writers, validators, scaffold rule"
    },
    {
      "path": "ledger/schemas/design-tree.schema.json",
      "kind": "schema",
      "id": null,
      "installed_path": ".opencode/ledger/schemas/design-tree.schema.json",
      "required": false,
      "consumers": [
        "coordinator",
        "scripts/design-tree.py"
      ],
      "purpose": "pack-only reference JSON Schema (draft 2020-12) for .agent/design-tree.json; never copied to .agent/"
    },
    {
      "path": "ledger/schemas/tree.schema.json",
      "kind": "schema",
      "id": null,
      "installed_path": ".opencode/ledger/schemas/tree.schema.json",
      "required": false,
      "consumers": [
        "coordinator",
        "scripts/validate-tree.py"
      ],
      "purpose": "pack-only reference JSON Schema (draft 2020-12) for .agent/tree.json; never copied to .agent/"
    },
    {
      "path": "ledger/templates/contracts/README.md",
      "kind": "ledger-template",
      "id": null,
      "installed_path": ".agent/contracts/README.md",
      "required": false,
      "consumers": [
        "coordinator"
      ],
      "purpose": "contract module conventions ctr:<mod>@v<n>; coordinator-only writer"
    },
    {
      "path": "ledger/templates/decisions.log",
      "kind": "ledger-template",
      "id": null,
      "installed_path": ".agent/decisions.log",
      "required": false,
      "consumers": [
        "coordinator"
      ],
      "purpose": "seed for append-only ADR log adr:<n>|decision|reason|affected_paths"
    },
    {
      "path": "ledger/templates/design-tree.json",
      "kind": "ledger-template",
      "id": null,
      "installed_path": ".agent/design-tree.json",
      "required": false,
      "consumers": [
        "coordinator",
        "scripts/design-tree.py"
      ],
      "purpose": "seed for grilling decision tree design:<id>(/<node>); mutated only via scripts/design-tree.py"
    },
    {
      "path": "ledger/templates/glossary.md",
      "kind": "ledger-template",
      "id": null,
      "installed_path": ".agent/glossary.md",
      "required": false,
      "consumers": [
        "coordinator"
      ],
      "purpose": "seed for canonical project glossary; coordinator-only writer"
    },
    {
      "path": "ledger/templates/logs/.gitkeep",
      "kind": "ledger-template",
      "id": null,
      "installed_path": ".agent/logs/.gitkeep",
      "required": false,
      "consumers": [
        "git"
      ],
      "purpose": "keep .agent/logs/ directory in git"
    },
    {
      "path": "ledger/templates/spec.md",
      "kind": "ledger-template",
      "id": null,
      "installed_path": ".agent/spec.md",
      "required": false,
      "consumers": [
        "coordinator"
      ],
      "purpose": "seed for versioned spec spec:<id>@v<n>; coordinator-only writer"
    },
    {
      "path": "ledger/templates/tree.json",
      "kind": "ledger-template",
      "id": null,
      "installed_path": ".agent/tree.json",
      "required": false,
      "consumers": [
        "coordinator",
        "plugins/coordinator-guard"
      ],
      "purpose": "seed Spine task DAG (root_id=root, nodes={}); validated by scripts/validate-tree.py"
    },
    {
      "path": "opencode.jsonc",
      "kind": "config",
      "id": null,
      "installed_path": ".opencode/opencode.jsonc",
      "required": true,
      "consumers": [
        "opencode"
      ],
      "purpose": "default_agent=coordinator; instructions; tool_output caps; subagent_depth=1; global shell permissions"
    },
    {
      "path": "plugins/coordinator-guard/index.ts",
      "kind": "plugin",
      "id": "coordinator.guard",
      "installed_path": ".opencode/plugins/coordinator-guard/index.ts",
      "required": false,
      "consumers": [
        "opencode"
      ],
      "purpose": "optional pre-dispatch gate (execute.before), child binding (execute.after), reply capture to .artifacts/, tree.json upserts; delegates shape checks to scripts/validate-envelope.py"
    },
    {
      "path": "protocol/envelopes.md",
      "kind": "protocol",
      "id": null,
      "installed_path": ".opencode/protocol/envelopes.md",
      "required": true,
      "consumers": [
        "opencode:instructions[]",
        "all agents",
        "scripts/validate-envelope.py"
      ],
      "purpose": "TASK/RES/VER key legend, pointer refs, caps, budgets"
    },
    {
      "path": "protocol/envelopes.schema.json",
      "kind": "schema",
      "id": null,
      "installed_path": ".opencode/protocol/envelopes.schema.json",
      "required": false,
      "consumers": [
        "humans",
        "machines"
      ],
      "purpose": "reference JSON Schema (draft 2020-12) for TASK/RES/VER; validator script is enforced gate"
    },
    {
      "path": "scripts/check-diff.py",
      "kind": "script",
      "id": null,
      "invocation": "python3 scripts/check-diff.py <TASK.json> [--base REF] [--allow GLOB]... [--allow-ledger]",
      "installed_path": ".opencode/scripts/check-diff.py",
      "required": false,
      "consumers": [
        "coordinator"
      ],
      "purpose": "stdlib-only diff-vs-TASK scope check (protected paths, ro, outside rw); exit 0/1"
    },
    {
      "path": "scripts/design-tree.py",
      "kind": "script",
      "id": null,
      "invocation": "python3 scripts/design-tree.py [--file PATH] init|add|frontier|settle|defer|reopen|confirm|show|validate",
      "installed_path": ".opencode/scripts/design-tree.py",
      "required": false,
      "consumers": [
        "coordinator",
        "commands/grill.md",
        "skill:grilling"
      ],
      "purpose": "CLI owner of .agent/design-tree.json: atomic validated writes, frontier computation, settle ordering by construction; exit 0/1"
    },
    {
      "path": "scripts/generate-pack-manifest.py",
      "kind": "script",
      "id": null,
      "installed_path": ".opencode/scripts/generate-pack-manifest.py",
      "required": false,
      "consumers": [
        "coordinator",
        "developers",
        "tests/test_inventory.py"
      ],
      "purpose": "regenerates README/AGENTS inventory sections (file count + structure); preserves existing per-file definitions and adds TODO stubs for new files",
      "invocation": "python3 scripts/generate-pack-manifest.py [--check]"
    },
    {
      "path": "scripts/validate-envelope.py",
      "kind": "script",
      "id": null,
      "invocation": "python3 scripts/validate-envelope.py [file|stdin]",
      "installed_path": ".opencode/scripts/validate-envelope.py",
      "required": true,
      "consumers": [
        "coordinator",
        "plugins/coordinator-guard"
      ],
      "purpose": "stdlib-only TASK/RES/VER validator; exit 0 OK / 1 violations"
    },
    {
      "path": "scripts/validate-skill.py",
      "kind": "script",
      "id": null,
      "installed_path": ".opencode/scripts/validate-skill.py",
      "required": false,
      "consumers": [
        "coordinator",
        "developers",
        "skill:pack-artifacts"
      ],
      "purpose": "stdlib-only skill validator (frontmatter name/description, name=dir, Use-when trigger, refs depth, local links); exit 0/1",
      "invocation": "python3 scripts/validate-skill.py <skill-dir-or-SKILL.md> [...]"
    },
    {
      "path": "scripts/validate-tree.py",
      "kind": "script",
      "id": null,
      "invocation": "python3 scripts/validate-tree.py [path=.agent/tree.json]",
      "installed_path": ".opencode/scripts/validate-tree.py",
      "required": false,
      "consumers": [
        "coordinator"
      ],
      "purpose": "stdlib-only tree.json validator: structure, deps/cycles, RUNNING rw disjointness; exit 0/1"
    },
    {
      "path": "skills/authoring/agents-md/SKILL.md",
      "kind": "skill",
      "id": "agents-md",
      "installed_path": ".opencode/skills/authoring/agents-md/SKILL.md",
      "required": false,
      "consumers": [
        "skill:agents-md"
      ],
      "purpose": "Create or audit project AGENTS.md instructions (SSOT, concrete rules, critical-change checks)",
      "domain": "authoring"
    },
    {
      "path": "skills/authoring/agents-md/references/agents-md-template.md",
      "kind": "skill-asset",
      "id": null,
      "installed_path": ".opencode/skills/authoring/agents-md/references/agents-md-template.md",
      "required": false,
      "consumers": [
        "skill:agents-md"
      ],
      "purpose": "Base AGENTS.md template and critical-change check pattern for project instruction files"
    },
    {
      "path": "skills/authoring/pack-artifacts/SKILL.md",
      "kind": "skill",
      "id": "pack-artifacts",
      "installed_path": ".opencode/skills/authoring/pack-artifacts/SKILL.md",
      "required": false,
      "consumers": [
        "skill:pack-artifacts"
      ],
      "purpose": "Create or revise OpenCode pack artifacts (agents, skills, commands, plugins, validators) with deterministic enforcement",
      "domain": "authoring"
    },
    {
      "path": "skills/authoring/pack-artifacts/references/opencode-conventions.md",
      "kind": "skill-asset",
      "id": null,
      "installed_path": ".opencode/skills/authoring/pack-artifacts/references/opencode-conventions.md",
      "required": false,
      "consumers": [
        "skill:pack-artifacts"
      ],
      "purpose": "OpenCode agent/command/skill format and subagent wiring checklist for this pack"
    },
    {
      "path": "skills/exploration/codebase-map/SKILL.md",
      "kind": "skill",
      "id": "codebase-map",
      "domain": "exploration",
      "installed_path": ".opencode/skills/exploration/codebase-map/SKILL.md",
      "required": false,
      "consumers": [
        "skill:codebase-map"
      ],
      "purpose": "produce compact ref-exact codebase maps"
    },
    {
      "path": "skills/planning/contract-first/SKILL.md",
      "kind": "skill",
      "id": "contract-first",
      "domain": "planning",
      "installed_path": ".opencode/skills/planning/contract-first/SKILL.md",
      "required": false,
      "consumers": [
        "skill:contract-first"
      ],
      "purpose": "freeze spec/contracts/scope/acceptance before implementation; consumes a confirmed design tree"
    },
    {
      "path": "skills/planning/domain-modeling/SKILL.md",
      "kind": "skill",
      "id": "domain-modeling",
      "domain": "planning",
      "installed_path": ".opencode/skills/planning/domain-modeling/SKILL.md",
      "required": false,
      "consumers": [
        "skill:domain-modeling",
        "skill:grilling",
        "coordinator"
      ],
      "purpose": "glossary discipline and ADR bar mapped to .agent/glossary.md and .agent/decisions.log"
    },
    {
      "path": "skills/planning/grilling/SKILL.md",
      "kind": "skill",
      "id": "grilling",
      "domain": "planning",
      "installed_path": ".opencode/skills/planning/grilling/SKILL.md",
      "required": false,
      "consumers": [
        "skill:grilling",
        "coordinator",
        "commands/grill.md"
      ],
      "purpose": "frontier-round design-tree interview with script-owned persistence and confirmation gate"
    },
    {
      "path": "skills/planning/to-github-issues/SKILL.md",
      "kind": "skill",
      "id": "to-github-issues",
      "domain": "planning",
      "installed_path": ".opencode/skills/planning/to-github-issues/SKILL.md",
      "required": false,
      "consumers": [
        "coordinator"
      ],
      "purpose": "Manual-only (@to-github-issues): turn settled planning docs into confirmed, scoped GitHub Issues via the GitHub MCP issues toolset"
    },
    {
      "path": "skills/quality/adversarial-review/SKILL.md",
      "kind": "skill",
      "id": "adversarial-review",
      "domain": "quality",
      "installed_path": ".opencode/skills/quality/adversarial-review/SKILL.md",
      "required": false,
      "consumers": [
        "skill:adversarial-review",
        "verifier"
      ],
      "purpose": "Tier 2 skeptical review checklist and severity calibration"
    },
    {
      "path": "skills/quality/comment-sweep/SKILL.md",
      "kind": "skill",
      "id": "comment-sweep",
      "domain": "quality",
      "installed_path": ".opencode/skills/quality/comment-sweep/SKILL.md",
      "required": false,
      "consumers": [
        "skill:comment-sweep",
        "comment-sweeper",
        "coordinator",
        "builder"
      ],
      "purpose": "comment keep-list, suppression triage, encoding ladder, audit/fix procedure"
    },
    {
      "path": "skills/quality/maintainability/SKILL.md",
      "kind": "skill",
      "id": "maintainability",
      "domain": "quality",
      "installed_path": ".opencode/skills/quality/maintainability/SKILL.md",
      "required": false,
      "consumers": [
        "skill:maintainability",
        "builder",
        "verifier"
      ],
      "purpose": "diff hygiene and anti-overengineering rules"
    },
    {
      "path": "skills/writing/unslop/SKILL.md",
      "kind": "skill",
      "id": "unslop",
      "domain": "writing",
      "installed_path": ".opencode/skills/writing/unslop/SKILL.md",
      "required": false,
      "consumers": [
        "skill:unslop"
      ],
      "purpose": "cut AI tells from writing; stable rule IDs"
    },
    {
      "path": "tests/test_inventory.py",
      "kind": "test",
      "id": null,
      "installed_path": null,
      "required": false,
      "consumers": [
        "developers"
      ],
      "purpose": "fails when README/AGENTS inventory sections drift from pack files; directs regeneration via generate-pack-manifest.py",
      "invocation": "python3 -m unittest tests.test_inventory"
    },
    {
      "path": "tests/test_line_limits.py",
      "kind": "test",
      "id": null,
      "installed_path": null,
      "required": false,
      "consumers": [
        "developers"
      ],
      "purpose": "fails when AGENTS.md or any skills/**/SKILL.md exceeds 200 lines",
      "invocation": "python3 -m unittest tests.test_line_limits"
    },
    {
      "path": "tests/test_root_docs.py",
      "kind": "test",
      "id": null,
      "installed_path": null,
      "required": false,
      "consumers": [
        "TODO: define consumers"
      ],
      "purpose": "TODO: define purpose"
    },
    {
      "path": "tests/test_validators.py",
      "kind": "test",
      "id": null,
      "invocation": "python3 -m unittest discover -s tests",
      "installed_path": null,
      "required": false,
      "consumers": [
        "developers"
      ],
      "purpose": "21 stdlib unittest tests: EnvelopeTests, TreeTests, DesignTreeTests, CheckDiffTests, AgentPermissionTests"
    }
  ]
}
```
<!-- inventory:end -->

Consistency check (manifest section matches pack files on disk). Run from pack root:

```sh
python3 scripts/generate-pack-manifest.py --check
```

If it fails (files added/removed/renamed), regenerate and then fill any new `TODO` definition fields:

```sh
python3 scripts/generate-pack-manifest.py
```

## Agents

| Agent id | File | Mode | `steps` | Responsibility | May spawn | May ask user | May edit |
|---|---|---|---|---|---|---|---|
| `coordinator` | `agents/coordinator.md` | `primary` | (unbounded) | Clarifies requirements, plans, delegates, runs checks, integrates results, reports to the user | `builder`, `explorer`, `verifier`, `comment-sweeper` only | Yes (`question` tool) | Yes |
| `builder` | `agents/builder.md` | `subagent` | 60 | Implements one scoped change in explicitly listed files | No | No | Yes, except protected paths |
| `explorer` | `agents/explorer.md` | `subagent` | 25 | Maps unfamiliar code, traces callers and dependencies, inventories invariants | No | No | No |
| `verifier` | `agents/verifier.md` | `subagent` | 25 | Adversarially reviews a diff against stated acceptance criteria in fresh context | No | No | No |
| `comment-sweeper` | `agents/comment-sweeper.md` | `subagent` | 25 | Classifies every comment/suppression in a pinned scope against the `comment-sweep` keep-list; reports only | No | No | No |

Subagents receive self-contained `TASK` envelopes and reply with single `RES`/`VER` envelopes (see Protocol). The `verifier` receives criteria, scope, and check results only, never the builder's reasoning. The `comment-sweeper` likewise returns findings only (TSV inventory in `RES.data`); the coordinator audits them and `builder` lands accepted fixes, so the finder never marks its own homework. Each subagent also carries a `steps` ceiling in its frontmatter (builder 60, explorer/verifier/comment-sweeper 25). the hard turn limit behind the protocol's `bud.turns`.

## Skills

Skills load on demand through the `skill` tool; OpenCode advertises each skill by its `description`. They are organized in a two-level hierarchy (domain directory, then skill directory: `skills/<domain>/<skill-id>/SKILL.md`) so the library can grow by domain without flattening trigger semantics. Note the skill **ID is the leaf directory name** (`skills/quality/adversarial-review/` to `adversarial-review`); keep leaf names unique across domains. Each skill's frontmatter stays minimal (`name` + a short `description` beginning "Use when …", which carries the trigger phrasing OpenCode shows the model).

| Skill ID (leaf dir = frontmatter `name:`) | File | Use when (frontmatter `description:` trigger) |
|---|---|---|
| `codebase-map` | `skills/exploration/codebase-map/SKILL.md` | Mapping unfamiliar code, tracing callers, or summarizing architecture and invariants before planning |
| `contract-first` | `skills/planning/contract-first/SKILL.md` | Decomposing multi-file or multi-module work, defining shared interfaces, or deciding inline execution or spawning a subagent; consumes a confirmed design tree when one exists |
| `grilling` | `skills/planning/grilling/SKILL.md` | Stress-testing a plan/design/idea ("grill me"), or settling a tree of dependent decisions round by round before planning |
| `domain-modeling` | `skills/planning/domain-modeling/SKILL.md` | Resolving/challenging project terms, sharpening fuzzy language, or judging whether a decision earns an ADR entry |
| `to-github-issues` | `skills/planning/to-github-issues/SKILL.md` | Manual only (`@to-github-issues`): turn settled planning docs into confirmed, scoped GitHub Issues through the GitHub MCP `issues` toolset |
| `comment-sweep` | `skills/quality/comment-sweep/SKILL.md` | Auditing/deleting comments, TODOs, and suppressions; judging keep-list exceptions or encoding a comment-stated constraint |
| `adversarial-review` | `skills/quality/adversarial-review/SKILL.md` | Verifying a diff against acceptance criteria, or running a Tier 2 review |
| `maintainability` | `skills/quality/maintainability/SKILL.md` | Writing non-trivial code, refactoring, or auditing diff hygiene |
| `pack-artifacts` | `skills/authoring/pack-artifacts/SKILL.md` | Creating or revising OpenCode pack artifacts in this repo (agents, skills, commands, plugins, validators, wiring) |
| `agents-md` | `skills/authoring/agents-md/SKILL.md` | Creating or auditing a project's AGENTS.md instructions (SSOT, concrete rules, critical-change checks) |
| `unslop` | `skills/writing/unslop/SKILL.md` | Cutting AI tells from any writing |

## Commands

| Command | File | Frontmatter | Effect |
|---|---|---|---|
| `/verify [criteria]` | `commands/verify.md` | `agent: verifier`, `subagent: true` | Runs the `verifier` subagent against the current diff (`git status` + `git diff --stat HEAD` are included in the prompt). Pass acceptance criteria as arguments, or omit them to have the verifier infer criteria from the surrounding code and tests. |
| `/simplify [scope]` | `commands/simplify.md` | (`description:` only) | Inline pass over the current diff applying safe simplifications (net less code, behavior preserved): removes overdefensive validation, one-use helpers, over-generalized functions, and redundant tests; runs checks and reports the net change, or reports that there is nothing worth simplifying. |
| `/stacked-commits [instructions]` | `commands/stacked-commits.md` | (`description:` only) | Sequences the uncommitted change set into stacked, individually reviewable commits (neither trivial nor mega), each left building and passing its relevant checks. Reports clean trees instead of rewriting history. Does not push. |
| `/api-docs [scope]` | `commands/api-docs.md` | `subagent: false` | Inline documentation pass over the diff in public-documentation quality (plain, readable, no em dashes or jargon), plus idiomatic naming for new or changed identifiers in whatever language the diff touches. Runs formatting and checks for touched modules. |
| `/no-comments [scope]` | `commands/no-comments.md` | (inline; coordinator spawns `comment-sweeper`) | Comment sweep over a pinned scope or the base-branch diff: `comment-sweeper` classifies every comment/suppression, the coordinator audits (incl. a grep cross-check for missed suppressions, one rerun max), and `builder` lands accepted deletions and `MUST_KILL` reshapes. Comment-stated constraints are offered as encodings (type/test/lint/CI) for user approval before encoding and deletion. |
| `/grill [topic]` | `commands/grill.md` | (inline; coordinator runs the interview) | Grilling session over `$ARGUMENTS`: frontier rounds with recommendations, facts resolved via `explorer`, every answer settled into `.agent/design-tree.json` through `scripts/design-tree.py`; resumes an unconfirmed tree instead of restarting. |

## Configuration

`opencode.jsonc` sets:

- `default_agent: "coordinator"`. Sets the primary agent for new sessions.
- `instructions: [".opencode/AGENTS.md", ".opencode/protocol/envelopes.md"]`. Loads the shared invariants and the envelope key legend (the static prefix) every session.
- `tool_output: {max_lines: 2000, max_bytes: 8192}`. Sets the inline tool-output ceiling. Larger output is persisted to `.agent/logs/<task_id>.log` and referenced with a digest.
- `experimental.subagent_depth: 1`. Prevents subagents from spawning further subagents.
- Global shell permissions: `ask` by default, `allow` for `git status` / `git diff` / `git log`, `deny` for `git push`

Models are unset by default; subagents inherit the session model. Bind a model per agent in that agent's frontmatter (`model: provider/model#variant`) or under `agents.<id>.model` in `opencode.jsonc`. see the commented example in `opencode.jsonc`.

## Protocol

Coordinator↔subagent traffic is machine-first (`protocol/envelopes.md`):

- **Two-phase generation**. Subagents reason freely in thinking tokens, then emit exactly one JSON envelope as the final message, with no surrounding prose.
- **Envelopes**. `TASK` (dispatch: objective, refs, `rw`/`ro` scope, skills, acceptance commands, verify mode, budget), `RES` (result: status, changed files, check receipt, capped notes, optional TSV `data`, blocker), and `VER` (verdict plus a typed defect list). Full field definitions: `protocol/envelopes.schema.json`.
- **Pointer-first payloads**. `path#L40-L95`, `sym:Symbol.method`, `git:<base>..<head>`, `spec:<id>@v<n>`, `ctr:<mod>@v<n>`, `artifact:<id>`, `log:<id>` instead of inline code or logs. Oversized output goes to `.artifacts/` files and is referenced.
- **Validation gate**. The `coordinator-guard` plugin validates each dispatch before the subagent runs and each reply on completion (captured verbatim to `.artifacts/<id>.json`). The coordinator independently re-runs `python3 .opencode/scripts/validate-envelope.py` at Tier 0 as defense in depth. An invalid envelope is reprompted once, and a second failure is treated as `FAIL`. A claimed `PASS` is never accepted with failing checks, including a partial `"passed/total"` test string. The validator enforces strict per-type key allowlists, `d == 1`, and `bud.turns` below the target's `steps` ceiling.
- **Budgets**. `bud: {tok, turns, s}` is advisory except for turns, which must stay below the per-agent `steps` ceilings (builder 60, explorer/verifier/comment-sweeper 25). A subagent that hits its ceiling incomplete replies `st: "BUDGET"`.

Enforcement is deliberately tiered: hard boundaries (who may edit/run/spawn/ask) are OpenCode permission rules; envelope shape is gated by the validator script (enforced pre-dispatch by the plugin when installed, otherwise by the coordinator); per-task `rw`/`ro` diff scope is checked deterministically at Tier 0 by `scripts/check-diff.py`; the tok/time budgets remain prompt-level obligations.

## Shared state (`.agent/` ledger) and context compilation

Persistent, git-grounded state lives in the **project's** `.agent/` directory. The coordinator scaffolds it from this pack's `ledger/templates/` contents when a task is multi-step. The coordinator copies the contents verbatim. `ledger/schemas/` and `ledger/README.md` stay in the pack. See `ledger/README.md` for the index. Single-step tasks need no ledger:

| Path | Contents | Writers |
|---|---|---|
| `.agent/spec.md` | Versioned specification (`spec:<id>@v<n>` sections). Single source of truth. | Coordinator only (permission-denied to `builder`) |
| `.agent/contracts/` | Shared types/schemas/interfaces (`ctr:<mod>@v<n>`) | Coordinator only |
| `.agent/decisions.log` | Append-only ADRs: `adr:<n> \| decision \| reason \| affected_paths` | Coordinator appends |
| `.agent/tree.json` | Task DAG: per-node status, deps, `rw`/`ro`, refs, check receipt, verdict, log ref (schema: `ledger/schemas/tree.schema.json`) | Plugin upserts dispatched-task nodes when present; coordinator owns root/structural edits; validate with `scripts/validate-tree.py` |
| `.agent/design-tree.json` | Grilling decision tree: per-node decision/fact kind, question, recommendation, parent, `needs`, status, answer/rationale, refs (schema: `ledger/schemas/design-tree.schema.json`); ref `design:<id>/<node>` | Coordinator only, through `scripts/design-tree.py` only (`init`/`add`/`frontier`/`settle`/`defer`/`reopen`/`confirm`). Validate with `scripts/design-tree.py validate`. |
| `.agent/glossary.md` | Canonical project terms (what each term *is*, plus `_Avoid_` synonyms); no implementation detail | Coordinator only (domain-modeling skill); updated inline as terms settle |
| `.agent/logs/<task_id>.log` | Full checker/test output beyond the inline threshold | Producing agent (builder may write its own log) |

**Just-in-time context compilation:** every dispatch carries only the static loaded prefix (AGENTS.md invariants + protocol legend, via `instructions`) to the active `TASK` envelope pinned to current spec/contract versions and unfinished scope (from `git status` + `RUNNING` tree nodes) to nothing else. Completed sibling transcripts and raw failing output are never injected; oversized output is persisted to `.agent/logs/` and referenced as `log:<task_id>` with a tail/error digest. When a child reaches a terminal state, the coordinator retains only its tree node summary, receipt, and verdict.

## Tool access

Agents see only OpenCode's core deterministic tools: `read`/`edit`/`write`/`grep`/`glob` (filesystem), `shell` (including `git worktree` for the coordinator), `skill`, `subagent`, `question`, and web fetch/search. Permission rules gate these tools per agent. The pack defines **no MCP servers**, so nothing beyond the core set is exposed by default. If a project adds MCP servers of its own, keep the set lean the same way: subagents here deny `*` first and then allow core actions only. This also denies the `execute` (Code Mode) action and every MCP tool action (`<server>_<tool>`) whatever servers the host project enables. The deny-all matters beyond leanness: in OpenCode V2 an `execute` deny by itself lists Code Mode's tools directly as top-level tools, and some providers reject the whole request when any listed tool schema is recursive (`Recursive JSON schemas are not currently supported`). An `execute` deny without the preceding `*` deny can make every subagent dispatch fail on those providers. To give a subagent a specific MCP/plugin tool, add an explicit `allow` for its `<server>_<tool>` action after the deny-all in that agent's frontmatter.

## Workflow and quality gates

The `coordinator` runs every task through seven phases: **Clarify, Explore, Plan, Execute, Check, Verify, Integrate**. Small, single-module tasks follow the fast path: clarify, brief direct exploration, inline execution, Tier 0 checks, report, with no subagents spawned.

Spawning a subagent requires at least one predicate: `context_isolation`, `parallel_disjoint_writes`, `subsystem_decomposition`, or `adversarial_independence`. Parallel builders must have strictly disjoint file sets, including lockfiles, generated files, and shared barrels; overlapping work is serialized. All subagents work in the main checkout, and the coordinator integrates the resulting diff.

| Gate | When | What runs |
|---|---|---|
| Tier 0 | Every task | Build, typecheck, lint, scoped tests, reply re-validation (`validate-envelope.py`), and diff-scope check (`check-diff.py`: protected paths + `rw`/`ro`). via `shell`, before any success claim or Tier 2 dispatch |
| Tier 1 | At integration | Broader/integration tests, dead-code and dependency sanity checks on the combined diff |
| Tier 2 | Conditionally | The `verifier` subagent, when a public API or contract changes, security/auth/concurrency/migration code is touched, the diff exceeds ~250 net LOC, the deliverable is subjective UI/UX, ≥2 repair retries were needed, or the task is final root acceptance |

Every task terminates in one of `PASS`, `FAIL`, `ESCALATE`, or `BUDGET`. Identical failures are retried at most twice before escalating with the failure output. The coordinator escalates to the user through the `question` tool for ambiguous or conflicting requirements, missing credentials, destructive or irreversible operations, unspecified security posture, and deploy/publish requests.

## Permissions and protected paths

Boundaries are enforced by OpenCode permission rules in each agent's frontmatter, appended after the global rules in `opencode.jsonc`:

- `explorer`: edits and shell denied entirely
- `verifier`/`comment-sweeper`: edits denied; shell denied except read-only `git diff`, `git status`, `git log`, and `git show`
- every subagent: all actions denied (`*`) first, then core actions allowed (`read`, `external_directory`, `glob`, `grep`, `skill`, `webfetch`, `websearch`, plus `edit`/`shell` for `builder` and shell for `verifier`. later, narrower denies still win), so MCP/plugin tools and Code Mode (`execute`) never reach a subagent's tool payload
- `builder`: subagents and user questions denied; edits to `.opencode/**`, `specs/**`, and the `.agent/` ledger files denied; `git push`, `git commit`, `git merge`, `git reset --hard`, `git checkout`, `git restore`, and `git worktree` denied
- `explorer`/`verifier`/`comment-sweeper`: edits and (except the read-only git commands for `verifier`/`comment-sweeper`) shell denied as well
- `coordinator`: subagents denied except `builder`, `explorer`, `verifier`, and `comment-sweeper`; shell asks before running anything other than the routine git inspection commands above (approved command prefixes are saved per project)

Add project-specific locked paths (for example, acceptance-test directories) to the `builder` edit-deny rules and to the coordinator's protected-path diff check in `agents/coordinator.md`.

## Customization

- **Models:** set `model` per agent in frontmatter or `opencode.jsonc`, as shown in the commented example there.
- **Protected paths:** extend the `builder` permission rules in `agents/builder.md`.
- **Tier 2 triggers:** edit the gate list in `AGENTS.md` and `agents/coordinator.md`.
- **Skills:** add `skills/<domain>/<skill-id>/SKILL.md` (leaf names must be unique. The leaf is the skill ID) with `name` and a short "Use when …" `description` frontmatter; OpenCode discovers them automatically. Split a domain when it grows past roughly ten skills.
- **Ledger templates/schemas.** Edit `ledger/templates/` files and the pack-only reference schemas in `ledger/schemas/`. The coordinator copies template files verbatim into a project's `.agent/` on first use. Installed `.agent/` paths are a stable contract. Do not rename them. Keep the map in `ledger/README.md` current.
- **Commands:** add Markdown prompt templates under `commands/`; each file becomes a `/command`.
