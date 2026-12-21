---
name: maintainability
description: Use when writing non-trivial code, refactoring, or auditing diff hygiene. Anti-overengineering and multi-commit maintainability checklist.
---

# Skill: maintainability

Optimize for the **next 50 commits** on this repository, not merely making the current test pass.

## Implementation and diff hygiene rules

1. **Minimal cohesive diff.** Change only what the objective requires. Reject drive-by reformatting, renaming, or unrelated file churn.
2. **Match existing repo idioms.** Reuse existing helpers, error types, loggers, and module boundaries before introducing new utilities or dependencies.
3. **No speculative abstractions.** Avoid single-use wrapper layers, premature config knobs, unused extension hooks, or defensive fallbacks for impossible states.
4. **Shallow, legible control flow.** Extract a helper only when it eliminates genuine duplication or clarifies a distinct sub-step; keep nesting shallow via early returns.
5. **Explicit errors, never swallowed.** Propagate typed/contextual errors; never silently return `null`/empty defaults to hide failures.
6. **Zero dead weight.** Remove unused imports, unreachable branches, obsolete helpers, commented-out code, and debug logs introduced by your change.
7. **Dependency discipline.** Do not add a third-party package for logic trivially implemented with the standard library or existing repo dependencies.

## Audit questions (check before claiming PASS)

- Is net LoC proportional to the objective? (Flag >250 net LOC changes for split or Tier 2 review.)
- Does any modified function accumulate branching/coupling that makes future changes fragile?
- Are new invariants covered by concise, durable tests rather than brittle mock assertions?
- Were any comments written to explain *what* the code does instead of non-obvious *why* invariants? Delete the former.
