---
description: Inline API and documentation pass over the current diff, with idiomatic naming for the project language
subagent: false
---

Do an API and documentation pass, inline in this session, over the current diff. Scope: $ARGUMENTS (if empty, the whole uncommitted diff against HEAD).

Current change summary:

!`git status --short && git diff --stat HEAD`

Inspect the full diff yourself, including new files. Then edit the documentation and comments in the diff so they read as public developer documentation:

- Explain what code does and why, in complete sentences a new reader can follow without outside context
- Document exported APIs fully: purpose, parameters, return values, and error behavior where relevant
- Keep the tone plain and direct. Avoid em dashes, avoid stacking semicolons, and avoid jargon (or define a term on first use)
- Write comments about intent and invariants, not narration of the next line. Delete comments that only restate the code.
- Structure longer docs with headings and short paragraphs, and prefer a small concrete example where it clarifies usage

Also check names introduced or changed by the diff:

- Any new or changed variable, function, method, type, and module names should be idiomatic for the language and codebase they are in: match the naming, casing, and abbreviation conventions already used in the surrounding module, keep names descriptive of purpose and scope, and avoid stutter (a type repeating its container's name) and redundant prefixes or suffixes
- Rename identifiers where the current name clearly breaks the host project's conventions or obscures intent. Keep behavior and API semantics otherwise unchanged unless a rename is itself the API improvement.

After editing, run the project's formatter and the relevant checks for touched modules (lint, typecheck, scoped tests).

Report: files edited, renames made (old to new), documentation gaps you filled, and anything you intentionally left alone.
