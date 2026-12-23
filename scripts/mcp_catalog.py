#!/usr/bin/env python3
"""Measure what an MCP server hands the model: its tool catalog, instructions and skill list.

    python -I mcp_catalog.py [options] -- COMMAND [ARG ...]     start a stdio server and ask it
    python -I mcp_catalog.py [options] --from tools.json        measure a saved tools/list result

Speaks MCP over stdio as a client does (initialize, tools/list with paging), then prints a Markdown
report: catalog characters (name + description + input schema, as JSON: what a host sends the
model for each tool), split into descriptions and schemas and by annotation (read-only, destructive,
other, no hints), the server instructions, the skill catalog, the biggest tools, sentences repeated
across descriptions, and the deferred view (name + first description line, all a tool search shows
before it loads a tool).
Tokens are an estimate: characters / --chars-per-token. Standard library only.

  --env KEY=VALUE   set for the server process (repeat); measure each variant or flag separately
  --skills DIR      also count name + description of every SKILL.md under DIR (repeat): the skills
                    a host loads beside the server. A skill the server lists itself counts once
  --call NAME JSON  call a tool and report its result size (repeat). Only tools marked
                    readOnlyHint run; use test data, never anything you may not change
  --allow-unsafe-call  also call tools without readOnlyHint (they may write)
  --budget N        exit 1 if the catalog is over N characters
  --compare FILE    diff against an earlier --json (another variant, branch or release)
  --json FILE       also write every number as JSON
  --top N           tools listed by size (default 15; 0 = all)
  --repeat-min N    report sentences found in at least N descriptions (default 3)
  --chars-per-token N  for the token estimate (default 4)
  --timeout S       seconds to wait for each answer (default 60)
Exit 2 if the server does not answer or an argument is wrong.
"""
import argparse
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
from collections import defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PROTOCOL = "2025-11-25"
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n\s*\n|\n\s*[-*]\s")


def size(obj):
    return len(json.dumps(obj, ensure_ascii=False))


class Stdio:
    """A minimal MCP client over newline-delimited JSON-RPC."""

    def __init__(self, cmd, env, timeout):
        self.err = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace")
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=self.err, env=env, text=True,
                                     encoding="utf-8", bufsize=1)
        self.timeout, self.next_id, self.lines = timeout, 0, queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def send(self, msg):
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def request(self, method, params=None):
        self.next_id += 1
        self.send({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params or {}})
        while True:
            try:
                line = self.lines.get(timeout=self.timeout)
            except queue.Empty:
                raise TimeoutError(f"no answer to {method} within {self.timeout} s")
            if line is None:
                raise ConnectionError(f"server closed before answering {method}")
            try:
                msg = json.loads(line)
            except ValueError:
                continue  # a stray non-JSON line
            if "method" in msg and "id" in msg:  # the server asks us something
                if msg["method"] == "ping":
                    self.send({"jsonrpc": "2.0", "id": msg["id"], "result": {}})
                else:
                    self.send({"jsonrpc": "2.0", "id": msg["id"],
                               "error": {"code": -32601, "message": "not supported by this client"}})
            elif msg.get("id") == self.next_id:
                return msg

    def stderr_tail(self, n=20):
        self.err.flush()
        self.err.seek(0)
        return self.err.read().splitlines()[-n:]

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=10)
        except Exception:
            self.proc.kill()
        self.err.close()


