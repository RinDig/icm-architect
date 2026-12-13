# Decision tree — branch on a step's result, walk it with one script

Read this when the same process does not always run the same steps: a check passes or fails, a person or model answers a question, and the answer chooses what happens next. The tree is still folders and markdown; branching lives in frontmatter, and one standard-library walker follows it.

Do not restate the invariants or the other forms. Those live in `SKILL.md` and `forms.md`.

## When to use it

Use it when the work is **checked, repeatable, and chooses its own route**: a maintenance check that either fixes or ships, a build pipeline with early exits, a review whose answer sends the work back or forward, or a process that calls smaller process trees and returns.

Do **not** use it for real-time collaboration, high-concurrency multi-user serving, or work with no stable shape. A process that always runs the same steps in the same order is a Pipeline; adding a tree only adds machinery. A process that has never repeated is still a saved prompt or a single stage.

## What the tree is

A tree is a sequence whose next step is chosen at run time. It keeps the invariants rather than replacing them:

- one folder per node, each with its own `CONTEXT.md` contract (1, 4);
- order on disk, and numbered folders where order matters (3);
- every step ends at a check whose verdict is a file (6);
- a node loads only its own contract and inputs (7);
- state is on disk, so a stopped walk resumes from the files (9);
- a new tree is copied from a template (10).

It uses the three primitives directly: the ordered nodes are the **sequence**, `nodes/` is the **shelf** of same-shaped node folders, and the root `CONTEXT.md` plus `AGENTS.md` are the **catalog**. One script replaces the framework that branching would otherwise seem to need.

## Target tree

```
workspace/
├─ AGENTS.md              entry: what the tree is and how to run it
├─ CONTEXT.md             catalog: type: tree, start: nodes/01_...
├─ _templates/
│  └─ decision-node.md    blank starter; a new node is a copy
├─ _tools/
│  └─ walk.py             the one script this form needs
├─ nodes/                 the shelf: one folder per node
│  ├─ 01_triage/
│  │  ├─ CONTEXT.md       frontmatter + contract
│  │  ├─ output/          this node's product
│  │  ├─ check.md         verdict written by the walker
│  │  └─ answer.md        a judgment's answer, when this is a judgment
│  ├─ 02_fix/
│  └─ 03_ship/
└─ gaps/                  stops the tree does not cover, counted by fingerprint
```

Nodes can be flat in `nodes/` and reach each other by branch paths; branches make the tree, not nested folders. Nest only when a whole branch is a **subtree** worth calling and reusing. Do not create empty nodes or branches for outcomes that have not happened.

The root `CONTEXT.md` is the catalog. It names the start and nothing else that belongs in a node:

```markdown
---
type: tree
start: nodes/01_triage
---

# Maintenance check - the tree

Start at `nodes/01_triage`; the walker follows the branches from there.
```

## The node file

A node is a folder whose `CONTEXT.md` carries a small frontmatter header and the usual contract. The header says what kind of node it is:

| `type:` | Carries | The walker does |
|---|---|---|
| `step` | `command`, `on_pass`, `on_fail` | runs the command, writes `check.md`, follows the branch |
| `judgment` | `question`, `options`, optional `answer` | reads the answer file and follows its option; no answer stops the walk |
| `leaf` | nothing | reports done |
| `subtree` | `tree`, optional `next` | walks another tree, then resumes at `next` in the caller |

Branch targets are relative paths to node folders (or to their `CONTEXT.md`). A target may point outside the current folder, as long as it stays inside the tree.

### Step

```markdown
---
type: step
command: python _tools/run_checks.py
on_pass: ../03_ship
on_fail: ../02_fix
---

# 01_check - run the maintenance checks

One job: run the checks and let the exit code decide.

## Inputs
- Working (this run): `input/`

## Process
1. Run `python _tools/run_checks.py` from the tree root.

## Outputs
- `output/report.md`

## Check
The command's exit code: 0 passes, anything else fails. The walker writes `check.md` here.
```

A step may use `next:` instead of `on_pass:` and `on_fail:` when both outcomes go to the same place, and may omit either branch. If a verdict has no branch, the walk stops and writes a gap; it never improvises a route. An existing `check.md` is reused on a rerun.

### Judgment

```markdown
---
type: judgment
question: Does the draft make the argument in the brief?
answer: answer.md
options:
  yes: ../04_ship
  revise: ../02_revise
  stop: ../05_stopped
---

# 03_review - a person decides

One job: answer the question and record the answer.

## Inputs
- Working (this run): `../02_draft/output/draft.md`
- Reference (every run): `../../_shared/voice.md`

## Process
1. Read the draft against the brief.
2. Write the chosen option's key on the first line of `answer.md`.

## Outputs
- `answer.md`

## Check
A person writes `answer.md`; the first line must be one of the keys under `options:`.
```

