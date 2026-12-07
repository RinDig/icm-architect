# {Workspace} - file lifecycle policy (optional)

Status: draft - no cleanup authorized until the owner adopts a completed policy.

Delete this template from the plan if no lifecycle policy is wanted. Keep one filled policy in the workspace and link to it from participating stage contracts. Omit unused fields only by explicitly stating why they do not apply.

## Scope and authority
- Owner / adoption evidence: {who adopted which version, and where that decision is recorded}.
- Path base: {directory against which this policy's paths resolve}.
- Run identifier and exact managed roots: {one current run; no other runs or shared roots}.
- Allowed action and executor: {delete or archive, by whom/which tool; no implied schedule}.

## Paths and retention

| Class | Exact paths or run-owned roots | Retain / eligibility rule |
|---|---|---|
| Original inputs | {paths} | Keep originals; identify any working copies separately. |
| Shared dependencies | {paths, including any within a managed root} | Exclude from run cleanup. |
| Intermediate artifacts | {paths} | {trigger plus consumer release; identify adopted/recovery files to keep}. |
| Temporary caches | {paths} | {trigger plus release and reproduction basis}. |
| Final deliverables | {paths} | {owner-selected retention; no default expiry}. |

## Trigger and dependency evidence
- Trigger: {task complete, delivery accepted, downstream release, or retention expiry; choose and define}.
- Evidence: {actual completion/acceptance/release record; a stage pass alone is not permission}.
- If time-based: {anchor event, duration, time zone, computed expiry; otherwise state not applicable}.
- Consumers and release evidence: {stage contracts, review/revision needs and known external consumers; unknown means hold}.

## Retained recovery basis and completion status
- Keep: {necessary sources, adopted assets, parameters/configuration, provenance and acceptance/check evidence}.
- Rebuild/resume procedure: {command or documented steps using retained inputs; limits to reproduction}.
- Completion record: {retained path outside candidates; how contracts locate status after intermediates are removed}.

## Cleanup record
- Record location: {outside all candidate paths}.
- Before action: {run ID, policy version, trigger evidence, exact candidate paths/actions, exclusions/holds, consumer release and recovery basis; owner approval only if not already authorized}.
- After action: {timestamp, exact paths actually deleted/archived and archive destinations, retained/held files, failures/partial results, retained completion and recovery pointers; hashes where needed}.
- Verify: {protected files remain, active links/inputs resolve, completion is readable; record the actual result}.

Unfilled fields disable cleanup for the affected scope. Resolve paths and reject escapes, symlinks/junction targets and active files before any recursive operation. A retention period never overrides an unresolved consumer or protected file.
