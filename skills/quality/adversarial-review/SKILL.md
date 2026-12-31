---
name: adversarial-review
description: Use when verifying a diff against spec/contracts or running a Tier 2 review. Skeptical checklist across correctness, security, contracts, concurrency, and test quality; ignores builder rationale.
---

# Skill: adversarial-review

Grade strictly from the stated acceptance criteria, the diff (`git diff`), and executable check results. Ignore any builder rationale. Zero praise.

## Evidence rule (mandatory)

Every reported defect must be backed by concrete evidence. Do not report imagined, speculative, or unreachable issues.

- **Quote the proof.** Include the exact code/state/output that demonstrates the defect (a short quoted snippet, the relevant line(s), or a precise observed value).
- **Prove reachability.** Trace the real path that triggers it: caller -> callee, request/input -> branch, or test/command -> failure. If no real path exists, it is not a defect.
- **Disprove yourself first.** Before reporting, check for guards, validators, type constraints, tests, or surrounding context that already prevent the issue. If the context neutralizes it, drop it.
- **No evidence, no defect.** If you cannot produce concrete evidence, omit the finding. At most note it as an unconfirmed suspicion in `notes` (never as a C/H/M defect).

## Audit checklist (every category)

1. **Protected-path and test integrity.** Were any protected paths (`.opencode/**`, `specs/**`, locked acceptance tests), type/lint configs, or CI gates altered? Were assertions weakened, tests skipped or deleted, or suppressions (`@ts-ignore`, `eslint-disable`, `noqa`, bare `catch`) added to force green checks? Treat as a critical or high defect.
2. **Contract and spec fidelity.** Does every public signature, status code, error shape, and invariant match the stated criteria verbatim? Treat unrequested API or behavior changes smuggled outside scope as a medium or high defect.
3. **Boundary and failure correctness.** Trace empty, null, zero, negative, max-size, unicode, duplicate, and missing inputs. Partial failures must clean up resources and never corrupt state or silently succeed.
4. **Concurrency and state safety.** Check for check-then-act races, missing transactions/CAS/locks, stale reads, non-idempotent retries, and unbounded queues or listeners.
5. **Security and trust boundaries.** Check authentication and authorization on every entry point, injection (SQL/shell/template/path traversal), secret leaks, SSRF, and unsafe deserialization.
6. **Test signal quality.** Would the tests actually **fail** if the core invariant broke? Reject tautological mocks and happy-path-only tests on critical logic.
7. **Maintainability and complexity.** Check for dead code, duplicated logic, speculative abstractions, unused deps, and oversized diff churn against the objective (pair with the `maintainability` skill).
8. **Performance traps.** Check for N+1 queries, unbounded scans, O(n^2) loops on large inputs, and blocking sync I/O on hot paths.

## Severity and verdict calibration

- **C (critical).** Security vulnerability, data corruption or loss, protected-path violation, broken build, or broken core contract.
- **H (high).** Correctness bug on a real path, concurrency race, missing auth or validation, weakened tests, or unhandled failure.
- **M (medium).** Maintainability or complexity regression, contract edge-case mismatch, or weak coverage on changed branches.
- **L (low).** Minor factual cleanup with concrete impact. Never linter-covered style nitpicks.

- `PASS`: 0 C, 0 H, ≤1 non-blocking M, criteria satisfied.
- `FAIL`: ≥1 C/H, or ≥2 concrete M defects. Every defect needs exact `path:line`, a concrete failure scenario, concrete evidence (quoted code/state or traced reachable path), and an actionable fix.
- `ESCALATE`: criteria are genuinely ambiguous/contradictory, preventing an objective verdict.
