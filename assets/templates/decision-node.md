---
type: {step | judgment | leaf | subtree}
command: "{command run from the tree root}"        # step
on_pass: "{../NN_next-on-pass}"                    # step
on_fail: "{../NN_next-on-fail}"                    # step
question: "{the question a person or model answers}"  # judgment
answer: answer.md                                  # judgment
options:                                           # judgment
  "{key}": "{../NN_next}"
tree: "{../../path-to-subtree}"                    # subtree
next: "{../NN_after-return}"                       # subtree
---

# {NN}_{node-name} - {the job in five words}

One job: {the single thing this node decides or does}.

## Inputs
- Working (this run): `../{prev-node}/output/{file}`
- Reference (every run): `../../_shared/{rules-file}.md`

Do NOT load: {other nodes' outputs, earlier runs, the whole workspace}.

## Process
1. If an input is missing or empty, stop and say which.
2. {Do the one thing. A step names its command, run from the tree root. A judgment names the answer file and the options.}

## Outputs
- `{artifact}` -> `output/`
- `answer.md` -> this folder, for a judgment

## Check
{Who or what checks, as one concrete act. A check that is not a person writes `check.md` here, first line `pass` or `fail: <why>`.}
