# ICM Core

The detail behind the invariants, from the ICM paper (arXiv:2603.16021) and production workspaces. Read this when writing contracts, arguing a structural call, or checking a workspace against the method.

Contents: Five-layer hierarchy · Contract format · Naming · Library rules · Configuration lifecycle · Structural relationships and integrity · Keeping steps small

## The five-layer context hierarchy

| Layer | Typical file | Question it answers | Role | Size |
|---|---|---|---|---|
| L0 | `AGENTS.md` | Where am I? | routing | 300–800 tokens |
| L1 | root `CONTEXT.md` | Where do I go? | routing | 200–500 tokens |
| L2 | stage `CONTEXT.md` | What do I do? | **the control point** | 200–500 tokens |
| L3 | `references/`, `_shared/` | What rules apply? | factory (stable) | 500–2k tokens |
| L4 | `output/`, run artifacts | What am I working with? | product (per-run) | varies |

The five layers describe the context hierarchy, not a requirement that every workspace instantiate every layer as a separate folder or file. Apply the layers according to the selected form and the work's actual needs.

- L0–L2 are the catalog: small, stable, no content payload.
- L2 is the control surface of the whole system. Its Inputs section is what makes context selection explicit, editable, and auditable instead of left to agent judgment.
- L3 vs L4 is the factory/product split. L3 is the recipe (voice.md, design-system.md, schema.md); L4 is the ingredients and the dish (research-output.md, draft.md).
- A large L3 collection gets its own internal `CONTEXT.md` router: the L1 routing pattern applied recursively, inside any folder that grows past easy scanning.

## Contract format

Every working folder carries a `CONTEXT.md` shaped like this (copy from `assets/templates/stage-CONTEXT.md`):

```markdown
# 02_script - turn research into a script

One job: write the script from the research output.

## Inputs
- Working (this run): `../01_research/output/research.md`
- Reference (every run): `../../_shared/voice.md`
- Reference (every run): `references/structure.md`

Do NOT load: other stages' references, earlier runs, the whole `_shared/` folder.

## Process
1. Confirm required inputs and prerequisites are available.
   - If required information or an input is missing, mark the stage incomplete.
   - If a required external prerequisite is unavailable, mark the stage blocked.
   - State what must be resolved before execution can begin.
2. Draft to the structure in structure.md, in the tone of voice.md.
3. Keep it under 90 seconds spoken.

## Outputs
- `script_draft.md` -> `output/`

## Check
A person reads the draft aloud and confirms the argument order survived from research. Edit in place; the next stage reads whatever is here.
```

Rules: inputs are exact backticked paths, split working vs reference. The process is numbered and short; constraints live in L3 files, not restated here, and a step that is code names its command. Commands run from the workspace root and say `python`; use `python3` or `py` where that is the name. Exactly one check, stated as something a person, a script or a small model does, never a vague "review". A check that isn't a person writes `check.md` beside the output, first line `pass` or `fail: <why>`.

## Naming

- The entry file is `AGENTS.md`. A tool that reads another name gets a one-line pointer, never a second copy (syntax as of October 2026): `CLAUDE.md` holds `@AGENTS.md` for Claude Code; `GEMINI.md` holds `@./AGENTS.md` for Gemini CLI; anything else gets a file that says "Read AGENTS.md first."
- Stage folders: `NN_kebab-name` (`01_research`). Ordinal-only prefixes (`00-tracker.md`) for ordered files inside a folder.
- Underscore folders are about the workspace, not of the work, and sort to the top: `_shared/` (the factory), `_templates/`, `_tools/` (scripts), `_meta/` (schema and rules), `_archive/`.
- Records and nodes: kebab-case slugs for machine-facing files, or Title Case where a person browses daily (an Obsidian vault). Pick one per workspace and write the choice into the schema; drift between schema and files is the most common decay.
- Typed content files may prefix their type: `data-customer-list.md`.
- Templates are blank, named for what they produce, and live together: `_templates/pilot-brief.md`.

## Library rules

