# ICM Acceptance Criteria

These criteria evaluate whether a generated or restructured workspace faithfully applies the ICM methodology.

They are acceptance checks, not a requirement that every workspace contain every possible structure. Apply only the criteria relevant to the selected form and declared requirements.

## 1. Workspace structure

- [ ] The workspace has a clear entry point with concise routing instructions.
- [ ] Each folder has one identifiable job.
- [ ] The structure is no larger or more complicated than the work requires.
- [ ] Working stages have contracts describing inputs, process, outputs, and checks.
- [ ] Stable factory instructions and templates are separated from run-specific products and artifacts.

## 2. Configuration and readiness

- [ ] Persistent configuration has a canonical home and is not repeatedly requested.
- [ ] Run-specific information is collected at the point of use.
- [ ] Derived values have an identified derivation rather than being requested unnecessarily.
- [ ] Prerequisites identify what must be available and how availability is established.
- [ ] Secrets are obtained through an approved secure configuration mechanism, never stored as credential values in workspace Markdown.
- [ ] Missing required information is distinguished from unavailable external prerequisites.
- [ ] Optional omissions do not block work unless a documented condition makes them required.
- [ ] Failed required checks are distinguished from incomplete information and unavailable prerequisites.

## 3. Relationships and integrity

- [ ] Execution, information, and ownership relationships are distinguishable.
- [ ] Relationships are documented in the direction appropriate to their meaning.
- [ ] Information references resolve to their intended artifacts or sources.
- [ ] Each maintained fact has an identifiable authoritative home.
- [ ] Intentional copies identify their origin and purpose.
- [ ] Change-impact paths identify affected consumers, contracts, and references.
- [ ] Cycles are rejected only where the relevant execution model requires acyclicity.

## 4. Stage execution and checks

- [ ] A stage begins only when its required inputs and prerequisites are available; incomplete or blocked stages do not execute.
- [ ] A failed check does not count as a passed stage.
- [ ] A failed stage records what must be corrected and rechecked.
- [ ] Independent work can continue when another stage is incomplete or blocked.
- [ ] Resume behavior is determined from workspace artifacts and check evidence, not assumptions from conversation history.

## 5. Context and maintainability

- [ ] The entry file routes rather than duplicating detailed content.
- [ ] Context is loaded progressively; unnecessary material is not included in every stage.
- [ ] Links and paths resolve.
- [ ] Generated indexes are treated as generated artifacts, not manually maintained canonical sources.
- [ ] A new agent can identify where to begin and what to do next without relying on the original conversation.

## 6. Form-specific validation

Apply the relevant checks from `references/forms.md`.

- [ ] Pipeline: required execution dependencies and handoffs are valid.
- [ ] Record library: record references and ownership conventions are valid.
- [ ] Knowledge bundle: provenance, citations, and source references are valid.
- [ ] Context map: process/data-asset relationships and governance are traceable.
- [ ] System map: object relationships, process effects, ownership, and change-impact paths are traceable.

## 7. Acceptance outcome

A workspace passes when all applicable required criteria are satisfied.

For each failure, record:
- The affected file, stage, artifact, or relationship.
- The violated criterion.
- Whether the problem is missing information, an unavailable prerequisite, a broken reference, an ownership ambiguity, or an actual execution dependency cycle.
- The correction needed.

Do not mark a workspace as passing merely because its folders and files exist.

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