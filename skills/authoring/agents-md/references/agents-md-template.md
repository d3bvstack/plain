# AGENTS.md Template

Use this as a starting point. Delete sections that do not earn their keep for the target project. Replace placeholders with real repo commands and real critical areas.

## Base AGENTS.md template

```markdown
# AGENTS.md — [Project Name]

## Overview
- Purpose of this repository: [1–2 sentences]
- Information classification handled: [e.g. public / internal / confidential level policy] (state what is out of scope)
- Related documents: [design docs / ADRs / runbooks location]

## Setup & Commands
- Language / Runtime: [e.g., Python 3.12 / Node.js 22]
- Install dependencies: [e.g., uv sync / npm ci]
- Tests: [e.g., pytest / npm test] (run after making changes)
- Static analysis / lint: [e.g., ruff check / npm run lint]

## Testing & Quality
- When adding or modifying features, write/update tests and verify they fail before the fix when practical.
- When fixing bugs, add a regression test that reproduces the bug before implementing the fix.
- When modifying existing code that lacks tests, add a characterization/regression test for current behavior first.
- Keep refactors separate from behavior changes; commit separately when possible.
- After changes, run relevant tests and static analysis; report exact commands and results (including failures).

## Security
- Do not include credentials, tokens, or personal information in code, logs, commits, or outputs.
- Validate external inputs at system boundaries; enforce authorization checks.
- Do not expose internals (stack traces, SQL, secrets) in errors.
- Use approved cryptography/secure randomness where relevant.

## Prohibited Actions
- Reading or committing `.env` files or files containing credentials.
- Connecting to production environments or using production data without explicit approval.
- Modifying human-confirmed expected test results without stating why and getting confirmation.
- Adding dependencies without approval.

## When to Stop Work
- Stop and confirm with a human if the same failure repeats, the spec is ambiguous, or a rule-violating/destructive action becomes necessary.

## Pull Requests
- Describe purpose, scope of AI usage, tests/checks run, and known risks/gaps.
```

## Critical-logic pre-change rule pattern

Add project-specific checks for risky areas (cost/money, auth/access control, data deletion/migration, security boundaries, deploy/publish):

```markdown
## Critical-Change Checks
- **Cost/money calculations or monetary aggregation:** compare before/after values on representative data; show change details and impact scope before implementing.
- **Auth/access control:** verify allow/deny cases, least-privilege paths, and protected-resource coverage; run relevant tests.
- **Destructive/data-migration operations:** require explicit human confirmation, backup/rollback plan, and non-production verification first.
- **Production operations (DB updates, email sends, deploy/publish):** prohibited without explicit approval and verified staging/preview evidence.
```

## Notes

- Prefer mechanical enforcement (permissions, hooks, CI, gitignore, validators) for rules that must not be ignored.
- Keep AGENTS.md project-specific; avoid generic filler and duplicated policy text.
- Put volatile/path-specific procedures in separate skills/commands/docs and link them.