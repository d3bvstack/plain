---
name: create-pr
description: Use when asked to create a feature branch, push local commits, or open a pull request. Branches, pushes committed work, and opens the PR via the GitHub MCP with a body filled from the repository pull request template.
---

# Skill: create-pr

Turn committed local work into a pull request. The description follows the target repository's template, so review starts from the same structure every time.

Run this skill as the `coordinator` only. The pack denies `git push` and `git commit` to subagents (see `opencode.jsonc` and `agents/builder.md`), so a subagent must never run this procedure. If a push is denied, stop and report the exact command the user needs to approve or run. Do not work around a denied push with remote file-writing MCP tools: that rewrites history and loses the local commits.

## Inputs (all optional)

- Title, base (target) branch, draft flag, linked issues, reviewers.
- Defaults when omitted: title from the linked issue or the dominant commit subject, base from the repository default branch (`git symbolic-ref refs/remotes/origin/HEAD`, short name), non-draft, no reviewers.

## Procedure

1. **Preflight, read-only.** Run `git status`, `git branch --show-current`, `git log <base>..HEAD --oneline`, and `git diff --stat <base>...HEAD`. Confirm the remote and the `owner`/`repo` for the GitHub MCP from `git remote get-url origin`. Resolve the base branch before anything mutates: a user-specified base wins, otherwise use the repository default branch. Read `.github/pull_request_template.md` from the working tree now, so a later template change cannot drift the body.
2. **Branch.** If already on a feature branch, keep it; never create, rename, or switch branches gratuitously. If on the base branch or in detached HEAD, create one branch named for the work, following the repository's existing convention (for example `issue-<n>-<slug>` when an issue is linked, `<type>/<slug>` otherwise). If that branch already exists locally or on the remote, reuse it and continue from it. Never push directly to the base branch.
3. **Work must be committed.** If the working tree is dirty, list the uncommitted files and stop. This skill pushes local commits; it does not stage, commit, amend, or stash on the user's behalf. The exception is an explicit user instruction in this request to commit, in which case use the repository's commit style and say in the report what was committed.
4. **Verify before pushing.** Run the project's Tier 0 checks (build, typecheck, lint, scoped tests) and record the exact commands and results. Scan the diff (`git diff <base>...HEAD`) for credentials, secrets, and protected-path changes made without authorization. Do not open a non-draft PR on failing checks: either fix the failure first, or open a draft and state the failure in the body.
5. **Push.** Push only this branch with `git push -u origin <head>`. Never force-push, never push `--all`, and never push the base branch. A non-fast-forward rejection means the remote moved: stop and report it instead of rewriting history.
6. **Check for an existing PR.** Via the GitHub MCP, list open pull requests for the head branch. If one already exists, report its URL and stop; do not create a duplicate or silently retitle it.
7. **Build the body from the template.** Preserve every heading in `.github/pull_request_template.md` exactly and in order, and fill each section:
   - Summary: what changed and why, grounded in the commits and diff from step 1.
   - Linked issues: link the issues this PR addresses. Use `Closes #<n>` only when the PR fully resolves the issue.
   - Type of change: check exactly the box that applies (add a short note for Other).
   - Testing/verification: the exact commands from step 4 and their results, plus any check not run and why.
   - Checklist: check an item only when it was actually verified in steps 1 to 4.
   Remove the template's HTML guidance comments once their section is filled. If the template is missing, stop and ask the user (via `question`, coordinator only) whether to proceed with a minimal Summary and Testing/verification body. Do not invent template headings.
8. **Open the PR.** Create it with the GitHub MCP `create_pull_request` tool: `owner`, `repo`, `title`, `body` from step 7, `head` from step 2, `base` from step 1, `draft` only when step 4 or the user says so, and `reviewers` only when the user named them. The MCP needs the head branch on the remote, which is why step 5 comes first.
9. **Report.** Give the PR number and URL, base and head, the checks run with results, and anything skipped or left uncommitted. Creating a PR is the end of this skill: do not merge, approve, or request changes.

## Stop conditions

Stop and report, with the evidence, when any of these holds: dirty working tree without a commit instruction, detached HEAD that cannot be assigned to the requested branch, missing or ambiguous base branch, no commits ahead of base, failing checks the user has not accepted as a draft, an existing open PR for the head branch, a denied or rejected push, or a missing PR template with no user decision. Never retry an identical failing push or PR creation more than once without changing something and saying what changed.
