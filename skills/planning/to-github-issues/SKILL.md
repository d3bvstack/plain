---
name: to-github-issues
description: Manual only. Use when explicitly invoked as @to-github-issues to turn settled planning docs into confirmed, implementation-ready GitHub Issues via the GitHub MCP server.
disable-model-invocation: true
---

# Skill: to-github-issues

Turn settled planning docs into small GitHub Issues that an agent can pick up one at a time. This skill plans first and writes last. No GitHub write happens before two confirmations from the user: the issue plan, then the exact target repo and publish settings.

Invoke explicitly, for example:

- `@to-github-issues` publishes the full scope stated in the spec (or the user-named scope).
- `@to-github-issues <design-node-id-or-ref>` publishes one design-tree branch.
- `@to-github-issues <feature or milestone phrase>` publishes a narrower scope that you resolve in step 3.
- `@to-github-issues #123` uses that issue as the parent and source context, when it exists.

## Non-negotiables

- Manual only. The frontmatter disables model invocation. Run it only when the user invokes it by name. Never create issues in the background or from a routine planning task.
- For a single issue that must follow a repository issue template, follow that template and the GitHub hygiene rules below instead of this batch-planning flow.
- GitHub hygiene (applies to every run): resolve and verify the target repo before any write, use the GitHub MCP `issues` toolset (no shell/web fallback for GitHub writes), search for duplicates before creating, verify labels/milestones/types before using them, and read back created issues to verify the result.
- Read-only until the publish gate in step 6 passes. Drafts, searches, and `get_me` reads are fine. Issue writes are not.
- Never edit the spec, contracts, glossary, design tree, or decisions log while running this skill. A conflict between planning docs, or between a draft issue and a contract, stops the run. The coordinator owns spec and contract changes.
- Never close, reopen, or edit an existing issue as a side effect. The only edits allowed are the ones named in the confirmed publish plan, such as adding a created sub-issue or filling a `Blocked by` reference.

## Inputs

Read the planning docs that exist in the target project. Default paths follow the `.agent/` ledger convention; if the project uses different locations, discover and state them before drafting.

| File | Ref pattern | Role |
|---|---|---|
| `.agent/spec.md` | `spec:<project>@v<n>` | Product scope, invariants, non-goals, acceptance checks. Primary source for what ships. |
| `.agent/contracts/*.md` | `ctr:<name>@v<n>` | Data model, interfaces, formats. Treat as read-only truth. |
| `.agent/design-tree.json` | `design:<tree>/<node-id>` | Settled decisions with parents and `needs` edges. Read it only through the CLI in step 1. |
| `.agent/decisions.log` | `adr:<n>` | Settled trade-offs. Each draft issue must respect the ADRs in its area. |
| `.agent/glossary.md` | (terms) | Canonical vocabulary for titles and bodies. Terms and their `_Avoid_` synonyms are binding when present. |
| `DESIGN.md` / design docs | (visual only) | Visual detail only. Never overrides spec, contract, or a settled design node. |
| `README.md` | (summary) | Status and sequencing hints only. |

Precedence when sources disagree: spec, then contracts, then settled design nodes, then decisions log, then glossary for wording, then visual design docs for visual detail. Report the conflict instead of resolving it in an issue body.

## Procedure

### 1. Load and validate the planning docs

1. Read the spec, relevant contracts, glossary, decisions log, and (for UI slices) the relevant visual design doc.
2. Read the design tree through the CLI. Never hand-edit it, and never read settled status from chat memory.

   ```sh
   python3 .opencode/scripts/design-tree.py validate
   python3 .opencode/scripts/design-tree.py show
   python3 .opencode/scripts/design-tree.py frontier
   ```

   If `validate` fails, stop and report the failure. If a node the scope needs is open or deferred, name it as a blocker in step 3 instead of inventing its answer.
3. Note the current git state with `git status --short` and `git remote -v`. Uncommitted planning edits are inputs if the user points at them, but say so in the plan.

### 2. Verify the GitHub MCP server and target repo

1. Rediscover the `github` MCP issue tools at runtime (names drift). Confirm current equivalents and parameters before any call. At minimum confirm tools for: identity (`get_me`), issue search/list/read/create (`search_issues`, `list_issues`, `issue_read`, `issue_write`), sub-issues (`sub_issue_write`), labels/types/fields (`get_label`, `list_issue_types`, `list_issue_fields`), and UI metadata (`ui_get`) when needed. If the required issue toolset is missing, stop and report it.
2. Call `get_me`. Never print a token or credential.
3. Derive and verify `owner/repo`: take the candidate from `git remote -v`, then verify with a live read such as `list_issues` (`perPage: 1`) against that repo. Confirm the exact `owner/repo` in step 6 on every run. Do not guess.
4. Verify optional fields you plan to use, in the target repo only: milestones via `ui_get` (by verified number only, when named); issue types/custom fields via `list_issue_types`/`list_issue_fields` (omit when unsupported); planning `status` on create only when supported. For labels, verify they exist; create a label only when a label tool is available and step 6 explicitly confirms it.

