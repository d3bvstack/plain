---
name: contract-first
description: Use when decomposing multi-file/multi-module work, defining shared interfaces, or deciding inline vs spawn. Freezes scope, interfaces, and acceptance checks before implementation.
---

# Skill: contract-first

Freeze interfaces and acceptance criteria *before* writing implementation code. Prevents drift, merge collisions, and needless agent spawning.

## Procedure

1. **Pin the truth in the `.agent/` ledger.** If the ledger is absent, scaffold it from the pack's `ledger/templates/` contents. See `ledger/README.md`. Put versioned sections in `.agent/spec.md` (`spec:<id>@v<n>`, coordinator-written, read-only to subagents). Put shared types, interfaces, and APIs in `.agent/contracts/` (`ctr:<mod>@v<n>`). Freeze both before implementation starts. For single-step tasks the `TASK` envelope's `obj`/`done` are the pin; no ledger needed.
2. **Define minimal subtasks as `tree.json` nodes**, each with: one coherent deliverable, hard dependencies (`deps`), in-scope files (`rw`, edits allowed only there), protected files (`ro`), pinned `refs`, and executable acceptance checks (`done`) ideally authored before implementation.
3. **Apply the spawn predicate per subtask** (do not spawn every subtask):
   - Default inline for sequential, tightly coupled work.
   - Spawn `builder`/`explorer` only for `context_isolation`, `parallel_disjoint_writes`, `subsystem_decomposition`, or `adversarial_independence`.
   - Parallel builders require **zero file overlap** (including lockfiles, generated files, shared barrels); otherwise serialize via dependencies.
4. **Any contract/API change sets the Tier 2 trigger** in AGENTS.md / `coordinator`. A `verifier` pass is required before acceptance.
5. **Escalation criteria up front.** List which contract changes require stopping and asking the user rather than editing locally, and lock acceptance tests into the protected set before dispatching builders.
6. **Record non-obvious trade-offs** as one append-only line per choice in `.agent/decisions.log`: `adr:<n> | decision | reason | affected_paths`. Without a ledger, put them in the final report to the user instead.
7. **Consume a confirmed design tree when one exists.** If `.agent/design-tree.json` is confirmed, use `grilling` rules for it. Settled nodes become spec sections, invariants, and acceptance sources. Reference settled nodes in `refs` as `design:<tree-id>/<node-id>`. Do not restate settled nodes. Carry deferred nodes into the spec as explicit non-goals or open risks. Never leave deferred nodes as silent assumptions. An unconfirmed tree is unfinished planning, not a contract. Finish the grill or name the open frontier as the blocker. Apply the ADR bar from `domain-modeling`. If a node meets the bar and the grill did not write its `decisions.log` line, write that line here.

## Self-check before executing

- Are acceptance checks executable and non-subjective wherever possible?
- Could two parallel workers touch the same generated file, lockfile, barrel export, or migration sequence? If yes, serialize them.
- Is a `verifier` pass planned for every contract/API/security/concurrency change?
