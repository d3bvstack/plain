---
description: Break the current work into a stack of incremental, reviewable commits
---

Break the current work into incremental commits stacked on top of each other. Extra instructions: $ARGUMENTS (if empty, use the defaults below).

Current change summary:

!`git status --short && git diff --stat HEAD`

Inspect the full change set yourself, including untracked files shown by status. Then:

1. Group the changes into logical, reviewable slices ordered so each commit builds on the previous one (dependencies and setup first, consumers after). Keep related code, tests, and docs for one concern in the same commit.
2. Calibrate slice size: nothing too small to review on its own (fold trivial setup into the commit that needs it), and no mega commits. When in doubt, split by module or concern rather than by line count.
3. Commit the slices in order with clear messages in the repository's existing commit style. Do not add co-author trailers or any coauthor attribution. Each commit should leave the tree in a working state: it builds, and the tests relevant to that slice pass. Run those checks per commit when feasible; if a check fails, fix it in that slice or stop and report rather than stacking a broken commit.
4. Do not push, rebase, or amend existing commits. If the working tree is clean and everything is already committed, say so and stop instead of rewriting history (unless the extra instructions above explicitly ask for a history rewrite).

Report the resulting stack in order: one line per commit with its subject and the files it contains, plus the checks you ran. Note anything you left uncommitted and why.
