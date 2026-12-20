# {NN}_{stage-name} - {the job in five words}

One job: {the single thing this stage does}.

## Inputs
- **Required — Working:** `{exact/path}` ({what this run must provide})
  - If no working input is required, write: None.
- **Required — Reference:** `{exact/path}` ({constraint or guidance needed})
  - If no reference input is required, write: None.
- **Optional — Reference:** `{exact/path}` ({when to use it and what happens if absent})
- **Optional — Example:** `examples/` ({one real input and one good output from a run worth matching})

List exact paths. Do not make the agent search for inputs.

## Prerequisites
- {Required tool, approval, access, or resource, and how its availability is established. If none, write: None.}

If a required prerequisite is unavailable, stop before execution. State what is missing and what must happen to resolve it.

## Do NOT load
{Anything an eager agent would wrongly pull in: other stages' references, prior runs, the whole `_shared/` folder}.

## Process
1. Confirm required inputs and prerequisites are available.
   - If required information or an input is missing, mark the stage incomplete.
   - If a required external prerequisite is unavailable, mark the stage blocked.
   - State what is missing and what must happen before execution can begin.
2. {Transform, following the reference constraints. A step that is code names its command, run from the workspace root: Run `python _tools/{script}.py {args}`.}
3. {Hard limits worth restating: length, count, format.}
4. If execution fails, preserve existing valid outputs, record the failure and its cause, and do not advance. Resume only after resolving the cause.

## Outputs
- `{artifact}.md` -> `output/`
- `{artifact}` -> `output/` — {final, provisional, or intermediate; identify any downstream consumer if applicable.}

{For a shelf of notes rather than an executable stage, replace Process and Check with the note structure and requirements from `_meta/schema.md`. Do not invent execution steps, prerequisites, or completion checks that do not apply.}

Do not treat an incomplete or unchecked output as passed.

## Check
{Who or what checks, as one concrete act: a person reads it aloud / `_tools/{script}.py` confirms the totals / a small model answers {question}. A check that isn't a person writes `check.md` beside the output, first line `pass` or `fail: <why>`.}

A failed check requires correction and a new check. The next stage reads the output only after the check passes.
