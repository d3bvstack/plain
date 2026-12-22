# Lean Multi-Agent Framework for OpenCode

**Version 1.3.0**

A drop-in `.opencode/` pack for OpenCode: one primary orchestrator, four specialized subagents, six on-demand skills, and five commands. Native OpenCode agents, permissions, and configuration enforce the structure. Deterministic gates add stdlib-only Python validators and one small optional plugin (`coordinator-guard`) that validates subagent dispatches before they run and captures child replies on completion. The pack works without the plugin (the coordinator runs the same validators by hand). The plugin only removes the possibility of forgetting.

## Install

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

Paths below are pack-relative (POSIX separators), exhaustive (33 tracked files), and explicit. no globs. Two views of the same facts: a human table, then a machine-readable manifest (parse the fenced JSON between the `inventory:start`/`inventory:end` markers). If they ever disagree, the manifest is wrong and must be fixed in the same commit as the file change.

### Discovery rules (how OpenCode finds things after install)

| Pattern (installed under `.opencode/`) | ID derived from | Loaded by |
|---|---|---|
| `opencode.jsonc` |. (single config) | OpenCode at startup; sets `default_agent`, `instructions[]`, permissions |
| `AGENTS.md`, `protocol/envelopes.md` |. | OpenCode `instructions[]` in `opencode.jsonc`, every session |
| `agents/<id>.md` | filename stem = agent id (`coordinator`, `builder`, `explorer`, `verifier`) | OpenCode agent registry (`mode:` + `permissions:` in frontmatter) |
| `commands/<name>.md` | filename stem = command (`/verify`, …) | OpenCode slash commands (`$ARGUMENTS` = user args) |
| `skills/<domain>/<id>/SKILL.md` | leaf dir = skill id = frontmatter `name:` (must match, unique across domains) | `skill` tool, on demand, matched on frontmatter `description:` |
| `plugins/coordinator-guard/index.ts` | plugin `id: "coordinator.guard"` | OpenCode plugin auto-discovery (optional; pack works without it) |
| `ledger/<rest>` |. | **Not** loaded by OpenCode: templates the coordinator copies to the project's `.agent/<rest>` |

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
| `skills/exploration/codebase-map/SKILL.md` | skill | id `codebase-map`, domain `exploration` | Compact, ref-exact codebase maps before planning |
| `skills/planning/contract-first/SKILL.md` | skill | id `contract-first`, domain `planning` | Freeze spec/contracts/scope/acceptance before implementation |
| `skills/quality/adversarial-review/SKILL.md` | skill | id `adversarial-review`, domain `quality` | Tier 2 skeptical review checklist + severity calibration |
| `skills/quality/comment-sweep/SKILL.md` | skill | id `comment-sweep`, domain `quality` | Comment keep-list, suppression triage, constraint-encoding ladder, coordinator audit/builder-fix procedure |
| `skills/quality/maintainability/SKILL.md` | skill | id `maintainability`, domain `quality` | Diff hygiene / anti-overengineering rules |
| `skills/writing/unslop/SKILL.md` | skill | id `unslop`, domain `writing` | Cut AI tells from writing; stable rule IDs |
| `protocol/envelopes.md` | protocol | envelope types `TASK`/`RES`/`VER` | Key legend, pointer refs (`path#L`, `sym:`, `git:`, `spec:`, `ctr:`, `artifact:`, `log:`), caps, budgets |
| `protocol/envelopes.schema.json` | schema | JSON Schema draft 2020-12, `$id` `…/schemas/envelopes.schema.json` | Reference schema for the 3 envelopes; `scripts/validate-envelope.py` is the enforced gate |
| `ledger/spec.md` | ledger-template | installed `.agent/spec.md` (`spec:<id>@v<n>`) | Versioned spec; coordinator-only writer |
| `ledger/contracts/README.md` | ledger-template | installed `.agent/contracts/README.md` (`ctr:<mod>@v<n>`) | Contract-module conventions; coordinator-only writer |
| `ledger/decisions.log` | ledger-template | installed `.agent/decisions.log` (`adr:<n> \| …`) | Append-only ADR log; coordinator appends |
| `ledger/tree.json` | ledger-template | installed `.agent/tree.json` (seed `root_id: root`, empty `nodes`) | Task DAG; plugin upserts, coordinator owns structure |
| `ledger/tree.schema.json` | schema | JSON Schema draft 2020-12, `$id` `…/schemas/tree.schema.json` | Reference schema for `.agent/tree.json`; enforced by `scripts/validate-tree.py` |
| `ledger/logs/.gitkeep` | ledger-template | installed `.agent/logs/` | Keeps the otherwise-empty log dir in git; receives `log:<task_id>` files |
| `scripts/validate-envelope.py` | script | `validate-envelope.py [file\|stdin]` to `OK <t> <id>`, exit 0/1 | Stdlib-only TASK/RES/VER validator; coordinator Tier 0 gate + plugin delegate |
| `scripts/validate-tree.py` | script | `validate-tree.py [path=.agent/tree.json]` to `OK <root_id> <n> nodes`, exit 0/1 | Stdlib-only `tree.json` validator: structure, deps/cycles, RUNNING-sibling `rw` disjointness |
| `scripts/check-diff.py` | script | `check-diff.py <TASK.json> [--base REF] [--allow GLOB]… [--allow-ledger]` to `OK …`, exit 0/1 | Stdlib-only diff-vs-`TASK` scope check: protected paths, `ro`, outside-`rw` |
| `plugins/coordinator-guard/index.ts` | plugin | id `coordinator.guard` (optional) | `execute.before`/`execute.after` hooks + session events: pre-dispatch validation, child binding, reply capture to `.artifacts/<id>.json`, `tree.json` upserts; unexpected errors fail open, validation failures fail closed |
| `tests/test_validators.py` | test | classes `EnvelopeTests`, `TreeTests`, `CheckDiffTests`, `AgentPermissionTests` (17 tests) | Stdlib `unittest` for all 3 scripts plus subagent permission ordering: `python3 -m unittest discover -s tests` |

