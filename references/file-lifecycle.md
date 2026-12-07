# File lifecycle - optional retention and cleanup

Use this when recurring work accumulates drafts, previews or caches. It is an opt-in extension, not an eleventh invariant or a cleanup program. Without an owner-adopted policy, do not infer new permission to delete anything. Existing user instructions and retention obligations still apply.

## Adopt a policy

Copy [the policy template](../assets/templates/file-lifecycle.md) into the workspace only if needed, for example as `_shared/file-lifecycle.md`. The owner chooses the managed run boundary, file classes, retained set, trigger and allowed action. Link to that one policy from each participating stage's `CONTEXT.md`; each contract declares its exact temporary and output paths and downstream consumers. Paths are relative to the containing contract or policy, with the base stated explicitly.

A reusable policy may authorize cleanup after named conditions; do not add a fresh approval gate on every run when that authorization already covers it. Missing fields, a draft policy or an unresolved dependency mean **keep the affected files**, not guess. This feature does not change Restructure mode's inventory, approval or archive rules: classifying a file as Dead is not cleanup authorization.

## File classes

These describe lifetime, independently of the Catalog / Contract / Factory / Product roles used in an inventory.

| Class | Examples | Default retention when adopting a policy |
|---|---|---|
| Original inputs | Received media, raw transcripts, source datasets | Keep; use working copies. Never delete the owner's original. |
| Shared dependencies | Models, fonts, libraries, templates, common assets | Keep outside per-run cleanup, even if stored near a run. |
| Intermediate artifacts | Drafts, previews, extracted frames, stage handoffs | Keep until the policy trigger is met and every consumer releases them; retain any needed for recovery or provenance. |
| Temporary caches | Proxies, render scratch, reproducible downloads | Eligible only when explicitly run-owned, no longer in use, and reproducible from retained inputs and parameters. |
| Final deliverables | Accepted outputs, adopted assets, required source and parameters | Keep according to the owner's stated retention; a final delivery is not temporary just because it can be rebuilt. |

If a path has more than one role, use the longest required retention. Do not turn an original input or shared dependency into a cache by relabeling it.

## State the trigger, scope and retained set

Choose a trigger that fits the work: task completion, recorded delivery acceptance, an explicit downstream release, or a project retention period. An elapsed period needs an anchor event, duration, time zone and a recorded expiry, not a guess from a filename or modification time. No period or duration is prescribed here.

A trigger makes files candidates; it does not waive the other checks. Keep necessary source files, configuration/parameters, adopted assets, provenance and enough check/acceptance evidence to understand and recover the final work. State what can be rebuilt, from which retained inputs, and by which command or procedure. If that recovery basis is missing, hold those files. Recovery may require rerendering; do not promise exact regeneration or undo after permanent deletion.

Only the current run's explicitly managed files may be candidates. A policy names managed roots and the retained set; before acting, enumerate an exact action list within those roots. Never search other runs or the workspace for names such as `temp`, `old` or `cache` and delete by pattern. A directory name, stage pass, completed task or old date is not ownership evidence.

## Cleanup check

Before an authorized cleanup:

1. **Bound the operation.** Resolve candidate paths and managed roots to absolute paths. Reject anything outside the current run's authorized scope, including paths escaping through `..`, symlinks or Windows junctions. Do not follow directory links or act on their targets. Inspect directory contents before a recursive operation; a protected file blocks deletion of its parent.
2. **Check consumers.** Verify the selected trigger and the release of all downstream inputs, review/revision needs and known external consumers. Check contracts, links and hardcoded paths; stop on an unresolved consumer. Mere absence of local references is not proof of release. Do not clean files while a writer, render or other active process still uses them.
3. **Protect and enumerate.** Exclude original inputs, shared dependencies, final deliverables and the retained recovery/evidence set. Record the exact proposed paths and actions (delete or archive) and the basis for eligibility. If the adopted policy does not authorize that action for these paths, present this concrete list to the owner before acting. Archiving is also a move and must preserve or update consumers.
4. **Record the result.** After execution, record what actually happened, including retained/held files, errors and partial results; never report planned actions as completed. Keep the record and recovery basis outside the cleanup candidates. A failure stops further cleanup until its scope and result are understood.

No universal deletion command is supplied: the workspace's tools implement its exact policy. Do not create a scheduled cleanup job merely by adopting a retention period.

## Keep status and provenance readable

Cleanup must not erase the only evidence of completion. Before retiring an intermediate, retain a small run record naming the accepted deliverable, its check/acceptance evidence, the policy/trigger, released consumers and the recovery basis. Record the retired path as historical text with its removal date, not a live input or clickable link to a missing file. Keep a content hash where needed to distinguish adopted versions; do not copy sensitive source content into the log.

If a stage's output or `check.md` is retired, its contract must point to this retained completion record and explain the exception to presence-based status. Update active input paths and navigation only after consumers have switched to retained replacements, and rerun the link check. Preserve historical provenance; do not remove a reference merely to make deletion appear safe.

## Walk test

- With no adopted policy, or with a draft/missing field: no new cleanup takes place.
- Given a specific run: locate its temporary/output paths, retained set, trigger and action authority from its contract plus policy.
- A stage passes but its output is still a downstream input: hold it. Retention expiry must not override that hold.
- A candidate contains an original, shared asset, deliverable, active file or unresolved consumer: hold it; reject an out-of-scope path or directory-link escape.
- A released, run-owned cache meets the policy trigger and has a retained recovery basis: it may enter the exact authorized action list.
- After cleanup, another person can find what was accepted, what was removed/held, why, and how to resume or rebuild; active links and inputs still resolve.
