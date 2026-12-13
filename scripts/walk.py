#!/usr/bin/env python3
"""Walk a decision tree of folders: run steps, stop at judgments, record gaps.

Copy to _tools/ in a workspace and run from anywhere:
    python -I _tools/walk.py TREE [--gaps DIR] [--fresh]
    python -I _tools/walk.py check TREE

TREE is a folder whose CONTEXT.md has  start: <node>  (or is itself a node).
A node is a folder with a CONTEXT.md (or a .md file) whose frontmatter says type:

  step      command, on_pass, on_fail   run the command; the exit code picks the branch
  judgment  question, options, answer   read a written answer; no answer stops the walk
  leaf      (no fields)                 done
  subtree   tree, next                  walk another tree, resume at next when it ends

Commands run from the tree root. A step's verdict is written to check.md beside its
contract: first line  pass  or  fail: <why>. A judgment's answer is a file (answer.md by
default) whose first line names the chosen option. Existing files are used on a rerun, so
a stopped walk resumes from disk. --fresh ignores existing verdicts and answers.

An uncovered stop (a failed step with no on_fail, or an answer with no option) writes a
gap file under gaps/. Gaps with the same node and reason share a file and increment count.

Exit codes:
  0  leaf reached, the walk is done
  1  usage error or unreadable tree
  2  tree broken, a branch target is missing or a node cannot be followed
  3  judgment needed, the answer file is missing
  4  open question, a gap file was written
  5  loop detected, a node was revisited in one walk
Standard library only.
"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

NODE_TYPES = {"step", "judgment", "leaf", "subtree"}
CHECK = "## Check"
LEAF, USAGE, BROKEN, JUDGMENT, OPEN, LOOP = 0, 1, 2, 3, 4, 5
HEADING = re.compile(r"^##\s+Check\b", re.I | re.M)
COMMENT = re.compile(r"\s+#")


def front_matter(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[3:end], text[end + 4:]
    return "", text


def scalar(value):
    value = value.strip()
    if not value:
        return ""
    if value[0] in "\"'":
        end = value.rfind(value[0])
        if end > 0:
            return value[1:end]
    return COMMENT.split(value, maxsplit=1)[0].strip()


def fields(front):
    """Parse the small YAML subset the form uses: scalars, one-level maps and lists."""
    data, parent = {}, None
    for raw in front.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" \t"))
        line = raw.strip()
        if line.startswith("- "):
            if parent is not None:
                if not isinstance(data.get(parent), list):
                    data[parent] = []
                data[parent].append(scalar(line[2:]))
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key, value = key.strip().strip("\"'"), value.strip()
        if indent == 0:
            if not value or value.startswith("#"):
                data[key], parent = {}, key
            else:
                data[key], parent = scalar(value), None
        elif parent is not None:
            if not isinstance(data.get(parent), dict):
                data[parent] = {}
            data[parent][key] = scalar(value)
    return data


def read_doc(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    front, body = front_matter(text)
    return fields(front), body


def rpath(root, path):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def under(path, root):
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve_node(base, target):
    path = Path(target)
    if not path.is_absolute():
        path = base / path
    path = path.resolve()
    if path.is_dir() or path.suffix.lower() != ".md":
        return path / "CONTEXT.md"
    return path


def resolve_tree(base, target):
    path = Path(target)
    if not path.is_absolute():
        path = base / path
    path = path.resolve()
    if path.is_dir():
        return path
    if path.name == "CONTEXT.md" or path.suffix.lower() == ".md":
        return path.parent
    return path


def node_type(data):
    return str(data.get("type") or data.get("kind") or "").strip()


def step_branch(data, outcome):
    names = (("on_pass", "on_success", "pass", "success") if outcome == "pass"
             else ("on_fail", "on_failure", "fail", "failure"))
    for name in names:
        if data.get(name):
            return data[name]
    return data.get("next")


def option_map(data):
    options = (data.get("options") or data.get("branches") or data.get("choices")
               or data.get("answers") or {})
    if not isinstance(options, dict):
        return {}
    return {str(k).strip().strip("\"'"): str(v).strip() for k, v in options.items() if v}


def subtree_target(data):
    return data.get("tree") or data.get("subtree") or data.get("call")


def question_of(data):
    return data.get("question") or data.get("prompt") or data.get("ask")


def answer_name(data):
    return data.get("answer") or data.get("answer_file") or data.get("answer_path") or "answer.md"


def match_option(options, answer):
    candidates = [answer, answer.rstrip(" .,:;!?"), answer.split(":", 1)[0].strip()]
    candidates.extend(answer.split()[:1])
    lowered = {key.lower(): key for key in options}
    for candidate in candidates:
        if candidate and candidate.lower() in lowered:
            return lowered[candidate.lower()]
    return None


def branch_targets(data):
    typ = node_type(data)
    out = []
    if typ == "step":
        for outcome in ("pass", "fail"):
            if step_branch(data, outcome):
                out.append(step_branch(data, outcome))
        if data.get("next"):
            out.append(data["next"])
    elif typ == "judgment":
        out.extend(option_map(data).values())
    elif typ == "subtree" and data.get("next"):
        out.append(data["next"])
    return out


def contract_body(path, body):
    if path.name != "CONTEXT.md":
        contract = path.parent / "CONTEXT.md"
        if contract.is_file():
            try:
                return read_doc(contract)[1]
            except OSError:
                pass
    return body


def validate_node(root, path, data, body, errors):
    rel = rpath(root, path)
    typ = node_type(data)
    if typ not in NODE_TYPES:
        errors.append(f"{rel}: type must be one of {', '.join(sorted(NODE_TYPES))}")
        return
    if not HEADING.search(contract_body(path, body)) and not (data.get("check") or data.get("check_file")):
        errors.append(f"{rel}: its contract has no {CHECK} section")
    if typ == "step":
        if not (data.get("command") or data.get("run")):
            errors.append(f"{rel}: a step needs command:")
    elif typ == "judgment":
        if not question_of(data):
            errors.append(f"{rel}: a judgment needs question:")
        if not option_map(data):
            errors.append(f"{rel}: a judgment needs options:")
    elif typ == "subtree" and not subtree_target(data):
        errors.append(f"{rel}: a subtree needs tree:")


def node_candidates(root):
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        parts = rel.parts[:-1]
        if any(part.startswith(".") or part.startswith("_") for part in parts):
            continue
        if path == root / "CONTEXT.md":
            continue
        try:
            data, _ = read_doc(path)
        except OSError:
            continue
        if node_type(data) in NODE_TYPES:
            yield path.resolve()


def validate_tree(root, seen=None, allow_cycles=False):
    """Return (errors, reachable node paths) for one tree and its subtrees."""
    root = root.resolve()
    seen = set() if seen is None else seen
    if root in seen:
        return [], set()
    seen.add(root)
    errors, visited, state, child_roots = [], set(), {}, set()

    catalog = root / "CONTEXT.md"
    if not catalog.is_file():
        return [f"{rpath(root, root)}: no CONTEXT.md (expected {rpath(root, catalog)})"], visited
    try:
        meta, _ = read_doc(catalog)
    except OSError as exc:
        return [f"{rpath(root, catalog)}: {exc}"], visited
    start = meta.get("start")
    if not start:
        if node_type(meta) in NODE_TYPES:
            start = "."
        else:
            return [f"{rpath(root, catalog)}: the tree has no start:"], visited

    def visit(path, chain):
        if state.get(path) == 1:
            if not allow_cycles:
                errors.append(f"{rpath(root, path)}: cycle: " + " -> ".join(rpath(root, p) for p in chain + [path]))
            return
        if state.get(path) == 2:
            return
        state[path] = 1
        rel = rpath(root, path)
        if not path.is_file():
            errors.append(f"{rel}: branch target does not exist")
            state[path] = 2
            return
        if not under(path, root):
            errors.append(f"{rel}: branch target is outside the tree")
            state[path] = 2
            return
        try:
            data, body = read_doc(path)
        except OSError as exc:
            errors.append(f"{rel}: {exc}")
            state[path] = 2
            return
        visited.add(path)
        validate_node(root, path, data, body, errors)
        if node_type(data) == "subtree" and subtree_target(data):
            child = resolve_tree(path.parent, subtree_target(data))
            child_roots.add(child)
            child_catalog = child / "CONTEXT.md"
            if not child_catalog.is_file():
                errors.append(f"{rel}: subtree has no CONTEXT.md at {rpath(root, child_catalog)}")
            else:
                child_errors, _ = validate_tree(child, seen, allow_cycles)
                errors.extend(child_errors)
        for target in branch_targets(data):
            visit(resolve_node(path.parent, target), chain + [path])
        state[path] = 2

    visit(resolve_node(root, start), [])

    for path in node_candidates(root):
        if path in visited:
            continue
        if any(under(path, child) for child in child_roots):
            continue
        errors.append(f"{rpath(root, path)}: orphan node (not reachable from start)")
    return errors, visited


def check_file(path):
    return path.parent / "check.md"


def read_verdict(path):
    verdict = check_file(path)
    if not verdict.is_file():
        return None
    for line in verdict.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip().lstrip("#").strip()
        if line:
            return line
    return "fail: check.md is empty"


def write_verdict(path, code):
    text = "pass\n" if code == 0 else f"fail: exit {code}\n"
    check_file(path).write_text(text, encoding="utf-8", newline="\n")


def read_answer(path, name):
    answer = Path(name)
    if not answer.is_absolute():
        answer = path.parent / answer
    if not answer.is_file():
        return None
    data, body = read_doc(answer)
    value = data.get("answer") or data.get("choice") or data.get("value")
    if value:
        line = str(value)
    else:
        line = next((x.strip() for x in body.splitlines() if x.strip()), "")
    line = re.sub(r"^(?:answer|choice|value)\s*:\s*", "", line, flags=re.I)
    line = line.strip().lstrip("#").lstrip("-* ").strip().strip("\"'`*").strip().lower()
    return line


def gap(root, gaps_dir, path, reason, fingerprint=""):
    rel = rpath(root, path)
    slug = re.sub(r"[^a-z0-9]+", "-", rel.lower()).strip("-") or "node"
    digest = hashlib.sha1((fingerprint or reason).encode("utf-8")).hexdigest()[:8]
    gaps_dir = gaps_dir if gaps_dir.is_absolute() else root / gaps_dir
    gaps_dir.mkdir(parents=True, exist_ok=True)
    target = gaps_dir / f"{slug}-{digest}.md"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    count, first, status = 1, now, "open"
    if target.is_file():
        try:
            old, _ = read_doc(target)
            first = old.get("first_seen") or now
            status = old.get("status") or status
            count = int(old.get("count") or 1) + 1
        except (OSError, ValueError):
            pass
    target.write_text(
        "---\n"
        "type: gap\n"
        f"node: {json.dumps(rel)}\n"
        f"reason: {json.dumps(reason)}\n"
        f"status: {status}\n"
        f"count: {count}\n"
        f"first_seen: {first}\n"
        f"last_seen: {now}\n"
        "---\n\n"
        f"# Gap - {rel}\n\n"
        "The walk stopped at a place the tree does not cover. This is an open question for\n"
        "the tree, not an invitation to improvise. Add the missing branch, check or node, or\n"
        "retire the gap once a person has decided it is out of scope.\n\n"
        f"- Node: `{rel}`\n"
        f"- Reason: {reason}\n"
        f"- Seen: {count} time(s)\n"
        f"- Last seen: {now}\n",
        encoding="utf-8", newline="\n",
    )
    return target


class Stop:
    def __init__(self, code, message, options=None):
        self.code = code
        self.message = message
        self.options = options or []


def walk_tree(root, trail=frozenset(), gaps_dir=Path("gaps"), fresh=False):
    root = root.resolve()
    try:
        meta, _ = read_doc(root / "CONTEXT.md")
    except OSError as exc:
        return Stop(BROKEN, str(exc))
    start = meta.get("start")
    if not start:
        if node_type(meta) in NODE_TYPES:
            start = "."
        else:
            return Stop(BROKEN, "the tree has no start:")
    return walk_node(root, root, start, trail, gaps_dir, fresh)


def walk_node(root, base, target, trail, gaps_dir, fresh):
    path = resolve_node(base, target)
    rel = rpath(root, path)
    if path in trail:
        return Stop(LOOP, f"loop detected at {rel}")
    if not path.is_file():
        return Stop(BROKEN, f"{rel}: branch target does not exist")
    try:
        data, _ = read_doc(path)
    except OSError as exc:
        return Stop(BROKEN, f"{rel}: {exc}")
    typ = node_type(data)
    here = trail | {path}
    if typ == "leaf":
        return Stop(LEAF, f"leaf reached: {rel}")
    if typ == "step":
        command = data.get("command") or data.get("run")
        if not command:
            return Stop(BROKEN, f"{rel}: a step needs command:")
        verdict = None if fresh else read_verdict(path)
        if verdict is None:
            print(f"step: {command}", file=sys.stderr)
            try:
                code = subprocess.run(command, shell=True, cwd=str(root)).returncode
            except OSError as exc:
                print(f"step failed to start: {exc}", file=sys.stderr)
                code = 127
            write_verdict(path, code)
            verdict = "pass" if code == 0 else f"fail: exit {code}"
        low = verdict.lower()
        if low.startswith("pass"):
            next_target = step_branch(data, "pass")
        elif low.startswith("fail"):
            next_target = step_branch(data, "fail")
        else:
            return Stop(OPEN, str(gap(root, gaps_dir, path, f"check.md did not start with pass or fail: {verdict}", "verdict")))
        if not next_target:
            reason = f"step ended {verdict.split(':', 1)[0]} with no branch for it"
            return Stop(OPEN, str(gap(root, gaps_dir, path, reason, "step-branch")))
        return walk_node(root, path.parent, next_target, here, gaps_dir, fresh)
    if typ == "judgment":
        options = option_map(data)
        if not options:
            return Stop(BROKEN, f"{rel}: a judgment needs options:")
        answer = None if fresh else read_answer(path, answer_name(data))
        if answer is None:
            question = question_of(data) or "(no question written)"
            return Stop(JUDGMENT, f"{rel}: {question}", list(options))
        if not answer:
            reason = "the judgment answer file is empty"
            return Stop(OPEN, str(gap(root, gaps_dir, path, reason, "judgment-empty")))
        match = match_option(options, answer)
        if not match:
            reason = f"judgment answer {answer!r} is not one of: {', '.join(options)}"
            return Stop(OPEN, str(gap(root, gaps_dir, path, reason, "judgment-answer")))
        return walk_node(root, path.parent, options[match], here, gaps_dir, fresh)
    if typ == "subtree":
        child_target = subtree_target(data)
        if not child_target:
            return Stop(BROKEN, f"{rel}: a subtree needs tree:")
        child = resolve_tree(path.parent, child_target)
        result = walk_tree(child, here, gaps_dir, fresh)
        if result.code != LEAF:
            return result
        if data.get("next"):
            return walk_node(root, path.parent, data["next"], here, gaps_dir, fresh)
        return Stop(LEAF, f"subtree returned: {rel}")
    return Stop(BROKEN, f"{rel}: type must be one of {', '.join(sorted(NODE_TYPES))}")


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(LEAF)
    check = bool(args and args[0] == "check") or "--check" in args
    if args and args[0] == "check":
        args = args[1:]
    if "--check" in args:
        args.remove("--check")
    if args and args[0] in ("walk", "run"):
        args = args[1:]
    fresh = "--fresh" in args
    if fresh:
        args.remove("--fresh")
    gaps_dir = Path("gaps")
    if "--gaps" in args:
        i = args.index("--gaps")
        if i + 1 >= len(args):
            sys.exit(__doc__)
        gaps_dir = Path(args[i + 1])
        del args[i:i + 2]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    root = Path(args[0]).resolve()
    if not root.is_dir():
        sys.exit(f"not a tree folder: {root}")

    if check:
        errors, visited = validate_tree(root)
        for error in errors:
            print(error)
        if errors:
            print(f"{len(visited)} nodes, {len(errors)} problem(s)")
            sys.exit(BROKEN)
        print(f"{len(visited)} nodes, ok")
        sys.exit(LEAF)

    result = walk_tree(root, gaps_dir=gaps_dir, fresh=fresh)
    if result.code == JUDGMENT:
        print(f"judgment needed: {result.message}")
        if result.options:
            print("options: " + ", ".join(result.options))
    elif result.code == OPEN:
        print(f"open question: {result.message}")
    elif result.code == LOOP:
        print(result.message)
    elif result.code == BROKEN:
        print("tree broken:")
        print(result.message)
    else:
        print(result.message)
    sys.exit(result.code)


if __name__ == "__main__":
    main()