Runtime-generated (in the *host project*, never in this pack): `.agent/logs/<task_id>.log` (oversized checker/test output, ref `log:<task_id>`) and `.artifacts/<id>.json` (captured child envelopes, ref `artifact:<id>`).

### Machine-readable manifest

Field legend: `path` (pack-relative) · `kind` · `id` (agent/skill/command/plugin id, else `null`) · `installed_path` (where it lands in the host project; `null` = not loaded at runtime) · `required` (pack fails/misbehaves without it) · `consumers` (who loads/calls it) · `purpose` (one clause).

<!-- inventory:start -->
```json
{
  "pack": "lean-multi-agent",
  "version": "1.3.0",
  "installed_root": ".opencode",
  "ledger_root_in_host_project": ".agent",
  "generated_in_host_project_not_in_pack": [
    ".agent/logs/<task_id>.log",
    ".artifacts/<id>.json"
  ],
  "files": [
    {"path": "README.md", "kind": "doc", "id": null, "installed_path": null, "required": false, "consumers": ["humans", "machines-reading-docs"], "purpose": "pack documentation and inventory"},
    {"path": ".gitignore", "kind": "config", "id": null, "installed_path": null, "required": false, "consumers": ["git"], "purpose": "ignore Python caches in pack repo"},
    {"path": "opencode.jsonc", "kind": "config", "id": null, "installed_path": ".opencode/opencode.jsonc", "required": true, "consumers": ["opencode"], "purpose": "default_agent=coordinator; instructions; tool_output caps; subagent_depth=1; global shell permissions"},
    {"path": "AGENTS.md", "kind": "instructions", "id": null, "installed_path": ".opencode/AGENTS.md", "required": true, "consumers": ["opencode:instructions[]", "all agents"], "purpose": "shared invariants loaded every session"},
    {"path": "agents/coordinator.md", "kind": "agent", "id": "coordinator", "mode": "primary", "steps": null, "installed_path": ".opencode/agents/coordinator.md", "required": true, "consumers": ["opencode"], "purpose": "only user-facing agent; spawns builder/explorer/verifier; may question user"},
    {"path": "agents/builder.md", "kind": "agent", "id": "builder", "mode": "subagent", "steps": 60, "installed_path": ".opencode/agents/builder.md", "required": true, "consumers": ["opencode", "coordinator:TASK(mode=write_isolated)"], "purpose": "implements one scoped change; protected-path edits denied"},
    {"path": "agents/explorer.md", "kind": "agent", "id": "explorer", "mode": "subagent", "steps": 25, "installed_path": ".opencode/agents/explorer.md", "required": true, "consumers": ["opencode", "coordinator:TASK(mode=read_only)"], "purpose": "read-only codebase mapping"},
    {"path": "agents/verifier.md", "kind": "agent", "id": "verifier", "mode": "subagent", "steps": 25, "installed_path": ".opencode/agents/verifier.md", "required": true, "consumers": ["opencode", "coordinator:TASK(mode=read_only,rw=[])"], "purpose": "read-only adversarial review vs acceptance criteria"},
    {"path": "agents/comment-sweeper.md", "kind": "agent", "id": "comment-sweeper", "mode": "subagent", "steps": 25, "installed_path": ".opencode/agents/comment-sweeper.md", "required": false, "consumers": ["opencode", "coordinator:TASK(mode=read_only,rw=[])"], "purpose": "read-only classified comment/suppression inventory; report only, never edits"},
    {"path": "commands/verify.md", "kind": "command", "id": "/verify", "frontmatter": {"agent": "verifier", "subagent": true}, "installed_path": ".opencode/commands/verify.md", "required": false, "consumers": ["opencode"], "purpose": "run verifier subagent on current diff"},
    {"path": "commands/simplify.md", "kind": "command", "id": "/simplify", "frontmatter": {}, "installed_path": ".opencode/commands/simplify.md", "required": false, "consumers": ["opencode"], "purpose": "inline behavior-preserving simplification of current diff"},
    {"path": "commands/stacked-commits.md", "kind": "command", "id": "/stacked-commits", "frontmatter": {}, "installed_path": ".opencode/commands/stacked-commits.md", "required": false, "consumers": ["opencode"], "purpose": "sequence uncommitted changes into stacked commits; never pushes"},
    {"path": "commands/api-docs.md", "kind": "command", "id": "/api-docs", "frontmatter": {"subagent": false}, "installed_path": ".opencode/commands/api-docs.md", "required": false, "consumers": ["opencode"], "purpose": "inline docs and idiomatic-naming pass over current diff"},
    {"path": "commands/no-comments.md", "kind": "command", "id": "/no-comments", "frontmatter": {}, "installed_path": ".opencode/commands/no-comments.md", "required": false, "consumers": ["opencode"], "purpose": "coordinator workflow: comment-sweeper sweep, audit, builder fixes for accepted findings"},
    {"path": "skills/exploration/codebase-map/SKILL.md", "kind": "skill", "id": "codebase-map", "domain": "exploration", "installed_path": ".opencode/skills/exploration/codebase-map/SKILL.md", "required": false, "consumers": ["skill:codebase-map"], "purpose": "produce compact ref-exact codebase maps"},
    {"path": "skills/planning/contract-first/SKILL.md", "kind": "skill", "id": "contract-first", "domain": "planning", "installed_path": ".opencode/skills/planning/contract-first/SKILL.md", "required": false, "consumers": ["skill:contract-first"], "purpose": "freeze spec/contracts/scope/acceptance before implementation"},
    {"path": "skills/quality/adversarial-review/SKILL.md", "kind": "skill", "id": "adversarial-review", "domain": "quality", "installed_path": ".opencode/skills/quality/adversarial-review/SKILL.md", "required": false, "consumers": ["skill:adversarial-review", "verifier"], "purpose": "Tier 2 skeptical review checklist and severity calibration"},
    {"path": "skills/quality/comment-sweep/SKILL.md", "kind": "skill", "id": "comment-sweep", "domain": "quality", "installed_path": ".opencode/skills/quality/comment-sweep/SKILL.md", "required": false, "consumers": ["skill:comment-sweep", "comment-sweeper", "coordinator", "builder"], "purpose": "comment keep-list, suppression triage, encoding ladder, audit/fix procedure"},
    {"path": "skills/quality/maintainability/SKILL.md", "kind": "skill", "id": "maintainability", "domain": "quality", "installed_path": ".opencode/skills/quality/maintainability/SKILL.md", "required": false, "consumers": ["skill:maintainability", "builder", "verifier"], "purpose": "diff hygiene and anti-overengineering rules"},
    {"path": "skills/writing/unslop/SKILL.md", "kind": "skill", "id": "unslop", "domain": "writing", "installed_path": ".opencode/skills/writing/unslop/SKILL.md", "required": false, "consumers": ["skill:unslop"], "purpose": "cut AI tells from writing; stable rule IDs"},
    {"path": "protocol/envelopes.md", "kind": "protocol", "id": null, "installed_path": ".opencode/protocol/envelopes.md", "required": true, "consumers": ["opencode:instructions[]", "all agents", "scripts/validate-envelope.py"], "purpose": "TASK/RES/VER key legend, pointer refs, caps, budgets"},
    {"path": "protocol/envelopes.schema.json", "kind": "schema", "id": null, "installed_path": ".opencode/protocol/envelopes.schema.json", "required": false, "consumers": ["humans", "machines"], "purpose": "reference JSON Schema (draft 2020-12) for TASK/RES/VER; validator script is enforced gate"},
    {"path": "ledger/spec.md", "kind": "ledger-template", "id": null, "installed_path": ".agent/spec.md", "required": false, "consumers": ["coordinator"], "purpose": "seed for versioned spec spec:<id>@v<n>; coordinator-only writer"},
    {"path": "ledger/contracts/README.md", "kind": "ledger-template", "id": null, "installed_path": ".agent/contracts/README.md", "required": false, "consumers": ["coordinator"], "purpose": "contract module conventions ctr:<mod>@v<n>; coordinator-only writer"},
    {"path": "ledger/decisions.log", "kind": "ledger-template", "id": null, "installed_path": ".agent/decisions.log", "required": false, "consumers": ["coordinator"], "purpose": "seed for append-only ADR log adr:<n>|decision|reason|affected_paths"},
    {"path": "ledger/tree.json", "kind": "ledger-template", "id": null, "installed_path": ".agent/tree.json", "required": false, "consumers": ["coordinator", "plugins/coordinator-guard"], "purpose": "seed task DAG (root_id=root, nodes={}); validated by scripts/validate-tree.py"},
    {"path": "ledger/tree.schema.json", "kind": "schema", "id": null, "installed_path": ".opencode/ledger/tree.schema.json", "required": false, "consumers": ["coordinator", "scripts/validate-tree.py"], "purpose": "reference JSON Schema (draft 2020-12) for .agent/tree.json"},
    {"path": "ledger/logs/.gitkeep", "kind": "ledger-template", "id": null, "installed_path": ".agent/logs/.gitkeep", "required": false, "consumers": ["git"], "purpose": "keep .agent/logs/ directory in git"},
    {"path": "scripts/validate-envelope.py", "kind": "script", "id": null, "invocation": "python3 scripts/validate-envelope.py [file|stdin]", "installed_path": ".opencode/scripts/validate-envelope.py", "required": true, "consumers": ["coordinator", "plugins/coordinator-guard"], "purpose": "stdlib-only TASK/RES/VER validator; exit 0 OK / 1 violations"},
    {"path": "scripts/validate-tree.py", "kind": "script", "id": null, "invocation": "python3 scripts/validate-tree.py [path=.agent/tree.json]", "installed_path": ".opencode/scripts/validate-tree.py", "required": false, "consumers": ["coordinator"], "purpose": "stdlib-only tree.json validator: structure, deps/cycles, RUNNING rw disjointness; exit 0/1"},
    {"path": "scripts/check-diff.py", "kind": "script", "id": null, "invocation": "python3 scripts/check-diff.py <TASK.json> [--base REF] [--allow GLOB]... [--allow-ledger]", "installed_path": ".opencode/scripts/check-diff.py", "required": false, "consumers": ["coordinator"], "purpose": "stdlib-only diff-vs-TASK scope check (protected paths, ro, outside rw); exit 0/1"},
    {"path": "plugins/coordinator-guard/index.ts", "kind": "plugin", "id": "coordinator.guard", "installed_path": ".opencode/plugins/coordinator-guard/index.ts", "required": false, "consumers": ["opencode"], "purpose": "optional pre-dispatch gate (execute.before), child binding (execute.after), reply capture to .artifacts/, tree.json upserts; delegates shape checks to scripts/validate-envelope.py"},
    {"path": "tests/test_validators.py", "kind": "test", "id": null, "invocation": "python3 -m unittest discover -s tests", "installed_path": null, "required": false, "consumers": ["developers"], "purpose": "17 stdlib unittest tests: EnvelopeTests, TreeTests, CheckDiffTests, AgentPermissionTests"}
  ]
}
```
<!-- inventory:end -->

