# {Workspace name}

{One sentence: what this workspace is and what leaves it.}

## Where things live

| Folder | What it holds |
|---|---|
| `stages/` | the pipeline, in execution order |
| `_shared/` | factory: rules and reference that never change per run |
| `_templates/` | blank starters: new work is a copy, not a blank page |
| `_tools/` | scripts the stages call; `links.py` checks every link and input path |
| `setup/` | one-time factory configuration |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| starting a new run | [01_{name}](stages/01_{name}/CONTEXT.md) | the stage's check |
| the previous stage passed its check | next numbered stage | the stage's check |
| a stage's check failed | that same stage | resolve the failure and rerun its check |
| a required input or prerequisite is missing | the affected stage's `CONTEXT.md` | resolve the missing requirement before starting that stage |
| asked to resume work | inspect stage outputs and `check.md` files; continue from the earliest stage with unfinished work or an unresolved check | resolve that stage before proceeding downstream |
| asked for status | scan `stages/*/output/` and any `check.md` | report completed, incomplete, failed, and blocked stages |
| setting up for a new user | [questionnaire](setup/questionnaire.md) | answers written to `_shared/` |

## Readiness and status

- **Ready:** required configuration, inputs, and prerequisites are available.
- **Incomplete:** required information or input has not yet been supplied or resolved. Independent preparation may continue, but the affected stage cannot begin.
- **Blocked:** a required external prerequisite is unavailable, or a required check has failed. State what must be resolved before work can continue.
- **Passed:** the stage's check has passed; the next stage may begin.

Determine status from workspace artifacts and checks, not assumptions or conversation history.

## The one rule

Nothing moves to the next stage until the last one's check passes. A failed check must be resolved and rerun; never treat missing evidence as a pass.
