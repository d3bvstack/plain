---
name: grilling
description: Use when the user wants to stress-test a plan, design, or idea ("grill me"), or when a decision splits into dependent choices that need settlement round by round before planning. The skill interviews the user in frontier rounds. It persists every settled decision to .agent/design-tree.json through scripts/design-tree.py.
---

# Skill: grilling

Interview the user until you reach shared understanding. Map the decisions as a **design tree**. Each decision branches into the decisions that depend on it. Write the tree to `.agent/design-tree.json`. The file survives the session, compaction, and handoff. Chat text does not survive the session, compaction, or handoff.

You are the `coordinator`, the only user-facing agent. Send rounds as ordinary messages to the user. Reserve the `question` tool for AGENTS.md escalation triggers. Do not use it for routine round questions.

## Non-negotiables

- **Facts are yours. Decisions are the user's.** Find facts yourself in code, configs, and docs. Spawn `explorer` for large or noisy lookups. Give `explorer` a `TASK` envelope with `skills: ["codebase-map"]`. Settle each found fact as a `fact` node. Never ask the user for a fact.
- **Wait for exploration before round 1.** Do not ask questions while a fact-finding `explorer` is still running. Its answer can change the first round.
- **Ask the whole frontier, then stop.** Ask every frontier question in one round. Do not act before the confirmation gate below.

## Persistence

Never hand-edit `.agent/design-tree.json`. All reads and writes go through `python3 .opencode/scripts/design-tree.py [--file .agent/design-tree.json] <cmd>`. Put `--file` before the subcommand. Omit `--file` for the default path.

| Command | Effect |
|---|---|
| `init --id <slug> --topic "..."` | Start a tree. The command refuses to overwrite without `--force`. Scaffold `.agent/` from `ledger/templates/` first if absent. See `ledger/README.md`. |
| `add --title "..." --question "..." [--recommendation "..."] [--kind decision\|fact] [--parent ID] [--needs ID,ID] [--ref REF]...` | Append a node. The command prints its `dec-NNN-<slug>` id. |
| `frontier` | Print JSON with each open node askable now. The parent must be settled or absent. Every `needs` node must be settled. |
| `settle ID --answer "..." [--rationale "..."]` | Record the answer. Run it only from the frontier. The script enforces ordering. |
| `defer ID --rationale "..."` | Defer a node after the user parks it. The node blocks its dependents. |
| `reopen ID` | Reopen a node. The command also reopens descendants and transitive dependents. |
| `confirm` | Confirm the tree. The command fails while any node stays open. |
| `show [--id ID]` / `validate` | Print the tree in human-readable form. Run Tier 0 validation. |

**Resume after a new session or compaction.** Run `show` and `frontier` first. Continue from the tree. Do not re-ask settled nodes. Do not reconstruct state from chat memory. Keep one active tree per file. Starting a second topic while one tree is unconfirmed needs explicit user approval. Use `--file .agent/design-tree-<slug>.json` for a second tree.

## Procedure

1. **Seed the tree.** Run `init`. Run `add` for each root decision and each branch you can already see. Pass `--parent` for parent decisions. Pass cross-branch prerequisites with `--needs`. Add `fact` nodes for unknowns the round needs.
2. **Resolve facts first.** For each fact on or near the frontier, look it up yourself or dispatch `explorer`. Run `settle` with the found answer. Cite a `path#L` or `sym:` ref as the rationale. Base recommendations on what you found. If code contradicts the user's premise, make that contradiction a frontier question.
3. **Ask the frontier as one round.** Run `frontier`. Number the questions. Put the whole round to the user in one message. Word each question so "yes" accepts your recommendation. Give your recommendation with each question:

   ```
   Q1. **<title>**: <question body; spell out choices and state the trade-off>
   Recommendation: <recommended answer; "yes" means this answer>

   ---

   Q2. **<title>**: ...
   Recommendation: ...
   ```

   A question whose answer depends on another open question in the same round belongs in a later round. `--needs` and `--parent` encode that dependency.
4. **Record answers as soon as you receive them.** For each answer, run `settle` before you compose the next round. If the user parks the answer, run `defer` with the user's reason as the rationale. If an answer invalidates a settled branch, run `reopen` on the shallowest wrong node. Let the cascade clear dependent nodes. Derive the affected questions again from the tree. Do not keep the old question wording.
5. **Capture language inline.** When the user resolves a term, contradicts the glossary, or uses a fuzzy or overloaded word, apply `domain-modeling` at that point. Challenge the term. Sharpen the wording. Write the glossary entry at once. Never batch entries. If a settled decision meets the ADR bar in `domain-modeling`, append a `decisions.log` line for it. Keep the full rationale in the design-tree node either way.
6. **Reshape the tree as you settle nodes.** Settling a node can make its children frontier nodes. Run `add` for new child decisions that settlement reveals. Include the parent answer in the child wording when it limits the child.
7. **Confirm, then stop.** When `frontier` is empty and no node is open, run `show`. Present the settled tree in compact form. Ask the user to confirm shared understanding. Deferred nodes may remain. Record a rationale for each deferred node. Park dependents of a parked node too. `confirm` refuses the tree while any node is open. Name every parked node in the summary. On confirmation, run `confirm`. On pushback, run `reopen` as needed and continue. **Do not implement anything until the user confirms the tree.** Afterwards, pass the tree to `contract-first`. Settled nodes become spec sections and acceptance sources. Write `decisions.log` lines for ADR-bar nodes if the grill did not write them. Deferred nodes become open risks or non-goals. Reference nodes as `design:<tree-id>/<node-id>`.

## Self-check before each round

- Is every question on the current `frontier` output?
- Did you look up each fact instead of asking the user? Is each decision the user's to make?
- Does every question carry a recommendation the user can accept with "yes"?
- Did you record each frontier answer from the last round with `settle` or `defer`?
