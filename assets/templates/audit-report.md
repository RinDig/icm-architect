---
type: audit
subject: {repo or folder}
commit: {commit per variant}
date: {YYYY-MM-DD}
status: draft   # draft · read · decided
---

# Audit: {subject}

**Asked:** {the owner's question, in their words}
**Scope:** {what was read, run and measured; what was not}. Nothing in the subject was changed.

## Measurements

| What | Variant | Value | How measured |
|---|---|---:|---|
| {fixed cost per conversation, characters} | {trunk, flags} | {number} | `{command}` at `{commit}` |

## Tasks

{For a tool server: one row per task users ask. Drop this section otherwise.}

| Task | Tool calls | Upstream requests | Counts against quota |
|---|---|---|---|
| {a task users ask} | {n} | {n} | {yes · no · which part} |

## Findings

1. **{finding}**: {evidence: a number or `path:line`}. {Why it costs.}

## Proposals

| # | Proposal | Saves | Risk | Also costs | Findings |
|---|---|---|---|---|---|
| 1 | {change} | {number} | {low · medium · high} | {merges, approvals revoked, consumers to update} | {1, 3} |

## Outside consumers

- {repo, config or job}: {what it calls} ({its test command})

## Open for the owner

- {a decision only they can make}