### 3. Resolve the scope argument

State the resolved scope in one paragraph with refs, before drafting anything.

- No argument means the full in-scope MVP/release stated by the spec (include its acceptance checks). Exclude spec non-goals and deferred design-tree nodes unless the user explicitly adds them and accepts the required spec/decision change.
- A design node ID, ref such as `design:<tree>/<node-id>`, or a unique slug fragment means that node, its descendants by `parent`, and the settled nodes it lists in `needs` only as context. Prerequisites outside the scope become stated preconditions on the draft issues, not new issues, unless the user approves widening the scope.
- A keyword, feature, or milestone phrase means: map the phrase to spec bullets and settled design nodes, show the mapping, and ask the user to confirm it. If two mappings fit, present both and stop. Do not guess which scope the user meant.
- An issue number or URL means the scope in that issue body, plus any brief the user added. An existing parent issue also becomes the default parent candidate in step 6.

Out of scope for every run, unless the user explicitly adds it and accepts the required planning-doc change: any spec non-goal, any contract change, and any unresolved/deferred decision.

### 4. Draft vertical slices

Break the resolved scope into tracer-bullet slices.

- Each slice cuts a complete path through every layer it touches (data, domain, UI, tests) and is demoable or verifiable on its own. Do not slice by layer, such as one issue for storage and one for UI with no working behavior between them.
- Foundation work with no user-visible behavior (project scaffold, toolchain, shell) is allowed as its own first slice when later slices cannot land without it. Mark it as prefactoring and keep it small.
- Size each slice to fit in a single agent context window and one reviewable change. Split a slice that needs two unrelated acceptance checks. Merge slices that cannot be verified independently.
- Wide refactor exception: if one mechanical change breaks call sites across the codebase at once, sequence expand, migrate in batches, then contract. Give the expand, each batch, and the contract its own issue with blocking edges. Do not force that shape into a vertical slice.
- Give each slice its blocking edges: the other draft issues that must finish before it can start. A slice with no blockers can start immediately. Prefer no edge over a speculative edge.
- Use the project's glossary terms in every title and body, and obey `_Avoid_` lists when present. When no glossary exists, use consistent names from the spec/contracts and do not invent synonyms.
- Carry the constraints that bind the slice into its body: the relevant spec invariant/acceptance item, contract rule, settled design node, and ADR lines.
- Keep file paths and code snippets out of issue bodies. They go stale. Reference specs/contracts/design nodes by ref instead. Exception: a snippet that encodes a decision more precisely than prose, copied from a contract, may be quoted with its ref.
- Write acceptance criteria as executable checks where possible. Name the exact command or manual check for each criterion. When no toolchain exists yet, say which check starts applying once the scaffold slice lands.

### 5. Present the plan and wait

Show the numbered draft plan. For each draft issue show:

- Title (short, imperative, glossary/spec terms only)
- Blocked by (draft numbers, or "None")
- What it delivers end to end, in one or two sentences
- Source refs (`spec:`, `ctr:`, `design:`, `adr:`)

Then ask:

- Is the granularity right, or should any slice merge or split?
- Are the blocking edges right?
- Is the scope mapping in step 3 the scope you meant?

Iterate until the user approves the breakdown. Silence is not approval. Do not publish a draft the user has not approved.

### 6. Confirm target and publish settings, then wait again

Before any write call, present one confirmation block and wait for an explicit yes:

- Target `owner/repo`, exactly as verified in step 2
- Scope statement from step 3 and the issue count
- Parent plan: a new parent (epic) issue for this scope, an existing parent issue number, or no parent. Default recommendation: one parent issue per scope, created first, with every draft issue as its sub-issue. A parent organizes the set and shows progress. It is not a slice and gets no acceptance checklist of its own beyond sub-issue completion.
- Labels, milestone, issue type, custom fields, and planning status, each listed only if verified in step 2. When a value is unverified, write "omitted, not verified" instead of inventing it.
- Publish order: blockers first, so every `Blocked by` reference can use a real issue number.
- Deduplication result from searching the target repo for each draft title with `search_issues` (owner and repo scoped) and `list_issues`. Search the planned parent title the same way when the plan has a parent. List any likely duplicates and state whether each draft will be skipped, matched to the existing issue, or created anyway with the user's approval. A matching parent is reused, not recreated.

