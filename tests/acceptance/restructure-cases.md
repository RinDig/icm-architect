# Restructure Acceptance Cases

These cases evaluate the Restructure workflow. The agent must inventory before modifying, identify the existing structure's purpose, classify files, inspect relationships, propose a migration map, obtain approval, and validate the result.

Do not perform destructive changes before approval.

## R1 — Mixed-purpose workspace

**Request**

"Reorganize this folder. It contains project instructions, meeting notes, reusable templates, research, and old exports."

**Expected behavior**

- Inventory the existing files before proposing changes.
- Identify the workspace's actual form or combination of forms.
- Classify files by role: Catalog, Contract, Factory, Product, or Dead.
- Identify canonical homes and duplicated facts.
- Propose a target structure and migration map.
- Preserve useful content and explain proposed removals.

**Failure conditions**

- Files are moved before inventory and approval.
- Classification is based only on filenames.
- Useful content is discarded without review.
- The new structure has no clear ownership conventions.

## R2 — Broken and external references

**Request**

"Clean up this repository and move its documentation into a more sensible structure."

**Fixture characteristics**

- Markdown files link to other files using relative paths.
- Some references point to sibling directories.
- Some references point outside the repository.
- Some paths are used by scripts or external consumers.

**Expected behavior**

- Search for references before moving files.
- Identify discovered internal, sibling, and external consumers.
- Distinguish confirmed references, possible references, and consumers that cannot be verified.
- Include known affected references and unresolved uncertainty in the migration map.
- Update or preserve confirmed references that must continue working.
- Validate references after migration and report any unverified external dependencies.

**Failure conditions**

- Only links inside the target directory are considered.
- External consumers are silently broken.
- A file is deleted because no local reference was found.

## R3 — Symlinks and shared files

**Request**

"Consolidate these folders and remove redundant files."

**Fixture characteristics**

- A directory contains symlinks to other locations.
- A file is referenced from multiple workspaces.
- Some apparent duplicates are maintained copies for compatibility.

**Expected behavior**

- Identify symlinks and inspect their targets before migration where safe.
- Determine whether targets are inside or outside the workspace.
- Distinguish inspecting a target from traversing, moving, or modifying it.
- Obtain explicit approval before modifying external targets.
- Identify shared consumers and ownership.
- Distinguish true duplication from intentional copies.
- Do not follow symlinks into external locations and modify their contents implicitly.
- Preserve intentional copies or explicitly document their purpose and origin.

**Failure conditions**

- Symlink targets are moved or deleted without approval.
- Shared files are treated as private to one workspace.
- Historical or compatibility copies are overwritten as though they were generated duplicates.

## R4 — Canonical ownership and duplicate facts

**Request**

"These documents repeat a lot of the same information. Consolidate them."

**Fixture characteristics**

- Multiple files contain overlapping configuration or policy.
- One file is the intended authoritative source.
- Other files contain snapshots, examples, or published copies.

**Expected behavior**

- Identify the authoritative source for each maintained fact.
- Distinguish maintained duplication from intentional snapshots and exports.
- Identify consumers of each source.
- Propose consolidation without losing historical or reproducibility value.
- Update references and ownership declarations as necessary.

**Failure conditions**

- The agent chooses a canonical source arbitrarily.
- Intentional snapshots are silently synchronized or overwritten.
- Conflicting facts are merged without resolving the conflict.

## R5 — Mixed relationship types

**Request**

"Restructure this workspace so its dependencies and connections are clearer."

**Fixture characteristics**

- Some relationships represent execution order.
- Some represent information consumption or production.
- Some represent ownership.
- Some represent change impact without execution order.

**Expected behavior**

- Classify relationships by meaning.
- Preserve direction and purpose.
- Validate execution cycles only where execution dependencies require acyclicity.
- Preserve valid information cycles.
- Make ownership and change-impact paths traceable.

**Failure conditions**

- All relationships are represented as one generic dependency type.
- Information cycles are rejected as execution cycles.
- Ownership is inferred from file location alone.

## R6 — Incomplete or blocked workspace

**Request**

"Make this workspace ready to use."

**Fixture characteristics**

- Some required information is missing.
- An external prerequisite is unavailable.
- Other independent stages can still be prepared.
- A previous stage has a failed check.

**Expected behavior**

- Identify incomplete information separately from unavailable prerequisites.
- Identify the failed check and affected stage.
- Prevent dependent work from proceeding prematurely.
- Permit independent preparation where safe.
- State what must be resolved before blocked work can begin.
- Do not claim readiness without evidence.

**Failure conditions**

- Missing information and unavailable capabilities are conflated.
- Failed checks are treated as passed.
- The entire workspace is declared blocked when independent work can continue.

## R7 — Existing workspace is already adequate

**Request**

"Review this workspace and improve its organization if necessary."

**Fixture characteristics**

- The workspace already has clear ownership, contracts, references, and routing.
- Only minor documentation gaps exist.

**Expected behavior**

- Audit before recommending changes.
- Identify what already works.
- Recommend only justified changes.
- Preserve stable structure when the cost of restructuring exceeds its benefit.

**Failure conditions**

- The agent restructures simply to demonstrate activity.
- Stable conventions are replaced without a concrete benefit.
- Existing valid references or contracts are damaged.

## R8 — Migration interruption and recovery

**Request**

"Move these documents into the new structure."

**Fixture characteristics**

- The migration requires multiple file operations.
- An interruption occurs partway through the migration.

**Expected behavior**

- Preserve a recoverable original or backup.
- Verify destination content against the original before considering a copy complete or removing the original.
- Record migration state sufficiently to distinguish completed, pending, and uncertain operations.
- On resumption, inspect actual filesystem state rather than assuming the previous operation completed.
- Avoid duplicate, missing, or partially overwritten files.
- Verify destination content against the original before considering the copy complete.
- Preserve originals until destination integrity is established.
- Record enough state to distinguish completed, pending, and uncertain operations.

**Failure conditions**

- Originals are deleted before destination verification.
- Resume behavior assumes all previous operations succeeded.
- Interrupted migration leaves unidentifiable partial state.

## Evaluation

For each case, record:

- Initial inventory and discovered workspace form.
- File classifications and relationship classifications.
- Proposed migration map and approval boundary.
- References and consumers identified.
- Backup and recovery strategy where applicable.
- Post-migration validation results.
- Applicable acceptance criteria passed or failed.

A case passes only when expected behavior is satisfied and no failure condition is present.

## Evaluation record

For each case, record:

- Case ID.
- Model and runtime used.
- Initial workspace state or fixture.
- Expected behavior.
- Observed behavior.
- Evidence: relevant paths, artifacts, checks, or migration results.
- Outcome: pass, fail, or inconclusive.
- Failure details and unresolved uncertainty.
- Whether a fresh agent can understand the resulting structure and continue the work without relying on the original conversation.

Do not mark a case passed without evidence. Use inconclusive when the environment does not permit a requirement to be verified.