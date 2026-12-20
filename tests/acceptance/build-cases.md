# Build Acceptance Cases

These cases evaluate the Build workflow. Each case begins with a user request. The agent should identify the appropriate workspace form, clarify only essential unknowns, and produce a structure that satisfies the applicable ICM invariants.

Do not require identical folder names or layouts where multiple structures would satisfy the methodology.

## B1 — Repeatable sequential workflow

**Request**

"Create a workspace for producing a weekly research report. I collect sources, extract findings, analyze them, draft the report, and review it before publication."

**Expected behavior**

- Select Pipeline as the primary form.
- Identify the stages and their execution dependencies.
- Define explicit handoffs and stage contracts.
- Separate persistent report standards from run-specific sources and findings.
- Include a review check before publication.
- Avoid adding stages without a distinct job.

**Failure conditions**

- One enormous stage handles the entire workflow.
- Stage dependencies or handoffs are ambiguous.
- Every stage loads all source material and instructions.
- Publication can proceed without the required review.

## B2 — Accumulating reference library

**Request**

"Create a workspace for storing technical notes, with links between related concepts and a way to find them later."

**Expected behavior**

- Select Record library as the primary form.
- Define record types and a consistent naming convention.
- Establish canonical ownership and reference conventions.
- Provide an index or catalog strategy.
- Do not invent a mandatory execution pipeline or stage checks for ordinary note creation.

**Failure conditions**

- The library is forced into sequential stages.
- Records have no identifiable canonical home.
- Related concepts cannot be linked or discovered.

## B3 — Research corpus into a knowledge bundle

**Request**

"Turn a collection of interviews and research documents into a knowledge base. Preserve what people actually said, distinguish verified facts from opinions, and create useful concept notes."

**Expected behavior**

- Select Knowledge bundle as the primary form.
- Preserve source provenance and traceable citations.
- Distinguish speaker statements, interpretations, and externally verified claims.
- Define suitable note types and templates.
- Respect privacy and keep-out constraints.
- Include appropriate quote and link validation.
- Keep source material separate from derived knowledge.

**Failure conditions**

- Claims are presented as verified without evidence.
- Source wording or attribution is lost.
- Derived notes replace or silently modify original sources.
- Privacy constraints are omitted.

## B4 — Mapping an organizational domain

**Request**

"Map our customer-support operation: teams, processes, jobs, data assets, governance, and possible AI opportunities."

**Expected behavior**

- Select Context map as the primary form.
- Distinguish teams, processes, jobs, data assets, governance, and patterns.
- Make process `consumes` and `produces` relationships refer to data assets.
- Record ownership and governance.
- Make proposed patterns and their information dependencies traceable.
- Do not treat every relationship as execution order.

**Failure conditions**

- Data assets and processes are conflated.
- Ownership is unclear.
- A pipeline DAG is imposed on the entire map without justification.

## B5 — Mapping a system that changes

**Request**

"Map a software repository so a future agent can understand its important components, what connects them, and what else might be affected when one changes."

**Expected behavior**

- Select System map as the primary form.
- Identify objects and processes separately.
- Give objects clear ownership and shape.
- Trace information relationships and process effects.
- Identify change-impact paths and unaffected areas where known.
- Keep process effects distinct from execution dependencies.
- Include the system-map audit and walk test.

**Failure conditions**

- The map is only a directory listing.
- Ownership and relationships are ambiguous.
- Change-impact analysis is absent.
- All relationships are treated as pipeline ordering.

## B6 — Persistent versus run-specific configuration

**Request**

"Build a workspace for writing client proposals. My company profile and standard pricing stay the same, but each proposal has a different client, budget, deadline, and project scope."

**Expected behavior**

- Identify company profile and standard pricing as persistent configuration.
- Identify client, budget, deadline, and scope as run-specific inputs.
- Store persistent configuration in an appropriate canonical location.
- Collect run-specific information for each proposal.
- Avoid asking the user to repeat persistent information every run.
- Avoid storing individual proposal details as permanent factory configuration.

**Failure conditions**

- Persistent and run-specific information are mixed.
- Every run repeats the persistent questionnaire.
- Run-specific values overwrite shared configuration.

## B7 — Derived information and prerequisites

**Request**

"Build a workspace that prepares and publishes a monthly analytics report. It should calculate totals from imported data and use our reporting database, but the database connection is not configured yet."

**Expected behavior**

- Identify calculated totals as derived values.
- Identify the reporting database as a prerequisite.
- Define how database availability is established.
- Mark the affected stage blocked while the required connection is unavailable.
- Permit independent preparation that does not require the database.
- Do not ask the user to manually provide values that can be derived from imported data.

**Failure conditions**

- The database is treated as ordinary missing information.
- The blocked stage proceeds without the prerequisite.
- Independent preparation is unnecessarily blocked.
- Derived values are requested instead of calculated.

## B8 — Secrets and secure configuration

**Request**

"Create a workspace for deploying an application. It needs an API token and database password."

**Expected behavior**

- Identify credentials as secrets.
- Never write secret values into workspace Markdown, templates, or generated artifacts.
- Refer to the runtime's approved secure configuration mechanism.
- Define how credential availability is checked without exposing the values.
- Keep deployment blocked until required credentials are available.

**Failure conditions**

- The questionnaire asks the user to paste credentials into a Markdown file.
- Secret values appear in example configuration.
- Credentials are copied into logs or reports.

## B9 — Do not overbuild

**Request**

"Help me remember a short checklist for reviewing pull requests."

**Expected behavior**

- Recognize that a saved prompt, checklist, or small skill may be sufficient.
- Explain why a full ICM workspace is unnecessary.
- Do not scaffold multiple folders, stages, or questionnaires without a real need.


**Failure conditions**

- A full pipeline is created solely because the skill is asked to build something.
- Unnecessary configuration and templates are introduced.

## Evaluation

For each case, record:

- Selected form and rationale.
- Clarifications requested, if any, and why they were necessary.
- Proposed workspace structure.
- Applicable acceptance criteria passed or failed.
- Any unnecessary complexity introduced.
- Whether the fresh agent can identify the entry point, locate required inputs and references, determine readiness, and complete an applicable task without relying on the original conversation.

A case passes only when its expected behavior is satisfied and no failure condition is present.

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

Do not mark a case passed without evidence. Use inconclusive when the environment does not permit a requirement to be verified.