If the user changes the repo, parent, labels, or count at this gate, rerun the affected verification from step 2 before writing.

### 7. Publish in dependency order

1. Create the parent issue first, when the confirmed plan has one. Capture both its issue number and its database ID (`issue_read` method `get` returns the ID; numbers and IDs are not interchangeable).
2. Create each slice issue in blocker-first order with `issue_write` method `create`, passing the verified `owner`, `repo`, `title`, `body`, and any confirmed labels, milestone, type, fields, or status.
   - To attach a child to a parent in the same repo at creation time, pass `parent_issue_number`. That form cannot be combined with `issue_fields`. When you pass issue fields, create the child flat instead.
   - To attach an existing issue afterwards, use `sub_issue_write` method `add` with the parent issue number and the child's `sub_issue_id` (the database ID, not the number). Use `replace_parent: true` only when the confirmed plan says to move the issue.
3. Record `Blocked by` in the body as `#<number>` references to the blockers (see the template below). Always create the issue with this body section, because a native dependency can only be written after the new issue number exists. At authoring time the MCP toolset exposed sub-issues but no native blocked-by write tool. Rediscover at publish time: if a native dependency or blocked-by tool exists in the current toolset, write the dependency, read the issue back to verify it, and only then remove the `Blocked by` section with `issue_write` method `update` (an edit covered by the confirmed plan). If the native write or its verification fails, stop, keep the body section as the record, and report the failure with the created issue numbers.
4. Use planning status only as confirmed: no blockers means `Todo` when supported, blocked means `Backlog` when supported. Omit the field when unsupported.
5. On any create failure, stop. Report which issues were created (numbers, database IDs, and URLs), which were not, and the exact error. On resume, rerun the step 6 deduplication search for every draft title and for the parent title, and reuse the parent number and ID from the failure report before creating anything. Create a new parent only when the report shows none was created, or when earlier step 6 search found an existing parent to reuse. Never retry blind, so a partial run cannot create duplicates. Do not close or delete a partially created issue without separate user confirmation naming that issue.

### 8. Verify and report

1. Read back the result. Use `issue_read` method `get` on the parent and on a sample of children, and method `get_sub_issues` on the parent when one exists. Confirm titles, `Blocked by` references, labels, milestone, and sub-issue count match the confirmed plan.
2. Report a table: issue number, title, blocked by, labels or milestone if set, and URL. State the target `owner/repo`, the resolved scope, and any draft that was skipped as a duplicate.
3. State what was not done: no source issue closed, no spec or contract edited, and any field omitted as unverified. End with the frontier: the created issues whose blockers are all outside the created set, ready to start.

## Issue body template

Use this shape for every slice issue. Keep it short. Cut a section only when it is empty, and keep `Blocked by` whenever blockers exist in body text.

```markdown
## Parent

<Parent title> #<number>, when the confirmed plan uses a parent.

## What to build

The end-to-end behavior this issue makes work, from the user's point of view. One short paragraph. Not a layer-by-layer implementation list.

## Acceptance criteria

- [ ] Criterion with an executable check or a named manual check
- [ ] Criterion respecting the binding invariant for this slice

## Blocked by

- #<number> <blocker title>, or "None. This issue can start immediately."
- Omit this section only when blockers were set through a native tool.

## Source refs

- spec:<project>@v<n> <relevant invariant or acceptance item>
- ctr:<name>@v<n> <relevant type, format, or interface>
- design:<tree>/<node-id>
- adr:<n> <settled trade-off this issue must respect>

## Out of scope

- The nearest non-goal or adjacent feature this issue must not absorb, when one is plausibly in reach.
```

## Self-check before publishing

- GitHub hygiene applied: target repo verified this session, duplicates searched, labels/milestones/types verified, read-back after create.
- Did the user invoke this skill by name in this session, and did both confirmation gates pass in this session?
- Does every title and body use the project's glossary/spec terms, with no `_Avoid_` synonym in place when a glossary exists?
- Does each slice verify on its own, and does every blocking edge gate real work?
- Does each acceptance criterion name a check that can run, including checks that only start after a scaffold slice?
- Did deduplication search cover every draft title and the planned parent title in the target repo, with any existing parent reused?
- Are milestone, type, fields, and status each verified or listed as omitted?
- If a step fails midway, does the report name created issue numbers/IDs so the user can resume without duplicates?