Consistency check (manifest paths match tracked files). Run from pack root, expect `IN-SYNC 33 files`:

```sh
python3 - <<'PY'
import json, re, subprocess
md = open('README.md').read()
fence = chr(96) * 3
block = re.search(r'inventory:start.*?' + fence + r'json(.*?)' + fence, md, re.S).group(1)
listed = sorted(f['path'] for f in json.loads(block)['files'])
tracked = sorted(subprocess.check_output(['git', 'ls-files'], text=True).split())
ok = listed == tracked
print('IN-SYNC', len(tracked), 'files' if ok else
      f'DRIFT listed-only={sorted(set(listed)-set(tracked))} tracked-only={sorted(set(tracked)-set(listed))}')
PY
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
| `contract-first` | `skills/planning/contract-first/SKILL.md` | Decomposing multi-file or multi-module work, defining shared interfaces, or deciding inline execution or spawning a subagent |
| `comment-sweep` | `skills/quality/comment-sweep/SKILL.md` | Auditing/deleting comments, TODOs, and suppressions; judging keep-list exceptions or encoding a comment-stated constraint |
| `adversarial-review` | `skills/quality/adversarial-review/SKILL.md` | Verifying a diff against acceptance criteria, or running a Tier 2 review |
| `maintainability` | `skills/quality/maintainability/SKILL.md` | Writing non-trivial code, refactoring, or auditing diff hygiene |
| `unslop` | `skills/writing/unslop/SKILL.md` | Cutting AI tells from any writing |

## Commands

| Command | File | Frontmatter | Effect |
|---|---|---|---|
| `/verify [criteria]` | `commands/verify.md` | `agent: verifier`, `subagent: true` | Runs the `verifier` subagent against the current diff (`git status` + `git diff --stat HEAD` are included in the prompt). Pass acceptance criteria as arguments, or omit them to have the verifier infer criteria from the surrounding code and tests. |
| `/simplify [scope]` | `commands/simplify.md` | (`description:` only) | Inline pass over the current diff applying safe simplifications (net less code, behavior preserved): removes overdefensive validation, one-use helpers, over-generalized functions, and redundant tests; runs checks and reports the net change, or reports that there is nothing worth simplifying. |
| `/stacked-commits [instructions]` | `commands/stacked-commits.md` | (`description:` only) | Sequences the uncommitted change set into stacked, individually reviewable commits (neither trivial nor mega), each left building and passing its relevant checks. Reports clean trees instead of rewriting history. Does not push. |
| `/api-docs [scope]` | `commands/api-docs.md` | `subagent: false` | Inline documentation pass over the diff in public-documentation quality (plain, readable, no em dashes or jargon), plus idiomatic naming for new or changed identifiers in whatever language the diff touches. Runs formatting and checks for touched modules. |
| `/no-comments [scope]` | `commands/no-comments.md` | (inline; coordinator spawns `comment-sweeper`) | Comment sweep over a pinned scope or the base-branch diff: `comment-sweeper` classifies every comment/suppression, the coordinator audits (incl. a grep cross-check for missed suppressions, one rerun max), and `builder` lands accepted deletions and `MUST_KILL` reshapes. Comment-stated constraints are offered as encodings (type/test/lint/CI) for user approval before encoding and deletion. |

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

Persistent, git-grounded state lives in the **project's** `.agent/` directory, scaffolded by the coordinator from this pack's `ledger/` templates when a task is multi-step (single-step tasks need no ledger):

| Path | Contents | Writers |
|---|---|---|
| `.agent/spec.md` | Versioned specification (`spec:<id>@v<n>` sections). Single source of truth. | Coordinator only (permission-denied to `builder`) |
| `.agent/contracts/` | Shared types/schemas/interfaces (`ctr:<mod>@v<n>`) | Coordinator only |
| `.agent/decisions.log` | Append-only ADRs: `adr:<n> \| decision \| reason \| affected_paths` | Coordinator appends |
| `.agent/tree.json` | Task DAG: per-node status, deps, `rw`/`ro`, refs, check receipt, verdict, log ref (schema: `ledger/tree.schema.json`) | Plugin upserts dispatched-task nodes when present; coordinator owns root/structural edits; validate with `scripts/validate-tree.py` |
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
- **Ledger templates:** edit `ledger/` files; the coordinator copies them into a project's `.agent/` on first use.
- **Commands:** add Markdown prompt templates under `commands/`; each file becomes a `/command`.
