# Machine-First Inter-Agent Communication Protocol

Internal agent-to-agent traffic uses **two-phase generation + compact JSON envelopes + pointer-first references**. Prose is restricted to the `coordinator` ↔ user boundary.

1. **Two-phase emission:** reason freely in thinking/scratchpad tokens, then emit exactly one JSON envelope as the final message. Never interleave prose, politeness, or explanation with the envelope.
2. **Standard JSON only:** no custom compressed syntaxes (TOON/TRON) for envelopes. Flat tabular data (symbol inventories, defect rows) goes in compact arrays or TSV strings inside envelope fields.
3. **Pointer-first payloads:** pass refs instead of inline code, diffs, or logs. Large payloads are written to artifact files and referenced.
4. **Caps:** `notes` is an array of short factual strings totaling ≤120 words (`RES`) or ≤80 words (`VER`). Full checker output goes to a log/artifact file, never into an envelope beyond a short digest in `notes`.

Enforcement levels in OpenCode: envelope *shape* is gated by `scripts/validate-envelope.py` (strict per-type key allowlists, `d == 1`, `bud.turns` below the target's `steps` ceiling, `PASS` never with a failing `chk`, including a partial `"passed/total"` test string). When the `coordinator-guard` plugin is installed (`.opencode/plugins/coordinator-guard/`), it runs that validator on every dispatch to `builder`/`explorer`/`verifier` **before** the subagent tool executes (plus agent and mode match, verifier `rw: []`, duplicate-RUNNING and parallel-builder `rw`-overlap checks), and validates/captures each child's final reply to `.artifacts/<id>.json` on completion, upserting `tree.json` nodes when a ledger exists. The coordinator still re-validates every reply at Tier 0 (defense if the plugin is absent) and reprompts once on failure. Per-task `rw`/`ro` *diff* scope is enforced at integration by `scripts/check-diff.py`. `bud.tok`/`bud.s` remain advisory. Hard path/permission boundaries remain the static permission rules in `agents/*.md` and `opencode.jsonc`.

## Pointer references

| Prefix | Example | Resolution |
|---|---|---|
| `path#L` | `src/auth/refresh.ts#L40-L95` | Exact file line slice |
| `sym:` | `sym:TokenStore.revoke` | Symbol name; resolve with `grep`/targeted reads |
| `git:` | `git:a1b2c3..d4e5f6` | Commit range to diff |
| `spec:` | `spec:auth@v3` | Versioned spec section in the project's spec/docs files; search for the heading |
| `ctr:` | `ctr:auth-api@v2` | Versioned contract/interface in the project's contract location |
| `design:` | `design:auth-refresh/dec-003` | Node `dec-003` in `.agent/design-tree.json` for tree `auth-refresh`. Resolve it with `scripts/design-tree.py show`. |
| `artifact:` | `artifact:exp-01` | File `.artifacts/exp-01.*` in the project root (create `.artifacts/` when writing one) |
| `log:` | `log:sub-02.a` | File `.agent/logs/sub-02.a.log` with full tool/test output (written by the producing agent; the envelope carries a tail/error digest) |

Unresolvable refs are never guessed at: reply `ESCALATE` with `blk.k: "env_missing"` naming the ref.

## Key legend

| Key | Meaning |
|---|---|
| `t` | Envelope type: `TASK` \| `RES` \| `VER` |
| `id` / `p` / `d` | Task id / parent task id / depth (`1` for all dispatched subagents; subagents cannot spawn) |
| `mode` | `write_isolated` (builder) \| `read_only` (explorer, verifier) |
| `obj` | Imperative objective, ≤240 chars |
| `refs` | Pointer refs (above) |
| `rw` / `ro` | Editable file globs / protected globs for this task (prompt-level scope; static deny rules are the backstop) |
| `skills` | Skill IDs to load before starting, if available |
| `done` | Deterministic acceptance commands (e.g. `pnpm typecheck`, `pnpm test tests/auth/refresh`) |
| `verify` | `none` \| `gate` \| `always`. Whether Tier 2 verification applies. |
| `bud` | `{tok, turns, s}` advisory budget; `turns` must be < the agent's `steps` ceiling (builder 60, explorer/verifier/comment-sweeper 25), validator-enforced |
| `st` | Result status: `PASS` \| `FAIL` \| `ESCALATE` \| `BUDGET` |
| `diff` / `chg` | `git:<base>..<head>` ref (or `"working-tree"` when uncommitted) / changed files |
| `chk` | `{build, type, lint, test}`. `1` pass, `0` fail, `null` n/a; `test` is `"passed/total"` or `1`/`0`. |
| `notes` | Factual bullets, capped (above); key choices, edge cases, trade-offs |
| `data` | Optional compact string: TSV inventory (explorer) or digest |
| `blk` | `null`, or `{k, ref, ask, delta?}` with `k` ∈ `contract_conflict \| spec_ambiguity \| env_missing \| repeated_failure \| unsafe_action \| merge_conflict` |
| `v` | Verifier verdict: `PASS` \| `FAIL` \| `ESCALATE` |
| `def` | Defect list `[{s, c, loc, i, ev, fix}]`. `s` ∈ `C\|H\|M\|L`; `c` ∈ `cor\|sec\|ctr\|con\|mnt\|tst\|prf`; `loc` is `path:line` or `sym:...`; `i` is the issue plus a concrete failure scenario; `ev` is concrete proof the defect is real and reachable (quoted code/state, command/output ref, or traced call path/input); `fix` is actionable. |
| `tok` | Tokens consumed if known; omit rather than invent |

## Envelopes

Schema: `protocol/envelopes.schema.json`. Validate with `python3 .opencode/scripts/validate-envelope.py <file>` (reads stdin by default; prints `OK <t> <id>` or the list of violations, exit 1).

### `TASK` (coordinator to subagent, the entire dispatched prompt)

```json
{
  "t": "TASK",
  "id": "sub-02.a",
  "p": "root",
  "d": 1,
  "mode": "write_isolated",
  "obj": "Implement token refresh rotation with replay detection",
  "refs": ["spec:auth@v3", "ctr:auth-api@v2", "sym:TokenStore.revoke"],
  "rw": ["src/auth/refresh.*", "tests/auth/refresh.*"],
  "ro": [".opencode/**", "specs/**", "src/auth/interface.*"],
  "skills": ["maintainability"],
  "done": ["pnpm typecheck", "pnpm test tests/auth/refresh"],
  "verify": "gate",
  "bud": { "tok": 80000, "turns": 20, "s": 300 }
}
```

### `RES` (builder/explorer to coordinator, the entire final message)

```json
{
  "t": "RES",
  "id": "sub-02.a",
  "st": "PASS",
  "diff": "working-tree",
  "chg": ["src/auth/refresh.ts", "tests/auth/refresh.test.ts"],
  "chk": { "build": 1, "type": 1, "lint": 1, "test": "14/14" },
  "notes": ["Replay window=30s; revoked family on reuse"],
  "data": null,
  "blk": null
}
```

`ESCALATE` requires a non-null `blk`; `BUDGET` means the task is incomplete (for example, `steps` ceiling reached). `chg` lists what was finished and `notes` say what remains.

### `VER` (verifier to coordinator, the entire final message)

```json
{
  "t": "VER",
  "id": "sub-02.a",
  "v": "FAIL",
  "def": [
    { "s": "H", "c": "sec", "loc": "src/auth/refresh.ts:88", "i": "Race: non-atomic check-then-revoke allows double refresh", "ev": "L88-94 reads token.used then updates in separate statements; no transaction/WHERE used=false guard; concurrent POST /refresh can both pass the check", "fix": "Wrap lookup+rotate in transaction/CAS" }
  ],
  "notes": ["No tests exist in repo; verdict rests on diff inspection"],
  "blk": null
}
```

`FAIL` requires a non-empty `def`. `ESCALATE` requires a non-null `blk`.
