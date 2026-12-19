# Specification

Canonical source of truth for the task. Referenced as `spec:<id>@v<n>`.
Written only by the coordinator; read-only to all subagents. Bump `@v<n>`
on every change — never edit a versioned section in place.

## main@v1

- Goal: <what must be true when this task is done>
- Invariants: <properties that must hold; include numeric bounds (windows, limits, error codes)>
- Non-goals: <explicitly out of scope>
- Acceptance: <executable checks and criteria negative cases>