- **The catalog holds no books.** Routing files point at everything and store almost nothing. When a routing file grows, it is absorbing payload: move the payload to a shelf.
- **One home per fact; a link beats a copy.** Duplication is how structures rot.
- **Generated indexes are never hand-edited.** An index built from frontmatter by a script (`_tools/index.py`) cannot drift; a hand-curated one always does.
- **The structure is the documentation.** If something needs explaining, the explanation goes in that folder's `CONTEXT.md`, not in a wiki elsewhere and not in anyone's head. A new collaborator should understand the pipeline by reading the CONTEXT files top to bottom, without running anything.
- **Method and instance live apart.** The blank, reusable template of a structure is a different artifact from any filled-in deployment of it. When a structure proves out, extract the template before it tangles with the data.
- **Working sessions end in artifacts.** A workshop, interview, or planning call that produces only slides has failed the structure; it should end with files the structure can shelve.

## Configuration lifecycle

Before scaffolding, identify the variables and prerequisites the workspace needs. Do not turn every variable into a questionnaire question.

Classify each configuration item or requirement:

- **Persistent:** applies across runs, such as a preferred output format or established voice.
- **Run-specific:** supplied for one execution, such as a topic or source file.
- **Derived:** determined from other inputs, such as an output filename.
- **Prerequisite:** exists outside the workspace, such as installed software, an available tool, or an account permission.
- **Secret:** sensitive credentials or tokens. Never write these into Markdown workspace files. Obtain secrets through the runtime's approved secure configuration mechanism. Refer to the mechanism by name or environment-variable name, never by value.

Assign every required item a source or availability condition: an existing canonical reference, persistent configuration, the current run, a derivation rule, or an external prerequisite. Do not leave required variables with an unspecified source.

Ask for persistent configuration once and preserve it in the appropriate factory location. Ask for run-specific information at the point where a run begins or where the relevant stage needs it.

Create a questionnaire only when the number or complexity of persistent settings justifies one. A few settings can be collected conversationally. If there are no persistent settings to collect, do not create an empty questionnaire.

Evaluate readiness at the level of the stage that needs the information:

- **ready:** all required inputs and prerequisites are available.
- **incomplete:** required information has not yet been supplied or derived; preparation and independent work may continue, but the affected stage cannot begin.
- **blocked:** a required external prerequisite, permission, or capability is unavailable, or a required check has failed. State what must be resolved.

A blocked stage must identify its blocking cause: unavailable prerequisite, failed required check, or another unmet external condition. Do not report these causes interchangeably.

Missing optional inputs or integrations produce a warning, not a block. A blocked stage does not automatically block independent stages. Never mark a workspace ready merely because its folders and files exist.

## Structural relationships and integrity

Distinguish three kinds of relationships. A relationship does not imply another kind unless the workspace explicitly says so.

- **Execution:** one stage must complete before another can proceed.
- **Information:** one artifact refers to, cites, or uses another artifact.
- **Ownership:** one location is authoritative for an object, fact, or configuration.

Use the existing conventions to express these relationships:

- Pipeline stages and their handoffs express execution.
- Relative links and `consumes` / `produces` fields express information flow.
- Canonical locations and ownership sections express ownership.

Document each relationship in the direction appropriate to its meaning: execution dependencies identify what must finish first; information relationships identify what consumes or produces an artifact; ownership identifies the authoritative home. Do not infer one relationship from another.

Use one canonical home for each maintained fact. Intentional copies are permitted for historical snapshots, frozen reproducibility inputs, external compatibility, or published exports. Identify their origin and purpose. Snapshots and frozen inputs preserve their historical contents; they are not automatically updated when the canonical source changes.

Validate relationships according to the workspace form, using `references/forms.md`. Do not impose a universal execution graph or require every form to be acyclic.

When a canonical object, contract, or shared configuration changes, identify the dependent stages, artifacts, and references that may need review. Update affected references or record why they remain valid.

## Keeping steps small

A step's full context (entry file, contract, references, inputs) should stay under about 8,000 tokens. That keeps every load auditable. A monolithic everything-prompt for the same pipeline typically runs 30k–50k tokens, most of it irrelevant to the current step; ICM never loads those tokens rather than compressing them later. If a step's context balloons, split the stage, tighten the Inputs list, or push detail down into an L3 file the contract points at but doesn't inline.