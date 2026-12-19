---
name: adversarial-review
description: Use when verifying a diff against spec/contracts or running a Tier 2 review. Skeptical checklist across correctness, security, contracts, concurrency, and test quality; ignores builder rationale.
---

# Skill: adversarial-review

Grade strictly from the stated acceptance criteria, the diff (`git diff`), and executable check results. Ignore any builder rationale. Zero praise.

## Audit checklist (every category)

1. **Protected-path & test integrity:** Were any protected paths (`.opencode/**`, `specs/**`, locked acceptance tests), type/lint configs, or CI gates altered? Were assertions weakened, tests skipped/deleted, or suppressions (`@ts-ignore`, `eslint-disable`, `noqa`, bare `catch`) added to force green checks? → critical/high defect.
2. **Contract & spec fidelity:** Does every public signature, status code, error shape, and invariant match the stated criteria verbatim? Unrequested API/behavior changes smuggled outside scope → medium/high.
3. **Boundary & failure correctness:** Trace empty/null/zero/negative/max-size/unicode/duplicate/missing inputs. Partial failures must clean up resources and never corrupt state or silently succeed.
4. **Concurrency & state safety:** Check-then-act races, missing transactions/CAS/locks, stale reads, non-idempotent retries, unbounded queues/listeners.
5. **Security & trust boundaries:** Authn/authz on every entry point, injection (SQL/shell/template/path traversal), secret leaks, SSRF, unsafe deserialization.
6. **Test signal quality:** Would the tests actually **fail** if the core invariant broke? Reject tautological mocks and happy-path-only tests on critical logic.
7. **Maintainability & complexity:** Dead code, duplicated logic, speculative abstractions, unused deps, oversized diff churn vs. the objective (pair with the `maintainability` skill).
8. **Performance traps:** N+1 queries, unbounded scans, O(n²) loops on large inputs, blocking sync I/O on hot paths.

## Severity & verdict calibration

- **C (critical):** Security vulnerability, data corruption/loss, protected-path violation, broken build/core contract.
- **H (high):** Correctness bug on a real path, concurrency race, missing auth/validation, weakened tests, unhandled failure.
- **M (medium):** Maintainability/complexity regression, contract edge-case mismatch, weak coverage on changed branches.
- **L (low):** Minor factual cleanup with concrete impact — never linter-covered style nitpicks.

- `PASS`: 0 C, 0 H, ≤1 non-blocking M, criteria satisfied.
- `FAIL`: ≥1 C/H, or ≥2 concrete M defects. Every defect needs exact `path:line`, a concrete failure scenario, and an actionable fix.
- `ESCALATE`: criteria are genuinely ambiguous/contradictory, preventing an objective verdict.