def from_server(cmd, env, timeout, calls, allow_unsafe):
    client = Stdio(cmd, env, timeout)
    try:
        init = client.request("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                             "clientInfo": {"name": "mcp_catalog", "version": "1"}})
        if "error" in init:
            raise ConnectionError(f"initialize failed: {init['error']}")
        client.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        tools, cursor, cursors = [], None, set()
        while True:
            page = client.request("tools/list", {"cursor": cursor} if cursor else {})
            if "error" in page:
                raise ConnectionError(f"tools/list failed: {page['error']}")
            tools += page["result"].get("tools", [])
            cursor = page["result"].get("nextCursor")
            if not cursor:
                break
            if cursor in cursors:
                print(f"tools/list repeated cursor {cursor!r}: stopped paging", file=sys.stderr)
                break
            cursors.add(cursor)
        try:  # the MCP skills extension; most servers answer with an error
            skills = client.request("skills/list")
        except TimeoutError:
            skills = {}
        served = [s.get("frontmatter", s) for s in (skills.get("result") or {}).get("skills", [])]
        hints = {t["name"]: (t.get("annotations") or {}).get("readOnlyHint") is True for t in tools}
        results = []
        for name, args in calls:
            row = {"tool": name, "arguments": args, "chars": 0, "text_chars": 0}
            if name not in hints:
                results.append({**row, "is_error": "not in the catalog, not called"})
                continue
            if not hints[name] and not allow_unsafe:
                results.append({**row, "is_error": "not marked readOnlyHint, not called "
                                                    "(--allow-unsafe-call runs it anyway)"})
                continue
            try:
                answer = client.request("tools/call", {"name": name, "arguments": args})
            except (TimeoutError, ConnectionError, OSError) as e:
                results.append({**row, "is_error": str(e)})
                continue
            res = answer.get("result") or {}
            text = sum(len(c.get("text", "")) for c in res.get("content", []) if c.get("type") == "text")
            err = answer.get("error", {}).get("message") or ("isError" if res.get("isError") else "")
            results.append({**row, "chars": size(res), "text_chars": text, "is_error": err})
        info = init["result"]
        return tools, info.get("instructions") or "", info.get("serverInfo", {}), served, results
    except Exception:
        tail = client.stderr_tail()
        if tail:
            print("last lines the server wrote to stderr:", *tail, sep="\n  ", file=sys.stderr)
        raise
    finally:
        client.close()


def local_skills(folders):
    found = []
    for folder in folders:
        for f in sorted(Path(folder).rglob("SKILL.md")):
            text = f.read_text(encoding="utf-8-sig", errors="replace")
            front = text[3:text.find("\n---", 3)] if text.startswith("---") else ""
            entry = {"path": f.as_posix()}
            for key in ("name", "description"):
                m = re.search(rf"^{key}:\s*(.+)$", front, re.M)
                entry[key] = m.group(1).strip().strip("\"'") if m else ""
            found.append(entry)
    return found


def first_line(text):
    return (text or "").strip().split("\n", 1)[0].strip()


def measure(tools, instructions, server, skills, results, repeat_min):
    rows = []
    for t in tools:
        desc, schema = t.get("description") or "", t.get("inputSchema") or {}
        ann = t.get("annotations") or {}
        kind = ("read-only" if ann.get("readOnlyHint") else
                "destructive" if ann.get("destructiveHint") else
                "other" if "readOnlyHint" in ann or "destructiveHint" in ann else "no hints")
        rows.append({"name": t["name"], "chars": size({"name": t["name"], "description": desc,
                                                       "input_schema": schema}),
                     "description": len(desc), "schema": size(schema),
                     "params": len(schema.get("properties", {})), "kind": kind,
                     "first_line": first_line(desc)})
    rows.sort(key=lambda r: -r["chars"])

    seen = defaultdict(set)
    for t in tools:
        for s in SENTENCE.split(t.get("description") or ""):
            s = " ".join(s.split()).lstrip("-* ")
            if len(s) >= 25:
                seen[s].add(t["name"])
    repeated = sorted(({"sentence": s, "tools": len(n), "chars_saved_if_once": len(s) * (len(n) - 1)}
                       for s, n in seen.items() if len(n) >= repeat_min),
                      key=lambda r: -r["chars_saved_if_once"])

    by_first = defaultdict(list)
    for r in rows:
        by_first[r["first_line"]].append(r["name"])
    deferred = {"chars": sum(len(r["name"]) + len(r["first_line"]) for r in rows),
                "empty_first_line": [r["name"] for r in rows if not r["first_line"]],
                "shared_first_line": [n for line, n in by_first.items() if line and len(n) > 1],
                "long_first_line": [r["name"] for r in rows if len(r["first_line"]) > 200]}

    kinds = {}
    for r in rows:
        k = kinds.setdefault(r["kind"], {"tools": 0, "chars": 0})
        k["tools"] += 1
        k["chars"] += r["chars"]
    skill_chars = sum(len(s.get("name", "")) + len(s.get("description", "")) for s in skills)
    catalog = sum(r["chars"] for r in rows)
    return {"server": server, "tools": len(rows), "catalog_chars": catalog,
            "description_chars": sum(r["description"] for r in rows),
            "schema_chars": sum(r["schema"] for r in rows), "by_kind": kinds,
            "instructions_chars": len(instructions), "skills": len(skills),
            "skill_catalog_chars": skill_chars,
            "fixed_chars": catalog + len(instructions) + skill_chars,
            "repeated": repeated, "deferred": deferred, "results": results, "per_tool": rows}


def report(m, cpt, top, old):
    tok = lambda c: f"~{round(c / cpt):,}"
    out = [f"# MCP catalog: {m['server'].get('name', '?')} {m['server'].get('version', '')}".rstrip(), "",
           "| What the model gets every conversation | Characters | Tokens |", "|---|---:|---:|",
           f"| Tool catalog ({m['tools']} tools) | {m['catalog_chars']:,} | {tok(m['catalog_chars'])} |",
           f"| of which descriptions | {m['description_chars']:,} | |",
           f"| of which input schemas | {m['schema_chars']:,} | |"]
    for kind, k in sorted(m["by_kind"].items()):
        out.append(f"| {kind} tools ({k['tools']}) | {k['chars']:,} | |")
    out += [f"| Server instructions | {m['instructions_chars']:,} | {tok(m['instructions_chars'])} |",
            f"| Skill catalog ({m['skills']} skills, name + description) | {m['skill_catalog_chars']:,} "
            f"| {tok(m['skill_catalog_chars'])} |",
            f"| **Fixed cost** | **{m['fixed_chars']:,}** | **{tok(m['fixed_chars'])}** |", "",
            f"Tokens at {cpt} characters per token, an estimate. The host adds its own wrapping.", ""]

    if old:
        names, old_names = {r["name"] for r in m["per_tool"]}, {r["name"] for r in old["per_tool"]}
        old_chars = {r["name"]: r["chars"] for r in old["per_tool"]}
        out += ["## Compared with the earlier run", "",
                "| | Earlier | Now | Change |", "|---|---:|---:|---:|"]
        for key, label in (("tools", "Tools"), ("catalog_chars", "Catalog"),
                           ("description_chars", "Descriptions"), ("instructions_chars", "Instructions"),
                           ("skill_catalog_chars", "Skill catalog"), ("fixed_chars", "Fixed cost")):
            a, b = old.get(key, 0), m[key]
            pct = f" ({(b - a) / a:+.0%})" if a else ""
            out.append(f"| {label} | {a:,} | {b:,} | {b - a:+,}{pct} |")
        changed = sorted(((r["chars"] - old_chars[r["name"]], r["name"]) for r in m["per_tool"]
                          if r["name"] in old_chars and r["chars"] != old_chars[r["name"]]))
        biggest = changed if len(changed) <= 6 else changed[:3] + changed[-3:]
        out += ["", f"Only now: {', '.join(sorted(names - old_names)) or 'none'}",
                f"Only earlier: {', '.join(sorted(old_names - names)) or 'none'}",
                f"Changed size: {len(changed)} tools"
                + (f", biggest {', '.join(f'{n} {d:+,}' for d, n in biggest)}" if changed else ""), ""]

    shown = m["per_tool"] if top == 0 else m["per_tool"][:top]
    out += [f"## Biggest tools ({len(shown)} of {m['tools']})", "",
            "| Tool | Kind | Chars | Description | Schema | Params |", "|---|---|---:|---:|---:|---:|"]
    out += [f"| {r['name']} | {r['kind']} | {r['chars']:,} | {r['description']:,} | {r['schema']:,} "
            f"| {r['params']} |" for r in shown]

    out += ["", "## Repeated sentences", ""]
    if m["repeated"]:
        out += ["| Tools | Chars saved if said once | Sentence |", "|---:|---:|---|"]
        out += [f"| {r['tools']} | {r['chars_saved_if_once']:,} | {r['sentence'][:120]} |"
                for r in m["repeated"][:15]]
    else:
        out.append("None found.")

    d = m["deferred"]
    out += ["", "## Deferred view (name + first description line)", "",
            f"{d['chars']:,} characters for all tools. Can a model pick the right tool from this alone?", ""]
    for key, label in (("empty_first_line", "No first line"), ("shared_first_line", "Same first line"),
                       ("long_first_line", "First line over 200 characters")):
        if d[key]:
            out.append(f"- {label}: {', '.join(map(str, d[key]))}")
    out += [f"- `{r['name']}`: {r['first_line'][:140]}" for r in shown]

    if m["results"]:
        out += ["", "## Result sizes", "", "| Tool | Arguments | Chars | Text | Error |",
                "|---|---|---:|---:|---|"]
        out += [f"| {r['tool']} | `{json.dumps(r['arguments'])}` | {r['chars']:,} | {r['text_chars']:,} "
                f"| {r['is_error'] or ''} |" for r in m["results"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("command", nargs="*")
    ap.add_argument("--from", dest="source")
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--skills", action="append", default=[])
    ap.add_argument("--call", nargs=2, action="append", default=[], metavar=("NAME", "JSON"))
    ap.add_argument("--budget", type=int)
    ap.add_argument("--compare")
    ap.add_argument("--json")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--repeat-min", type=int, default=3)
    ap.add_argument("--chars-per-token", type=float, default=4.0)
    ap.add_argument("--allow-unsafe-call", action="store_true")
    ap.add_argument("--timeout", type=float, default=60)
    a = ap.parse_args()
    if bool(a.command) == bool(a.source):
        ap.error("give a server command after -- or a saved tools/list result with --from")

    instructions, server, served, results = "", {}, [], []
    if a.source:
        data = json.loads(Path(a.source).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("result", data)
        tools = data.get("tools") if isinstance(data, dict) else data
        if not isinstance(tools, list):
            ap.error(f"{a.source} holds no tools/list result (a list of tools, or {{\"tools\": [...]}})")
        if isinstance(data, dict):
            instructions = data.get("instructions") or ""
        server = {"name": Path(a.source).name}
    else:
        env = dict(os.environ)
        for pair in a.env:
            key, eq, value = pair.partition("=")
            if not key or not eq:
                ap.error(f"--env {pair!r}: write KEY=VALUE")
            env[key] = value
        calls = []
        for name, args in a.call:
            try:
                calls.append((name, json.loads(args)))
            except ValueError as e:
                ap.error(f"--call {name}: arguments are not JSON ({e})")
            if not isinstance(calls[-1][1], dict):
                ap.error(f"--call {name}: arguments must be a JSON object")
        try:
            tools, instructions, server, served, results = from_server(a.command, env, a.timeout, calls,
                                                                       a.allow_unsafe_call)
        except (OSError, TimeoutError, ConnectionError) as e:
            print(f"server did not answer: {e}", file=sys.stderr)
            sys.exit(2)

    skills = list({s.get("name") or s.get("path"): s for s in served + local_skills(a.skills)}.values())
    m = measure(tools, instructions, server, skills, results, a.repeat_min)
    m["env"] = a.env
    old = json.loads(Path(a.compare).read_text(encoding="utf-8")) if a.compare else None
    print(report(m, a.chars_per_token, a.top, old))
    if a.json:
        Path(a.json).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.budget is not None and m["catalog_chars"] > a.budget:
        print(f"\nover budget: catalog {m['catalog_chars']:,} > {a.budget:,} characters")
        sys.exit(1)


if __name__ == "__main__":
    main()
