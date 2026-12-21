---
name: codebase-map
description: Use when mapping unfamiliar code, tracing callers, or summarizing architecture/invariants before planning. Produces a compact map of exact file refs and symbols instead of raw dumps.
---

# Skill: codebase-map

Produce a grounded, compact map so planning and implementation start with exact references instead of grep-and-scroll churn.

## Procedure

1. **Locate entry points first.** Use `grep` (definitions, callers, imports) and targeted `read` slices. Do not read whole files unless a slice is insufficient.
2. **Trace boundary contracts.** Find public signatures, data schemas, DB/API calls, error types, and concurrency primitives touching the objective.
3. **Locate existing tests and check commands.** Find test paths, fixtures, build/typecheck/lint commands, and any protected acceptance tests.
4. **Stop once sufficient.** Do not map unrelated modules. Target 1,000 to 2,000 tokens of output.

## Output

Use the explorer `RES` envelope: the map as TSV in `data` (`path#Lstart-Lend`, `symbol`, `role`, `risk` per row), with invariants, test/check commands found, and gaps/ambiguities in `notes`. Flag surprises immediately so the coordinator can replan before editing.
