---
description: Simplify the current diff for net less code, preserving behavior
---

Do a pass through the current diff and simplify it. Scope: $ARGUMENTS (if empty, the whole uncommitted diff against HEAD).

Current change summary:

!`git status --short && git diff --stat HEAD`

Inspect the full diff yourself (include untracked files from status). Look specifically for:

- Overdefensive validation that is already asserted earlier, or whose failure downstream produces an acceptable, clear error
- Overly generalized functions, frameworks, or configuration knobs used in only one place
- Small one-time-use helpers and wrappers that add indirection without clarifying anything
- Dead code, duplicated logic, and unreachable branches introduced or exposed by this diff
- Redundant tests, and tests whose assertions duplicate other tests or only restate the implementation

Apply the simplifications that are safe and behavior-preserving. Keep core functionality and public behavior intact. Do not change tests to make a breakage pass, and do not weaken coverage of real invariants.

After editing, run the relevant project checks for the touched modules (build, typecheck or vet, lint, scoped tests) and fix anything the simplification broke.

Report: net line change, each simplification applied (file, what was removed or inlined, estimated lines saved), and any candidate you deliberately skipped and why. There may be none worth doing. If so, say so plainly, change nothing, and state what you checked.
