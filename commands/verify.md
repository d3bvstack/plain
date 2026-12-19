---
description: Adversarially review the current changes with the verifier subagent
agent: verifier
subagent: true
---

Adversarially review the current changes. Acceptance criteria: $ARGUMENTS (if empty, infer them from the surrounding code/tests and state your assumptions; ESCALATE only if they are genuinely ambiguous).

Current change summary:

!`git status --short && git diff --stat HEAD`

Inspect the full diff yourself with git, audit per your checklist, and return only your `VER` envelope. Ignore any rationale for why the change is correct.
