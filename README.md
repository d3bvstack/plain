# Lean Multi-Agent Framework for OpenCode

**Version 1.2.0**

A drop-in `.opencode/` pack for OpenCode: one primary orchestrator, three specialized subagents, four on-demand skills, and one review command — enforced through native OpenCode agents, permissions, and configuration, plus deterministic gates: stdlib-only Python validators and one small optional plugin (`coordinator-guard`) that validates subagent dispatches before they run and captures child replies on completion. The pack works without the plugin (the coordinator runs the same validators by hand); the plugin only removes the possibility of forgetting.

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

## Layout

| Path | Role |
|---|---|
| `opencode.jsonc` | OpenCode configuration: default agent, instruction loading, subagent depth, shell permission defaults |
| `AGENTS.md` | Shared invariants loaded every session: topology, scope ownership, protected paths, quality gates, escalation triggers, termination states |
| `agents/coordinator.md` | Primary agent definition |
| `agents/builder.md` | Subagent definition |
| `agents/explorer.md` | Subagent definition |
| `agents/verifier.md` | Subagent definition |
| `skills/exploration/codebase-map/SKILL.md` | Read-only codebase mapping skill |
| `skills/planning/contract-first/SKILL.md` | Scoping and contract-freezing skill |
| `skills/quality/adversarial-review/SKILL.md` | Skeptical diff-review skill |
| `skills/quality/maintainability/SKILL.md` | Diff-hygiene and anti-overengineering skill |
| `commands/*.md` | Slash commands: `/verify`, `/simplify`, `/stacked-commits`, `/api-docs` |
| `protocol/envelopes.md` | Inter-agent envelope protocol: key legend, pointer-ref resolution, caps, budgets |
| `protocol/envelopes.schema.json` | Reference JSON Schema for the three envelope types |
| `ledger/` | Templates the coordinator scaffolds into the project's `.agent/` ledger (`spec.md`, `contracts/`, `decisions.log`, `tree.json`, `logs/`) |
| `ledger/tree.schema.json` | Reference JSON Schema for `.agent/tree.json` |
| `scripts/validate-envelope.py` | Stdlib-only envelope validator used as the coordinator's acceptance gate (also invoked by the plugin) |
| `scripts/validate-tree.py` | Stdlib-only validator for `.agent/tree.json` (structure, deps/cycles, parallel `rw` glob disjointness) |
| `scripts/check-diff.py` | Stdlib-only diff-vs-`TASK` scope checker: protected paths, `ro`, and outside-`rw` files (`--allow-ledger` exempts coordinator-owned `.agent/` ledger files) |
| `plugins/coordinator-guard/index.ts` | Optional V2 plugin: pre-dispatch gate for pack subagents, child-session binding, reply capture to `.artifacts/`, `tree.json` upserts |
| `tests/test_validators.py` | Stdlib `unittest` suite for the three scripts (`python3 -m unittest discover -s tests`) |

## Agents

| Agent | Mode | Responsibility | May spawn | May ask user | May edit |
|---|---|---|---|---|---|
| `coordinator` | `primary` | Clarifies requirements, plans, delegates, runs checks, integrates results, reports to the user | `builder`, `explorer`, `verifier` only | Yes (`question` tool) | Yes |
| `builder` | `subagent` | Implements one scoped change in explicitly listed files | No | No | Yes, except protected paths |
| `explorer` | `subagent` | Maps unfamiliar code, traces callers and dependencies, inventories invariants | No | No | No |
| `verifier` | `subagent` | Adversarially reviews a diff against stated acceptance criteria in fresh context | No | No | No |

Subagents receive self-contained `TASK` envelopes and reply with single `RES`/`VER` envelopes (see Protocol). The `verifier` receives criteria, scope, and check results only, never the builder's reasoning. Each subagent also carries a `steps` ceiling in its frontmatter (builder 60, explorer/verifier 25) — the hard turn limit behind the protocol's `bud.turns`.

## Skills

Skills load on demand through the `skill` tool; OpenCode advertises each skill by its `description`. They are organized in a two-level hierarchy — domain directory → skill directory (`skills/<domain>/<skill-id>/SKILL.md`) — so the library can grow by domain without flattening trigger semantics. Note the skill **ID is the leaf directory name** (`skills/quality/adversarial-review/` → `adversarial-review`); keep leaf names unique across domains. Each skill's frontmatter stays minimal (`name` + a short `description` beginning "Use when …", which carries the trigger phrasing OpenCode shows the model).

| Skill ID | Use when |
|---|---|
| `codebase-map` | Mapping unfamiliar code, tracing callers, or summarizing architecture and invariants before planning |
| `contract-first` | Decomposing multi-file or multi-module work, defining shared interfaces, or deciding inline execution vs. spawning a subagent |
| `adversarial-review` | Verifying a diff against acceptance criteria, or running a Tier 2 review |
| `maintainability` | Writing non-trivial code, refactoring, or auditing diff hygiene |

