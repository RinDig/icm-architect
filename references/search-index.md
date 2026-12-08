# Search index - one ranked search instead of many greps

An optional layer for large workspaces: `_tools/search.py` keeps a SQLite full-text index of every note, and a short rule in the entry file sends the agent there before it greps. The agent searches once, gets the best few files with dates and snippets, and opens only those. Read this when a workspace or vault has grown past what one grep answers, or when the owner asks for fewer tokens per answer.

Contents: When it pays · How it fits ICM · Setup · The rule · The timer · Checks · Catches · Levers

Adapted from the "Half the Tokens" field notes (Glitch Cat Club, October 2026), which measured it on one person's notes with Claude Code on Opus, graded blind.

## When it pays

The saving grows with how much searching the agent would otherwise do.

| Situation | Tokens saved per answer (measured) |
|---|---|
| Agent searches ~3,000 notes from another folder | about half |
| Agent opened inside a ~3,000-note vault | about 12% |
| A few hundred notes | none: one grep already finds it, so the index adds a step |

Accuracy stayed about the same: it makes finding cheaper, not answers better. Don't add it to a small workspace; that is over-structuring (SKILL.md, Guardrails).

## How it fits ICM

- **Invariant 7, load only what the step needs.** The index is a way to *prevent* loading: one search result is a page, not nine files.
- **Invariant 9, generated indexes are never hand-edited.** `_search/notes.db` is rebuilt by script, like `_index.md`. Add `_search/` to `.gitignore`.
- **Status on disk.** Every search prints a health line first (rows, last refreshed, last error), so the agent sees a stale or broken index without asking.
- **Catalog, not shelf.** The index points at files; the files stay the one home for each fact. A result is a pointer: open the file before stating a fact from it.
- **No vendor lock.** The summariser is any command that reads a note on stdin and prints JSON. Without one, the index still works on raw text.

It complements, not replaces, the routing files: `AGENTS.md` and `CONTEXT.md` say where to go for a *task*; the index answers "where did I write about X" across shelves.

## Setup

1. Copy `scripts/search.py` into the workspace's `_tools/`. Add `_search/` to `.gitignore`.
2. Choose the summariser, or none. With one, each note over 4,000 characters also gets topic rows (title, the question someone would type to find it, a two-to-three-sentence summary) and fact rows (exact errors and fixes, commands that worked, decisions with reasons, paths), so a search in plain words finds the note even when its raw text used other words. Use a small, cheap model and its full path, e.g. `--summarise "/usr/local/bin/claude -p --model haiku"` (find the path with `which claude`, or `where claude` on Windows). It runs on the owner's plan; ask before using an API key. Set it once in the `ICM_SUMMARISE` environment variable or in the timer's command.
3. **Check before spending.** Run `python -I _tools/search.py update --dry-run` and show the owner the counts: notes found, long notes, summary calls. Estimate time (about 30 minutes per 1,000 long notes at 6 in parallel) and cost, and wait for a yes. This is the stage's check: a person approves the one-off cost.
4. Run `python -I _tools/search.py update`. It saves each note as it finishes, so an interrupted first pass resumes where it stopped.
5. Add the rule (below) to `AGENTS.md`.
6. Set the timer (below).
7. Run three searches about things the owner worked on recently and show the results.

## The rule

Add this block to the root `AGENTS.md`, with the real path. It is routing, so it belongs in the entry file; keep it this short.

```markdown
## Notes index: search before you grep
Before answering about past work, decisions or notes, run:
python -I _tools/search.py search "distinctive words"
- Use the words the note itself would use. If nothing fits, search once more with other words.
- Results are pointers: open the file before stating a fact from it.
- If the first line shows an error or says stale, run: python -I _tools/search.py update
```

In testing the agent followed it in 91 of 92 runs. It is an instruction; nothing forces it.

## The timer

The scheduler only ever runs one command, `python -I <root>/_tools/search.py update`, so the choice is the owner's. Show the options for their computer, one line of trade-offs each, recommend one, and wait:

- **cron** (Linux) or **launchd** (Mac): runs with no agent open; the computer must be on.
- **Task Scheduler** (Windows): same; use `pythonw.exe` so no window opens (the script already starts the summariser with no window).
- **A session-start hook** in the agent: no system setup, but it only refreshes when a session opens, and it adds a wait to that start.

Every six hours is a sensible default. Use full paths. Trigger it once and show that `_search/index.log` gained a line. If you can't install it yourself, give the owner one command to paste.

## Checks

- `update` exits non-zero and writes `last error` when anything failed; `last refreshed` moves only when the whole run succeeded. A run skipped because another holds the lock counts as a failure. A lock left by a killed run is ignored.
- `python -I _tools/search.py status` prints files, rows, last refreshed, last error and the last log line.
- Add to the walk test: does a search for a phrase you know is in the workspace put that file in the top five, and is the health line clean?

## Catches

- **Keyword search.** It depends on the words used; the summaries add the words people search with.
- **The first pass costs once.** After that only new or changed notes cost anything: each note's content fingerprint is stored.
- **Secrets.** Things that look like API keys or passwords are masked before storage, but the index is still a copy of the notes: keep it out of version control and off shared drives.

## Levers

Change one at a time and compare tokens and answers.

- **Don't grep after a hit.** Add to the rule: "If the search found it, don't also grep." Agents often search, then grep anyway, paying twice.
- **Trust the snippet.** Change "open the file before stating a fact" to "open the file only if the snippet doesn't hold the answer". File reads are the biggest single cost; you give up some checking.
- **Fewer results.** `--limit` defaults to 5; each result is a few lines.
- **Check for newer.** Add: "Before answering, search once more for anything newer on the same topic." When answers went wrong, an older note had usually been found first. `--after YYYY-MM-DD` narrows by date.
