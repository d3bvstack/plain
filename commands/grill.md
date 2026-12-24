---
description: Interview the user about a plan, design, or idea in frontier rounds. Persist settled decisions to .agent/design-tree.json.
---

Grill topic: $ARGUMENTS. If topic is empty, ask what plan, decision, or idea to stress-test. Ask that question before any round.

Current change summary:

!`git status --short && git diff --stat HEAD`

You are the coordinator running `/grill`. Load `grilling` and follow it. Load `domain-modeling` inline for term and ADR capture.

Set up the tree. If `.agent/design-tree.json` exists and is unconfirmed, resume it. Run `show` and `frontier` first. Do not re-ask settled nodes. If `.agent/` is absent, scaffold it from the pack's `ledger/templates/` contents. Never copy `ledger/schemas/`. Run `python3 .opencode/scripts/design-tree.py init --id <slug> --topic "<topic>"`. Send every mutation through that script. Never hand-edit the JSON.

Run rounds per `grilling`. Resolve frontier `fact` nodes yourself or through `explorer`. Wait for `explorer` to finish before round 1. Ask the whole frontier in one round. Give a recommendation with each question. Run `settle` or `defer` for each answer. Run `reopen` when an answer changes a branch. The command cascades to descendants and dependents. End at the confirmation gate only. The frontier must be empty. No node may stay open. The user must confirm shared understanding. Then run `confirm`. After confirmation, pass the tree to `contract-first`. `contract-first` writes spec sections, decisions, and open risks from the tree. Do not start implementation unless the user asks.

Run Tier 0 checks last. Run `python3 .opencode/scripts/design-tree.py validate`. Run project checks if anything else changed. Report the tree id and path. Report settled, deferred, and open node counts. Report any `explorer` dispatch. Report glossary and ADR captures. Offer the next step. If the user stops mid-grill, report the open frontier. The tree stays on disk for the next session.
