# MCP audit — what a tool server costs the model, and what a change to it hits

Read this when the tree is, or ships, an MCP server (or any tool catalog a host loads into every conversation) and the owner wants it audited: "audit this MCP server," "why does every chat cost so much," "make the catalog leaner," "what would renaming this tool break." Do not restate the invariants or the other forms; they live in `SKILL.md` and `forms.md`. Pair it with a System map when later agents will also edit the tree.

The files do not show the cost. A host sends the model what the server emits at runtime: descriptions assembled in code, tools registered behind a flag or per deployment, schemas generated from type hints. So every number here comes from a running server, through a real client, at a named commit and flag set.

## The report

This is an Audit-mode run: it writes nothing into the subject tree. The deliverable is one report, copied from [assets/templates/audit-report.md](../assets/templates/audit-report.md), kept outside the tree or handed over in chat: scope, measurements, findings, ranked proposals, outside consumers, questions for the owner. Changes come later, once the owner picks proposals; that run takes the report as its input.

Every number names what produced it: command, commit, variant, flags. A finding with neither a number nor a `path:line` is a hunch; label it one.

## Audit pipeline

This pipeline replaces Restructure steps 1 to 4 in Audit mode; it never changes the subject's files. Stop after step 3: the owner reads the measurements and the task table before findings turn into proposals.

### 1 — Pin the variants

List every shape the catalog ships in: branches on a common trunk (an open-source main and a hosted branch), deployment modes, env switches (a write flag, a read-only mode), user tiers. Measure each on its own; a single number for a server with variants is wrong for all but one. Record commit and flags per variant.

### 2 — Measure what the model gets

Run [scripts/mcp_catalog.py](../scripts/mcp_catalog.py) (from the skill folder, or copied into `_tools/`) once per variant:

```
python -I mcp_catalog.py --json main.json -- <server command>
python -I mcp_catalog.py --env WRITE_FLAG=1 --json main-write.json -- <server command>
```

It speaks MCP over stdio like a host, pages through `tools/list` and reports:

- **the catalog**: name + description + input schema per tool, as JSON, split description vs. schema and read-only vs. other;
- **the fixed cost per conversation**: catalog + server instructions + skill catalog (`--skills DIR` for skills a host loads beside the server; a server that answers `skills/list` is counted too);
- the biggest tools, sentences repeated across descriptions, and the deferred view (step 5).

Quote characters, which are exact; tokens are characters / 4, an estimate. For a server reachable only over HTTP, save one `tools/list` result with any client and pass it with `--from`. `--budget N` turns the number into a check a test or CI can run: a catalog with a budget stops growing by accident.

The fixed cost is paid on every request of every conversation, before the user asks anything. Result size is paid per call: run `--call NAME '{json}'` on 3–5 read-only tools against test data, or feed the tool's result shaping a fixture. The script calls only tools marked `readOnlyHint`; a tool you cannot prove only reads stays uncalled.

### 3 — Run the tasks

Pick 3–5 tasks users actually ask ("how is X doing," "answer the open questions," "compare two of them"). For each, plan the calls the way a model would from the descriptions, then count from code or logs:

| Task | Tool calls | Upstream requests | Counts against quota or rate limit |
|---|---|---|---|

Look for a lookup every conversation pays because the instructions demand it ("get the id from list_x first"), list-then-get-each (N+1), one question spread over five tools where one aggregate would do, and a preview step that costs as much as the real call.

### 4 — Checklist

Walk every tool against the list; each hit becomes a finding with its number.

- **Repeated text**: the same sentence in many descriptions (the script lists them with the characters saved). Say it once in the server instructions, or enforce it in code.
- **Rule in prose**: "always preview first" written into twenty descriptions is twenty copies; a server-side check is none.
- **Raw passthrough**: upstream payloads forwarded unshaped, or a `raw`/`debug` argument that returns them. The model pays for every field it never reads.
- **Result bounds**: every list has a limit, a character cap, a truncation marker and a cursor for the rest; the cap never cuts inside a link or an id.
- **Error paths**: does an error, a refusal or a preview spend quota or an upstream request? Does the error say why, or only "error executing tool"?
- **Always loaded, rarely used**: tools reached once a month that sit in every catalog. Merge them into one tool with an action argument, or gate them behind a flag.
- **Flags and annotations**: write tools disappear when the write flag is off; `readOnlyHint` and `destructiveHint` match what each tool does.

### 5 — Deferred discovery

Hosts with many tools defer them: the model sees names only and searches, and the search shows name + description, often just the first line. Read the script's deferred view as the model would: for each task in step 3, can the right tool be picked from name + first line alone? Flag first lines that are empty, shared by several tools, or spent on a warning instead of what the tool does.

### 6 — Variants and merges

Diff each variant against the trunk: `--compare main.json` lists tools present in only one, size changes and totals. Then list the conflict sites: files both branches edit (`git diff --stat trunk...variant`), budgets each keeps, descriptions that differ. A proposal that rewrites shared descriptions costs one merge per variant; put that beside its saving.

### 7 — Costs outside the files

Some costs never show in a diff. Name them for each proposal:

- **Approvals**: hosts may store user approvals per tool name, and some may pin a skill's approval to a hash of its text. Renaming a tool or editing a skill can then silently revoke what users allowed. Bundle such edits into one release and say so in the changelog.
- **Names in the wild**: permission allowlists, saved prompts and other agents' configs name tools. A removed or renamed tool breaks them: version it as breaking.

### 8 — Who points here

Search before asking. Grep sibling repos and agent configs for the server's module name, its imports and its tool names (`grep -rlE 'server_module|tool_name' ..`, plus host configs, allowlists, scheduled jobs). Code that imports the server's functions directly breaks on an internal rename even when the MCP surface stays the same. Record each consumer with its test command; the change run keeps them green. Then ask the owner for what grep cannot reach (other machines, hosted agents).

### 9 — Entry file and change map

If the server repo's entry file runs past ~60 lines, propose the split in [core.md](core.md), Entry file over 60 lines. A new tool that must touch ten files is a finding in itself; the change map puts the ten in one row.

## Walk test (this form)

1. Does every number in the report name its command, commit and variant?
2. Can the fixed cost per conversation be read off one table, per variant?
3. Does each task list calls, upstream requests and quota, and does each proposal point at the tasks or findings it improves?
4. Does each proposal state its saving, risk, merge cost and outside costs?
5. Is the subject tree unchanged (`git status` clean)?

## Failure modes

- Counting characters in source files instead of what the client receives.
- One number for a server that ships in several variants.
- Calling write tools to measure results.
- Shrinking descriptions until the deferred view no longer picks the right tool.
- Renaming tools for tidiness: every rename revokes approvals and breaks callers nobody listed.