A model may be started here, but only here. If `answer.md` is missing, the walker prints the question and the options and exits with "judgment needed". If the answer names no option, the walker writes a gap rather than guessing.

### Leaf

```markdown
---
type: leaf
---

# 05_done - nothing left to do

The run is complete. State what exists; do not add a next step.

## Check
A person confirms the named artifact exists and the run is closed.
```

The leaf still has a contract and a `## Check` section, because every node keeps invariant 6. Its check may be as simple as "a person confirms the named artifact exists".

### Subtree

```markdown
---
type: subtree
tree: ../../_shared/checks
next: ../05_done
---

# 04_verify - call the shared check tree

One job: run the shared check tree and return here.

## Check
The child tree stops at its own leaf; a stop before that propagates to this caller unchanged.
```

The child tree starts at its own `start:` and walks until it reaches a leaf, then control returns to the caller's `next:`. A stop inside the child propagates unchanged, so the parent does not hide a broken or waiting subtree.

## The walker

Copy `walk.py` from `scripts/` into the workspace's `_tools/`. It uses the standard library only.

```bash
python -I _tools/walk.py check .      # validate without running anything
python -I _tools/walk.py .            # walk from the tree's start node
python -I _tools/walk.py . --fresh    # ignore old verdicts and answers
python -I _tools/walk.py . --gaps gaps
```

Commands run from the tree root, so a contract names them the same way a Pipeline does. The walker re-derives its position from files on disk: an existing `check.md` or `answer.md` is the record that a node is finished. Delete that file to make the same node run again, or pass `--fresh` to ignore all of them for one walk.

`walk` follows the path it takes. Run `check` first when the tree has changed, so a broken branch that this run would not reach is still caught. `check` is the walk test as a script. It verifies that every branch target exists, every node has a contract with a `## Check`, every `step`, `judgment` and `subtree` has the fields its kind needs, every node is reachable from `start:`, and no node is orphaned. It also checks each subtree's catalog and nodes. It never executes a command or needs an answer.

### Exit codes

| Code | Name | Meaning |
|---|---|---|
| `0` | leaf | A leaf was reached; the run is done. |
| `1` | usage | Bad arguments or an unreadable tree; nothing was walked. |
| `2` | tree broken | A branch target is missing or a node cannot be followed; fix the tree. |
| `3` | judgment needed | The walk stopped at a judgment with no `answer.md`. |
| `4` | open question | A gap file was written; the tree does not cover this stop. |
| `5` | loop detected | A node was revisited in the same walk. |

The code is the handover: an unattended runner can look at `$?`, report the reason, and leave the workspace ready for the next person or model.

## The gap loop

A stop the tree does not cover writes a **gap** file under `gaps/` instead of improvising. A gap records the node, the reason, the first and last time it was seen, and a `count:`. Gaps with the same node and reason share one file, so recurring stops climb in count.

The gap is not a new route. It is an open question for the tree:

1. A person reads the open gaps, highest `count:` first.
2. Recurring gaps become change requests for the tree: add the missing node, branch or check, or state why the stop is correctly out of scope.
3. The change goes through a person and the normal check, then the gap is marked `status: fixed` or retired.

A small separate tree can do steps 1 and 2, turning its own gaps into proposed changes. Keep that maintenance tree apart from the tree it edits, so fixing the process is itself a checked, reviewable run.

## Walk test (this form)

A cold agent, no memory of the tree:

1. Open `AGENTS.md` and `CONTEXT.md`. Can it name the start node and the command that walks the tree?
2. Run `python -I _tools/walk.py check .`. Does it pass with no orphan nodes and no missing branch targets?
3. Open one step. Does it name its command, the branches it needs, its input, its output and its check?
4. Open one judgment. Is the question answerable from this node's inputs alone, and does every option name a real next node?
5. Stop at a judgment and write an invalid answer. Does the walker write a gap and exit `4` instead of guessing?
6. Fix the tree and rerun. Does the walk resume from the files rather than starting over?
7. Does one node's contract plus its inputs stay under about 8,000 tokens?

If a step fails, fix the tree, not the walker. A tree that needs the walker to be clever is not yet a tree.

## Failure modes

- A branch target that looks right but starts with the wrong relative base. Resolve it from the node's folder, not the workspace root (the walker does).
- A judgment whose options do not cover what people actually answer. Add the option or narrow the question; do not hide the mismatch in prose.
- A step that writes no output and leaves only an exit code. Keep the verdict, but also keep the artifact a person can open.
- A subtree that swallows a stop. Propagate the child's exit code; the caller is not a place to recover silently.
- Gaps treated as a backlog of prompts. A gap is a missing part of the tree, not an invitation for the next model to invent one.
- A loop used as a retry without a bound. The walker reports the first revisit; a retry that must repeat belongs in one step with its own counter and check.
