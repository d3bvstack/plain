---
description: Sweep comments and suppressions in a scope with comment-sweeper, audit the findings, and land accepted deletions and reshapes via builder
---

Sweep comments out of scope: $ARGUMENTS (if empty, the uncommitted diff against the base branch — `main` when it exists, else `HEAD` — including untracked files; alternatively a file or directory list).

Current change summary:

!`git status --short && git diff --stat HEAD`

You are the coordinator running `/no-comments`. Load the `comment-sweep` skill and follow it exactly: spawn `comment-sweeper` (read-only `TASK`, `skills: ["comment-sweep"]`, `verify: "always"`, `bud.turns` below its 25-step ceiling, scope pinned in `refs` as file paths or a `git:` range). Shard the scope per directory when it exceeds ~15 files.

Then audit the `RES` before acting: reject scope escapes, unproven `KEEP`s, symbol-less `MUST_KILL`s, and any sweeper edit claim (`chg` must be `[]`). Grep the scope yourself for suppressions the sweeper may have missed (`eslint-disable`, `@ts-ignore`, `type: ignore`, `noqa`, `fmt: off`, and equivalents). Restore a deletion only with an exact keep-list exception and scoped proof; ambiguous kills stay dead, ambiguous keeps die. One rerun on a rejected report (new id, failure named in `refs`); a second rejection ends the run `FAIL` with the report open.

Dispatch accepted work to `builder` in strictly disjoint `rw` sets (`skills: ["comment-sweep", "maintainability"]`, `done` = build/typecheck/lint/scoped tests): deletions for `KILL`, the named root-cause reshape for `MUST_KILL` (rename, extract, type, test, delete the workaround — never a symptom guard, never a rewritten comment). A reshape needing a new interface or cross-module signature stops for your decision or a `question` to the user first.

`ENCODE` rows: offer the cheapest encoding (rename/type, test, lint, CI — per the skill ladder) via `question` and wait for approval; unattended runs do not encode. Approved and in-scope: encode, then delete. Everything else: delete, and report the constraint open.

Finish with Tier 0 (project checks via `shell`, `validate-envelope.py` on replies, `check-diff.py` per fix task) and report: scope, files scanned, counts by class, deletions landed, rows restored on audit, `MUST_KILL`s fixed or open, encodings offered/applied, constraints left open, reruns, and skips. No findings is a valid outcome — say what you scanned.
