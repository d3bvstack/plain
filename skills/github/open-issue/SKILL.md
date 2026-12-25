---
name: open-issue
description: Use when opening a GitHub issue in a repository. Reads the target repo's issue templates before drafting, checks for duplicates, and creates the issue through the GitHub MCP following the matching template.
---

# Skill: open-issue

Create one GitHub issue that matches the target repository's own issue template. The coordinator (primary agent) runs this inline. Subagents deny the `execute` action and every MCP tool, so never delegate issue creation to a subagent.

## Procedure

1. **Resolve the target repository.** Take the owner and repo from the user, or from the current checkout's `origin` remote. Confirm the GitHub MCP is available. If it is not, stop and report that. Do not silently fall back to a shell command, a web form, or an invented format.
2. **Read the templates before drafting.** List `.github/ISSUE_TEMPLATE/` in the target repository (the local checkout when present, otherwise the repository contents through the GitHub MCP). Forms are usually YAML (`.yml` or `.yaml`) and sometimes legacy Markdown. From each template, extract:
   - `name` and `description`, for matching intent.
   - The `title` prefix, when the template defines one (for example `[Bug]: `); many templates define none.
   - The default `labels`.
   - Every body field in template order, with its label, type, and whether it is required (`validations.required`, or a required checkbox option).
   - Dropdown options and any default values.
3. **Pick the matching template.** Match by intent: a defect or regression goes to the bug report form, a new capability or improvement goes to the feature request form, and a scoped chore, documentation update, refactor, or tracking item goes to the task form. If no template matches, if the repository has no templates, or if two templates fit equally well, stop and ask the user which sections, title prefix, and labels to use. Never invent a prefix or a label.
4. **Check for duplicates before creating.** Search existing issues first, open and closed: use the GitHub MCP issue search with the distinctive words from the proposed title, and list open issues with the matching title prefix. Check for an exact title match as well. If a likely duplicate exists, stop. Report its number, title, and URL, and ask whether to proceed anyway or work on the existing issue instead. Do not create a second copy.
5. **Collect the required fields.** Every field the template marks required must have real content before creation. Ask the user for anything required that is missing. Do not fabricate content to fill a required field. Optional fields with no content are omitted from the body.
6. **Render the body from the template, in template order.** Use one `### <label>` heading per field, spelled exactly as the template spells it.
   - `textarea` and `input` fields: put the collected content under the heading.
   - `checkboxes` fields: render `- [x] <option label>` for each option that has actually been performed. The duplicate-search option is checked only when step 4 found no duplicate.
   - `dropdown` fields: put the chosen option text under the heading. Map the choice to a label only when the repository has that convention and the label exists (verified in step 7). Never invent a label.
7. **Apply title and labels exactly.** The title is the template title prefix (when the template defines one) plus a short summary, with no duplicated prefix; when there is no prefix, the title is just the short summary. The labels are the template labels exactly as declared (including any triage label such as `needs-triage`), plus any verified labels from step 6. Verify every label exists in the repository through the GitHub MCP label listing before applying it; if a template label does not exist, stop and report it instead of inventing a substitute.
8. **Create the issue through the GitHub MCP.** Create it in the target repository with the rendered title, body, and labels. If the user supplied the content and asked for the issue to be opened, create it directly. If required fields had to be collected in step 5, or the template choice was ambiguous, show the draft and confirm before creating.
9. **Verify and report.** Read the created issue back through the GitHub MCP and confirm the title prefix, labels, and body sections match the draft. Report the issue number and its URL to the user. If creation fails, report the error. Fix a label problem once and retry. Anything else is an escalation, not a retry loop.

## Self-check before creating

- Was the matching template read from the target repository in this session, not remembered from another repository?
- Did the duplicate search run before creation, and is a likely duplicate reported instead of copied?
- Does every required field have content, and does the body follow the template labels, order, and headings with nothing added?
- Do the title prefix and every label come from the template or from a verified repository label?
