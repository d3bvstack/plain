---
name: domain-modeling
description: Use when project language matters. It covers term resolution and challenges, fuzzy language, domain relationships tested with concrete scenarios, and ADR decisions. It accompanies grilling during a session and also works standalone in implementation or review.
---

# Skill: domain-modeling

Use one canonical language for the project. Specs, tickets, code, and reviews then use the same term for the same thing. `domain-modeling` is a separate skill from `grilling`. Term discipline applies outside interviews, in implementation, review, and docs. During a grilling session, apply it inline as terms settle. Do not run it as a separate phase.

## Glossary

The coordinator writes `.agent/glossary.md`. The glossary contains terms only. It contains no implementation details, specs, or rationale. Seed it from `ledger/templates/glossary.md` if `.agent/glossary.md` is absent. Add entries as terms settle. Never batch entries.

- **Write the entry as soon as a term resolves.** Use this format: `**Term**:` followed by one or two sentences that say what it is. Do not say what it does. Bold other glossary terms inline. Add `_Avoid_: synonym, wrong-sense` if a word or sense causes confusion.
- **Challenge conflicts at once.** If the user, code, or a doc uses a term against its glossary definition, state the conflict now. Example: "The glossary defines *cancellation* as X. You seem to mean Y. Which is it?" Update the glossary or correct the usage. Do not leave both definitions in place.
- **Sharpen fuzzy language.** Qualify overloaded words. Propose the canonical term. Ask the user whether they mean **Customer** or **User**. Qualify the generic word when both senses exist in one context. Use **Message Action**, not Action, when an order action and a message action both exist.
- **Only domain terms belong.** General programming concepts such as timeout, retry, and handler stay out. Before you add a term, ask whether it is unique to this project.
- **One context, one glossary.** Add subheadings when clusters emerge. Split into multiple glossaries only when the project has separate bounded contexts. Do not split by speculation.

## Stress-testing terms

- **Use concrete scenarios, not abstractions.** When someone claims a relationship, such as "an Order can be partially cancelled", invent an edge case. Ask the user to say where the claim stops.
- **Cross-check claims against code.** When the user states how something works, verify the claim with `grep` or targeted reads. Use `explorer` for large searches. Treat a code-vs-claims contradiction as a `grilling` frontier question. Do not reduce it to a footnote. Example: "The code cancels entire Orders. You said partial cancellation is possible. Which is right?"

## ADR entries

Offer or record an ADR only when **all three** criteria hold:

1. **Hard to reverse.** Changing your mind later is costly.
2. **Surprising without context.** A future reader will wonder why someone chose it.
3. **A real trade-off.** Real alternatives existed. Someone chose one option for specific reasons.

Skip the ADR if any criterion fails. The design-tree node or the diff records the choice. If all three criteria hold, the coordinator appends one line to `.agent/decisions.log`. This pack records ADRs there. Do not start a separate `docs/adr/` tree.

```
adr:<n> | <decision> | <reason, including the rejected alternative> | <affected_paths, including design:<tree>/<node> when grilling produced it>
```

`n` is the next sequence number. To reverse a decision later, append a new line that supersedes the old line. Never edit a line in place.