## Commands

| Command | Effect |
|---|---|
| `/verify [criteria]` | Runs the `verifier` subagent against the current diff (`git status` + `git diff --stat HEAD` are included in the prompt). Pass acceptance criteria as arguments, or omit them to have the verifier infer criteria from the surrounding code and tests. |
| `/simplify [scope]` | Inline pass over the current diff applying safe simplifications (net less code, behavior preserved): removes overdefensive validation, one-use helpers, over-generalized functions, and redundant tests; runs checks and reports the net change, or reports that there is nothing worth simplifying. |
| `/stacked-commits [instructions]` | Sequences the uncommitted change set into stacked, individually reviewable commits (neither trivial nor mega), each left building and passing its relevant checks. Reports clean trees instead of rewriting history. Does not push. |
| `/api-docs [scope]` | Inline documentation pass over the diff in public-documentation quality (plain, readable, no em dashes or jargon), plus idiomatic naming for new or changed identifiers in whatever language the diff touches. Runs formatting and checks for touched modules. |

## Configuration

`opencode.jsonc` sets:

- `default_agent: "coordinator"` — the primary agent for new sessions
- `instructions: [".opencode/AGENTS.md", ".opencode/protocol/envelopes.md"]` — loads the shared invariants and the envelope key legend (the static prefix) every session
- `tool_output: {max_lines: 2000, max_bytes: 8192}` — inline tool-output ceiling; larger output is persisted to `.agent/logs/<task_id>.log` and referenced with a digest
- `experimental.subagent_depth: 1` — subagents cannot spawn further subagents
- Global shell permissions: `ask` by default, `allow` for `git status` / `git diff` / `git log`, `deny` for `git push`

Models are unset by default; subagents inherit the session model. Bind a model per agent in that agent's frontmatter (`model: provider/model#variant`) or under `agents.<id>.model` in `opencode.jsonc` — see the commented example in `opencode.jsonc`.

## Protocol

Coordinator↔subagent traffic is machine-first (`protocol/envelopes.md`):

- **Two-phase generation** — subagents reason freely in thinking tokens, then emit exactly one JSON envelope as the final message, with no surrounding prose.
- **Envelopes** — `TASK` (dispatch: objective, refs, `rw`/`ro` scope, skills, acceptance commands, verify mode, budget), `RES` (result: status, changed files, check receipt, capped notes, optional TSV `data`, blocker), and `VER` (verdict plus a typed defect list). Full field definitions: `protocol/envelopes.schema.json`.
- **Pointer-first payloads** — `path#L40-L95`, `sym:Symbol.method`, `git:<base>..<head>`, `spec:<id>@v<n>`, `ctr:<mod>@v<n>`, `artifact:<id>`, `log:<id>` instead of inline code or logs. Oversized output goes to `.artifacts/` files and is referenced.
- **Validation gate** — the `coordinator-guard` plugin validates each dispatch *before* the subagent runs and each reply on completion (captured verbatim to `.artifacts/<id>.json`); the coordinator independently re-runs `python3 .opencode/scripts/validate-envelope.py` at Tier 0 as defense in depth. An invalid envelope is reprompted once, and a second failure is treated as `FAIL` (a claimed `PASS` is never accepted with failing checks — including a partial `"passed/total"` test string). The validator enforces strict per-type key allowlists, `d == 1`, and `bud.turns` below the target's `steps` ceiling.
- **Budgets** — `bud: {tok, turns, s}` is advisory except for turns, which must stay below the per-agent `steps` ceilings (builder 60, explorer/verifier 25). A subagent that hits its ceiling incomplete replies `st: "BUDGET"`.

Enforcement is deliberately tiered: hard boundaries (who may edit/run/spawn/ask) are OpenCode permission rules; envelope shape is gated by the validator script (enforced pre-dispatch by the plugin when installed, otherwise by the coordinator); per-task `rw`/`ro` diff scope is checked deterministically at Tier 0 by `scripts/check-diff.py`; the tok/time budgets remain prompt-level obligations.

## Shared state (`.agent/` ledger) and context compilation

Persistent, git-grounded state lives in the **project's** `.agent/` directory, scaffolded by the coordinator from this pack's `ledger/` templates when a task is multi-step (single-step tasks need no ledger):

| Path | Contents | Writers |
|---|---|---|
| `.agent/spec.md` | Versioned specification (`spec:<id>@v<n>` sections) — single source of truth | Coordinator only (permission-denied to `builder`) |
| `.agent/contracts/` | Shared types/schemas/interfaces (`ctr:<mod>@v<n>`) | Coordinator only |
| `.agent/decisions.log` | Append-only ADRs: `adr:<n> \| decision \| reason \| affected_paths` | Coordinator appends |
| `.agent/tree.json` | Task DAG: per-node status, deps, `rw`/`ro`, refs, check receipt, verdict, log ref (schema: `ledger/tree.schema.json`) | Plugin upserts dispatched-task nodes when present; coordinator owns root/structural edits; validate with `scripts/validate-tree.py` |
| `.agent/logs/<task_id>.log` | Full checker/test output beyond the inline threshold | Producing agent (builder may write its own log) |

