#!/usr/bin/env python3
"""Search a large shelf of notes before grepping it: a local full-text index, rebuilt on demand.

    python -I _tools/search.py build [FOLDER ...] [--no-summaries]
    python -I _tools/search.py search "QUERY" [-n 5]
    python -I _tools/search.py status

FOLDER is relative to the workspace root (the folder that holds _tools/); with none, build reuses
the folders of the last build, or the whole root. The index lives in _tools/notes.db: generated,
never hand-edited, never committed. Every .md file is indexed as text chunks by heading, plus a
topic row from its frontmatter (title, description, status, tags). A file over 4,000 characters
also gets one call to Claude Haiku (`claude -p --model haiku`) for a title, the question it
answers, a summary and facts (errors, fixes, commands, decisions). With no `claude` on PATH, or
with --no-summaries, the index keeps text and frontmatter only and says so.

build is incremental: a file whose SHA-256 has not changed is skipped, a file that is gone is
dropped, and each file is saved as it is done, so a killed build resumes where it stopped. A lock
holding the process id stops two builds at once; a lock left by a dead process is taken over.
Each build appends one line to _tools/search.log. "refreshed" moves only when a whole build
succeeds; a failed one keeps the old time and records the error.

search prints a health line first (rows, files, last refresh, files changed since, last error),
then the top hits: path, heading and snippet. Results merge the text, topic and fact rankings by
reciprocal rank fusion, with a small bonus for newer files. Open the file before stating a fact
from it. Standard library only (sqlite3 with FTS5).
"""
import hashlib
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "_tools"
DB = TOOLS / "notes.db"
LOCK = TOOLS / "notes.lock"
LOG = TOOLS / "search.log"
SKIP_DIRS = {".git", ".obsidian", "node_modules", "_archive", "_tools", ".venv", "__pycache__"}
NOT_NOTES = {"_index.md"}
SUMMARY_AT = 4000  # characters; shorter files are cheap enough to read whole
CHUNK = 1500  # characters per text row
SUMMARY_CMD = ["claude", "-p", "--model", "haiku"]
PROMPT = (
    "You index notes for search. Read the note on stdin and reply with JSON only, no prose: "
    '{"title": "...", "question": "the question a person would search to find this note", '
    '"summary": "two or three sentences", "facts": ["each error, fix, command, decision or '
    'number worth finding, one short line each, at most 12"]}'
)


