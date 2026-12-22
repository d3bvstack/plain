---
name: comment-sweep
description: Use when auditing or deleting comments, TODOs, and lint/type suppressions, judging keep-versus-kill exceptions, or encoding a comment-stated constraint as code. The comment-hygiene rules for comment-sweeper, coordinator, and builder.
---

# Skill: comment-sweep

Comments are debt the code failed to repay as names, types, structure, or tests. This skill is the shared law for the sweep: `comment-sweeper` classifies, the coordinator audits, `builder` fixes. Nobody rewrites a bad comment into a shorter bad comment.

## Classification (exhaustive)

Every comment site in scope gets exactly one class. When in doubt after checking, it dies.

| Class | Meaning | Disposition |
|---|---|---|
| `KEEP:license` | Legal/license/copyright header, or a generated-file marker | Stays |
| `KEEP:directive` | Load-bearing when removed: shebang, encoding cookie, build tags/constraints, conditional-compilation markers, tool-consumed directives | Stays |
| `KEEP:public-api` | Doc comment defining the contract of an exported/public surface (parameters, errors, units, ownership) | Stays |
| `KEEP:external` | Constraint imposed by an external dependency, platform, vendor, or protocol this codebase cannot reshape, proven live on a traced path | Stays |
| `KEEP:fmt-ignore` | Formatter-ignore (e.g. `prettier-ignore`) where the formatter is faulty or style-only on this construct | Stays |
| `KILL:*` | Everything else: narration of the next line, banners/section dividers, commented-out code, stale or unlinked `TODO`/`FIXME`/`HACK`, explanations of obvious behavior, long justifications with no proven exception | Delete |
| `MUST_KILL` | Our own code surprises the reader, or a suppression hides a correctness/safety/type problem, or workaround code exists only because of the comment | Delete the comment; reshape the named symbol (rename, extract, type, test, delete the workaround). Coordinator dispatches `builder` |
| `ENCODE` | A live constraint about our own code that prose currently enforces (`do not remove`, `do not change wording`, `ask X before changing`) | Coordinator offers the cheapest encoding (below); on approval, encode then delete; otherwise delete and report the constraint open |

Private-function docstrings, module essays, and example walkthroughs are `KILL` unless they define a public contract. A `TODO` linked to a tracked issue is still `KILL` from the code's perspective: the issue tracker holds it, the comment does not (the coordinator may re-file before deletion and note it).

## Suppression triage

Inventory every suppression in scope: `eslint-disable*`, `@ts-ignore`, `@ts-expect-error`, `type: ignore`, `noqa`, `pylint`/`ruff` disables, `shellcheck disable`, `fmt: off`, `# include` guards of the same kind, and equivalents in other ecosystems.

1. Look up the suppressed rule (project lint config first, then vendor docs) and read what it protects.
2. Correctness, safety, security, concurrency, or type-safety rule → `MUST_KILL` on the exact symbol the suppression protects. The fix is in the code, not in removing the suppression and letting the checker go red.
3. Faulty, pedantic, or style-only rule → `KEEP` with the rule named. `fmt-ignore` lives here.
4. Rule semantics not established → `MUST_KILL` (reason: unproven). Uncertainty never earns a keep.

## Justifications and claimed constraints

`IMPORTANT`, `do not remove`, `too risky`, `fine for now`, and multi-paragraph rationales are claims, not verdicts. Before judging, trace the named symbol/call (`grep`, targeted reads, read-only `git log`/`git blame` via `git show`) and check the claim against live code:

- Claim false, stale, or about unreachable code → `KILL` (and `MUST_KILL` the workaround if one exists).
- Claim true but about our own code → `ENCODE` if it is a constraint prose enforces, else `MUST_KILL` with the reshape named.
- Claim true and about an external system, with a named source (vendor doc, spec, platform behavior) → `KEEP:external`, citing the source.
- Claim unverifiable after tracing → `KILL`. Doubt is meat.

## Encoding ladder (cheapest first)

For an `ENCODE` the coordinator offers exactly one cheapest option and waits for user approval (`question` tool; unattended runs skip encoding and report the constraint open):

1. Rename/extract/retype so the constraint is self-evident.
2. A test or runtime assertion that fails when the constraint breaks.
3. A lint rule in the project's existing configuration.
4. A CI check or script in the project's existing gate.

If approved and in scope, encode first, delete the comment second. Out-of-scope encodings are sketched in the report, never landed silently.

## Coordinator audit and builder fix (consumers)

- **Audit the sweeper's report, never rubber-stamp it.** Reject: application-code edits by the sweeper (it has none — `chg` must be `[]`), flags outside scope, `KEEP` rows without a named exception and source, `MUST_KILL` rows naming no exact symbol or reshape, and `KEEP`s refuted by your own trace. Restore a deletion only with an exact exception plus scoped proof; ambiguous kills stay dead, ambiguous keeps die. Cross-check missed suppressions by grepping the scope for the patterns above before dispatching fixes. A rejected report gets one rerun (new task id, failure named in `refs`); a second rejection is reported open and the run ends `FAIL`.
- **Shard large scopes.** More than ~15 files or ~25 candidate sites per sweep exceeds the sweeper's turn budget: dispatch parallel read-only sweepers per directory (no write conflicts possible), synthesize rows centrally, then serialize `builder` fixes over strictly disjoint `rw` sets.
- **Builder fixes.** Trivial `KILL`s and named `MUST_KILL` reshapes go in one `write_isolated` `TASK` per disjoint file set, `skills: ["comment-sweep", "maintainability"]`, `done` = the project's build/typecheck/lint/scoped tests. The builder deletes comments and performs the named reshape only — no drive-by simplification, no new comments, no new suppressions (adding one is a `FAIL` at Tier 0). Reshapes needing a shape decision (new interface, cross-module signature) stop for a coordinator decision before the builder runs.
- **Verify.** Tier 0 via `shell`, `validate-envelope.py` on replies, and `check-diff.py` against the fix `TASK` (deletions must land only in `rw`). A comment deletion that breaks a directive or doc tool is a defect, not a cleanup.

## Reporting

Per run: scope and base ref, files scanned, counts by class, comments deleted, rows restored on audit (with exception), `MUST_KILL`s fixed vs. left open, encodings offered/approved/applied vs. constraints reported open, reruns, and skips (generated/vendor/lockfile). State defects plainly; zero findings is a valid outcome, stated with what was scanned.