**Just-in-time context compilation:** every dispatch carries only the static loaded prefix (AGENTS.md invariants + protocol legend, via `instructions`) → the active `TASK` envelope pinned to current spec/contract versions and unfinished scope (from `git status` + `RUNNING` tree nodes) → nothing else. Completed sibling transcripts and raw failing output are never injected; oversized output is persisted to `.agent/logs/` and referenced as `log:<task_id>` with a tail/error digest. When a child reaches a terminal state, the coordinator retains only its tree node summary, receipt, and verdict.

## Tool surface

Agents see only OpenCode's core deterministic tools — `read`/`edit`/`write`/`grep`/`glob` (filesystem), `shell` (including `git worktree` for the coordinator), `skill`, `subagent`, `question`, and web fetch/search — gated per agent by the permission rules above. The pack defines **no MCP servers**, so nothing beyond the core set is exposed by default. If a project adds MCP servers of its own, keep the surface lean the same way: deny the `execute` (Code Mode) action for subagents (done in every subagent here), and deny specific MCP tool actions (`<server>_<tool>` permission resources) per agent in frontmatter rather than exposing every domain tool to every role.

## Workflow and quality gates

The `coordinator` runs every task through seven phases: **Clarify → Explore → Plan → Execute → Check → Verify → Integrate**. Small, single-module tasks follow the fast path — clarify, brief direct exploration, inline execution, Tier 0 checks, report — with no subagents spawned.

Spawning a subagent requires at least one predicate: `context_isolation`, `parallel_disjoint_writes`, `subsystem_decomposition`, or `adversarial_independence`. Parallel builders must have strictly disjoint file sets, including lockfiles, generated files, and shared barrels; overlapping work is serialized. All subagents work in the main checkout, and the coordinator integrates the resulting diff.

| Gate | When | What runs |
|---|---|---|
| Tier 0 | Every task | Build, typecheck, lint, scoped tests, reply re-validation (`validate-envelope.py`), and diff-scope check (`check-diff.py`: protected paths + `rw`/`ro`) — via `shell`, before any success claim or Tier 2 dispatch |
| Tier 1 | At integration | Broader/integration tests, dead-code and dependency sanity checks on the combined diff |
| Tier 2 | Conditionally | The `verifier` subagent, when a public API or contract changes, security/auth/concurrency/migration code is touched, the diff exceeds ~250 net LOC, the deliverable is subjective UI/UX, ≥2 repair retries were needed, or the task is final root acceptance |

Every task terminates in one of `PASS`, `FAIL`, `ESCALATE`, or `BUDGET`. Identical failures are retried at most twice before escalating with the failure output. The coordinator escalates to the user through the `question` tool for ambiguous or conflicting requirements, missing credentials, destructive or irreversible operations, unspecified security posture, and deploy/publish requests.

## Permissions and protected paths

Boundaries are enforced by OpenCode permission rules in each agent's frontmatter, appended after the global rules in `opencode.jsonc`:

- `explorer`: edits and shell denied entirely
- `verifier`: edits denied; shell denied except read-only `git diff`, `git status`, `git log`, and `git show`
- `builder`: subagents, user questions, and Code Mode (`execute`) denied; edits to `.opencode/**`, `specs/**`, and the `.agent/` ledger files denied; `git push`, `git commit`, `git merge`, `git reset --hard`, `git checkout`, `git restore`, and `git worktree` denied
- `explorer`/`verifier`: Code Mode (`execute`) denied as well
- `coordinator`: subagents denied except `builder`, `explorer`, and `verifier`; shell asks before running anything other than the routine git inspection commands above (approved command prefixes are saved per project)

Add project-specific locked paths (for example, acceptance-test directories) to the `builder` edit-deny rules and to the coordinator's protected-path diff check in `agents/coordinator.md`.

## Customization

- **Models:** set `model` per agent in frontmatter or `opencode.jsonc`, as shown in the commented example there.
- **Protected paths:** extend the `builder` permission rules in `agents/builder.md`.
- **Tier 2 triggers:** edit the gate list in `AGENTS.md` and `agents/coordinator.md`.
- **Skills:** add `skills/<domain>/<skill-id>/SKILL.md` (leaf names must be unique — the leaf is the skill ID) with `name` and a short "Use when …" `description` frontmatter; OpenCode discovers them automatically. Split a domain when it grows past roughly ten skills.
- **Ledger templates:** edit `ledger/` files; the coordinator copies them into a project's `.agent/` on first use.
- **Commands:** add Markdown prompt templates under `commands/`; each file becomes a `/command`.