def split(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[3:end], text[end + 4:]
    return "", text


def field(front, name):
    m = re.search(rf"^{name}:\s*(.+)$", front, re.M)
    if not m:
        return ""
    v = m.group(1).strip()
    if v[:1] not in "\"'":
        v = re.split(r"\s+#", v, maxsplit=1)[0]
    return v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" else v


def connect():
    TOOLS.mkdir(exist_ok=True)
    db = sqlite3.connect(DB)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, sha TEXT, mtime REAL, summarised INTEGER);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS rows USING fts5(
            path UNINDEXED, kind UNINDEXED, heading, body, tokenize='porter unicode61');
        """
    )
    return db


def meta(db, key, default=""):
    r = db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return r[0] if r else default


def set_meta(db, key, value):
    db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (key, str(value)))


def notes(folders):
    for folder in folders:
        base = ROOT / folder
        if base.is_file() and base.suffix == ".md":
            yield base
            continue
        for dirpath, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
            for f in sorted(files):
                if f.endswith(".md") and f not in NOT_NOTES:
                    yield Path(dirpath) / f


def chunks(body):
    """Split on headings, then cap each piece, so a hit lands near its answer."""
    heading, buf = "", []
    for line in body.splitlines():
        if re.match(r"#{1,6} ", line) and buf:
            yield from cap(heading, "\n".join(buf))
            buf = []
        if re.match(r"#{1,6} ", line):
            heading = line.lstrip("#").strip()
        buf.append(line)
    if buf:
        yield from cap(heading, "\n".join(buf))


def cap(heading, text):
    text = text.strip()
    for i in range(0, len(text), CHUNK):
        piece = text[i:i + CHUNK]
        if piece.strip():
            yield heading, piece


def summarise(text):
    """One Haiku call. Returns (dict, None) or (None, error)."""
    try:
        out = subprocess.run(
            SUMMARY_CMD + [PROMPT], input=text[:60000], capture_output=True,
            text=True, encoding="utf-8", timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"summary call failed: {e}"
    if out.returncode != 0:
        return None, f"summary call exited {out.returncode}: {out.stderr.strip()[:200]}"
    m = re.search(r"\{.*\}", out.stdout, re.S)
    try:
        data = json.loads(m.group(0)) if m else None
    except ValueError:
        data = None
    if not isinstance(data, dict):
        return None, "summary call returned no JSON"
    return data, None


def index_file(db, rel, text, summary):
    front, body = split(text)
    db.execute("DELETE FROM rows WHERE path=?", (rel,))
    heading = re.search(r"^# (.+)$", body, re.M)
    title = field(front, "title") or (heading.group(1).strip() if heading else Path(rel).stem)
    topic = [title, field(front, "description"), field(front, "status"), field(front, "tags"), rel]
    if summary:
        topic += [str(summary.get("title", "")), str(summary.get("question", "")), str(summary.get("summary", ""))]
    db.execute("INSERT INTO rows VALUES(?,?,?,?)", (rel, "topic", title, "\n".join(t for t in topic if t)))
    for fact in (summary or {}).get("facts", [])[:12]:
        db.execute("INSERT INTO rows VALUES(?,?,?,?)", (rel, "fact", title, str(fact)))
    for h, piece in chunks(body):
        db.execute("INSERT INTO rows VALUES(?,?,?,?)", (rel, "text", f"{title} › {h}" if h and h != title else title, piece))


def pid_alive(pid):
    if os.name == "nt":
        return True  # no cheap check; age decides below
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def take_lock():
    if LOCK.exists():
        try:
            pid = int(LOCK.read_text().strip() or 0)
        except ValueError:
            pid = 0
        old = time.time() - LOCK.stat().st_mtime > 6 * 3600
        if pid and pid_alive(pid) and not old:
            sys.exit(f"a build is already running (pid {pid}); if it is not, delete {LOCK}")
        print(f"taking over a stale lock from pid {pid}")
    LOCK.write_text(str(os.getpid()))


def build(args):
    no_summaries = "--no-summaries" in args
    folders = [a for a in args if not a.startswith("--")]
    TOOLS.mkdir(exist_ok=True)
    take_lock()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("build stopped by SIGTERM"))
    start = time.time()
    db = connect()
    try:
        folders = folders or json.loads(meta(db, "folders", "[]")) or ["."]
        set_meta(db, "folders", json.dumps(folders))
        can_summarise = not no_summaries and shutil.which(SUMMARY_CMD[0]) is not None
        mode = "on" if can_summarise else ("off (--no-summaries)" if no_summaries else "off (claude not found)")
        set_meta(db, "summaries", mode)
        db.commit()
        known = {p: (sha, s) for p, sha, s in db.execute("SELECT path, sha, summarised FROM files")}
        seen, changed, summarised, errors = set(), 0, 0, []
        for f in notes(folders):
            rel = f.relative_to(ROOT).as_posix()
            seen.add(rel)
            try:
                raw = f.read_bytes()
            except OSError as e:
                errors.append(f"{rel}: {e}")
                continue
            sha = hashlib.sha256(raw).hexdigest()
            text = raw.decode("utf-8-sig", errors="replace")
            wants = can_summarise and len(text) > SUMMARY_AT
            if rel in known and known[rel][0] == sha and (known[rel][1] or not wants):
                db.execute("UPDATE files SET mtime=? WHERE path=?", (f.stat().st_mtime, rel))
                continue
            summary = None
            if wants:
                summary, err = summarise(text)
                if err:
                    errors.append(f"{rel}: {err}")
                else:
                    summarised += 1
            index_file(db, rel, text, summary)
            db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?)",
                       (rel, sha, f.stat().st_mtime, 1 if summary else 0))
            db.commit()  # one file at a time, so an interrupted build resumes here
            changed += 1
        gone = [p for p in known if p not in seen]
        for p in gone:
            db.execute("DELETE FROM rows WHERE path=?", (p,))
            db.execute("DELETE FROM files WHERE path=?", (p,))
        now = datetime.now().isoformat(timespec="seconds")
        if errors:
            set_meta(db, "last_error", f"{len(errors)} failed at {now}; first: {errors[0]}")
        else:
            set_meta(db, "last_error", "none")
            set_meta(db, "refreshed", now)
        db.commit()
        line = (f"{now} files={len(seen)} changed={changed} removed={len(gone)} "
                f"summarised={summarised} errors={len(errors)} summaries={mode} "
                f"seconds={time.time() - start:.1f}")
        with LOG.open("a", encoding="utf-8") as log:
            log.write(line + "\n")
        print(line)
        for e in errors[:10]:
            print(f"  error: {e}")
    except BaseException as e:
        set_meta(db, "last_error", f"build stopped: {type(e).__name__}: {e}"[:300])
        db.commit()
        raise
    finally:
        db.close()
        LOCK.unlink(missing_ok=True)


def health(db):
    rows = db.execute("SELECT count(*) FROM rows").fetchone()[0]
    files = dict(db.execute("SELECT path, mtime FROM files"))
    refreshed = meta(db, "refreshed", "never")
    folders = json.loads(meta(db, "folders", "[]")) or ["."]
    stale = 0
    on_disk = set()
    for f in notes(folders):
        rel = f.relative_to(ROOT).as_posix()
        on_disk.add(rel)
        if rel not in files or f.stat().st_mtime > files[rel] + 1:
            stale += 1
    stale += len(set(files) - on_disk)
    ago = ""
    if refreshed != "never":
        hours = (datetime.now() - datetime.fromisoformat(refreshed)).total_seconds() / 3600
        ago = f" ({hours:.0f}h ago)" if hours >= 1 else " (<1h ago)"
    line = (f"index: {rows} rows · {len(files)} files · refreshed {refreshed}{ago} · "
            f"{stale} changed since · summaries {meta(db, 'summaries', 'unknown')} · "
            f"last error: {meta(db, 'last_error', 'none')}")
    if stale or meta(db, "last_error", "none") != "none" or refreshed == "never":
        line += "\n  -> run `python -I _tools/search.py build` before trusting these results"
    return line


def search(args):
    n = 5
    if "-n" in args:
        i = args.index("-n")
        n = int(args[i + 1])
        args = args[:i] + args[i + 2:]
    query = " ".join(args)
    words = re.findall(r"\w+", query)
    if not words:
        sys.exit("search needs some words")
    if not DB.exists():
        sys.exit("no index yet: run `python -I _tools/search.py build`")
    db = connect()
    print(health(db))
    mtimes = dict(db.execute("SELECT path, mtime FROM files"))
    newest = max(mtimes.values(), default=0)
    for joiner in (" AND ", " OR "):  # every word first; any word if that finds nothing
        match = joiner.join('"' + w.replace('"', "") + '"' for w in words)
        scores, best = {}, {}
        for kind in ("topic", "fact", "text"):
            hits = db.execute(
                "SELECT path, heading, snippet(rows, 3, '[', ']', ' … ', 24), bm25(rows, 0, 0, 2.0, 1.0) "
                "FROM rows WHERE rows MATCH ? AND kind=? ORDER BY bm25(rows, 0, 0, 2.0, 1.0) LIMIT 50",
                (match, kind)).fetchall()
            ranked = []
            for path, heading, snip, _ in hits:
                if path not in ranked:
                    ranked.append(path)
                    if path not in best or kind == "text" and best[path][2] != "text":
                        best[path] = (heading, snip, kind)
            for rank, path in enumerate(ranked):
                scores[path] = scores.get(path, 0) + 1 / (60 + rank)
        if scores:
            break
    if not scores:
        print("no hits; try other words, or the file names in _index.md")
        return
    for path in scores:  # newer files win ties: at most a tenth of one top-rank vote
        age_days = (newest - mtimes.get(path, newest)) / 86400
        scores[path] += 0.0016 * max(0.0, 1 - age_days / 365)
    for i, path in enumerate(sorted(scores, key=scores.get, reverse=True)[:n], 1):
        heading, snip, _ = best[path]
        snip = " ".join(snip.split())
        print(f"\n{i}. {path}  —  {heading}\n   {snip}")


def status(_args):
    if not DB.exists():
        sys.exit("no index yet: run `python -I _tools/search.py build`")
    db = connect()
    print(health(db))
    for kind, count in db.execute("SELECT kind, count(*) FROM rows GROUP BY kind"):
        print(f"  {kind}: {count} rows")
    print(f"  folders: {', '.join(json.loads(meta(db, 'folders', '[]')) or ['.'])}")


def main():
    commands = {"build": build, "search": search, "status": status}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
